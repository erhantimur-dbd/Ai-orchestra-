from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import anthropic

from .budgets import BudgetTracker, KillSwitch
from .contract import AgentConfig
from .tracing import TraceEmitter


class AgentIterationsExceeded(RuntimeError):
    pass


class ApprovalRequired(RuntimeError):
    """Raised when a tool call would require human approval. For week 1–2 the scaffold
    surfaces this as an exception; weeks 5–8 wire it to the approval queue."""

    def __init__(self, trace_id: str, tool_name: str, tool_input: dict[str, Any]):
        super().__init__(f"approval required for tool={tool_name} on trace={trace_id}")
        self.trace_id = trace_id
        self.tool_name = tool_name
        self.tool_input = tool_input


@dataclass
class AgentResult:
    trace_id: str
    text: str
    iterations: int
    total_cost_gbp: float


# Adaptive thinking is supported on Opus 4.7, Opus 4.6, Sonnet 4.6. Haiku 4.5
# does not accept the `thinking` parameter.
_ADAPTIVE_THINKING_MODELS = frozenset(
    {"claude-opus-4-7", "claude-opus-4-6", "claude-sonnet-4-6"}
)


def _extract_text(content: list[Any]) -> str:
    return "".join(getattr(b, "text", "") for b in content if getattr(b, "type", None) == "text")


def run_agent(
    config: AgentConfig,
    user_input: str,
    *,
    tools_registry: Any,
    tracer: TraceEmitter,
    budgets: BudgetTracker,
    kill_switch: KillSwitch,
    client: anthropic.Anthropic | None = None,
) -> AgentResult:
    """Single-task agent runner. Enforces kill switch, budgets, and max iterations.

    Uses the Anthropic SDK with a manual agentic loop so we can gate each turn
    against our own guardrails before making the next API call.
    """

    client = client or anthropic.Anthropic()
    kill_switch.check(config.id)

    tools_schema: list[dict[str, Any]] = [
        tools_registry.get_schema(name) for name in config.tools
    ]
    messages: list[dict[str, Any]] = [{"role": "user", "content": user_input}]
    trace_id = tracer.start(config.id, user_input)

    # Frozen system prompt as a cacheable text block. For prompts above the
    # model's minimum cacheable prefix (~1–4K tokens), subsequent calls on the
    # same trace hit the cache; below the minimum the API silently skips caching.
    system_blocks = [
        {
            "type": "text",
            "text": config.system_prompt,
            "cache_control": {"type": "ephemeral"},
        }
    ]

    thinking_param: dict[str, str] | None = (
        {"type": "adaptive"} if config.model in _ADAPTIVE_THINKING_MODELS else None
    )

    final_response: anthropic.types.Message | None = None
    iteration = 0

    for iteration in range(1, config.max_iterations + 1):
        kill_switch.check(config.id)
        budgets.check(config.id, trace_id, config.max_cost_gbp_per_task)

        create_kwargs: dict[str, Any] = {
            "model": config.model,
            "max_tokens": 16000,
            "system": system_blocks,
            "messages": messages,
        }
        if tools_schema:
            create_kwargs["tools"] = tools_schema
        if thinking_param is not None:
            create_kwargs["thinking"] = thinking_param

        response = client.messages.create(**create_kwargs)

        cached = getattr(response.usage, "cache_read_input_tokens", 0) or 0
        cost = budgets.record_usage(
            trace_id=trace_id,
            model=config.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            cached_input_tokens=cached,
        )
        tracer.turn(
            trace_id=trace_id,
            iteration=iteration,
            stop_reason=response.stop_reason,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            cached_input_tokens=cached,
            cost_gbp=cost,
        )

        if response.stop_reason == "end_turn":
            final_response = response
            break

        if response.stop_reason == "tool_use":
            # Preserve the full assistant turn (including any thinking blocks
            # with signatures) so the next call is well-formed.
            messages.append({"role": "assistant", "content": response.content})

            tool_results: list[dict[str, Any]] = []
            for block in response.content:
                if getattr(block, "type", None) != "tool_use":
                    continue
                tracer.tool_call(
                    trace_id=trace_id,
                    tool_name=block.name,
                    tool_input=dict(block.input) if isinstance(block.input, dict) else {},
                    tool_use_id=block.id,
                )
                try:
                    result_str = tools_registry.execute(
                        name=block.name,
                        raw_input=block.input,
                        approval_policy=config.approval_policy,
                        trace_id=trace_id,
                        tracer=tracer,
                    )
                    tracer.tool_result(trace_id, block.id, result_str, is_error=False)
                    tool_results.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                    )
                except ApprovalRequired:
                    tracer.end(
                        trace_id=trace_id,
                        total_cost_gbp=budgets.task_spend(trace_id).cost_gbp,
                        iterations=iteration,
                        status="awaiting_approval",
                    )
                    raise
                except Exception as exc:  # tool failures are recoverable — tell the model
                    msg = f"tool error: {exc}"
                    tracer.tool_result(trace_id, block.id, msg, is_error=True)
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": msg,
                            "is_error": True,
                        }
                    )

            messages.append({"role": "user", "content": tool_results})
            continue

        raise RuntimeError(f"unexpected stop_reason={response.stop_reason}")
    else:
        tracer.end(
            trace_id=trace_id,
            total_cost_gbp=budgets.task_spend(trace_id).cost_gbp,
            iterations=iteration,
            status="iterations_exceeded",
        )
        raise AgentIterationsExceeded(
            f"agent '{config.id}' exceeded max_iterations={config.max_iterations}"
        )

    assert final_response is not None
    text = _extract_text(final_response.content)
    total_cost = budgets.task_spend(trace_id).cost_gbp
    tracer.end(
        trace_id=trace_id,
        total_cost_gbp=total_cost,
        iterations=iteration,
        status="completed",
    )
    return AgentResult(
        trace_id=trace_id,
        text=text,
        iterations=iteration,
        total_cost_gbp=total_cost,
    )
