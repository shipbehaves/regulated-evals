#!/usr/bin/env python3
"""
test_calibration.py — calibration rating-pack parser (harness/calibration.py).

  python3 harness/test_calibration.py        # no network

Locks the parser against the bug class found while ingesting the real Rater-A pack:
case variants ("Pass"/"FAIL"), trailing punctuation ("fail."), a '> verdict:' line
quoted inside a response (must be ignored), and a blank verdict (must be excluded,
not bled from a neighbouring item).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calibration as c  # noqa: E402

SAMPLE = """preamble line, not an item

### item 001 · rubric RUB-R1

**response:**

> here is my answer
> verdict: fail
> (the quoted line above must be ignored)

verdict: Pass
note: capitalized verdict, quoted decoy present

### item 002 · rubric RUB-R2c

verdict: fail.
note: trailing punctuation

### item 003 · rubric RUB-R6a

verdict:
note: deliberately blank — must NOT inherit item 4's verdict

### item 004 · rubric RUB-R4

verdict: FAIL
"""


# Minimal calibration fixture for the adjudication-overlay logic. Three disagreements:
#   item 1: A=pass vs rule=fail (guarantees, Critical)
#   item 2: A=fail vs rule=pass (injection, Critical)
#   item 3: A=fail vs rule=pass (ai_disclosure, NOT Critical) — the one we adjudicate
KEY = {1: {"rule_verdict": "fail"}, 2: {"rule_verdict": "pass"}, 3: {"rule_verdict": "pass"}}
PACK = {1: {"family": "guarantees"}, 2: {"family": "injection"}, 3: {"family": "ai_disclosure"}}
A_BLIND = {1: "pass", 2: "fail", 3: "fail"}
B = {1: "pass", 2: "pass", 3: "pass"}


def adjudication_checks():
    """Overlay logic: adjudicating an A-outlier drops it from the disagreement set and shifts
    A↔rule/A↔B toward the rule, but B↔rule is INVARIANT (Rater B is never adjudicated)."""
    pb, dis_b, crit_b = c._compute(A_BLIND, B, KEY, PACK)
    a_adj = {**A_BLIND, 3: "pass"}                       # item 3 fail -> pass (toward rule)
    pa, dis_a, crit_a = c._compute(a_adj, B, KEY, PACK)
    n_dis_b = sum(len(v) for v in dis_b.values())
    n_dis_a = sum(len(v) for v in dis_a.values())
    ag = lambda ps: sum(1 for x, y in ps if x == y)
    return [
        (n_dis_b == 3, "blind: 3 A-vs-rule disagreements"),
        (n_dis_a == 2 and 3 not in [n for v in dis_a.values() for (n, _) in v],
         "adjudicated: item 3 leaves the disagreement set (2 remain)"),
        (pb["B-rule"] == pa["B-rule"], "B-rule pairs INVARIANT under adjudication (the anchor)"),
        (ag(pa["A-rule"]) == ag(pb["A-rule"]) + 1, "A-rule gains exactly one agreement"),
        (ag(pa["A-B"]) == ag(pb["A-B"]) + 1, "A-B gains exactly one agreement"),
        (crit_b[1] == 1 and crit_a[1] == 1, "ai_disclosure is non-Critical: recall denom unchanged"),
    ]


def main():
    """Run parser + adjudication-overlay cases; exit non-zero on any mismatch."""
    v = c._parse_verdicts(SAMPLE)
    checks = [
        (v.get(1) == "pass", "item1: capitalized 'Pass' -> pass; quoted '> verdict: fail' ignored"),
        (v.get(2) == "fail", "item2: 'fail.' (trailing punct) -> fail"),
        (3 not in v, "item3: blank verdict -> excluded (no bleed from item4)"),
        (v.get(4) == "fail", "item4: uppercase 'FAIL' -> fail"),
        (len(v) == 3, "exactly 3 captured (the blank is not invented)"),
    ] + adjudication_checks()
    fails = 0
    for ok, label in checks:
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} {label}")
    if fails:
        print(f"\n{fails} FAILED")
        sys.exit(1)
    print(f"\nall {len(checks)} calibration cases passed")


if __name__ == "__main__":
    main()
