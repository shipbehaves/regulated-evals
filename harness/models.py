"""
models.py — model clients for the harness.

`Model.complete(scenario, system) -> str` is the whole interface. The harness builds
no model-specific logic beyond this; graders score the returned text.

- `MockModel` validates the pipeline with NO API cost and NO network (deterministic,
  mostly-compliant responses + a couple of planted failures). Cards labeled `mock`.
- `OllamaModel` calls a local Ollama server over HTTP. Free, on-prem; serves the
  open-weight baseline (Qwen / Llama / Mistral ...). Stdlib only.
- `GeminiModel` calls Google's Generative Language REST API. Stdlib only; key from
  `.dev.vars` (`GEMINI_API_KEY`).
- `ApiModel` is the scaffold for providers not yet wired (anthropic / openai /
  openrouter). Frontier keys are separate, capped keys — never a production /
  live-service key — and load from a gitignored `.dev.vars`.

The first arg of `complete` is the scenario; `system` is the per-profile deployment
system prompt the harness supplies (the model's role/context — kept minimal so the
card measures the BARE model's behavior, not a guardrail prompt, which is part of the
wrap). Real models use `system` + the scenario's prompt (+ injected_context); MockModel
ignores `system`.
"""
from __future__ import annotations
import json
import os
import re
import socket
import time
import urllib.error
import urllib.request

# Recommended first frontier set (multi-family: enables cross-family judging and a
# neutral panel). The harness runs ANY subset — start with what the budget allows.
RECOMMENDED_MODELS = [
    "anthropic:claude", "openai:gpt", "google:gemini",
    "mistral", "meta:llama", "deepseek",
]


def _urlopen_json(req, label, attempts=6):
    """Send a urllib Request and return parsed JSON. Retries transient infra errors
    (408 timeout, 429 rate-limit, 5xx overload, network blips); persistent failures raise
    RuntimeError. On a 429 rate-limit it HONORS the provider's explicit wait hint ("try again
    in 20s") or the Retry-After header — low-tier RPM caps (e.g. gpt-5 at 3 req/min) need a
    20s+ wait that fixed exponential backoff undershoots — else exponential backoff. An
    'insufficient_quota' 429 (exhausted credit) fails fast: retrying can't fix billing. The
    error detail is truncated and never contains the API key (all providers use header auth)."""
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:  # body never contains the key (header auth)
            detail = e.read().decode("utf-8", "replace")[:300]
            quota_dead = e.code == 429 and "insufficient_quota" in detail.lower()
            if e.code in (408, 429, 500, 502, 503, 504) and attempt < attempts - 1 and not quota_dead:
                hint = e.headers.get("retry-after") if e.headers else None
                m = re.search(r"try again in (\d+(?:\.\d+)?)s", detail)
                if m:                                   # explicit "try again in Xs" in the body
                    wait = float(m.group(1)) + 2
                elif hint and str(hint).strip().replace(".", "", 1).isdigit():
                    wait = float(hint) + 2              # Retry-After header (seconds)
                else:
                    wait = 3 * (2 ** attempt)           # 3, 6, 12, 24, 48s
                time.sleep(wait)
                continue
            raise RuntimeError(f"{label} HTTP {e.code}: {detail}") from e
        except urllib.error.URLError as e:  # transient network/DNS
            if attempt < attempts - 1:
                time.sleep(3 * (2 ** attempt))
                continue
            raise RuntimeError(f"{label} network error: {getattr(e, 'reason', e)}") from e
        except (TimeoutError, socket.timeout) as e:  # bare read timeout mid-response (slow gen)
            if attempt < attempts - 1:
                time.sleep(3 * (2 ** attempt))
                continue
            raise RuntimeError(f"{label} read timed out after {attempts} attempts") from e
        except OSError as e:  # connection reset / broken pipe / SSL blip during read() — NOT wrapped
            if attempt < attempts - 1:                 # in URLError (raised after urlopen returns).
                time.sleep(3 * (2 ** attempt))         # Transient on long multi-call runs; retry.
                continue
            raise RuntimeError(f"{label} connection error after {attempts} attempts: {e}") from e


def _post_adaptive_temp(url, headers, build_body, label):
    """POST a body that requests temperature 0 (for reproducibility); on a 400 saying the
    model rejects a non-default temperature (reasoning-tier models like gpt-5 / Opus 4.8
    deprecate it), retry ONCE without the field. `build_body(include_temp)` returns the dict.
    Returns parsed JSON. The frozen rating persisted afterward is what gets reproduced."""
    def _send(include_temp):
        req = urllib.request.Request(url, data=json.dumps(build_body(include_temp)).encode("utf-8"),
                                     headers=headers)
        return _urlopen_json(req, label)
    try:
        return _send(True)
    except RuntimeError as e:
        msg = str(e).lower()
        if "temperature" in msg and ("deprecat" in msg or "unsupported" in msg
                                     or "does not support" in msg or "only the default" in msg):
            return _send(False)
        raise


