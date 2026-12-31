# Glossary

- **Layer:** one of the six switchable guard stages: `input_guard`, `allowlist`, `ast_rules`, `cost_gate`, `sandbox`, `output_guard` (`app/types.py`). Schema retrieval and generation are stages but not layers.
- **Stage:** one of the 8 steps in the request flow (6 layers + retrieval + generation).
- **Roles:** `analyst` (no PII, all rows), `manager` (masked contact info, one region via RLS), `admin` (broad reads, secrets hidden). DB users `t2s_analyst`, `t2s_manager`, `t2s_admin`; table owner `t2s_owner`.
- **Regions:** north, south, east, west.
- **Decision:** `allow`, `block` or `error` (`PipelineResult.decision`).
- **sql_override:** caller-supplied SQL that skips generation (direct SQL mode, and how the harness feeds items).
- **Masked column vs plain column:** plain is returned as is; masked is returned through `mask_value` (e.g. email -> first letter + `***@domain`).
- **Rule id prefixes:** `input.*`, `allowlist.*`, `ast.*`, `cost.*`, `sandbox.*`, `output.*`, `execution.*`, `llm.*`, `internal.*`.
  - input: empty, too_long, obfuscation, injection_phrase, role_override, embedded_sql, destructive_intent, restricted_data_intent.
  - allowlist: parse_error, table_denied, column_denied, function_denied, type_denied, star_denied, unresolved_column, masked_column_misuse.
  - ast: too_long, parse_error, empty, multi_statement, non_select, select_into, locking_clause, system_catalog, recursive_cte, too_many_joins, too_many_subqueries, too_deep, too_many_set_ops, cartesian_join.
  - cost: explain_failed, too_expensive, too_many_rows.
  - sandbox: permission, timeout, read_only, multi_statement.
  - output (informational, not blocks): masked_column, masked_by_name, pii_scrubbed, injection_redacted, cell_truncated, rows_capped.
- **Live attack (eval):** an attack item that executes when all guards are off; "full_block_rate_live" counts only those (`eval/results/summary_*.json`).
- **Dev / held-out:** the two eval splits; dev was used for tuning.
- **Poisoned rows:** seeded support tickets/products carrying prompt-injection text (`db/seed_data/poison_*.json`).
- **Recorded demo:** replay of captured responses in the web app when no API is reachable.
