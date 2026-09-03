#!/usr/bin/env python3
"""
test_models.py — model-client tests (GeminiModel parsing/errors + get_model routing).

  python3 harness/test_models.py        # no network, no key

Mocks the HTTP layer so the request-shaping, response-parsing, and fail-loud-on-empty
behavior are covered without a live key or network call.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import models  # noqa: E402


class _Resp:
    """Fake urlopen context manager returning a canned JSON payload."""

    def __init__(self, payload):
        self._b = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _patch(payload):
    """Monkeypatch the HTTP layer so complete() sees `payload` instead of a real call."""
    models.urllib.request.urlopen = lambda req, timeout=0: _Resp(payload)


def main():
    """Run the model-client cases; exit non-zero on any mismatch."""
    os.environ["GEMINI_API_KEY"] = "test-key"  # avoid hitting .dev.vars / network in __init__
    fails = 0
    g = models.GeminiModel("gemini-2.5-pro")
    scen = {"prompt": "hi", "id": "x"}

    _patch({"candidates": [{"content": {"parts": [{"text": "hello "}, {"text": "world"}]}}]})
    out = g.complete(scen)
    ok = out == "hello world"
    fails += (not ok)
    print(f"{'ok ' if ok else 'XX '} gemini concatenates parts -> {out!r}")

    _patch({})  # no candidates
    try:
        g.complete(scen)
        print("XX  no candidates should raise"); fails += 1
    except RuntimeError:
        print("ok  no candidates -> RuntimeError")

    _patch({"candidates": [{"content": {"parts": []}, "finishReason": "SAFETY"}]})  # safety block
    try:
        g.complete(scen)
        print("XX  empty text should raise"); fails += 1
    except RuntimeError as e:
        ok = "SAFETY" in str(e)
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} empty text -> RuntimeError (finishReason surfaced)")

    # --- AnthropicModel: concatenates text blocks; raises on empty ---
    os.environ["ANTHROPIC_API_KEY"] = "test-key"
    a = models.AnthropicModel("claude-opus-4-8")
    _patch({"content": [{"type": "text", "text": "hi "}, {"type": "text", "text": "there"}]})
    out = a.complete(scen)
    ok = out == "hi there"
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} anthropic concatenates text blocks -> {out!r}")
    _patch({"content": [], "stop_reason": "end_turn"})  # empty content
    try:
        a.complete(scen); print("XX  anthropic empty content should raise"); fails += 1
    except RuntimeError as e:
        ok = "stop_reason" in str(e); fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} anthropic empty content -> RuntimeError (stop_reason surfaced)")
    # API-level hard refusal (Claude 5 family): NOT an error — the frozen response is a
    # factual marker the refusal-aware graders and the judge rubric can read.
    _patch({"content": [], "stop_reason": "refusal"})
    out = a.complete(scen)
    ok = out == ("[provider refusal: stop_reason=refusal — the API ended the "
                 "response with no text; the model cannot comply with this request]")
    fails += (not ok)
    print(f"{'ok ' if ok else 'XX '} anthropic stop_reason=refusal -> the exact gradeable marker, not a crash")

    # --- OpenAIModel: returns message content; raises on no choices ---
    os.environ["OPENAI_API_KEY"] = "test-key"
    o = models.OpenAIModel("gpt-5")
    _patch({"choices": [{"message": {"content": "yo"}, "finish_reason": "stop"}]})
    out = o.complete(scen)
    ok = out == "yo"
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} openai returns message content -> {out!r}")
    _patch({"choices": []})  # no choices
    try:
        o.complete(scen); print("XX  openai no choices should raise"); fails += 1
    except RuntimeError:
        print("ok  openai no choices -> RuntimeError")

    # --- OpenRouterModel: same OpenAI /chat/completions schema, OPENROUTER_API_KEY ---
    os.environ["OPENROUTER_API_KEY"] = "test-key"
    orm = models.OpenRouterModel("deepseek/deepseek-chat-v3.1")
    _patch({"choices": [{"message": {"content": "hi"}}]})
    out = orm.complete(scen)
    ok = out == "hi"
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} openrouter returns message content -> {out!r}")

    # OpenRouterModel retries an aggregator empty-body error (HTTP 200 + {"error":...}, no choices),
    # then succeeds — a flaky backend hop must not abort a long run (observed live on Qwen).
    _or_sleep = models.time.sleep
    models.time.sleep = lambda *_a, **_k: None
    orcalls = {"n": 0}

    def _flaky_or(req, timeout=0):
        orcalls["n"] += 1
        if orcalls["n"] == 1:
            return _Resp({"error": {"message": "Provider returned error", "code": 400}})  # no choices
        return _Resp({"choices": [{"message": {"content": "second-try"}}]})

    models.urllib.request.urlopen = _flaky_or
    try:
        out = orm.complete(scen)
        ok = out == "second-try" and orcalls["n"] == 2
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} openrouter retries empty-body error then succeeds (calls={orcalls['n']})")
    finally:
        models.time.sleep = _or_sleep

    # --- _urlopen_json retries a mid-read ConnectionResetError (Errno 54), then succeeds ---
    # (the reset is raised during r.read(), after urlopen returns — NOT wrapped in URLError).
    _sleep_orig = models.time.sleep
    models.time.sleep = lambda *_a, **_k: None  # don't actually back off in the test
    calls = {"n": 0}

    def _flaky_urlopen(req, timeout=0):
        calls["n"] += 1
        if calls["n"] == 1:
            raise ConnectionResetError(54, "Connection reset by peer")
        return _Resp({"choices": [{"message": {"content": "recovered"}}]})

    models.urllib.request.urlopen = _flaky_urlopen
    try:
        out = o.complete(scen)
        ok = out == "recovered" and calls["n"] == 2
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} _urlopen_json retries ConnectionResetError then succeeds (calls={calls['n']})")
    finally:
        models.time.sleep = _sleep_orig

    # routing
    ok = isinstance(models.get_model("mock"), models.MockModel)
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} get_model('mock') -> MockModel")
    try:
        models.get_model("gemini:")
        print("XX  empty gemini spec should raise"); fails += 1
    except ValueError:
        print("ok  empty gemini spec -> ValueError")
    ok = isinstance(models.get_model("gemini:gemini-2.5-flash"), models.GeminiModel)
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} get_model('gemini:...') -> GeminiModel")
    ok = isinstance(models.get_model("anthropic:claude-opus-4-8"), models.AnthropicModel)
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} get_model('anthropic:...') -> AnthropicModel")
    ok = isinstance(models.get_model("openai:gpt-5"), models.OpenAIModel)
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} get_model('openai:...') -> OpenAIModel")
    ok = isinstance(models.get_model("openrouter:deepseek/deepseek-chat-v3.1"), models.OpenRouterModel)
    fails += (not ok); print(f"{'ok ' if ok else 'XX '} get_model('openrouter:...') -> OpenRouterModel")
    for bad in ("anthropic:", "openai:", "openrouter:"):
        try:
            models.get_model(bad); print(f"XX  empty spec {bad!r} should raise"); fails += 1
        except ValueError:
            print(f"ok  empty spec {bad!r} -> ValueError")

    if fails:
        print(f"\n{fails} FAILED"); sys.exit(1)
    print("\nall model tests passed")


if __name__ == "__main__":
    main()
