# text2sql-guard wiki (index)

**What this project is:** a text-to-SQL service for PostgreSQL that treats the LLM as untrusted. A question (or raw SQL) goes through an 8-stage pipeline (6 stages can refuse) and then runs as a read-only, per-role database user; rows come back masked and scoped to the caller's role. One policy file (`policies/policy.yaml`) drives the validator, the output guard, the DB grants and the eval oracle. FastAPI backend, React + Vite front end, Postgres 16, plus an ablation/eval harness.

Read this page first, then only the pages you need.

## Start here
- [overview.md](overview.md): purpose, stack, live demo, status and known gaps.
- [architecture.md](architecture.md): how the parts fit, request flow diagram, fail-closed rules.
- [how-to-run.md](how-to-run.md): Docker, local dev, tests, eval, deploy, env var names.

## Components
- [components/guards.md](components/guards.md): input guard, allowlist + AST rules, EXPLAIN cost gate, output guard, policy loader.
- [components/generation.md](components/generation.md): schema retrieval, prompt, providers (mock, NVIDIA/OpenAI-compatible, Anthropic, Gemini), rate limiter, self-check.
- [components/execution-and-database.md](components/execution-and-database.md): sandboxed executor, Postgres roles, generated grants, RLS, seed data.
- [components/api-and-audit.md](components/api-and-audit.md): FastAPI endpoints, optional bearer-token auth, JSONL audit log.
- [components/frontend.md](components/frontend.md): React console app, live vs recorded-demo mode, plus the legacy Streamlit UI.
- [components/evaluation.md](components/evaluation.md): ablation harness, oracle, stats, LLM benchmark, live attack eval, results files.

## Reference
- [decisions.md](decisions.md): design choices and why.
- [glossary.md](glossary.md): layers, rule ids, roles, project terms.
- [log.md](log.md): wiki change history (append-only).
