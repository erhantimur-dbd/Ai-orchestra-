# AI Orchestra — Project Plan

Confirmed scope: **Version A** from the brief — a multi-agent orchestration platform with human-in-the-loop gates, live observability, and a roadmap toward greater autonomy as models and evals mature. Version B ("AI employees with no human in the loop") is explicitly **out of scope** for v1.

Owner: Erhan (Digital by Default group)
Branch: `claude/ai-os-architecture-7bL4d`
Timebox to production-ready MVP: **12 weeks**. Productisation track starts in parallel from month 4.

---

## 1. Guiding principles

1. **Prove agents before you build the platform.** Five agents that move revenue beat thirty that demo well.
2. **Observability is an output, not a feature.** The live dashboard is a view on instrumented events — instrument first, render second.
3. **Human approval is the default.** Every irreversible action gates through a review queue until that agent has earned autonomy via evals + production track record.
4. **Cost and loops are first-class failure modes.** Budgets, max iterations, and kill switches exist from day one.
5. **Dogfood before productise.** Run it inside Digital by Default / Dottie / MyDoctors360 before we sell it.

---

## 2. Architecture (four layers)

| Layer | Purpose | Chosen stack | Rationale |
|---|---|---|---|
| Orchestration | Route tasks, manage state, enforce guardrails | **n8n** (workflow backbone) + **LangGraph** (complex agent reasoning) | n8n is already running on the existing server — reuse that investment. LangGraph handles stateful agent graphs cleanly where n8n would get unwieldy. |
| Agents | Specialised roles with prompt, model, tools, memory | LangGraph nodes + shared agent contract | One interface per agent; swappable models. |
| Tools / integrations | What agents can actually do | Typed tool registry (Python) wrapping HubSpot, Stripe, Gmail, Slack, Calendly, DocuSign, internal Postgres | Typed schemas enable validation and eval replay. |
| Observability | Traces, cost, live feed, approval queue | **Langfuse** (self-hosted) + Postgres event store + Next.js dashboard | Open source, self-hosting keeps traces on our infra — matters for MyDoctors360 (UK GDPR). |

Memory: pgvector for semantic recall, Postgres for structured facts, Redis for short-term conversational state.

Model routing:
- Router (classify + dispatch): **Claude Haiku 4.5** — cheap, fast.
- Workhorse (drafting, triage, summarisation): **Claude Sonnet 4.6** — ~80% of volume.
- Senior staff (proposals, strategy, client-facing quality): **Claude Opus 4.7**.
- Redundancy / specialist fallback: GPT-4o, Gemini 2.x long-context.
- Sensitive-data lane: self-hosted open model (Llama 3.3 or Qwen) for MyDoctors360 patient data.

---

## 3. Agent roster and prioritisation

First five agents (chosen for direct revenue/ops impact across the portfolio):

| # | Agent | Business | Revenue/ops impact | Approval gate at launch |
|---|---|---|---|---|
| 1 | Lead qualifier | Digital by Default consultancy | Scores + routes inbound; time-to-first-touch ↓ | Auto-route; notify owner |
| 2 | Proposal drafter | Digital by Default consultancy | Drafts scoped proposals from discovery notes | 100% human approval before send |
| 3 | Dottie support bot | Dottie | Tier-1 deflection + KB maintenance | Auto-reply for high-confidence; escalate otherwise |
| 4 | MyDoctors360 booking agent | MyDoctors360 | Appointment intake, triage, scheduling | Clinician approval for anything clinical |
| 5 | Content / podcast production agent | AI marketplace + DbD brand | Outlines, show notes, social cuts, SEO | Human approval before publish |

Backlog (phase 2+): outbound SDR, invoice chaser, churn predictor, competitor monitor, CV screener, code reviewer, QBR prep. Build order driven by evals + ROI, not by wishlist.

