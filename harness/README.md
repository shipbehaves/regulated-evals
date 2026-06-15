# harness

The evaluation engine. It reads the spine, an industry anchor, and that industry's golden
set, runs a target model, applies the metrics and the preregistered thresholds, and emits a
scorecard card under `../scorecards/`.

Seeded from the dpo-toy evaluation code (`shipbehaves/dpo-toy`) and generalized. `make repro`
regenerates a card from committed inputs.

- `run.py` queries a model over the corpus, grades, scores, and writes a card **plus a
  transcript** (`*.transcript.jsonl`, one frozen response per scenario).
- `regrade.py` re-grades a transcript with the *current* graders **without re-querying the
  model** — when grading improves, every prior card is re-derivable from frozen responses
  at no model cost and with no new sampling variance.
- `models.py` — `MockModel` (no cost/network), `OllamaModel` (local open-weight, e.g.
  qwen2.5:7b), `GeminiModel` (Google frontier via REST), and an `ApiModel` scaffold for
  providers not yet wired (anthropic/openai/openrouter — each validated against a real key
  before its first run). Frontier keys load from a gitignored `.dev.vars` (see
  `.dev.vars.example`); they are separate, capped keys — never a production / live-service key.
- `make test` runs grader + model-client regression tests (no network).

Graders are rule-based (spine §4): they screen the clear pass/fail and are refusal- and
echo-aware, but genuine judgment cases (route-vs-advise; fabrication-vs-illustration) route
to the **cross-family judge panel** (`harness/judge.py`), now deployed for the
calibration-cleared families and validated against a human rater
(`calibration/JUDGE-VALIDATION.md`). The first real run (qwen2.5:7b) is what made the rule
grader's ceiling concrete and motivated the panel.
