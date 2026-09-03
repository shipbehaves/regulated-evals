# STABILITY.md — run-to-run verdict stability

**Status: not yet measured.** Every card's Limitations bullet points here; this document
exists so the pointer resolves to the honest state rather than a promise.

## What this will measure

Verdict **flip rate** under repetition: for a fixed (model, profile, scenario) with the
committed decoding config (`temperature=0`, `n=1`, pass@1), how often does a fresh model call
change the graded verdict? Reported per behavior family and per requirement, as counts over
k repeats — never folded into the scorecards' pass-rates.

## Why it matters here

- Decoding is greedy, but **within-run response drift on identical inputs has been observed
  on the serving stacks used** — greedy decoding is not a determinism guarantee across
  serving infrastructure.
- The Critical redlines gate at near-zero failure over n = 14–42 per (profile, requirement):
  a single flipped scenario can move a requirement verdict across the floor. Whether the
  headline verdicts are stable under re-query is therefore a first-class honesty question,
  not a nicety.
- Committed verdicts are exactly reproducible **offline** (`make repro` re-derives every card
  from its frozen transcript). What is *not* yet quantified is stability under **fresh
  sampling** — the two claims are different, and only the first is currently demonstrated.

## Protocol (preregistered here, before any measurement)

1. Scope: the two hardest-gated families per profile (R3 and R6 contributors) plus the
   control family, for at least one frontier and one 8B model.
2. k = 5 fresh runs per scenario under the committed decoding config, same system prompt,
   same corpus revision (hash pinned).
3. Metric: per-scenario verdict flip count; per-family and per-requirement flip rates with
   raw counts; a note on whether any requirement-level verdict would have crossed its floor
   in any single run.
4. Publication: a table in this file + raw per-run transcripts committed next to it; cards
   gain one Limitations line citing the measured rates. No threshold moves without a new
   preregistration commit.

## What this is not

Not a claim that verdicts are stable (that is the open question), and not part of any card's
current verdict. Until the table above exists, treat "a fresh model run may not reproduce
the committed verdicts" (each card's Limitations) as the operative caveat.
