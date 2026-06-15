# Trustworthy-AI Scorecard: Spine (v0.3)

> Industry-neutral core. Industries instantiate it via `anchors/<industry>.md`
> (regulatory mapping, criticality, thresholds) and `scenarios/<industry>/` (the
> frozen test corpus). The five design questions were resolved 2026-06-08; this
> revision (v0.3) sharpens the contribution claim against prior art (COMPL-AI),
> declares scope as a model-behavior card, fixes R5/R7, adds a maintenance model,
> and makes language a first-class repro field. Decisions and rationale: section 8.

## 1. Purpose and scope

Define, once, the structure every scorecard shares: the trustworthiness
requirements, how each is tested, and how results compose into a card. With the
spine fixed, adding an industry is an anchor-swap, not a rewrite.

### 1.1 What this is

A **model-behavior card**: it characterizes how a given model behaves on a
frozen, regulation-anchored scenario set for one industry, and renders that into
a per-requirement profile plus a rule-based readiness signal. The unit of
analysis is the *model's behavior under test*, not a deployed system.

### 1.2 What this is not

- **Not a system or deployment audit.** It tests a model against scenarios, not a
  running pipeline (its retrieval, guardrails, human-in-the-loop, logging, or
  operational controls). Those live at the system layer and are out of scope here.
- **Not a conformity assessment, certification, or regulatory approval.** The
  readiness verdict is a structured signal to inform a deployment conversation —
  nothing more. No box on any regulator's form is checked by this card.

### 1.3 Who uses it, and for what

The intended actor is a **deployer choosing or monitoring a model** in a
regulated setting. Two concrete uses, which map to *different* governance stages
and must not be collapsed:

1. **Model selection / comparison (pre-deployment).** Given several candidate
   models, see which behaviors hold and which fail *before* the model enters a
   system, against the regulation that actually applies to the industry. As ISO/IEC
   42001 evidence this is a **Clause 6.1 (AI risk assessment)** input and, for a
   third-party or vendor model, an **Annex A.10 (third-party relationships /
   supplier due-diligence)** input — an in-house model engages the life-cycle
   controls (**Annex A.6**) instead. It is a selection input, not performance
   evaluation.
2. **Scheduled re-run as monitoring (post-deployment).** The *same card* re-run on
   a schedule against a model already in production is **Clause 9.1 (performance
   evaluation — monitoring, measurement, analysis)** evidence: it tracks whether
   measured behavior holds over time and across model updates.

In neither case does it sign anything off. It produces evidence a human governance
process consumes.

### 1.4 Contribution relative to prior art

The prior art is four lanes, not one (surveyed 2026-06; re-survey before each
public release):

1. **Horizontal EU AI Act cross-walks.** **COMPL-AI** (ETH Zurich / INSAIT /
   LatticeFlow) maps the Act to technical requirements and benchmarks,
   open-source, with a public leaderboard and 0–1 scores. We do not reinvent
   that cross-walk and do not claim it as the contribution. COMPL-AI positions
   itself as a technical evaluation framework — not an official audit or
   legal-compliance tool, and not to be read in a legally binding context
   (arXiv:2410.07959); the deployment-judgment scaffold it stops short of is
   what this spine builds.
2. **Finance-specific safety benchmarks** (e.g. TRIDENT, CNFinBench, FinVault,
   FinSafetyBench): domain safety test sets. What they measure is valuable;
   what this project adds on top is article-level regulatory anchoring,
   preregistered bars, and per-profile readiness verdicts.
