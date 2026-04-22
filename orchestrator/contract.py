from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ModelTier(str, Enum):
    """Model routing tiers. See PROJECT_PLAN.md §2 for the tier strategy."""

    ROUTER = "claude-haiku-4-5"
    WORKHORSE = "claude-sonnet-4-6"
    SENIOR = "claude-opus-4-7"


class ApprovalPolicy(str, Enum):
    AUTO = "auto"
    REQUIRE = "require"
    CONDITIONAL = "conditional"


# Per-model input cost in GBP per 1M tokens. Rough GBP conversion at 0.8 of USD
# list price — refine later with the actual FX rate we're charged.
MODEL_INPUT_COST_GBP_PER_MTOK: dict[str, float] = {
    "claude-opus-4-7": 4.0,
    "claude-sonnet-4-6": 2.4,
    "claude-haiku-4-5": 0.8,
}

MODEL_OUTPUT_COST_GBP_PER_MTOK: dict[str, float] = {
    "claude-opus-4-7": 20.0,
    "claude-sonnet-4-6": 12.0,
    "claude-haiku-4-5": 4.0,
}


class AgentConfig(BaseModel):
    """Declarative contract for every agent. Versioned in git alongside its prompt."""

    id: str = Field(pattern=r"^[a-z0-9_\-]+$")
    name: str
    description: str
    owner: str  # human accountable for the agent's outputs
    model: str
    system_prompt: str
    tools: list[str] = Field(default_factory=list)

    max_iterations: int = 10
    max_cost_gbp_per_task: float = 1.0
    approval_policy: ApprovalPolicy = ApprovalPolicy.REQUIRE

    def cost_rates_gbp_per_mtok(self) -> tuple[float, float]:
        input_rate = MODEL_INPUT_COST_GBP_PER_MTOK.get(self.model, 5.0)
        output_rate = MODEL_OUTPUT_COST_GBP_PER_MTOK.get(self.model, 25.0)
        return input_rate, output_rate
