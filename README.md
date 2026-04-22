# Ai Orchestra

Multi-agent orchestration platform. Scope, stack, and 12-week plan live in
[`PROJECT_PLAN.md`](./PROJECT_PLAN.md).

## Layout

```
orchestrator/        agent contract, runner, budgets + kill switch, tracing
tools/               typed tool registry (Pydantic input schemas)
agents/              one subpackage per agent (config, prompt, tools, evals)
  hello_world/       proof-of-life agent
evals/               eval harness (stub this week; wires up weeks 3–4)
infra/               docker-compose for Langfuse + Postgres (pgvector) + Redis
```

## Run the hello-world agent

```bash
cp .env.example .env          # fill in ANTHROPIC_API_KEY
pip install -e ".[dev]"
python -m agents.hello_world.run "What time is it in Istanbul right now?"
```

Traces print as JSONL on stderr; the Langfuse adapter lands once infra is up.

## Bring up infra (Langfuse, Postgres, Redis)

```bash
docker compose -f infra/docker-compose.yml up -d
# open http://localhost:3000, create a project, paste keys into .env
```

## Guardrails

- `ORCHESTRA_DAILY_BUDGET_GBP` caps org-wide daily spend; agents also have a
  per-task cap in `AgentConfig.max_cost_gbp_per_task`. Alerts fire at 80%.
- `ORCHESTRA_DISABLED_AGENTS=agent_id_a,agent_id_b` is the kill switch.
- Every tool call passes through the approval policy on `AgentConfig`. The
  scaffold raises `ApprovalRequired`; the queue UI lands weeks 3–4.
