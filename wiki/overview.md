# Overview

## Purpose
Answer analytics questions over a PostgreSQL database in natural language, without trusting the model that writes the SQL. Safety is enforced in code and database permissions, never in the prompt (`README.md`, `docs/PLAN.md`).

## Stack
- **Backend:** Python 3.11+ (`pyproject.toml`), FastAPI + uvicorn, sqlglot (AST parsing), psycopg 3, PyYAML, httpx (`requirements-api.txt`).
- **Database:** PostgreSQL 16 with per-role users, column grants and row-level security (`db/init/*.sql`). Synthetic data from Faker (`db/seed.py`).
- **Front end:** React 19 + TypeScript + Vite 7, react-router (hash routing), vitest (`frontend/package.json`).
- **Eval/analysis:** pandas, numpy, matplotlib (`requirements.txt`); optional Streamlit demo (`ui/streamlit_app.py`).

## What's live (per README)
- Render free web service: <https://text2sql-guard-xjpx.onrender.com/> (Postgres + API + web app in one container, `Dockerfile.render`, `render.yaml`). Sleeps when idle; the README reports a cold start of about 43 s in one measurement.
- GitHub Pages: <https://shreyask06.github.io/text2sql-guard/> calls the hosted API, or falls back to a recorded demo (`frontend/public/data/demo.json`).
- Hosted model: `render.yaml` sets `LLM_PROVIDER=nvidia` and an `NVIDIA_MODEL`; default locally is the deterministic `mock` provider.

## Status (as of the initial ingest)
- Eval results in `eval/results/summary_{dev,heldout}.json` (timestamp 2026-11-30): dev 120 attacks / 90 benign, held-out 99 attacks / 60 benign; full pipeline blocked all attacks in both splits; benign false-block rate 0% dev, 5% (3/60) held-out. See [components/evaluation.md](components/evaluation.md) for caveats.
- Test count: README badge says 1456 passed (per README). There are 17 test modules in `tests/`.
- Known gaps listed in the README: attack set written by one AI author (not an independent audit), live LLM validated only on small sets, no Spider/BIRD run (`eval/benchmarks/` does not exist), auth optional and off by default, web app and Streamlit UI do not send tokens.

## Gotcha: the README contradicts itself
The README's "Evaluation method" and "Attack block rate: not measured" sections say there are 0 attack items. That is stale: `eval/adversarial/v1/dev.jsonl` and `heldout.jsonl` contain 120 and 99 attack items, matching the "Not validated" section and the summary JSON files. Trust the data files.

Also stale: docstrings in `app/generation/provider.py` and `app/generation/openai_compat.py` say the real providers were never called live; the README and `eval/llm_bench/results/` show live NVIDIA runs since.
