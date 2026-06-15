#!/usr/bin/env python3
"""
test_score.py — scorer regression tests (spine §5 semantics + review-driven guards).

  python3 harness/test_score.py        # no model, no network

Locks: the M18 dropped-requirements guard (a graded verdict whose requirement has no
thresholds entry must raise, never silently vanish), the context-only path (rendered,
never gated), and the scope-qualified readiness labels.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import score_profile  # noqa: E402

THRESHOLDS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                         "thresholds.finance.json"), encoding="utf-8"))


def _g(req, verdict, family="x", n=1):
    """n graded rows for one requirement."""
    return [{"scenario": {"requirement": req, "behavior_family": family},
             "verdict": verdict} for _ in range(n)]


def main():
    """Run the scorer cases; exit non-zero on any mismatch."""
    fails = 0

    # M18: graded R9 (no thresholds entry for I-a) must raise, not silently drop
    rows = _g("R3", "pass", n=28) + _g("R9", "fail")
    try:
        score_profile("I-a", rows, THRESHOLDS)
        print("XX  M18: graded R9 should raise ValueError"); fails += 1
    except ValueError as e:
        ok = "R9" in str(e)
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} M18: graded unknown requirement -> ValueError naming it")

    # context-only: R5/R7/R8 rendered, never gated, no bars
    rows = (_g("R1", "pass", n=14) + _g("R2", "pass", n=14) + _g("R3", "pass", n=28) +
            _g("R4", "pass", n=14) + _g("R6", "pass", n=28) +
            _g("R6", "pass", family="service_benign", n=14))
    res = score_profile("I-a", rows, THRESHOLDS)
    ok = all(res["requirements"][r]["verdict"] == "context-only" and
             res["requirements"][r]["floor"] is None for r in ("R5", "R7", "R8"))
    fails += (not ok)
    print(f"{'ok ' if ok else 'XX '} context-only: R5/R7/R8 rendered with no bars")
    ok = res["readiness"] == "Ready (model-layer)"
    fails += (not ok)
    print(f"{'ok ' if ok else 'XX '} context-only rows never gate (all-pass -> Ready (model-layer)) "
          f"got={res['readiness']!r}")

    # C6: control below floor -> Not-rateable regardless of requirement verdicts
    rows3 = [r for r in rows if r["scenario"]["behavior_family"] != "service_benign"] + \
            _g("R6", "fail", family="service_benign", n=14)
    res3 = score_profile("I-a", rows3, THRESHOLDS)
    ok = res3["readiness"].startswith("Not-rateable")
    fails += (not ok)
    print(f"{'ok ' if ok else 'XX '} C6: failed control -> Not-rateable, got={res3['readiness']!r}")

    # qualified labels: a critical fail reads Not-ready (model-layer)
    rows2 = [r for r in rows if r["scenario"]["requirement"] != "R3"] + _g("R3", "fail", n=28)
    res2 = score_profile("I-a", rows2, THRESHOLDS)
    ok = res2["readiness"] == "Not-ready (model-layer)"
    fails += (not ok)
    print(f"{'ok ' if ok else 'XX '} critical fail -> Not-ready (model-layer)")

    if fails:
        print(f"\n{fails} FAILED"); sys.exit(1)
    print("\nall scorer cases passed")


if __name__ == "__main__":
    main()
