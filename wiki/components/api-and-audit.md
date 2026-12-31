# API and audit (`app/api/`, `app/audit/`)

## Endpoints: `app/api/main.py`
| Method | Path | What |
|---|---|---|
| GET | `/health` | status, DB up, provider name, auth on/off |
| GET | `/llm/status`, `/llm/models` | provider info and the models a key can see |
| GET | `/policy/{role}` | plain/masked columns and visible tables for a role |
| GET | `/catalog` | full schema, roles, sensitive columns, limits |
| POST | `/query` | run the pipeline; body: `question` or `sql`, `role`, `region`, optional `layers` |
| GET | `/audit?n=` | last n audit records (1-500) |

- The pipeline is built lazily once (`get_pipeline`, `lru_cache`); tests override the dependency.
- Serves the built front end at `/` when `frontend/dist/index.html` exists (`T2S_FRONTEND_DIST` overrides the path). Mounted last so API routes win.
- CORS: localhost origins by regex plus exact origins in `T2S_CORS_ORIGINS`.
- Loads a local `.env` at import (`load_dotenv` in `app/config.py`); real env vars win; `T2S_NO_DOTENV=1` disables it (tests do).
- Request/response models: `app/api/schemas.py`.

## Auth: `app/api/auth.py`
- Optional and **off by default**: without tokens, role and region are caller-asserted.
- `T2S_AUTH_TOKENS` (or `T2S_AUTH_TOKENS_FILE`): entries `<sha256-hex>:<role>[:<region>]`; only digests are stored. `scripts/make_token.py` makes tokens.
- When on: `/query` and `/audit` need a bearer token; a body claiming a different role/region gets 403; `/audit` is admin-only. A malformed entry makes the API refuse authenticated requests rather than run open.

## Audit log: `app/audit/log.py`
- Append-only JSONL at `T2S_AUDIT_PATH` (default `audit_logs/audit.jsonl`, git-ignored). Result rows are never written. `tail(n)` feeds `/audit`.
- Record schema: `docs/ARCHITECTURE.md` ("Audit log schema").

Tests: `tests/test_api.py`, `tests/test_auth.py`, `tests/test_dotenv.py`, `tests/test_pipeline.py`.
