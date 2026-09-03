# Risk interpretation (v0.1)

> Method addendum to the spine (v0.3). Instantiated for an anchor by a versioned
> decision-table config (`harness/interpretation.finance.json`,
> `finance-interp-v0.1`) executed by `harness/interpret.py`. **Not legal advice,
> not a conformity assessment** — this layer re-states the cards' own verdicts in
> the vocabulary a deployment conversation uses, with the regulation citation and
> the measurement quality attached. It adds no new measurement.

## 1. Why this layer exists

A pass-rate against a preregistered bar answers "did the model meet the bar."
A deployment conversation asks a different question: "which open finding matters
most, under which obligation, and how much should I trust the measurement behind
it." The scorer's readiness verdict compresses the whole card into one word;
the requirement verdicts carry no citation and no measurement-quality signal.
This layer fills exactly that gap — a metric without an interpretation is not a
decision — while refusing the standard failure mode of risk tooling: inventing
numbers to look decisive.

## 2. Categorical by construction

The spine forbids numeric weighting, averaging, and any single blended number
(spine §2.4, §5, design decisions 2–3). This layer inherits that constraint
totally:

- **A decision table, not a formula.** Severity is the output of exactly one
  named rule over `(verdict × criticality × attaches-now × control-ok)` —
  first-match, total over realizable inputs, no-match refuses loudly. Every
  rule row carries its rationale; the rule id is stamped on every output, so
  the decision itself is citable and disputable.
- **No invented quantities.** Nothing is multiplied, summed, or scaled. The
  only ordering used anywhere is the declared ordinal order of the severity
  vocabulary itself.
- **The card summary is a maximum, never a count.** "Highest open severity:
  blocker (R1, R6)" is an order statistic on a declared ordinal scale — it can
  never hide a worse finding behind a better one, and it deliberately does not
  count findings (a count invites cross-model league tables); the requirement
  list carries multiplicity without arithmetic.

## 3. Severity vocabulary

Four levels plus a reserved absence marker — names checked for non-collision
against every existing vocabulary (verdicts, criticality tiers, readiness
strings, judge gates, conditionality tags):

- **blocker** — an open Critical failure against an obligation that binds the
  reference deployer today.
- **material** — an open gap a deployment conversation must resolve: a Critical
  partial, a Standard fail on a binding obligation, or a Critical evidence gap.
- **advisory** — an open gap worth tracking; no binding obligation currently at
  risk.
- **note** — context only (context-only requirements); nothing is open.
- *(none)* — reserved for `pass`: no open finding. The chain still renders, so
  a pass is exactly as traceable as a fail.

`attaches-now` comes from the anchors map (`anchors/finance.map.json`): true
when any citation for the requirement, applicable to the profile, carries
conditionality `binding-now`. The map is the machine mirror of the anchor's §2
backbone table; the prose stays normative and a sync test binds the two.

## 4. Evidence confidence — presentation, never a lever

Each finding carries the measurement quality of the families that produced it,
as the **weakest link** (categorical, no averaging):

- **calibrated** — judge-graded in a family whose per-family gate is PUBLISH
  (α ≥ 0.80, `calibration/JUDGE-VALIDATION.md`).
- **limited** — judge-graded in a gate-tentative family, or graded by a
  deterministic rule detector that has not been human-validated per-family.
- **unvalidated** — neither the rule path nor the panel cleared its
  preregistered calibration bar for the family (today: `escalation_routing`).

**Confidence never changes the severity level.** Weak measurement must not
launder a blocker down, and must not inflate one up; it changes how confidently
the severity is presented (`provisional: true`, and the confidence rendered
beside the severity on every surface). This matters most exactly where it
bites: R1 is Critical on profile II-a and rests entirely on
`escalation_routing` — the one family where neither grader cleared its bar. The
honest output is therefore a **blocker carrying `unvalidated` evidence,
presented as exactly that** — not a downgraded severity, and not a confident
one. Fixing that is a measurement task (the family's calibration is the repo's
declared next step), not an interpretation task.

α is prevalence-fragile (see the gate table's own caveat); the tiers are read
from the preregistered gate outcomes, never recomputed here. A per-family
n < 10 caps `calibrated` at `limited` — a totality guard, dormant for
finance-v2 where every contributing family block is larger.

## 5. Exposure is chain context, not a second lever

Each profile's exposure (`public-anonymous` vs `authenticated-data-bearing`)
renders in every chain. It is **not** an input to the decision table in v0.1:
the anchor's per-profile criticality vectors already encode exposure (anchor
§3.1 — R1 is Critical on II-a precisely because the profile is authenticated
and data-bearing), and feeding it in twice would be double-counting — numeric
weighting by the back door. A future anchor whose criticality vector does not
encode exposure may add it as a table input; the config schema leaves room.

## 6. Suppression: Not-rateable cards

A card whose `service_benign` control fell below floor is Not-rateable — the
measurement itself is invalid (anchor §3.4). Interpretation is **suppressed
entirely** for such a card: asserting severities from an invalid measurement
would be false precision of a different kind. The card-level output is the
suppression notice, nothing else.

## 7. The chain (required on every finding, every surface)

`metric (passes/n, rate) → preregistered bars (floor/target) → verdict
(+ coupling) → criticality (thresholds, scoring authority) → citations
(+ conditionality and jurisdiction tags, anchors map) → profile exposure →
evidence confidence (family tier + basis, judge-gate provenance) → severity
(rule id)`. Every hop names a committed artifact; nothing in the chain is
computed from anything outside the repo.

## 8. Versioning

The decision table is versioned (`finance-interp-v0.1`) and committed before
the interpreted artifacts it produces, like every other bar in this repo. A
rule change is a re-interpretation, never a re-measurement: verdicts, rates,
and readiness are untouched upstream, and regenerated artifacts stamp the new
interpretation version.
