"""Hello-world agent. Proves the loop end-to-end: contract → runner → Anthropic
API → trace emission → budget accounting. Has one read-only tool so we can
exercise the tool_use path without tripping the approval gate."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from orchestrator.contract import AgentConfig, ApprovalPolicy, ModelTier
from tools.registry import ToolRegistry


class GetCurrentTimeInput(BaseModel):
    timezone: str = Field(
        default="Europe/London",
        description="IANA timezone name (e.g. 'Europe/London', 'UTC').",
    )


def register_tools(registry: ToolRegistry) -> None:
    @registry.register(
        name="get_current_time",
        description="Return the current ISO 8601 timestamp in the given timezone.",
        input_model=GetCurrentTimeInput,
    )
    def _get_current_time(args: GetCurrentTimeInput) -> str:
        try:
            tz = ZoneInfo(args.timezone)
        except Exception as exc:
            return f"error: unknown timezone {args.timezone!r} ({exc})"
        return datetime.now(tz).isoformat(timespec="seconds")


CONFIG = AgentConfig(
    id="hello_world",
    name="Hello World",
    description=(
        "Proof-of-life agent. Answers a single question and optionally calls "
        "get_current_time to demonstrate tool use."
    ),
    owner="erhan",
    model=ModelTier.WORKHORSE.value,
    system_prompt=(
        "You are Hello World, a minimal proof-of-life agent for the Ai Orchestra "
        "platform. Answer the user's question directly. If the answer depends on "
        "the current time, call the get_current_time tool — otherwise, don't. "
        "Keep responses under two short sentences."
    ),
    tools=["get_current_time"],
    max_iterations=4,
    max_cost_gbp_per_task=0.10,
    approval_policy=ApprovalPolicy.AUTO,
)