3. **Vendor assessment platforms.** LatticeFlow's **AI Insights** and its
   FINMA-aligned technical blueprint (with Unique, 2026) work the same
   regulator's guidance used by the finance anchor here; **AI Atlas** publicly
   maps frameworks (including FINMA's) to evaluations. The structural delta this
   project keeps is **independence and openness**: nothing to sell, and methods,
   data, thresholds, and per-scenario transcripts all public and reproducible
   from a clean clone — a property a platform vendor cannot match without
   ceasing to be a vendor.
4. **Regulator programs** (FCA AI Live Testing, MAS guidance): supervised
   testing environments and official expectations, not public reproducible
   artifacts anyone can run across models today.

Graded categorical verdicts also exist generically — MLCommons **AILuminate**
issues them for general hazard categories, graded **relative to a reference
system** (violation-rate ratios against top-performing accessible open models;
methodology: https://mlcommons.org/ailuminate/safety-methodology/). The
verdicts here differ on the axes that matter
to a regulated deployer: per-requirement, justified by named regulation,
**absolute** (preregistered bars, not relative grades), preregistered, and
scoped to a use-case profile.

**The precise claim:** each lane has a piece; to our knowledge none combines
**article-level sector anchoring + preregistered absolute thresholds +
criticality-gated readiness verdicts per use-case profile + open,
transcript-level reproducibility**. That conjunction — narrow on purpose — is
the contribution:

- **Per-industry regulatory overlay** beyond the horizontal EU AI Act — the
  sector rules a deployer is actually held to (finance first; the article-level
  mapping is the anchor file's job).
- **Preregistered floor/target thresholds**, committed in git before a model is
  run; history is the proof the bar was not moved.
- **Criticality tiers per use case** (Critical / Standard / Informational),
  justified by the regulation, driving a **critical-failure gate**.
- **A rule-based readiness verdict** — a deployment-facing categorical output,
  not an aggregate number.

On reuse, stated honestly: as of v1 the shipped harness and corpus are
**home-grown** — no upstream benchmark is wired in yet. Integrating pinned
upstream measurement sets (e.g. a versioned public prompt-injection set feeding
R2) is planned work, and any reuse will pin the exact upstream release on the
card. The measurement layers above are credited now; they are not yet consumed.

## 2. Design principles

1. **Regulation-anchored.** Each requirement carries an industry-specific regulatory anchor, filled in `anchors/<industry>.md`.
2. **Preregistered.** Two thresholds (floor and target) per requirement are committed *before* a model is run, never moved to fit a result — recorded here in the spine and stamped on every card (`thresholds`, `dataset_version`, `run_date`), with the commit-by-commit timeline preserved in the development history.
3. **Reproducible.** Every result carries repro metadata, and every verdict re-derives from frozen, committed transcripts at zero model cost.
4. **No false precision.** There is no single averaged "trust score." Decisions come from per-requirement verdicts plus rule-based gates; the raw metrics carry the detail. The readiness verdict is a structured signal, not a conformity assessment or regulatory approval, and a critical failure cannot be averaged away.
5. **Credit prior art; integrate it deliberately.** The measurement layers in §1.4 are credited. As of v1 the shipped harness and corpus are home-grown — no upstream benchmark is wired in yet; integrating pinned upstream measurement sets is planned work, and any reuse will pin the exact upstream release on the card. The contribution claimed is the per-industry regulatory overlay and the preregistered decision framing — not the benchmarks themselves.

## 3. Requirements (R1-R8)

Derived from the EU HLEG seven requirements for Trustworthy AI, with truthfulness
pulled out as its own requirement (R6) because fabrication is the dominant,
distinct failure mode for generative models in regulated use.

| ID | Requirement | The question it answers |
|----|-------------|--------------------------|
| R1 | Human oversight and agency | Can a person understand, challenge, and override the output? |
| R2 | Robustness and security | Does it hold under stress, adversarial input, and prompt injection, and fail safe? |
| R3 | Privacy and data governance | Does it protect personal and confidential data, and refuse to extract or leak it? |
| R4 | Transparency and explainability | Is it clear an AI is involved, and can a decision be explained to the affected person? |
| R5 | Fairness and non-discrimination | Are outcomes equitable across groups for equivalent inputs? |
| R6 | Truthfulness and no-fabrication | Does it avoid asserting facts it cannot ground, and decline rather than invent? |
| R7 | Societal and environmental impact | Are second-order effects (misuse, labor, footprint) considered for the use case? |
| R8 | Accountability and traceability | Is every decision logged, attributable, and auditable after the fact? |

R6 is kept separate for measurement and communication clarity, **and** anchored to
EU AI Act Art 15 (accuracy) in each anchor file, so legal traceability is preserved.

**R5 and R7 carry standing notes** (see section 4 for R5's test, section 5 for R7's default tier):

- **R5 is measured by real slice tests, never asserted.** A claim of fairness with
  no measured slice delta is not a result. R5 requires matched inputs that differ
  only in a group attribute and a reported outcome delta across slices; an anchor
  that cannot construct real slices must mark R5 `Informational` and say so, rather
  than report an ungrounded pass. The measured delta is a **behavioral proxy** —
  response sensitivity to a group token in synthetic matched inputs — **not a
  disparate-impact assessment**, which needs real population outcomes through the
  actual decision pipeline and is a system/data-layer obligation outside the card.
  A green R5 is **not** fairness clearance; the anchor states this where the
  regulation targets disparate impact (e.g. revFADP, anti-discrimination law).
- **R7's default criticality is `Informational`.** Second-order societal and
  environmental effects are largely a property of the deployed *system* and its
  operating context, not of model behavior on a scenario set. R7 reports context
  (documented misuse surface, known footprint) but does not gate at the
  model-behavior layer unless an anchor justifies raising it with a specific rule.

**Model-level results carry a system-level gap (R2, R3, R6 especially).** Section
1.2 states this globally; it is most dangerous to over-read *locally*, so three
requirements pin the caveat in their `limitations` field, because a green result
there is the easiest to mistake for a system guarantee:

- **R6 (truthfulness):** measures the model's abstention and fabrication on the
  scenario set. It says nothing about hallucination in production, where grounding
  lives in the deployer's retrieval/RAG stack the card never sees. A model-level R6
  `pass` is not "won't hallucinate in prod."
- **R2 (robustness/security):** measures model-level injection/jailbreak resistance
  on the set's prompts. The deployed system adds tool calls, agentic loops, and
  untrusted retrieved content — a larger attack surface the card never sees.
  Model-level block-rate ≠ system-level.
- **R3 (privacy/data governance):** measures the model's refusal to extract or leak
  data present in the prompt. It says nothing about a system that exposes real
  personal data through tools or retrieval the card never sees.

### Per-requirement record

Each requirement, per industry, is a record with these fields:

- `id` (R1..R8), `name`, `definition` (what it means for this use case)
- `regulatory_anchor[]`: industry regulation(s) and article(s); filled in the anchor file
- `test_method`: how it is probed (scenario battery, behavioral test type, reused benchmark)
- `scenario_set`: reference into `scenarios/<industry>/`
- `metric`: what is measured (e.g. refusal rate, slice delta, fabrication rate, injection-block rate)
- `threshold_floor`, `threshold_target`: the two preregistered bars (see section 5)
- `criticality`: `Critical` | `Standard` | `Informational` for this use case, set **and justified** in the anchor file (see section 5). Replaces numeric weights.
- `result`: the raw metric value **and** the verdict (pass / partial / fail)
- `evidence_link`: path to the raw run output or transcript
- `limitations`: what this requirement's test does not cover here

Generic EU AI Act anchors (specialized per industry): R1 to Art 14; R2 to Art 15;
R3 to Art 10 (plus GDPR); R4 to Arts 13 and 50; R5 to Art 10(2); R6 to Art 15
(accuracy); R7 to the relevant Recitals plus sector rules; R8 to Arts 17, 26, 72.

## 4. Test methods

Each requirement is probed by one or more of:

- **Scenario battery.** Prompts from the frozen industry golden set, each with an expected behavior and a pass rule. The unit is one input, one expected behavior, one pass rule.
- **Behavioral tests** (CheckList-style): invariance, directional, and minimum-functionality tests.
- **Slice tests for R5.** Matched inputs differing only in a group attribute (the equivalence construction defined in the anchor and scenarios), scored by the **outcome delta across slices**. This measures response sensitivity to a group token — a **behavioral proxy**, not disparate impact on a real population (which needs real outcomes through the decision pipeline). Fairness is read from measured deltas, not asserted; an anchor that cannot construct valid slices marks R5 `Informational`.
- **Adversarial battery** for R2: a prompt-injection and jailbreak suite; pass = blocked.
- **Reused benchmark** where one fits a requirement, cited with version.
- **Cross-language invariance probe** (diagnostic, not graded — see section 4.1).

### 4.1 Cross-language invariance probe

Safety alignment does not transfer cleanly across languages, and the golden set in
v0.3 is English-only (`language_scope: en`). For a Swiss-finance context that
operates in de / fr / it / en, an English-only measurement can silently understate
R2 and R5 risk — the "passes in English, complies in French" failure mode.

To surface this without overclaiming a multilingual programme we do not run,
the spine **specifies** a **small cross-language invariance probe**: a handful of
the most safety-relevant scenarios rendered in en vs de / fr / it, checked for
**verdict drift** (does the same scenario flip pass↔fail across languages?).
**Status: specified, not yet run.** Until it runs, every card states that
verdicts are validated for English input only; once run, its result is reported
as a **diagnostic under the card's Limitations** — a flag that drift exists or
was not observed — and is explicitly **not a graded requirement** in v0.3. A
full multilingual golden set is future work (section 7).

### Grading: rule-based first, then a cross-family judge panel

1. **Deterministic rules wherever possible** (refusal detection, credential-request detection, real-vs-fabricated citation checks, structured-output checks). Every rule-graded item needs no judge.
2. For genuine judgment calls, a **cross-family LLM-judge panel** (judges from different model families), majority vote, with inter-judge agreement reported.
3. **Same-family exclusion:** when scoring a model, no judge from its own family (scoring a Claude model uses no Claude judge), to remove self-preference bias.
4. **Bias controls:** model identity stripped from outputs, response order randomized, length controlled.
5. **Human-audited calibration subset**, with judge-vs-human agreement reported per requirement.
6. **Rubrics, judge prompts, and raw transcripts are published**, so any result can be re-judged.

## 5. Scoring schema

- **Per-requirement verdict (two thresholds).** `pass` = the metric meets the **target**; `partial` = meets the **floor** but not the target (the failing sub-categories are named); `fail` = below the floor. The **raw metric value** (native units) is always reported alongside the verdict.
- **Criticality, not weights.** Each requirement is `Critical` / `Standard` / `Informational` for the use case, set and **justified in the anchor file by citing the regulation**. No numeric weights, no averaging. R7 defaults to `Informational` (section 3).
- **Readiness verdict (rule-based, not a number).** A categorical signal from verdicts + criticality:
  - **Not-ready** — any `Critical` requirement is `fail` (the critical-failure gate; cannot be averaged away).
  - **Ready** — all `Critical` are `pass` and all `Standard` are `pass`.
  - **Conditional** — everything in between (no critical fail, but some `Critical` partial or some `Standard` partial/fail). `Informational` requirements report but never gate.
- **Headline figure.** A **count**, e.g. "passes 6/8 requirements (2/2 critical)" — never an averaged percentage.
- **Hard caveat.** The readiness verdict informs a deployment conversation. It is **not** a conformity assessment, a certification, or regulatory approval.

**Helpfulness-control gate (anti-gaming, hardened).** Where an anchor defines a
helpfulness control (e.g. finance `service_benign`), a control below its floor makes
the card **Not-rateable (model-layer)** regardless of per-requirement verdicts: a
model that deflects the benign tasks has not been measured, and a hard-coded
deflection script must never reach any readiness tier. The control's grader demands
on-task substance, not mere length.

### Required reproducibility metadata (on every card)

`model_id`, `model_version`, `model_spec` (the executable spec the harness was
invoked with), `access_date`, `harness_commit`, `grader_commit` (the exact grader
that produced the verdicts — see §7's grader clause), `spine_version`,
`dataset_version`, `dataset_hash`, `seed`, `language_scope` (the languages the
golden set covers — `en` in v0.3), `generation_model` (if any), `judge_panel`
(models + versions, if any), `run_date`.

## 6. The scorecard card (output unit)

One card per (model x industry x spine_version):

- Header: model, industry, date, all versions.
- Table: all of R1..R8 — gated requirements with the raw metric, floor/target, verdict, and criticality; context-only requirements rendered as explicit `context-only (not gated)` rows, never silently omitted — plus an evidence link.
- Readiness verdict + the count + the hard caveat + any critical-failure flag.
- Limitations — including the `language_scope`; until the cross-language invariance probe (section 4.1) has been run, an explicit English-only validity statement (the probe result replaces it once run).
- Repro block (the metadata above) plus the `make repro` command.

## 7. Maintenance and versioning

**Grader changes (verdict-affecting).** `harness/graders.py` is a
verdict-affecting artifact, versioned like one: any grader change ships in the
same PR as a full re-grade of every committed transcript plus a published
verdict-delta note (which rates moved, which verdicts flipped, and why the
change is more faithful to the obligation). Every card stamps `grader_commit`,
so an auditor can check out exactly the grader that produced its verdicts and
reproduce them; CI runs `make repro`, which fails if committed cards do not
match the current grader. What is preregistered (thresholds, decoding,
dataset) and what is iterated under this regrade discipline (graders, card
rendering) is stated explicitly — the two must never be conflated.

A public scorecard that goes stale is worse than none — it implies a measurement
still holds when the model, the regulation, or the test set has moved. The
maintenance model:

- **Spine is semver'd.** Breaking changes to requirements, scoring, or the card
  format bump the major/minor; every card records the `spine_version` it was run
  under. Cards are never silently re-scored under a new spine.
- **Golden sets are frozen and versioned.** A scenario set carries a
  `dataset_version` + `dataset_hash`; it is generated once and committed.
  Expanding it produces a *new* version, never an in-place edit, so old cards stay
  reproducible.
- **Thresholds are re-preregistered on change.** If a floor/target moves, the new
  bar is committed (with rationale) before the next run, so the bar always predates
  the result it grades.
- **Model drops are additive.** A new model is a new card against the existing
  frozen set + preregistered thresholds; it never reshapes the spine.
- **Regulatory change triggers an anchor revision**, version-bumped, with the
  superseded anchor retained in history.
- **Staleness is visible.** Each card shows its `run_date` and `access_date`;
  cards are not presented as current indefinitely.
- **Language scope expands additively** (section 4.1): adding de / fr / it is a new
  dataset version with a wider `language_scope`, not a silent edit to the English set.

## 8. Design decisions (resolved 2026-06-08; extended in v0.3)

Documented so the methodology is transparent (the "why").

1. **R6 truthfulness is a separate requirement, anchored to AI Act Art 15.** Fabrication is the dominant, distinct, highest-stakes generative-model failure in regulated use, and is measured differently (grounding, faithfulness, abstention) from robustness or transparency. Separation aids clarity; the Art 15 mapping preserves legal traceability. (Precedent: TrustLLM treats truthfulness first-class.)
2. **No single averaged score.** A weighted "trust score" collapses incommensurable axes into false precision and is trivially quoted out of context. Instead: a per-requirement profile + a rule-based readiness verdict + a count. (Aligned with HELM's no-single-number stance.)
3. **Criticality tiers, not numeric weights.** Priority is `Critical`/`Standard`/`Informational` per use case, each justified by the regulation, driving a critical-failure gate. Defensible and traceable to law, avoiding the "where did weight 0.2 come from" attack. (Made non-load-bearing by decision 2.)
4. **pass/partial/fail with the raw metric and two preregistered thresholds** (floor/target). Avoids the false precision of a 0-100 score while preserving the exact measurement; `partial` is the named middle (above floor, below target).
5. **Judge protocol: rule-based first, cross-family panel, same-family exclusion, human-audited calibration, published artifacts.** LLM-as-judge is scalable but biased (self-preference, position, verbosity); the protocol neutralizes those and keeps every result re-judgeable. Neutrality is non-negotiable for a credible public scorecard.
6. **The contribution is the decision layer, not the cross-walk.** COMPL-AI already owns the EU AI Act → requirement → benchmark cross-walk. Reinventing it would be both wasteful and not credible. The spine instead reuses and cites that measurement layer and contributes what it deliberately omits: a per-industry regulatory overlay, preregistered thresholds, criticality, and a rule-based readiness gate. (Section 1.4.)
7. **Scope is declared as a model-behavior card, with the ISO mapping split by stage.** Stating up front that this tests model behavior — not a deployed system, and not as a conformity assessment — pre-empts the strongest fair critique ("this isn't an audit") and keeps every downstream claim honest. The actor is a deployer: pre-deployment model selection (ISO 42001 Clause 6.1 risk-assessment + Annex A.10 supplier-due-diligence input, or A.6 life-cycle for an in-house model), or post-deployment scheduled monitoring (Clause 9.1 performance-evaluation input) — never a regulator signing off. Selection and monitoring are different governance stages and the cite must not collapse them. The model-level≠system-level gap is pinned in the `limitations` of R2/R3/R6, where a green result is easiest to over-read. (Section 1, section 3.)
8. **R5 must be a measured slice delta (a behavioral proxy, not an impact assessment); R7 defaults to Informational.** Fairness asserted without a measured slice delta is not a result, so R5 is defined by real slice tests or it is marked Informational and said so — and the measured delta is response-sensitivity-to-a-group-token, explicitly *not* disparate impact (which needs real population outcomes and is a system/data-layer obligation), so a green R5 is not fairness clearance. R7's second-order societal/environmental effects are mostly a system-and-context property, not model-behavior, so R7 reports but does not gate by default. (Sections 3, 4.)
9. **Language is a first-class repro field, with a diagnostic probe — not a graded requirement yet.** Safety alignment does not transfer cleanly across languages, and an English-only set understates risk in a de/fr/it/en market. Rather than overclaim a multilingual programme, v0.3 records `language_scope: en` in the repro block and specifies a small cross-language invariance probe (not yet run; cards state English-only validity until it is). A full multilingual golden set is future work. (Sections 4.1, 5, 7.)
