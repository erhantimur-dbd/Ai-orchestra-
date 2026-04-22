from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, TypeVar

from pydantic import BaseModel

from orchestrator.contract import ApprovalPolicy
from orchestrator.runner import ApprovalRequired
from orchestrator.tracing import TraceEmitter

InputT = TypeVar("InputT", bound=BaseModel)


@dataclass
class ToolDef:
    name: str
    description: str
    input_model: type[BaseModel]
    fn: Callable[[BaseModel], Any]
    # If True, this tool always gates through the approval queue regardless of
    # the agent's ApprovalPolicy. Use for irreversible actions (sending emails,
    # executing payments, signing contracts, deleting data, public posts).
    irreversible: bool = False


class ToolRegistry:
    """Typed tool registry. Schemas are generated from Pydantic models."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDef] = {}

    def register(
        self,
        name: str,
        *,
        description: str,
        input_model: type[InputT],
        irreversible: bool = False,
    ) -> Callable[[Callable[[InputT], Any]], Callable[[InputT], Any]]:
        def decorator(fn: Callable[[InputT], Any]) -> Callable[[InputT], Any]:
            if name in self._tools:
                raise ValueError(f"tool '{name}' is already registered")
            self._tools[name] = ToolDef(
                name=name,
                description=description,
                input_model=input_model,
                fn=fn,  # type: ignore[arg-type]
                irreversible=irreversible,
            )
            return fn

        return decorator

    def get_schema(self, name: str) -> dict[str, Any]:
        td = self._get(name)
        schema = td.input_model.model_json_schema()
        # Pydantic emits `title`/`description` keys that Claude's schema validator
        # is happy to ignore, so no post-processing is needed.
        return {
            "name": td.name,
            "description": td.description,
            "input_schema": schema,
        }

    def execute(
        self,
        *,
        name: str,
        raw_input: Any,
        approval_policy: ApprovalPolicy,
        trace_id: str,
        tracer: TraceEmitter,
    ) -> str:
        td = self._get(name)
        validated = td.input_model.model_validate(raw_input)

        needs_approval = td.irreversible or approval_policy == ApprovalPolicy.REQUIRE
        if needs_approval:
            tracer.approval_required(
                trace_id=trace_id,
                tool_name=name,
                tool_input=validated.model_dump(),
            )
            raise ApprovalRequired(
                trace_id=trace_id,
                tool_name=name,
                tool_input=validated.model_dump(),
            )

        result = td.fn(validated)
        return result if isinstance(result, str) else str(result)

    def _get(self, name: str) -> ToolDef:
        if name not in self._tools:
            raise KeyError(f"tool '{name}' is not registered")
        return self._tools[name]


default_registry = ToolRegistry()
