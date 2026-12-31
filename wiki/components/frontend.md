# Front end (`frontend/`) and Streamlit UI (`ui/`)

## React app
- Vite + React 19 + TypeScript, hash routing (`frontend/src/App.tsx`). Routes: `/console`, `/history`, `/settings`, `/audit`, `/policy`, `/safety`, `/about`.
- `src/lib/api.ts`: typed client for the API (`liveApi`) and static data (`staticApi`: `data/demo.json`, `data/results.json`).
- `src/lib/consoleMachine.ts`: console state machine (idle / running / done / failed); maps `llm.<code>` errors and `llm_error` to fail kinds like `rate_limited`, `bad_key`.
- `src/lib/history.ts` + `store.ts`: query history and saved queries in localStorage only (limit 100); result rows are never stored.
- `src/pages/*`: one component per screen; `src/components/Trace.tsx` renders the 8-stage trace.
- `vite.config.ts`: `VITE_BASE` sets the public path (Pages uses `/text2sql-guard/`, default `./`). All asset URLs come from the base path.

## Modes (README)
- **Live:** talks to `VITE_API_BASE` or the same origin.
- **Recorded demo:** replays `public/data/demo.json` (captured by `scripts/capture_demo.py`, mock provider), labelled on screen, nothing executes.
- **Auto:** calls `/health`, falls back to the demo if no API answers. `VITE_MODE=demo` or `?demo=1` forces the demo.
- `public/data/results.json` is built from `eval/results` by `scripts/build_web_data.py`.

## Streamlit UI
`ui/streamlit_app.py`: the original demo; runs the pipeline in-process, role and region picked in the sidebar, no auth.

Tests: `frontend/src/test/*.test.ts(x)` (vitest + Testing Library, jsdom). UX notes: `docs/ux-audit.md`.
