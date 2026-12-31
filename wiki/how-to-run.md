# How to run

Commands as the repo defines them (`README.md`, `db/README.md`, `.github/workflows/`). Windows paths in the README use `.venv\Scripts\`; elsewhere use `.venv/bin/`.

## Full stack with Docker (one port)
```
docker compose up --build     # postgres (host port 54329) + one-shot seed + api on :8000 serving the built React app
```
Default provider is `mock`, so no key is needed. README notes the Docker files were checked with `docker compose config` but not built by the author.

## Local dev
```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/db.py up            # start Postgres in Docker, wait, seed if empty
.venv/bin/python -m uvicorn app.api.main:app # API on http://127.0.0.1:8000
cd frontend && npm ci && npm run dev         # http://localhost:5173
```
For `npm run dev` against a local API, copy `frontend/.env.example` to `frontend/.env.local` and set `VITE_API_BASE`.

DB helpers: `scripts/db.py up|seed|down|reset|status`; regenerate grants with `python -m db.gen_grants` (`--check` to verify).

## Tests
```
pytest -q -p no:cacheprovider        # DB tests (marker `db`) skip when Postgres is down
cd frontend && npm run lint && npm run typecheck && npm test && npm run build
```

## Eval and data refresh
```
python scripts/reproduce.py                          # tests + ablation + figures + RESULTS.md
python -m eval.ablations.run_ablation --split dev --split heldout
python scripts/build_web_data.py                     # eval/results -> frontend/public/data/results.json
python scripts/capture_demo.py --base http://127.0.0.1:8000   # re-record demo.json (mock provider)
python scripts/llm_smoke.py                          # live LLM check, needs a key
```

## Deploy
- **GitHub Pages:** `.github/workflows/pages.yml` runs on every push to `main` (and manual dispatch): `npm ci`, typecheck, test, build with `VITE_BASE=/text2sql-guard/` (auto mode if the repo variable `API_BASE` is set, else demo), upload `frontend/dist`. Only `frontend/` affects the output.
- **CI:** `.github/workflows/ci.yml` on push to `main` and PRs: offline Python suite + front-end lint/typecheck/test/build.
- **Render:** `render.yaml` blueprint, `Dockerfile.render` (Postgres + API + web in one container, re-seeded on every boot by `scripts/render_start.sh`), `autoDeploy: true`.

## Env var names (values never go here)
- DB: `T2S_DB_HOST`, `T2S_DB_PORT`, `T2S_DB_NAME`, `T2S_OWNER_USER`, `T2S_OWNER_PASSWORD`, `T2S_ROLE_PASSWORD`, `T2S_SUPERUSER_PASSWORD` (compose).
- LLM: `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY`, `NVIDIA_API_KEY`, `NVIDIA_MODEL`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `LLM_RATE_LIMIT_PER_MIN`, `LLM_SELF_CHECK`; legacy `T2S_LLM_PROVIDER`, `T2S_LLM_MODEL`.
- App: `T2S_AUDIT_PATH`, `T2S_POLICY_PATH`, `T2S_MAX_RETRIES`, `T2S_WATCHDOG_MS`, `T2S_UNSANDBOXED_ROW_CAP`, `T2S_CORS_ORIGINS`, `T2S_FRONTEND_DIST`, `T2S_NO_DOTENV`, `T2S_AUTH_TOKENS`, `T2S_AUTH_TOKENS_FILE`, `T2S_ALLOW_LAYER_OVERRIDE`, `PORT` (Render).
- Front end: `VITE_API_BASE`, `VITE_BASE`, `VITE_MODE`.
Template: `.env.example` (copy to `.env`, which is git-ignored).
