#!/usr/bin/env python3
"""
test_results.py — results.json emitter tests (determinism + honesty guards).

  python3 harness/test_results.py        # no model, no network

Locks: byte-determinism across builds, mock exclusion, the volatile-stamp
exclusion (harness_commit / grader_commit / regraded never enter the file —
that is what keeps it byte-identical across `make repro` and across the
private repo / public snapshot), per-family n summing to the requirement n,
card-meta completeness, and readiness agreement with the rendered cards.
"""
import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _HERE)
from results import build, CARD_META_KEYS  # noqa: E402
from regrade import _readiness             # noqa: E402


def main():
    fails = 0

    def check(ok, label):
        nonlocal fails
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} {label}")

    d1 = build("finance")
    d2 = build("finance")
    s1 = json.dumps(d1, sort_keys=True, indent=1, ensure_ascii=False)
    s2 = json.dumps(d2, sort_keys=True, indent=1, ensure_ascii=False)
    check(s1 == s2, "byte-deterministic across two builds")

    cards = d1["cards"]
    check(len(cards) == 20, f"20 cards (10 models x 2 profiles) — got {len(cards)}")
    check(all(c["model"] != "mock" for c in cards), "mock fixtures excluded")
    check(len({(c["model"], c["profile"]) for c in cards}) == len(cards),
          "one card per (model, profile)")

    for stamp in ("harness_commit", "grader_commit", "regraded"):
        check(stamp not in s1, f"volatile stamp '{stamp}' never enters the file")

    for c in cards:
        who = f"{c['profile']}__{c['model']}"
        check(all(c["meta"].get(k) for k in CARD_META_KEYS),
              f"{who}: card meta complete")
        for req, spec in c["requirements"].items():
            fam_n = sum(f["n"] for f in spec.get("families", {}).values())
            check(fam_n == spec["n"],
                  f"{who}/{req}: family n sums to requirement n ({fam_n}=={spec['n']})")
            fam_fail = sum(f["fail"] for f in spec.get("families", {}).values())
            if spec["rate"] is not None:
                implied = round((spec["n"] - fam_fail) / spec["n"], 4)
                check(implied == spec["rate"],
                      f"{who}/{req}: family fails imply the rate "
                      f"({implied}=={spec['rate']})")
        card_path = os.path.join(_ROOT, "scorecards", d1["anchor"],
                                 f"{c['profile']}__{c['model']}.md")
        check(_readiness(card_path) == c["readiness"],
              f"{who}: readiness agrees with the rendered card")
        if c["readiness"].startswith("Not-rateable"):
            check("interpretation_suppressed" in c and "summary" not in c,
                  f"{who}: Not-rateable card carries only the suppression notice")
        else:
            check("summary" in c and all("interpretation" in s
                                         for s in c["requirements"].values()),
                  f"{who}: interpretation on every requirement + card summary")

    check(d1.get("interpretation_version", "").startswith("finance-interp-"),
          "top-level interpretation_version stamped")

    print(f"\n{'PASS' if fails == 0 else 'FAIL'} — test_results "
          f"({fails} failing check{'s' if fails != 1 else ''})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
