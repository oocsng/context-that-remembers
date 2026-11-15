# Force valid JSON from the local model

## Why
Local mode (gateway -> LM Studio qwen3-8b) sometimes returns malformed JSON
("Unterminated string ..."). The gateway log shows failures in runs of 3: the
existing retry asks again with the same prompt and the model breaks the same
way, so the page errors and the whole run stops. Answers are not truncated
(page 015 replayed 18 times: finish=stop, ~3.2k of 8k context).

## Goal / non-goals
- Goal: the local model cannot produce invalid translation JSON.
- Non-goal: remote API path (keeps the existing retry + `strict=False`).
- Non-goal: errors that are not JSON (timeouts, gateway 503) — out of scope.
- Anti-goal: guessing/repairing broken JSON (could silently corrupt translations).

## Approaches considered
1. **Constrained decoding via `response_format: json_schema`** (picked). LM Studio
   then generates only output matching the schema. Verified on the loaded model
   with a top-level array, which is what the prompt and parser already expect.
2. Repair broken JSON after the fact — guesses, may merge or cut translations.
3. Skip failed pages and continue — hides failures instead of preventing them.

## Design
- `src/mt/translate_api.py`: add `RESPONSE_FORMAT`, a `json_schema` describing the
  list the system prompt already asks for: `bubble_id` (string), `translation_vi`
  (string), `chosen_pronouns` (string or null), `confidence_score` (number),
  `notes` (string); all required. It lives next to `SYSTEM_PROMPT`, which owns
  the output format.
- `src/localai/backends.py`: `OpenAICompatBackend.chat(..., response_format=None)`
  adds `response_format` to the request body only when given.
- `src/localai/router.py`: `handle()` passes `RESPONSE_FORMAT` to the **local**
  backend only, and only when the request is a translation payload
  (`parse_user_payload` found dialogues). External backend call unchanged
  (DeepSeek and similar do not accept `json_schema`).
- Quality gate, cache, `ApiTranslator` retry: unchanged.

## Tests
- Router test: local backend receives the schema; external backend does not;
  non-translation messages get no schema.
- Existing fake backends accept the new keyword.
- Manual: run the app on tojime_no_siora through page 015+, gateway log shows no
  "JSON: model trả về không phải JSON hợp lệ".

## Risk
- If the local server is switched to one that rejects `json_schema`, local calls
  fail with `http_400` (visible in the gateway log), not silently.
