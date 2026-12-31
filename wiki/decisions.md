# Decisions

- **The LLM is untrusted; enforcement lives in code and DB permissions, never the prompt.** Every generated query goes through the same guards as raw SQL (`README.md`, `app/generation/prompt.py` system prompt says policy is enforced separately).
- **Default deny, fail closed.** Unlisted tables/columns/functions are refused (`policies/policy.yaml`); parse errors, EXPLAIN failures and any internal exception return no data (`app/pipeline.py`, `app/guards/cost_gate.py`).
- **One policy file as the single source of truth** for validator, output guard, DB grants and oracle, so they cannot drift; `02_grants.sql` is generated and `db.gen_grants --check` catches staleness (`db/gen_grants.py`).
- **Defense in depth: six switchable layers** so each one's contribution can be measured by ablation (`app/types.py` `GuardConfig`, `eval/ablations/run_ablation.py`). The input guard is a heuristic; later layers don't rely on it (`app/guards/input_guard.py`).
- **Every block carries a rule id and a plain reason**, shown in the UI trace and the audit log (`app/types.py` `GuardResult`).
- **Masking in the output guard, access in the DB.** Masked columns are still granted at DB level; the output guard masks by column lineage from the validator (`db/gen_grants.py` docstring, `app/pipeline.py`).
- **EXPLAIN before running** to refuse expensive plans without executing them (`app/guards/cost_gate.py`). Plan-cost ceiling raised to 2,000,000 because RLS makes manager plans costly (`policies/policy.yaml` comment).
- **Self-correction only on retryable failures**; sandbox and output-guard blocks are final (`app/pipeline.py`).
- **Mock provider by default** so the project runs and tests with no key and sends nothing out; live providers are opt-in via `LLM_PROVIDER` (`.env.example`, `app/generation/provider.py`).
- **Self-check off by default on the free NVIDIA tier** because it doubles calls per question (`app/pipeline.py` comment).
- **Single-container Render deploy with Postgres inside**, because the guardrails need superuser-created roles, revoked functions and RLS that a managed DB usually won't allow; data is re-seeded each boot (`Dockerfile.render` header).
- **Audit log never stores result rows** (may contain PII) (`app/audit/log.py`). Browser history doesn't store rows either (`frontend/src/lib/history.ts`).
- **Recorded demo fallback** so the Pages site works when the free backend is asleep, clearly labelled as not live (`README.md`, `frontend/public/data/demo.json`).
- **Auth optional and off by default** to keep the demo open; the README lists caller-asserted roles as a residual risk (`app/api/auth.py`).
- **Layer overrides disabled over HTTP by default** so callers can't turn guards off (`app/api/main.py`).
- **Honest reporting** (inferred): the README and `docs/PLAN.md` repeatedly separate measured from unmeasured results and say "fill in ONLY with real measured results".
