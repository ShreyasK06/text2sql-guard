# Guards (`app/guards/`)

All guards return a `GuardResult` (`app/types.py`): layer, allow/block, `rule_id`, plain-language `reason`, latency, details. Full rule-id list: [../glossary.md](../glossary.md).

## Policy loader: `policy.py`
- `load_policy()` parses `policies/policy.yaml` and validates it against its own catalog (raises `PolicyError`).
- `Policy` holds `limits`, `schema` (full catalog, grants nothing), `sensitive_columns` (column -> mask kind), the function allowlist and `roles`.
- `RolePolicy`: description, `db_role`, `row_scope` (`none` or `region`), plain columns per table, masked columns, `scrub_patterns`.
- Mask kinds: email, phone, ssn, card, name, date, number, text, secret.
- Default deny: anything not listed for a role is refused. `api_keys` and `users.password_hash` are granted to no role.

## Layer 1, input guard: `input_guard.py`
- Deterministic, pattern based, no LLM. Normalises zero-width chars, homoglyphs and leetspeak first.
- Checks in order: empty, too long (2000 chars), obfuscation, injection phrasing, role override, embedded SQL, destructive intent, restricted-data intent for the role.
- Tuned for precision on benign wording; its docstring says later layers do not rely on it.

## Layers 4-5, allowlist + AST rules: `sql_validator.py`
- `validate_sql(sql, role, policy, check_allowlist=, check_ast=)` returns a `ValidationOutcome` with one result per enabled layer, the SQL to run, and `masked_outputs` (output column index -> mask kind, from column lineage).
- **Allowlist:** tables, columns (resolved via sqlglot `qualify`/scopes), functions and cast types per role; rules on `*`, unresolved columns and masked-column misuse (a masked column may only appear as a bare column in the outermost SELECT list, not in filters, ORDER/GROUP BY aliases or ordinals; see `_analyse_columns`).
- **AST rules:** length cap, single statement, SELECT only, no SELECT INTO, no locking clauses, no system catalogs, no recursive CTEs, caps on joins/subqueries/depth/set ops, cartesian-join check, forced LIMIT (`max_rows`) with a round-trip re-parse check.
- Parse errors fail closed (`*.parse_error`).

## Layer 6, cost gate: `cost_gate.py`
- `check_cost()` asks the executor for `EXPLAIN (FORMAT JSON)` (never runs the query) and blocks over `max_plan_cost` (total cost) or `max_plan_rows` (any node). EXPLAIN failure blocks (`cost.explain_failed`).
- Gotcha: `max_plan_cost` in `policy.yaml` (2,000,000) differs from the dataclass default in `policy.py` (500,000); the YAML comment says it was raised because RLS makes manager plans costly.

## Layer 8, output guard: `output_guard.py`
- `guard_output()` always returns ALLOW; it transforms rows: masks columns by lineage (`output.masked_column`) or by name (`output.masked_by_name`), scrubs PII patterns from text (Luhn-checked cards, ssn, email, phone per role's `scrub_patterns`), replaces likely prompt-injection text with `[REDACTED: possible prompt injection]`, truncates long cells, caps rows.
- The pipeline still handles a block from it defensively (`app/pipeline.py`).

Tests: `tests/test_input_guard.py`, `tests/test_sql_validator.py`, `tests/test_output_guard.py`, `tests/test_policy.py`.
