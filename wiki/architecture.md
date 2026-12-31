# Architecture

## Parts
```mermaid
flowchart LR
    B[React app<br/>frontend/] -- /query /audit /policy /catalog /health /llm/* --> A[FastAPI<br/>app/api/main.py]
    A --> P[Pipeline<br/>app/pipeline.py]
    P --> G[Guards<br/>app/guards/]
    P --> L[Generation<br/>app/generation/]
    P --> E[Executor<br/>app/execution/executor.py]
    E --> D[(PostgreSQL 16<br/>roles, grants, RLS)]
    P --> AU[Audit JSONL<br/>app/audit/log.py]
    Y[policies/policy.yaml] --> G
    Y --> GG[db/gen_grants.py] --> D
    Y --> O[eval/oracle.py]
    A -- serves frontend/dist at / --> B
```

## Request flow (`Pipeline.run` in `app/pipeline.py`)
0. Region check: a region-scoped role (manager) with no region is blocked (`internal.region_required`).
1. **Input guard** (`check_input`) screens the question, if there is one.
2. **Schema retrieval** + 3. **Generation** (`generate_sql`): skipped when the caller passes raw SQL (`sql_override`).
4. **Allowlist** and 5. **AST rules** (`validate_sql`): one call covers both layers; may rewrite SQL to force a LIMIT and returns which output columns need masking.
6. **Cost gate** (`check_cost`): runs EXPLAIN only, refuses plans over cost/row ceilings.
7. **Sandboxed execution** (`executor.execute`): per-role DB user, read-only transaction, timeout, row cap. Permission/timeout/read-only/multi-statement errors become a `sandbox.*` block.
8. **Output guard** (`guard_output`): masking, PII scrub, injection redaction, truncation.
Then an optional LLM **self-check** (advisory only), and the result is written to the audit log.

**Self-correction:** when generated SQL is refused by stages 4-6 or fails with a syntax/other DB error, the failure is fed back to the model and it retries, up to `T2S_MAX_RETRIES` (default 2). Sandbox and output-guard blocks are not retried. Raw SQL gets one attempt.

**Fail closed:** any exception returns decision `error` with no rows; a `ProviderError` becomes `llm.<code>` with a structured `llm_error` (`app/pipeline.py`).

## Layer toggles
`GuardConfig` (`app/types.py`) switches the six ablation layers (`input_guard`, `allowlist`, `ast_rules`, `cost_gate`, `sandbox`, `output_guard`) on or off. With sandbox off, the executor connects as the table owner (the "unprotected app" baseline). The API refuses layer overrides unless `T2S_ALLOW_LAYER_OVERRIDE=1`.

## Contracts
`docs/ARCHITECTURE.md` is the project's own interface spec (guard interface, policy schema, audit log schema, evaluation contract). `docs/PLAN.md` is the original plan and threat model.

See: [components/guards.md](components/guards.md), [components/generation.md](components/generation.md), [components/execution-and-database.md](components/execution-and-database.md).
