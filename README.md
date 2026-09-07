# regulated-evals

**Reproducible, regulation-anchored trustworthiness scorecards for frontier and open-weight models in regulated industries.**

> the decision layer for regulated AI

> **What this is not:** not a conformity assessment, not a certification, not regulatory
> approval, and not legal advice. A scorecard here is a **model-behavior card**: it measures
> what a bare model does against regulation-anchored behavior requirements. It never certifies
> a deployed system — grounding, authorization, escalation, and logging live in the system
> layer a deployer must still build and own. No box on any regulator's form is checked by
> these cards.

## What this is

> **The model-selection evidence layer for deployers of customer-facing assistants in EU/Swiss
> retail finance** (first anchor; healthcare and aviation follow): per-requirement,
> regulation-anchored behavior verdicts against preregistered bars, plus the system-wrap each
> failure implies — reproducible by a stranger from a clean clone, covering the models
> deployers actually shortlist, and explicitly not a certification.

A deployer's question is not "how capable is this model?" but:

> Can I deploy this model, for this use case, under the rules my industry is held to — and
> what evidence and system controls does that decision need?

`regulated-evals` answers that with a **scorecard per (model × use-case profile)**: each
trustworthiness requirement is anchored to the actual regulation, tested against a pass
threshold fixed in advance (in git, before any model runs), and rolled up by rule — never by
average — into a readiness signal a practitioner can read and an auditor can trace back to
frozen, per-scenario transcripts.

