"""CLI entrypoint: `python -m agents.hello_world.run "what time is it in Istanbul?"`."""

from __future__ import annotations

import sys

from dotenv import load_dotenv

from orchestrator.budgets import BudgetTracker, KillSwitch
from orchestrator.runner import run_agent
from orchestrator.tracing import TraceEmitter
from tools.registry import default_registry

from .agent import CONFIG, register_tools


def main() -> int:
    load_dotenv()
    register_tools(default_registry)

    user_input = " ".join(sys.argv[1:]).strip() or "What time is it in London right now?"

    tracer = TraceEmitter()
    budgets = BudgetTracker.from_env()
    kill_switch = KillSwitch.from_env()

    result = run_agent(
        config=CONFIG,
        user_input=user_input,
        tools_registry=default_registry,
        tracer=tracer,
        budgets=budgets,
        kill_switch=kill_switch,
    )

    print(result.text)
    print(
        f"\n[trace={result.trace_id} iterations={result.iterations} "
        f"cost=£{result.total_cost_gbp:.6f}]",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
