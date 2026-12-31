# Execution and database (`app/execution/`, `db/`)

## Executor: `app/execution/executor.py`
- `PostgresExecutor(settings, limits)` with `execute()` and `explain()`; connections cached per key.
- **Sandbox on:** connect as the role's DB user (`t2s_analyst` / `t2s_manager` / `t2s_admin`), extended protocol (exactly one statement), `READ ONLY` transaction, `SET LOCAL statement_timeout`, `SET LOCAL app.current_region` for RLS, row cap, always rolled back.
- **Sandbox off** (ablation baseline): connect as the table owner, simple protocol, read-write, watchdog timeout (`T2S_WATCHDOG_MS`), row cap `T2S_UNSANDBOXED_ROW_CAP`, always rolled back. Transaction-control statements are refused first so the eval DB can never be changed (harness safety, not a counted layer).
- `classify_error` maps DB errors to kinds: permission, timeout, watchdog, read_only, multi_statement, syntax, other. The region value is checked against a fixed set before it goes into `SET LOCAL`.

## Database: `db/`
- `db/init/00_roles.sql`: roles, locked-down `public` schema, per-role defaults, revokes risky functions (`pg_sleep*`, `set_config`, `lo_import/export`, etc.) from PUBLIC (`db/README.md`).
- `db/init/01_schema.sql`: tables users, employees, products, orders, order_items, payments, support_tickets, api_keys.
- `db/init/02_grants.sql`: **generated** by `python -m db.gen_grants` from `policies/policy.yaml`; plain + masked columns get SELECT grants. `--check` exits 1 if stale. Do not edit by hand.
- `db/init/03_rls.sql`: analyst/admin see all rows; manager sees only `app.current_region` (child tables via parent). Empty region means no rows. RLS not forced, so the owner bypasses it.
- `db/seed.py`: deterministic Faker data; overwrites some tickets/products with poisoned rows from `db/seed_data/poison_*.json` (data-borne prompt injection). Row counts are listed in `db/README.md`.
- Init scripts only run on a fresh volume: after editing `db/init/`, run `python scripts/db.py reset`.

Credentials come from env vars (`T2S_OWNER_USER`, `T2S_OWNER_PASSWORD`, `T2S_ROLE_PASSWORD`); `app/config.py` has a local-dev default for the throwaway compose DB.

Tests: `tests/test_executor.py`, `tests/test_db_sandbox.py` (needs Postgres, marked `db`), `tests/test_gen_grants.py`.
