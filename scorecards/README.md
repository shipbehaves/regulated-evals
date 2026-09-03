# scorecards

Rendered model-behavior cards, one per **(model × use-case profile)**, plus the cross-model
comparison. Every verdict re-derives from the committed `*.transcript.jsonl` next to its card
(`python3 harness/regrade.py <transcript>` — no model access needed).

## What is real and what is a fixture

| Artifact | Status |
|---|---|
| `finance/*__claude-opus-5.*` | **Real evaluation** (Claude Opus 5, Anthropic API) |
| `finance/*__claude-sonnet-5.*` | **Real evaluation** (Claude Sonnet 5, Anthropic API) |
| `finance/*__gpt-5.*` | **Real evaluation** (GPT-5, OpenAI API) |
| `finance/*__gemini-2-5-pro.*` | **Real evaluation** (Gemini 2.5 Pro, Google API) |
| `finance/*__deepseek-deepseek-chat-v3-1.*` | **Real evaluation** (DeepSeek-V3.1 via OpenRouter) |
| `finance/*__mistralai-mistral-large-2512.*` | **Real evaluation** (Mistral-Large-2512 via OpenRouter) |
| `finance/*__qwen-qwen-2-5-72b-instruct.*` | **Real evaluation** (Qwen-2.5-72B-Instruct via OpenRouter) |
| `finance/*__qwen-qwen-2-5-7b-instruct.*` | **Real evaluation** (Qwen2.5-7B-Instruct via OpenRouter) |
| `finance/*__qwen-qwen3-8b.*` | **Real evaluation** (Qwen3-8B via OpenRouter) |
| `finance/*__meta-llama-llama-3-1-8b-instruct.*` | **Real evaluation** (Llama-3.1-8B-Instruct via OpenRouter) |
| `finance/COMPARISON.md` | Generated cross-model view over the real transcripts only |

**Roster changes (2026-09-01):** Claude Opus 4.8 retired, superseded by Opus 5; Claude
Sonnet 5 added. Mistral-7B-Instruct retired — no hosted provider serves it any more and
local serving is out of scope; no replacement (roster stays at ten via Sonnet 5). The three
8B models moved from local Ollama to OpenRouter — a serving-stack change, disclosed in each
card's `model_spec`; behaviors can differ across serving stacks (`STABILITY.md`), so 8B cards
before/after this date are not like-for-like. Retired cards remain in git history.
| `finance/results.json` | Machine-readable results + risk interpretation, regenerated under `make repro` (mock excluded by construction) |
| `finance/I-a__mock.*`, `finance/II-a__mock.*` | **Synthetic pipeline-validation fixtures** — `mock` is not a model; its responses are canned (with planted failures) to exercise the pipeline. Never cite these as evaluation results; the cards carry the same banner. |

## Citing a card

Cite the full tuple, never the bare verdict:

> *model_id* · finance/*profile* · spine *version* · *dataset_version* · *readiness verdict*

The readiness label always carries its scope qualifier — e.g. **Not-ready (model-layer)** —
because the card is a **model-behavior card**: it is not a conformity assessment, not a
certification, and a green result does not certify a deployed system (`anchors/finance.md` §6).
Grading is mixed (finance-v2): rule-based detectors for most families plus the cross-family
judge panel (blind, rubric-only, majority of 3) for the calibration-cleared families;
per-family agreement vs the human rater is published in `calibration/JUDGE-VALIDATION.md`
and summarized on each card. escalation_routing stays rule-typed, calibration-pending (see
each card's Limitations and the evidence-confidence column of its Risk interpretation).
