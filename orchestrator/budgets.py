from __future__ import annotations

import os
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date

from .contract import (
    MODEL_INPUT_COST_GBP_PER_MTOK,
    MODEL_OUTPUT_COST_GBP_PER_MTOK,
)


class BudgetExceeded(RuntimeError):
    pass


class KillSwitchEngaged(RuntimeError):
    pass


@dataclass
class TaskSpend:
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    cost_gbp: float = 0.0


@dataclass
class BudgetTracker:
    """In-memory spend tracker. Swap for a Postgres-backed version before production."""

    daily_budget_gbp: float
    alert_threshold: float = 0.8
    _today: date = field(default_factory=date.today)
    _daily_cost_gbp: float = 0.0
    _task_spend: dict[str, TaskSpend] = field(default_factory=lambda: defaultdict(TaskSpend))
    _alerted: bool = False

    @classmethod
    def from_env(cls) -> BudgetTracker:
        return cls(
            daily_budget_gbp=float(os.environ.get("ORCHESTRA_DAILY_BUDGET_GBP", "50")),
            alert_threshold=float(os.environ.get("ORCHESTRA_ALERT_THRESHOLD", "0.8")),
        )

    def _roll_day_if_needed(self) -> None:
        today = date.today()
        if today != self._today:
            self._today = today
            self._daily_cost_gbp = 0.0
            self._alerted = False

    def check(self, agent_id: str, trace_id: str, max_task_gbp: float) -> None:
        self._roll_day_if_needed()
        if self._daily_cost_gbp >= self.daily_budget_gbp:
            raise BudgetExceeded(
                f"daily budget of £{self.daily_budget_gbp:.2f} reached; blocking agent={agent_id}"
            )
        task_cost = self._task_spend[trace_id].cost_gbp
        if task_cost >= max_task_gbp:
            raise BudgetExceeded(
                f"task budget of £{max_task_gbp:.2f} reached on trace={trace_id}"
            )

    def record_usage(
        self,
        trace_id: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cached_input_tokens: int = 0,
    ) -> float:
        self._roll_day_if_needed()
        input_rate = MODEL_INPUT_COST_GBP_PER_MTOK.get(model, 5.0)
        output_rate = MODEL_OUTPUT_COST_GBP_PER_MTOK.get(model, 25.0)
        # Cached reads cost ~10% of input; treat uncached tokens at full rate.
        uncached = max(input_tokens - cached_input_tokens, 0)
        cost = (
            uncached * input_rate / 1_000_000
            + cached_input_tokens * input_rate * 0.1 / 1_000_000
            + output_tokens * output_rate / 1_000_000
        )
        spend = self._task_spend[trace_id]
        spend.input_tokens += input_tokens
        spend.cached_tokens += cached_input_tokens
        spend.output_tokens += output_tokens
        spend.cost_gbp += cost
        self._daily_cost_gbp += cost
        if (
            not self._alerted
            and self._daily_cost_gbp >= self.alert_threshold * self.daily_budget_gbp
        ):
            self._alerted = True
            # TODO: wire this to Slack/email once alerts channel is set up.
            print(
                f"[budget-alert] daily spend £{self._daily_cost_gbp:.2f} "
                f"≥ {self.alert_threshold * 100:.0f}% of £{self.daily_budget_gbp:.2f}"
            )
        return cost

    def task_spend(self, trace_id: str) -> TaskSpend:
        return self._task_spend[trace_id]

    def daily_spend_gbp(self) -> float:
        self._roll_day_if_needed()
        return self._daily_cost_gbp


@dataclass
class KillSwitch:
    """Global kill switch. Reads disabled agent IDs from env on each check."""

    _env_var: str = "ORCHESTRA_DISABLED_AGENTS"

    @classmethod
    def from_env(cls) -> KillSwitch:
        return cls()

    def disabled_agents(self) -> set[str]:
        raw = os.environ.get(self._env_var, "").strip()
        if not raw:
            return set()
        return {x.strip() for x in raw.split(",") if x.strip()}

    def check(self, agent_id: str) -> None:
        if agent_id in self.disabled_agents():
            raise KillSwitchEngaged(f"agent '{agent_id}' is disabled via {self._env_var}")
