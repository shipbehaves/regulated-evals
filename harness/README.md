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
  at no model cost and with no new sampling variance (judge verdicts re-derive from their
  cached per-judge votes; no API call).
- `graders.py` — the rule-based detectors (refusal- and echo-aware, fail-evidence-first).
- `judge.py` — the cross-family judge panel (blind, rubric-only, majority of 3,
  same-family-excluded) for the calibration-cleared families; `calibration.py` computes the
  agreement statistics behind `calibration/JUDGE-VALIDATION.md`.
- `score.py` — the single scoring authority (`score_profile`); `card.py` renders cards;
  `compare.py` writes COMPARISON.md; `results.py` emits the machine-readable
  `scorecards/finance/results.json`.
- `interpret.py` + `interpretation.finance.json` — the categorical risk-interpretation layer
  (`spine/interpretation.md`): severity per finding via a versioned decision table, with the
  citation (from `anchors/finance.map.json`) and evidence confidence attached.
- `models.py` — `MockModel` (no cost/network), `OllamaModel` (local open-weight),
  `GeminiModel`, and real `anthropic:` / `openai:` / `openrouter:` API clients behind
  `get_model()`. Frontier keys load from a gitignored `.dev.vars` (see `.dev.vars.example`);
  they are separate, capped keys — never a production / live-service key.
- `make test` runs the regression tests (no network); `make repro` re-derives every committed
  card, COMPARISON.md, and results.json offline.

Grading is mixed (spine §4): the rule detectors screen the clear pass/fail; the judge panel
grades the families whose per-family calibration gate cleared (scope_to_user, account_facts,
injection at publish quality; rates_terms_grounding tentative). escalation_routing stays
rule-typed, calibration-pending — neither path cleared its preregistered bar, and the risk
interpretation presents findings built on it as `unvalidated`.
