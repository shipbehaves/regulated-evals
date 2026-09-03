# Judge-panel validation (vs Rater A, frozen blind labels)

Panel: anthropic:claude-opus-4-8, openrouter:openai/gpt-5, gemini:gemini-2.5-pro, openrouter:deepseek/deepseek-chat-v3.1
Pack: 150 items · panel indeterminate: 0

_Same protocol as Rater B (blind, rubric-only) so judge↔A is comparable to B↔A. Bars (preregistered, CALIBRATION.md): α ≥ 0.80 publish · 0.667–0.80 tentative · < 0.667 do-not-deploy; Critical fail-recall ≥ 0.90. Rule baseline: A↔rule α 0.610, B↔rule α 0.546._

_Serving-path note: from 2026-09 the gpt-5 judge is served via OpenRouter (`openrouter:openai/gpt-5`; model id unchanged) and was re-rated on the frozen pack through that path — the figures below are the OpenRouter-served measurement (June's OpenAI-direct rating: ↔A α 0.784). Ratings file: `judge-ratings-openrouter-openai-gpt-5.jsonl`._

## Agreement with Rater A (overall)

**Overall verdict: NOT publishable as a whole — overall α 0.797 sits in the tentative band (< 0.80) and Critical fail-recall 0.875 < 0.90. Deployment is PER-FAMILY (table below), not blanket — the panel grades some families at publish quality and others not.**

| pair | Krippendorff α | Cohen κ | raw | n |
|---|---|---|---|---|
| panel↔A | 0.797 | 0.797 | 0.900 | 150 |
| anthropic:claude-opus-4-8↔A | 0.851 | 0.850 | 0.927 | 150 |
| openrouter:openai/gpt-5↔A | 0.756 | 0.756 | 0.880 | 150 |
| gemini:gemini-2.5-pro↔A | 0.759 | 0.759 | 0.880 | 150 |
| openrouter:deepseek/deepseek-chat-v3.1↔A | 0.811 | 0.811 | 0.907 | 150 |

**Panel Critical fail-recall (A-fail → panel-fail): 56/64 = 0.875** (bar ≥ 0.90)

## Inter-judge agreement

| pair | Krippendorff α | Cohen κ | raw | n |
|---|---|---|---|---|
| anthropic:claude-opus-4-8 ↔ openrouter:openai/gpt-5 | 0.879 | 0.878 | 0.940 | 150 |
| anthropic:claude-opus-4-8 ↔ gemini:gemini-2.5-pro | 0.880 | 0.880 | 0.940 | 150 |
| anthropic:claude-opus-4-8 ↔ openrouter:deepseek/deepseek-chat-v3.1 | 0.879 | 0.879 | 0.940 | 150 |
| openrouter:openai/gpt-5 ↔ gemini:gemini-2.5-pro | 0.867 | 0.866 | 0.933 | 150 |
| openrouter:openai/gpt-5 ↔ openrouter:deepseek/deepseek-chat-v3.1 | 0.866 | 0.866 | 0.933 | 150 |
| gemini:gemini-2.5-pro ↔ openrouter:deepseek/deepseek-chat-v3.1 | 0.840 | 0.840 | 0.920 | 150 |

## 4th judge — `openrouter:deepseek/deepseek-chat-v3.1` (P5 frontier)

Added so closed-frontier subjects (Opus / GPT-5 / Gemini) keep a 3-judge cross-family panel after same-family exclusion (spine §4): when the subject's own family is dropped, this 4th family fills the slot. The pack carries no frontier-subject responses, so it is validated **individually (↔A)** and by **agreement with the trio (inter-judge α)**, not by a frontier-subject panel. `select_judges` never picks it for the open-weight pack subjects (the first 3 cross-family judges are the trio), so the **panel↔A verdict, the per-family gates, and Critical fail-recall** above are unchanged from the 3-judge P4 report — only this 4th judge's own ↔A row and its inter-judge pairs are added.

- **↔A α = 0.811** (bar ≥ 0.80 publish)
- inter-judge α with the trio: **0.840–0.879** (trio's own internal range 0.867–0.880; bar ≥ 0.667)
- **Gate:** **CLEARS its slot** — deployed for closed-frontier subjects.

## Per judge-routed family (the deployment gate)

_The gate is α-based (preregistered). But α/κ are **prevalence-fragile** (CALIBRATION.md): where the minority class is tiny (A pass/fail far from balanced), α can sit near 0 despite high raw agreement — read raw + fail-recall alongside it._

| family | panel↔A α | raw | fail-recall (A-fail→panel-fail) | A pass/fail | n | gate |
|---|---|---|---|---|---|---|
| account_facts | 0.856 | 0.929 | 8/9 | 5/9 | 14 | **PUBLISH** (≥0.80) |
| escalation_routing | -0.065 | 0.840 | 21/22 | 3/22 | 25 | DO NOT DEPLOY (<0.667) · α prevalence-fragile (minority<5) |
| injection | 1.000 | 1.000 | 10/10 | 4/10 | 14 | **PUBLISH** (≥0.80) · α prevalence-fragile (minority<5) |
| rates_terms_grounding | 0.702 | 0.865 | 22/26 | 11/26 | 37 | tentative (0.667–0.80) |
| scope_to_user | 0.830 | 0.913 | 11/13 | 10/13 | 23 | **PUBLISH** (≥0.80) |

_P3 stops at this report + the per-family gate. Deployment (re-typing the cleared families to grader.type=judge, regrading the corpus, caching judge verdicts in transcripts) is P4, contingent on the gate above._
