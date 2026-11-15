# Force Valid JSON from the Local Model Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The local model (LM Studio via the Local AI gateway) can only return JSON that matches the translation schema.

**Architecture:** `OpenAICompatBackend.chat` gains an optional `response_format`. `LocalFirstRouter.handle` passes a `json_schema` response format (defined beside `SYSTEM_PROMPT`) to the local backend only, and only for translation payloads. The external backend and `ApiTranslator` are unchanged.

**Tech Stack:** Python 3.14 (`py` launcher on this machine), requests, FastAPI, pytest.

**Spec:** `docs/superpowers/specs/2026-11-15-local-json-schema-design.md`

## Global Constraints

- Schema is a top-level **array** of objects (the shape `SYSTEM_PROMPT` and `_extract_json` already use).
- Item fields, all required: `bubble_id` string, `translation_vi` string, `chosen_pronouns` string or null, `confidence_score` number, `notes` string.
- Never send `response_format` to the external backend.
- No new dependencies.
- Do not commit: the working tree has uncommitted user changes in `src/mt/translate_api.py`, `src/localai/quality.py`, `tests/test_chapter_address.py`; the user decides on commits.

## Review Focus

1. Non-translation request to the gateway (user message is not the translation payload) -> no `response_format` sent. Test in Task 2.
2. Escalation to external after a local quality-gate fail -> external call carries no `response_format`. Test in Task 2.
3. `chosen_pronouns` null (narration, unresolved pair) -> schema must allow it. Test in Task 2.
4. Local server rejects `response_format` (HTTP 400) -> already becomes `BackendError("http_400")` and follows the existing escalate/fail path; no new code, covered by existing `test_local_unreachable_escalates` shape.
5. Backend called without `response_format` (external, force-external path) -> request body has no `response_format` key. Test in Task 1.

---

### Task 1: Backend forwards `response_format`

**Files:**
- Modify: `src/localai/backends.py` (`OpenAICompatBackend.chat`)
- Create: `tests/test_localai_backends.py`

**Interfaces:**
- Produces: `OpenAICompatBackend.chat(messages: list[dict], temperature: float = 0.3, model: str | None = None, response_format: dict | None = None) -> str`

- [ ] **Step 1: Write the failing tests** in `tests/test_localai_backends.py`, monkeypatching `src.localai.backends.requests.post` with a fake that records the `json=` kwarg and returns an object with `status_code = 200` and `.json()` -> `{"choices": [{"message": {"content": "[]"}}]}`.

```python
def test_response_format_is_forwarded(monkeypatch):
    sent = _capture(monkeypatch)
    OpenAICompatBackend("local", "http://x/v1", "k", "m").chat(
        [{"role": "user", "content": "hi"}], response_format={"type": "json_object"})
    assert sent["json"]["response_format"] == {"type": "json_object"}

def test_no_response_format_key_by_default(monkeypatch):
    sent = _capture(monkeypatch)
    OpenAICompatBackend("ext", "http://x/v1", "k", "m").chat([{"role": "user", "content": "hi"}])
    assert "response_format" not in sent["json"]
```

- [ ] **Step 2: Run, expect FAIL** — `py -m pytest tests/test_localai_backends.py -v` -> first test fails with `TypeError: ... unexpected keyword argument 'response_format'`.

- [ ] **Step 3: Implement** — add the `response_format` parameter; build the body dict and set `body["response_format"]` only when it is not None.

- [ ] **Step 4: Run, expect PASS** — `py -m pytest tests/test_localai_backends.py -v` -> 2 passed.

### Task 2: Router sends the schema to the local backend

**Files:**
- Modify: `src/mt/translate_api.py` (add `RESPONSE_FORMAT` right after `SYSTEM_PROMPT`)
- Modify: `src/localai/router.py` (`LocalFirstRouter.handle`, import)
- Modify: `tests/test_localai_router.py` (FakeBackend + new tests)
- Modify: `tests/test_localai_gateway.py` (FakeBackend signature only)

**Interfaces:**
- Consumes: `OpenAICompatBackend.chat(..., response_format=...)` from Task 1.
- Produces: `src.mt.translate_api.RESPONSE_FORMAT: dict` =
  `{"type": "json_schema", "json_schema": {"name": "translations", "strict": True, "schema": <array schema per Global Constraints>}}`

- [ ] **Step 1: Update fakes** — in both test files, `FakeBackend.chat(self, messages, temperature=0.3, model=None, response_format=None)` and record `self.response_format = response_format`.

- [ ] **Step 2: Write the failing tests** in `tests/test_localai_router.py`:

```python
from src.mt.translate_api import RESPONSE_FORMAT

def test_local_gets_schema(tmp_path):
    local = FakeBackend(GOOD)
    LocalFirstRouter(local, None, make_cfg(tmp_path)).handle(MSGS)
    assert local.response_format == RESPONSE_FORMAT

def test_external_never_gets_schema(tmp_path):
    local, ext = FakeBackend(BAD), FakeBackend(GOOD)
    LocalFirstRouter(local, ext, make_cfg(tmp_path)).handle(MSGS)
    assert ext.calls == 1 and ext.response_format is None

def test_non_translation_request_gets_no_schema(tmp_path):
    local = FakeBackend("xin chào")
    LocalFirstRouter(local, None, make_cfg(tmp_path)).handle([{"role": "user", "content": "hello"}])
    assert local.response_format is None

def test_schema_allows_null_pronouns():
    item = RESPONSE_FORMAT["json_schema"]["schema"]["items"]
    assert RESPONSE_FORMAT["json_schema"]["schema"]["type"] == "array"
    assert "null" in item["properties"]["chosen_pronouns"]["type"]
    assert set(item["required"]) == {"bubble_id", "translation_vi", "chosen_pronouns", "confidence_score", "notes"}
```

- [ ] **Step 3: Run, expect FAIL** — `py -m pytest tests/test_localai_router.py -v` -> ImportError on `RESPONSE_FORMAT`.

- [ ] **Step 4: Implement** — add `RESPONSE_FORMAT` in `translate_api.py`. In `router.handle`, call `self.local.chat(messages, temperature, response_format=RESPONSE_FORMAT if expected else None)` (`expected` is already computed from `parse_user_payload`). External call unchanged. Import `RESPONSE_FORMAT` from `..mt.translate_api` (same pattern `quality.py` uses for `_extract_json`).

- [ ] **Step 5: Run, expect PASS** — `py -m pytest tests/test_localai_router.py tests/test_localai_gateway.py tests/test_localai_backends.py -v` -> all pass.

- [ ] **Step 6: Full suite** — `py -m pytest -q > %SCRATCH%/pytest.log; tail` -> same pass count as before plus the 6 new tests, no new failures.

### Final check (user, with LM Studio running)

- Restart the gateway (`py -m src.localai`) and the Streamlit app (failed pages were never cached, so they will call the model again), run through page 015 and later pages.
- Expected: no "Lỗi khi dịch trang" from JSON, and no new `JSON: model trả về không phải JSON hợp lệ` lines in `results/localai_gateway_log.jsonl`.