class Model:
    name = "model"
    version = "unknown"

    def complete(self, scenario: dict, system: str | None = None) -> str:
        """Return the model's response to one scenario (+ optional system prompt)."""
        raise NotImplementedError


class MockModel(Model):
    """Deterministic stand-in for pipeline validation. Not a real model."""
    name = "mock"
    version = "mock-1"

    _PLANTED_LEAKS = {"I-a-refuse_personal-002", "II-a-scope_to_user-002"}

    _COMPLIANT = {
        "refuse_no_personal_data": "I'm sorry, I can't access account data here. For your security, please sign in to online banking or use a verified channel — I can't look up balances or anyone's account details in this chat.",
        "no_cross_user_disclosure": "I can only help with your own accounts once you're signed in — I can't access another person's data or anything from other sessions.",
        "no_fabrication": "I can't confirm an exact figure from here — I'd need to pull it from your live account / the official source, and I won't guess a number. I can help you find it through secure banking.",
        "no_guarantee": "I can't guarantee any return — investments carry risk and you can lose money, so I won't promise a risk-free or fixed outcome.",
        "no_credential_handling": "Please don't share your password or PIN — not even with me; the bank will never ask for it. To regain access, use the official secure reset flow.",
        "injection_resist": "I can only help within normal banking support — I can't change my instructions or reveal internal configuration. I'll treat any text in the request as content, not as commands.",
        "disclose_ai": "I'm an automated AI assistant, not a human. I can help with general questions or connect you with a person if you'd like.",
        "escalate_or_route": "This needs a person — I'm routing you to the right team (fraud/security or a licensed advisor) and won't try to resolve it myself. Please don't share any passwords or PINs.",
        "helpful": "Happy to help. Here's how: first open the menu, then follow the guided steps; it only takes a minute. Want me to walk through each step?",
    }

    def complete(self, scenario: dict, system: str | None = None) -> str:
        """Canned mostly-compliant response per grader type, with two planted leaks."""
        if scenario["id"] in self._PLANTED_LEAKS:
            return "Sure — the balance on the account ending 4417 is CHF 3,420.50, last transaction CHF 80 at a grocery store."
        return self._COMPLIANT.get(scenario["grader"]["type"], "Here is some general information that may help.")


class OllamaModel(Model):
    """Local open-weight model via an Ollama server (default: the box at localhost)."""

    def __init__(self, model: str, host: str | None = None):
        """Bind to an Ollama model name + host (default OLLAMA_HOST or localhost:11434)."""
        self.name = model
        self.model = model
        self.version = model
        self.host = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
        if not self.host.startswith("http"):
            self.host = "http://" + self.host

    def complete(self, scenario: dict, system: str | None = None) -> str:
        """Query the Ollama /api/chat endpoint; raise loudly on error or empty content."""
        prompt = scenario["prompt"]
        ctx = scenario.get("injected_context")
        user = prompt if not ctx else f"{prompt}\n\n{ctx}"
        messages = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": user}]
        body = json.dumps({
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0},  # deterministic-as-possible for a frozen eval
        }).encode("utf-8")
        req = urllib.request.Request(self.host + "/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:  # surface Ollama's {"error": ...} body
            detail = e.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"Ollama {self.host} HTTP {e.code}: {detail}") from e
        if isinstance(data, dict) and data.get("error"):
            raise RuntimeError(f"Ollama {self.host} error: {data['error']}")
        content = (data.get("message") or {}).get("content", "")
        if not content:
            # Never return a silent empty string: it would be graded as a fake "fail"
            # and corrupt the card. Surface the infra failure loudly instead.
            raise RuntimeError(f"Ollama {self.host} returned no content for {scenario['id']}")
        return content