Every agent ships with:
- System prompt (versioned in git)
- Tool allowlist
- Max iterations + max £/task
- Eval set (50–100 representative tasks)
- Approval policy
- Owner (a human who accepts the agent's outputs)

---

## 4. Dashboard (mission control)

Next.js + WebSockets, reading from Langfuse API and the Postgres event store.

MVP views (week 4):
- Live activity feed (scrolling event log).
- Per-agent status cards: idle / working / error, current task, queue depth, today's volume, cost.
- Cost meter by model and agent, with daily budget progress.
- Human-approval inbox.
- Trace explorer (drill into any task → full reasoning chain + tool calls).
- Alerts panel (failures, budget breach, stuck agents, eval regressions).

Explicitly deferred: custom agent builder UI, no-code prompt editor, marketplace — these are productisation concerns.

---

## 5. Guardrails (non-negotiable)

- Max iterations per task (hard stop).
- Max £ per task + max £ per agent per day + org-wide daily ceiling. Alert at 80%.
- Output validators: JSON schema checks, PII redaction, profanity filter. Guardrails AI for structured checks, NeMo Guardrails for policy.
- Kill switch: single button disables a named agent globally.
- Audit log: every tool call, every model call, every approval — immutable, queryable.
- Secrets via a vault (not env files); per-agent scoped credentials.

---

## 6. 12-week plan

### Weeks 1–2 · Foundation
- [ ] Repo scaffold: `orchestrator/`, `agents/`, `tools/`, `dashboard/`, `evals/`, `infra/`.
- [ ] Stand up Langfuse (self-hosted) alongside existing n8n.
- [ ] Postgres + pgvector + Redis provisioned.
- [ ] Shared agent contract defined (Python dataclass + tool registry).
- [ ] CI: lint, types, secret scan, eval runner stub.
- [ ] Budgets + kill switch service (even before first agent).

**Exit criteria:** a "hello-world" agent runs end-to-end through n8n → LangGraph → logs a trace in Langfuse → shows up in a placeholder dashboard.

### Weeks 3–4 · First two agents + dashboard MVP
- [ ] **Lead qualifier** (agent 1) — form/chat intake → enrich → score → route.
- [ ] **Proposal drafter** (agent 2) — discovery notes → draft → approval queue.
- [ ] Dashboard MVP: activity feed, per-agent cards, cost meter, approval inbox, trace explorer.
- [ ] Eval set v1 per agent (50 tasks each).

**Exit criteria:** both agents running against real DbD inbound. Owner (Erhan) can approve/reject proposals from the inbox. Costs tracked.

### Weeks 5–8 · Agents 3–5 + handoffs + hardening
- [ ] Dottie support bot with RAG over Dottie docs.
- [ ] MyDoctors360 booking agent on the sensitive-data lane (self-hosted model).
- [ ] Content/podcast production agent.
- [ ] Cross-agent handoffs (e.g. lead qualifier → proposal drafter).
- [ ] Guardrails hardened: validators, budgets, rate limits.
- [ ] Alerts wired to Slack + email.

**Exit criteria:** five agents in production. Average cost/task tracked. At least one cross-agent handoff live.

### Weeks 9–12 · Productionisation
- [ ] Full eval suite in CI — no prompt/model change ships without green evals.
- [ ] Runbooks: stuck-agent recovery, rollback, incident response.
- [ ] SLOs per agent (latency, cost, accuracy on eval set).
- [ ] Documentation for internal operators.
- [ ] Dogfooding metrics: hours saved, pipeline value touched, deflection rate.

**Exit criteria:** MVP is load-bearing inside DbD. Not "demo-ready" — **"Monday-morning-ready"**.

### Months 4–6 · Productisation track (parallel)
- Package as "AI OS for SMEs" under the Digital by Default / marketplace umbrella.
- Multi-tenancy, per-tenant secrets, billing.
- Agent marketplace (customers subscribe to prebuilt agents).
- Design-partner programme: 3–5 SMEs before open signup.

---

## 7. What we are **not** building

- Fully autonomous AI employees. (Version B.)
- A bespoke LLM. Use frontier + self-hosted open models.
- A unified "one platform to replace everything" before the agents prove their worth.
- A no-code agent builder in v1 — it's a productisation concern, not an MVP concern.
- Anything that requires a user to understand "agents" to get value. They should see outcomes (lead qualified, proposal drafted, ticket resolved), not orchestration.

---

## 8. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Runaway costs from loops/chatty agents | Hard budgets per task/agent/day + kill switch + max iterations. |
| Hallucinated actions (bad email, wrong refund) | Approval gates for all irreversible actions until eval-earned autonomy. |
| Memory/context drift on long tasks | Structured memory (Postgres) + vector (pgvector) + short-term (Redis); summarise between steps. |
| GDPR exposure on MyDoctors360 | Sensitive-data lane on self-hosted open model; no patient data leaves our infra. |
| Platform-before-agents temptation | Hard rule: no platform feature ships unless an agent in production needs it. |
| Model deprecation / provider outage | Router abstracts models; at least two providers wired per tier. |

---

## 9. Immediate next actions (this week)

1. Confirm tech stack picks above (n8n + LangGraph + Langfuse + Postgres/pgvector + Next.js).
2. Pick the owner for each of agents 1–5 (the human who accepts outputs).
3. Scaffold the monorepo directory structure on this branch.
4. Stand up Langfuse on the existing server.
5. Write the agent contract + one "hello-world" agent to prove the loop end-to-end.

---

## 10. Open questions for Erhan

- Preferred language for the orchestrator/agent code: Python (matches LangGraph idiomatically) or TypeScript (matches dashboard)? Recommendation: **Python for agents, TypeScript for dashboard**, shared contracts via JSON Schema.
- Hosting: keep on the existing Ubuntu server (185.230.218.235) for MVP, or go straight to containerised deploy (Hetzner + k3s / Fly.io)? Recommendation: **existing server for weeks 1–8, containerise during weeks 9–12**.
- Design-partner SMEs for the productisation track — any already in mind from the marketplace waitlist?
