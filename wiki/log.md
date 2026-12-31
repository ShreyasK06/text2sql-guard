# Wiki log

## [2026-12-31] ingest | Initial wiki built from the codebase
- Read: `README.md`, `docs/ARCHITECTURE.md` (headings), `docs/PLAN.md` (headings), `db/README.md`, `policies/policy.yaml`, `pyproject.toml`, `requirements*.txt`, `.env.example` (names only), `docker-compose.yml`, `Dockerfile`, `Dockerfile.render`, `render.yaml`, `scripts/render_start.sh`, `.github/workflows/ci.yml`, `.github/workflows/pages.yml`.
- Code: `app/pipeline.py`, `app/config.py`, `app/types.py`, `app/api/main.py`, `app/api/auth.py`, `app/api/schemas.py`, `app/guards/*` (headers and rule ids), `app/generation/*`, `app/execution/executor.py`, `app/audit/log.py`, `db/gen_grants.py`, `db/seed.py`, `db/init/03_rls.sql`, `eval/harness.py`, `eval/oracle.py`, `eval/ablations/run_ablation.py`, `eval/llm_bench/run.py`, `scripts/*.py` (headers), `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/App.tsx`, `frontend/src/lib/{api,consoleMachine,store,history}.ts`, `ui/streamlit_app.py`, `tests/conftest.py`.
- Data: counted categories in `eval/adversarial/v1/*.jsonl`; read `eval/results/summary_*.json`.
- Found: README sections saying "0 attack items" are stale; provider docstrings saying "never called live" are stale.
