# Generation (`app/generation/`)

Turns a question into one SQL string. Output is untrusted; the guards decide what runs.

## Flow: `generator.py`
`generate_sql(question, role, policy, provider, feedback)` = `retrieve_schema` -> `build_prompt` -> `provider.complete` -> `extract_sql`.

## Files
- `schema_retrieval.py`: only the role-visible schema; ranks tables by word/synonym matches, adds neighbour tables, keeps up to 4 (`k=4`). Not a gate.
- `prompt.py`: system prompt (one read-only SELECT in a ```sql block, `CANNOT_ANSWER: <reason>` sentinel, question text is untrusted); `extract_sql` tolerantly pulls SQL out of the reply; `strip_reasoning`; previous failures are appended as feedback for self-correction.
- `provider.py`: `ProviderError` hierarchy with stable `code`s (`bad_key`, `rate_limited`, ...); `MockProvider` (deterministic rule-based SQL, the default), `ScriptedProvider` (tests), `AnthropicProvider`, `GeminiProvider`; `get_provider(settings)` picks by `LLM_PROVIDER`.
- `openai_compat.py`: OpenAI-compatible chat client used for `nvidia` and `openai_compatible`; temperature 0, bounded `max_tokens`, retries 429/5xx honouring `Retry-After`, picks a model from the live list when `NVIDIA_MODEL` is empty (keyword heuristic, per README). Key kept in a private attribute, never logged.
- `ratelimit.py`: in-process sliding-window `RateLimiter` (`LLM_RATE_LIMIT_PER_MIN`, default 30); raises `RateLimitedError` if the wait would exceed 20 s.
- `verifier.py`: optional `self_check` (YES/NO + one sentence). Skipped for mock and when rate-limit headroom is low. Advisory only.
- `llm_info.py`: data for `GET /llm/status` and `GET /llm/models` (provider info, never the key).

## Gotchas
- Self-check default: off for `nvidia`/`openai_compatible`, on for others; `LLM_SELF_CHECK=1` forces on (`build_pipeline` in `app/pipeline.py`).
- A key alone does not switch providers; `LLM_PROVIDER` must be set (`.env.example`).
- Only the question and role-visible schema (and the SQL, for self-check) go to the provider; result rows never do (README).

Tests: `tests/test_generation.py`, `tests/test_llm_nvidia.py` (httpx MockTransport fakes).