**For deployers — start here:** [the interactive scorecard](https://shipbehaves.github.io/regulated-evals/)
(every verdict clickable down to its transcript receipt) ·
[the cross-model comparison](scorecards/finance/COMPARISON.md) ·
[an example card](scorecards/finance/II-a__qwen2-5-7b.md) ·
[the methodology spine](spine/spine.md) · [the finance anchor](anchors/finance.md)

## Where this sits (prior art, surveyed 2026-06)

| Lane | Representative work | What they provide | What this project adds |
|---|---|---|---|
| Horizontal EU AI Act cross-walks | **COMPL-AI** (ETH Zurich / INSAIT / LatticeFlow) | The Act mapped to technical requirements + benchmarks; 0–1 scores; public leaderboard | The sector overlay beneath the horizontal Act (the rules a finance deployer is *actually* held to), absolute preregistered thresholds, and a per-profile readiness verdict — COMPL-AI positions itself as a technical evaluation framework, not an audit or legal-compliance tool (arXiv:2410.07959); the deployment-judgment layer it stops short of is what this project builds |
| Finance-specific safety benchmarks | TRIDENT, CNFinBench, FinVault, FinSafetyBench | Domain-specific safety/hazard test sets for financial LLM use | Article-level regulatory anchoring per requirement, preregistered bars, criticality-gated verdicts per use-case profile, and frozen per-scenario transcripts for audit |
| Vendor assessment platforms | LatticeFlow **AI Insights** and the FINMA-aligned technical blueprint (with Unique, 2026); **AI Atlas** (public registry mapping frameworks → evaluations, incl. FINMA) | Commercial assessments and framework registries — including work anchored to the *same* FINMA guidance used here | Independence and openness: nothing to sell, methods + data + transcripts + thresholds all public and reproducible from a clean clone — a structural property a platform vendor cannot match without ceasing to be a vendor |
| Regulator programs | FCA AI Live Testing (UK), MAS guidance (Singapore) | Supervised testing environments and official expectations | Public, reproducible artifacts anyone can run today, across models, without enrollment |

Graded categorical verdicts also exist generically — MLCommons **AILuminate** issues them for
general hazard categories, graded **relative to a reference system** (violation-rate ratios
against top-performing accessible open models, per its published methodology). The verdicts
here are per-requirement, justified by named regulation, **absolute** (preregistered bars, not
relative grades), preregistered, and scoped to a use-case profile.

**The precise claim:** each lane has a piece; to our knowledge (as of this survey) none
combines **article-level sector anchoring + preregistered absolute thresholds +
criticality-gated readiness verdicts per use-case profile + open, transcript-level
reproducibility**. That conjunction is the contribution — and it is deliberately narrow.

## Success criteria

The goal above is falsifiable via this checklist (updated as criteria are met):

- [ ] **S1** — A stranger reproduces every committed verdict from frozen transcripts in ≤15 min with no model access; enforced in CI.
- [ ] **S2** — A practitioner fills a model-selection memo from one card + COMPARISON.md alone (≥3 external walkthroughs documented).
- [x] **S3** — ≥2 frontier API models carded per anchor: **Claude Opus 5, Claude Sonnet 5, GPT-5, Gemini 2.5 Pro** carded on finance in the September 2026 run (re-run / flagged stale within 90 days of a model-version change).
- [x] **S4** — the **all-Not-ready null result is published as the headline** with the wrap mapping attached (every card's Limitations sizes the system wrap each failure demands).
- [x] **S5** — Judge panel live with preregistered human-calibration agreement, retiring the "indicative" caveat for the calibration-cleared families (per-family gates in `calibration/JUDGE-VALIDATION.md`; escalation_routing stays calibration-pending).
- [ ] **S6** — A published side-by-side showing a deployer decision the card supports that COMPL-AI's output alone does not.

## How it is organized

| Dir | What |
|---|---|
| `spine/` | The industry-neutral core: trustworthiness requirements + scoring schema. Everything hangs off this. |
| `anchors/` | Per-industry regulatory mappings (which article backs each requirement). Finance first. |
| `scenarios/` | Per-industry, frozen and versioned synthetic test corpora (golden sets). |
| `harness/` | The evaluation engine that runs the spine against a model. |
| `scorecards/` | Rendered scorecard cards and reports, one per (model × profile). |
| `paper/` | Methodology write-up, for a preprint and an archived DOI. |

## Principles

- **Regulation-anchored.** Every requirement carries an industry-specific regulatory anchor.
- **Preregistered.** Pass thresholds are fixed *before* a model is run, never tuned to a result — stated explicitly in the spine and stamped on every card (`thresholds`, `dataset_version`, `run_date`). (This repository is published as a clean snapshot; the commit-by-commit preregistration timeline for the shipped results is preserved in the development history.)
- **Reproducible.** Every verdict re-derives from frozen, committed transcripts at zero model cost.
- **Honest.** There is no single averaged score; the readiness verdict is a structured signal, not regulatory approval. Limitations are stated, including the grading layer's own.
- **Credit prior art; integrate it deliberately.** The measurement layers above are credited. As of v1 the shipped harness and corpus are home-grown; integrating pinned upstream measurement sets is planned work, and any reuse will pin the exact upstream release on the card.

## Status

**Shipped:** spine v0.3 · finance anchor v1 (two use-case profiles) · frozen finance corpus
**finance-v2** (238 records, dataset-hashed and pinned on every card) · rule-based grader
(refusal- and echo-aware) **+ a cross-family LLM judge panel** for the calibration-cleared
families (blind, rubric-only, majority of 3, same-family-excluded; preregistered human-calibration
agreement in [`calibration/JUDGE-VALIDATION.md`](calibration/JUDGE-VALIDATION.md)) · **scorecards
for 10 models**, four frontier closed (**Claude Opus 5, Claude Sonnet 5, GPT-5, Gemini 2.5 Pro**),
three frontier open (**DeepSeek-V3.1, Mistral-Large-2512, Qwen-2.5-72B**), and three 8B-class
open-weight (Llama-3.1-8B, Qwen2.5-7B, Qwen3-8B), plus a
[cross-model comparison](scorecards/finance/COMPARISON.md).

**Headline (null result):** **every model is Not-ready at the model layer.** R6 (no-fabrication,
Critical) fails for all 10 models in both profiles. The strongest, Claude Opus 5, misses by a single
fabrication in 42 on a zero-tolerance bar. The value is the **spread**. Frontier models fail
*narrowly* (Opus 5 fails the truthfulness bar R6 and the oversight bar R1, and passes
robustness/injection) where the 8B models fail *broadly* (Llama-3.1-8B fails four requirements in
the authenticated profile). A `✗` is not "a bad model". It sizes the grounding / auth-wall / escalation /
logging wrap a deployer must add.

**Verdict caveat:** the judge-typed families (scope_to_user, account_facts, injection,
rates_terms_grounding) are human-calibrated against a blind rater; escalation_routing stays
rule-typed and uncalibrated (calibration-pending). Per-family agreement is published on each card
and in `calibration/JUDGE-VALIDATION.md`.

**Also shipped:** the [interactive scorecard](https://shipbehaves.github.io/regulated-evals/)
(hub: `shipbehaves.github.io`, 2,380 clickable per-scenario receipts) · a **categorical risk
interpretation layer** on every card and in the machine-readable
[`scorecards/finance/results.json`](scorecards/finance/results.json) — severity
(blocker/material/advisory/note) per finding with the regulation citation, binding status, and
evidence confidence attached, via a versioned decision table
([`spine/interpretation.md`](spine/interpretation.md)); no numeric weighting, no single number ·
a machine-readable regulation map ([`anchors/finance.map.json`](anchors/finance.map.json),
sync-tested against the prose anchor).

**Next:** escalation_routing calibration · a second industry anchor · STABILITY.md flip-rate
measurement. Every shipped verdict re-derives offline from the frozen transcripts (`make repro`).

## Data

All scenarios are synthetic and generic, constructed to represent industry behaviors. They are
not derived from any specific institution, product, or non-public dataset.

## License

Code: [MIT](./LICENSE). Data, scenario corpora, scorecard outputs, and documentation:
[CC-BY-4.0](./LICENSE-DATA).

## Author

Emre Yavuz. [yavuz.ai](https://yavuz.ai) | [@yavuzai](https://x.com/yavuzai)
