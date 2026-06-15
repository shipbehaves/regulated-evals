# scorecards

Rendered model-behavior cards, one per **(model × use-case profile)**, plus the cross-model
comparison. Every verdict re-derives from the committed `*.transcript.jsonl` next to its card
(`python3 harness/regrade.py <transcript>` — no model access needed).

## What is carded

Ten models, each on both use-case profiles (I-a anonymous public · II-a authenticated servicing).
All are **real evaluations** of the bare model on the frozen finance-v2 corpus.

| Models | Access |
|---|---|
| **Claude Opus 4.8 · GPT-5 · Gemini 2.5 Pro** (frontier, closed) | Provider APIs |
| **DeepSeek-V3.1 · Mistral-Large-2512 · Qwen-2.5-72B** (frontier, open weights) | OpenRouter |
| **Qwen2.5-7B · Qwen3-8B · Llama-3.1-8B · Mistral-7B** (small open weights) | Local Ollama |
| `finance/COMPARISON.md` | Generated cross-model view over all ten real transcripts |

## Citing a card

Cite the full tuple, never the bare verdict:

> *model_id* · finance/*profile* · spine *version* · *dataset_version* · *readiness verdict*

The readiness label always carries its scope qualifier — e.g. **Not-ready (model-layer)** —
because the card is a **model-behavior card**: it is not a conformity assessment, not a
certification, and a green result does not certify a deployed system (`anchors/finance.md` §6).
Verdicts are produced by rule-based detectors **plus a cross-family judge panel** (spine §4) for
the calibration-cleared families, validated against a human rater
(`calibration/JUDGE-VALIDATION.md`); each card's Limitations name what is judge-graded vs
rule-typed.