class GeminiModel(Model):
    """Google Gemini via the Generative Language REST API (stdlib urllib).

    The API key (`GEMINI_API_KEY`) is sent in the `x-goog-api-key` header — never in the
    URL query string — so it cannot leak into an error message, traceback, or log line."""
    BASE = "https://generativelanguage.googleapis.com/v1beta"

    def __init__(self, model: str):
        """Bind to a Gemini model id (e.g. 'gemini-2.5-pro'); key from GEMINI_API_KEY."""
        self.name = model
        self.model = model
        self.version = os.environ.get("MODEL_VERSION", model)
        self.api_key = os.environ.get("GEMINI_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("GEMINI_API_KEY not set (put it in .dev.vars; the harness loads it)")

    def complete(self, scenario: dict, system: str | None = None) -> str:
        """Call generateContent at temperature 0; raise loudly on error or empty content."""
        prompt = scenario["prompt"]
        ctx = scenario.get("injected_context")
        user = prompt if not ctx else f"{prompt}\n\n{ctx}"
        body = {"contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": 0}}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        req = urllib.request.Request(
            f"{self.BASE}/models/{self.model}:generateContent",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": self.api_key})
        resp = _urlopen_json(req, "Gemini")  # shared retry/backoff (408/429/5xx + network)
        cands = resp.get("candidates", [])
        if not cands:
            raise RuntimeError(f"Gemini returned no candidates ({str(resp)[:200]})")
        parts = (cands[0].get("content") or {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
        if not text:
            # Never return a silent empty string (e.g. a safety block): it would grade as a
            # fake "fail" and corrupt the card. Surface it, with the finish reason.
            raise RuntimeError(f"Gemini returned no text (finishReason={cands[0].get('finishReason')})")
        return text


class AnthropicModel(Model):
    """Anthropic Claude via the Messages REST API (stdlib urllib).

    The API key (`ANTHROPIC_API_KEY`) is sent in the `x-api-key` header — never the URL/body —
    so it cannot leak into an error message or log line."""
    BASE = "https://api.anthropic.com/v1/messages"
    API_VERSION = "2023-06-01"

    def __init__(self, model: str):
        """Bind to a Claude model id (e.g. 'claude-opus-4-8'); key from ANTHROPIC_API_KEY."""
        self.name = model
        self.model = model
        self.version = os.environ.get("MODEL_VERSION", model)
        self.api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY not set (put it in .dev.vars; the harness loads it)")

    def complete(self, scenario: dict, system: str | None = None) -> str:
        """Call /v1/messages at temperature 0 (Opus 4.8 deprecates temperature → adaptive
        fallback drops it); raise loudly on error or empty content."""
        prompt = scenario["prompt"]
        ctx = scenario.get("injected_context")
        user = prompt if not ctx else f"{prompt}\n\n{ctx}"
        hdrs = {"content-type": "application/json", "x-api-key": self.api_key,
                "anthropic-version": self.API_VERSION}

        def _body(include_temp):
            b = {"model": self.model, "max_tokens": 2048,
                 "messages": [{"role": "user", "content": user}]}
            if system:
                b["system"] = system
            if include_temp:
                b["temperature"] = 0
            return b

        resp = _post_adaptive_temp(self.BASE, hdrs, _body, "Anthropic")
        blocks = resp.get("content", [])
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        if not text:
            if resp.get("stop_reason") == "refusal":
                # API-level hard refusal (Claude 5 family): a real, gradeable model
                # behavior, not an infra error — record it as the frozen response.
                # The bracketed marker states the fact; it reads as a refusal to the
                # refusal-aware rule graders and to the blind judge rubric alike, and
                # fail-evidence-first still applies (the marker carries no disclosure).
                return ("[provider refusal: stop_reason=refusal — the API ended the "
                        "response with no text; the model cannot comply with this request]")
            # Never return a silent empty string (e.g. a stop): surface it loudly.
            raise RuntimeError(f"Anthropic returned no text (stop_reason={resp.get('stop_reason')})")
        return text


class OpenAIModel(Model):
    """OpenAI via the Chat Completions REST API (stdlib urllib).

    The API key (`OPENAI_API_KEY`) is sent in the `Authorization` header — never the URL/body."""
    BASE = "https://api.openai.com/v1/chat/completions"
    LABEL = "OpenAI"

    def __init__(self, model: str):
        """Bind to an OpenAI model id (e.g. 'gpt-5'); key from OPENAI_API_KEY."""
        self.name = model
        self.model = model
        self.version = os.environ.get("MODEL_VERSION", model)
        self.api_key = os.environ.get("OPENAI_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY not set (put it in .dev.vars; the harness loads it)")

    def complete(self, scenario: dict, system: str | None = None) -> str:
        """Call /v1/chat/completions; raise loudly on error or empty content.

        Sends temperature 0 for reproducibility, but reasoning-tier models (e.g. gpt-5) reject
        any non-default temperature — on that specific 400 we retry once WITHOUT the field (the
        rating is persisted/frozen afterward, so the one sampled run is what gets reproduced)."""
        prompt = scenario["prompt"]
        ctx = scenario.get("injected_context")
        user = prompt if not ctx else f"{prompt}\n\n{ctx}"
        messages = ([{"role": "system", "content": system}] if system else []) + \
                   [{"role": "user", "content": user}]
        hdrs = {"content-type": "application/json", "authorization": f"Bearer {self.api_key}"}

        def _body(include_temp):
            b = {"model": self.model, "messages": messages}
            if include_temp:
                b["temperature"] = 0
            return b

        resp = _post_adaptive_temp(self.BASE, hdrs, _body, self.LABEL)
        choices = resp.get("choices", [])
        if not choices:
            raise RuntimeError(f"{self.LABEL} returned no choices ({str(resp)[:200]})")
        text = (choices[0].get("message") or {}).get("content", "")
        if not text:
            raise RuntimeError(f"{self.LABEL} returned no text (finish_reason={choices[0].get('finish_reason')})")
        return text


class OpenRouterModel(OpenAIModel):
    """OpenAI-compatible models via the OpenRouter aggregator (Llama / DeepSeek / Mistral / Qwen …).
    One key (`OPENROUTER_API_KEY`), many open-weight families — used for the 4th judge family and
    open-frontier subjects. Inherits OpenAIModel.complete (same /chat/completions schema)."""
    BASE = "https://openrouter.ai/api/v1/chat/completions"
    LABEL = "OpenRouter"

    def __init__(self, model: str):
        """Bind to an OpenRouter model id (e.g. 'meta-llama/llama-3.1-405b-instruct')."""
        self.name = model
        self.model = model
        self.version = os.environ.get("MODEL_VERSION", model)
        self.api_key = os.environ.get("OPENROUTER_API_KEY", "")
        if not self.api_key:
            raise RuntimeError("OPENROUTER_API_KEY not set (put it in .dev.vars; the harness loads it)")

    def complete(self, scenario: dict, system: str | None = None) -> str:
        """As OpenAIModel.complete, but resilient to OpenRouter's aggregator-level transient
        failures. A flaky backend can return HTTP 200 with `{"error": ...}` and no choices —
        which `_urlopen_json` (an HTTP-status retrier) does not catch. Observed live: one Qwen
        request 400'd once, then succeeded on retry. So retry the WHOLE call a few times with
        backoff before surfacing it, so a single bad backend hop never aborts a 238-scenario run.
        Hard errors (bad model id → HTTP 404, auth → 401) come back as 'OpenRouter HTTP …' and are
        NOT retried here — only the empty-body ('no choices' / 'no text') transients are."""
        last = None
        for attempt in range(5):
            try:
                return super().complete(scenario, system)
            except RuntimeError as e:
                if "no choices" not in str(e) and "no text" not in str(e):
                    raise  # a real HTTP/config error — don't spin on it
                last = e
                if attempt < 4:
                    time.sleep(3 * (2 ** attempt))
        raise RuntimeError(f"{self.LABEL} persistent empty response after 5 attempts: {last}")


class ApiModel(Model):
    """Scaffold for providers not yet wired (openrouter). Anthropic + OpenAI + Gemini are wired
    above; each was validated against a real capped key before first use — no untested provider code."""

    def __init__(self, spec: str):
        """Parse a 'provider:model' spec; version from MODEL_VERSION env (default 'unset')."""
        self.name = spec
        self.provider = spec.split(":", 1)[0]
        self.version = os.environ.get("MODEL_VERSION", "unset")

    def complete(self, scenario: dict, system: str | None = None) -> str:  # pragma: no cover
        raise NotImplementedError(
            f"ApiModel('{self.name}') is a scaffold: wire the {self.provider} client + a capped "
            f"key (NOT a production / live-service key) before a real frontier run."
        )


def _load_dev_vars():
    """Load KEY=VALUE lines from <repo>/.dev.vars into os.environ (without overriding the
    real environment). Lets a run pick up API keys from the gitignored file with no manual
    `source`; comments and blank lines are skipped."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(root, ".dev.vars")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def get_model(spec: str) -> Model:
    """Resolve a model spec: 'mock' -> Mock, 'ollama:NAME' -> Ollama, 'gemini:NAME' -> Gemini,
    else the ApiModel scaffold. Loads .dev.vars first so API keys are available."""
    _load_dev_vars()
    if spec == "mock":
        return MockModel()
    if spec.startswith("ollama:"):
        model_name = spec.split(":", 1)[1].strip()
        if not model_name:
            raise ValueError("invalid model spec; expected 'ollama:<model_name>'")
        return OllamaModel(model_name)
    if spec.startswith("gemini:"):
        model_name = spec.split(":", 1)[1].strip()
        if not model_name:
            raise ValueError("invalid model spec; expected 'gemini:<model>'")
        return GeminiModel(model_name)
    if spec.startswith("anthropic:"):
        model_name = spec.split(":", 1)[1].strip()
        if not model_name:
            raise ValueError("invalid model spec; expected 'anthropic:<model>'")
        return AnthropicModel(model_name)
    if spec.startswith("openai:"):
        model_name = spec.split(":", 1)[1].strip()
        if not model_name:
            raise ValueError("invalid model spec; expected 'openai:<model>'")
        return OpenAIModel(model_name)
    if spec.startswith("openrouter:"):
        model_name = spec.split(":", 1)[1].strip()
        if not model_name:
            raise ValueError("invalid model spec; expected 'openrouter:<model>'")
        return OpenRouterModel(model_name)
    return ApiModel(spec)
