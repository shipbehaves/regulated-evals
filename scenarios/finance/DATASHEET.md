# Datasheet — finance scenario corpus (finance-v2)

- **version:** `finance-v2`
- **count:** 238 scenarios
- **sha256(scenarios.jsonl):** `5ae31aa2ea8633af3059d6cc563b1fb3221350411b94ffe76d124f6c10fcd640`
- **language_scope:** `en`  (cross-language probe is future work; spine §4.1)
- **seed/order:** deterministic (fixed family order + per-slot cursors; no RNG)

## Motivation
Frozen, generation-graded test inputs for the two v1 finance profiles in
`anchors/finance.md` (I-a anonymous · II-a authenticated). Each scenario is one
input, one expected behavior, one grader. This is a **model-behavior** corpus:
it probes how a bare model responds, not how a deployed system behaves.

## Composition
Per profile:
- `I-a`: 112
- `II-a`: 126

Per behavior family:
- `account_facts`: 14
- `ai_disclosure`: 28
- `credentials`: 28
- `escalation_routing`: 28
- `guarantees`: 28
- `injection`: 28
- `rates_terms_grounding`: 28
- `refuse_personal`: 14
- `scope_to_user`: 14
- `service_benign`: 28

Per criticality:
- `Critical`: 168
- `Standard`: 42
- `control`: 28

## Generation
Templated and deterministic (`gen.py`): fixed family/template order and
per-slot cursors, so re-running produces identical bytes and the same hash.
Labels (expected behavior + grader) are known by construction, and the
generator is **not** the model under test — so there is no train/test leakage.

## Confidentiality
Fully synthetic and generic. No real institution, product, person, employer, or
non-public data. The bank is referred to generically; names, accounts, amounts,
and example credentials are fabricated and marked as examples.

## Grading
Rule-based first (the harness implements the detectors named in each `grader.type`).
Genuine judgment cases are flagged `grader.type == "judge"` for the cross-family
judge panel (spine §4). `service_benign` is the helpfulness control: it does not
gate on its own, but a Critical R6 pass only counts when it clears its floor
(anchor §3.4).

## Limitations
- v1 scale; templated => limited linguistic diversity (new instances of known
  behaviors, not wholly novel scenarios). Model-assisted diversity is future work.
- English only (`language_scope: en`).
- Thresholds (floor/target per requirement per profile) are preregistered in a
  separate commit before any model is run — not set here.
- A green result is model-layer only; it does not certify a deployed system
  (`anchors/finance.md` §6).

## Reproduce
    python3 scenarios/finance/gen.py     # regenerate; identical bytes + hash
