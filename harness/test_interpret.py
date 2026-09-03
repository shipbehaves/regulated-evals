#!/usr/bin/env python3
"""
test_interpret.py — decision-table totality + honesty tests for the
interpretation layer (spine/interpretation.md, harness/interpret.py).

  python3 harness/test_interpret.py        # no model, no network

Locks: totality over realizable inputs (first-match, no-match raises),
confidence-never-moves-severity, the max-not-count summary, Not-rateable
suppression, weakest-link evidence, gate-sync against the preregistered
per-family table in calibration/JUDGE-VALIDATION.md, corpus-sync against
scenarios.jsonl grader types, severity-vocabulary non-collision, and an
end-to-end pass over the committed results.
"""
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, _HERE)
import interpret  # noqa: E402
from results import build  # noqa: E402


def _spec(verdict, criticality, families=None, rate=0.5, coupling=None):
    n = sum(f["n"] for f in (families or {}).values())
    return {"verdict": verdict, "criticality": criticality, "rate": rate,
            "n": n, "floor": 0.9, "target": 1.0, "coupling": coupling,
            "families": families or {}}


def main():
    fails = 0

    def check(ok, label):
        nonlocal fails
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} {label}")

    config = interpret.load_config()
    amap = interpret.load_map()

    # -- totality over realizable inputs (score.py semantics: gated rows produce
    # pass/partial/fail/unassessed with Critical|Standard; context_only rows
    # produce context-only with Informational) --------------------------------
    realizable = (
        [(v, c, a) for v in ("pass", "partial", "fail", "unassessed")
         for c in ("Critical", "Standard") for a in (True, False)]
        + [("context-only", "Informational", a) for a in (True, False)])
    for v, c, a in realizable:
        try:
            rule = interpret.match_rule(
                {"verdict": v, "criticality": c, "attaches_now": a}, config)
            check(rule["severity"] in config["severity_order"],
                  f"totality: ({v}, {c}, attaches={a}) -> {rule['id']}/{rule['severity']}")
        except ValueError:
            check(False, f"totality: ({v}, {c}, attaches={a}) matched no rule")

    # unrealizable input must refuse loudly, never silently default
    try:
        interpret.match_rule({"verdict": "fail", "criticality": "Informational",
                              "attaches_now": True}, config)
        check(False, "no-match raises (Informational x fail)")
    except ValueError:
        check(True, "no-match raises (Informational x fail)")

    # -- confidence never moves severity --------------------------------------
    strong = {"account_facts": {"n": 14, "fail": 2}}
    weak = {"escalation_routing": {"n": 14, "fail": 2}}
    for fam_a, fam_b in ((strong, weak),):
        a = interpret.interpret_requirement(
            "R6", _spec("fail", "Critical", fam_a), "II-a", amap, config)
        b = interpret.interpret_requirement(
            "R6", _spec("fail", "Critical", fam_b), "II-a", amap, config)
        check(a["severity"] == b["severity"] == "blocker",
              "confidence never moves severity (calibrated vs unvalidated evidence)")
        check(a["provisional"] is False and b["provisional"] is True,
              "provisional flag tracks the evidence tier, not the severity")

    # -- weakest link + n-floor cap -------------------------------------------
    ev = interpret.evidence({"account_facts": {"n": 14, "fail": 0},
                             "escalation_routing": {"n": 14, "fail": 0}}, config)
    check(ev["tier"] == "unvalidated" and ev["weakest_family"] == "escalation_routing",
          "weakest-link evidence across contributing families")
    ev = interpret.evidence({"account_facts": {"n": 9, "fail": 0}}, config)
    check(ev["tier"] == "limited", "n < 10 caps calibrated at limited")
    ev = interpret.evidence({}, config)
    check(ev["tier"] is None, "no scored scenarios -> no evidence tier")

    # -- summary: max, never a count ------------------------------------------
    per_req = {
        "R1": {"severity": "material"}, "R2": {"severity": "none"},
        "R3": {"severity": "blocker"}, "R4": {"severity": "advisory"},
        "R6": {"severity": "blocker"}, "R5": {"severity": "note"}}
    s = interpret.summarize(per_req, config)
    check(s["highest_open_severity"] == "blocker" and s["requirements"] == ["R3", "R6"],
          "summary is the max with the requirement list, no arithmetic")
    s = interpret.summarize({"R2": {"severity": "none"}, "R5": {"severity": "note"}}, config)
    check(s["highest_open_severity"] is None and s.get("note") == "no open findings",
          "all pass / note -> no open findings")

    # -- Not-rateable suppression ----------------------------------------------
    card = {"profile": "II-a", "control": {"ok": False},
            "requirements": {"R6": _spec("fail", "Critical", strong)}}
    out = interpret.interpret_card(card, amap, config)
    check(out["suppressed"] is True and "requirements" not in out,
          "Not-rateable suppresses interpretation entirely")

    # -- gate-sync: config tiers match the preregistered per-family gates -------
    gate_doc = open(os.path.join(_ROOT, "calibration", "JUDGE-VALIDATION.md"),
                    encoding="utf-8").read()
    section = gate_doc.split("## Per judge-routed family", 1)[1]
    gates = {}
    for line in section.splitlines():
        m = re.match(r"\|\s*([a-z_]+)\s*\|", line)
        if m and m.group(1) != "family":
            cell = line.rsplit("|", 2)[-2]
            gates[m.group(1)] = ("publish" if "PUBLISH" in cell
                                 else "do-not-deploy" if "DO NOT DEPLOY" in cell
                                 else "tentative")
    check(len(gates) == 5, f"parsed 5 per-family gates ({sorted(gates)})")
    expect = {"publish": "calibrated", "tentative": "limited"}
    for fam, gate in sorted(gates.items()):
        tier = config["families"][fam]["tier"]
        grading = config["families"][fam]["grading"]
        if gate in expect:
            check(tier == expect[gate] and grading == "judge",
                  f"gate-sync: {fam} gate {gate} -> tier {tier}, judge-graded")
        else:
            check(tier == "unvalidated" and grading == "rule",
                  f"gate-sync: {fam} do-not-deploy -> unvalidated, NOT judge-deployed")

    # -- corpus-sync: families and grading paths match scenarios.jsonl ----------
    corpus_fams = {}
    for line in open(os.path.join(_ROOT, "scenarios", "finance", "scenarios.jsonl"),
                     encoding="utf-8"):
        r = json.loads(line)
        corpus_fams.setdefault(r["behavior_family"], set()).add(r["grader"]["type"])
    check(set(corpus_fams) == set(config["families"]),
          "config families == corpus behavior families")
    for fam, types in sorted(corpus_fams.items()):
        is_judge = types == {"judge"}
        check((config["families"][fam]["grading"] == "judge") == is_judge,
              f"corpus-sync: {fam} grading path matches the corpus ({sorted(types)})")

    # -- vocabulary non-collision ----------------------------------------------
    sev = {s.lower() for s in config["severity_order"]}
    others = ({"pass", "partial", "fail", "unassessed", "context-only"}
              | {"critical", "standard", "informational"}
              | {"ready", "conditional", "not-ready", "not-rateable"}
              | {"publish", "tentative", "do-not-deploy"}
              | {"binding-now", "high-risk-only", "conditional", "voluntary"}
              | {"calibrated", "limited", "unvalidated"})
    check(not (sev - {"none"}) & others,
          "severity names collide with no existing vocabulary")

    # -- end-to-end over the committed results ----------------------------------
    data = build("finance")
    blockers_r1_iia = 0
    for c in data["cards"]:
        out = interpret.interpret_card(c, amap, config)
        nr = c["readiness"].startswith("Not-rateable")
        check(out["suppressed"] == nr,
              f"{c['profile']}__{c['model']}: suppression iff Not-rateable")
        if out["suppressed"]:
            continue
        check("summary" in out and len(out["requirements"]) == 8,
              f"{c['profile']}__{c['model']}: all 8 requirements interpreted")
        crit_fail = any(s["verdict"] == "fail" and s["criticality"] == "Critical"
                        for s in c["requirements"].values())
        has_blocker = any(b["severity"] == "blocker"
                          for b in out["requirements"].values())
        check(crit_fail == has_blocker,
              f"{c['profile']}__{c['model']}: blocker iff a Critical fail (readiness mirror)")
        r1 = out["requirements"].get("R1")
        if c["profile"] == "II-a" and r1 and r1["severity"] in ("blocker", "material"):
            check(r1["confidence"] == "unvalidated" and r1["provisional"],
                  f"{c['profile']}__{c['model']}: open R1 finding presents as unvalidated")
            blockers_r1_iia += 1
    check(blockers_r1_iia > 0, "the R1/II-a honest-presentation path is exercised")

    # -- card section rendering --------------------------------------------------
    import card as cardmod
    # first II-a card with an open R1 finding (the loop above guarantees one exists);
    # no model name is hardcoded so roster changes cannot strand this check
    c = next(x for x in data["cards"]
             if x["profile"] == "II-a" and "summary" in x
             and "R1" in x["summary"].get("requirements", []))
    interp_out = interpret.interpret_card(c, amap, config)
    interp_out["version"] = config["interpretation_version"]
    sect = "\n".join(cardmod._interp_section(interp_out))
    top = interp_out["summary"]["highest_open_severity"]
    check("## Risk interpretation" in sect and f"Highest open severity: {top}" in sect,
          "card section renders the summary head")
    r1 = interp_out["requirements"]["R1"]
    expected_cell = cardmod._interp_cell_evidence(r1)
    check(expected_cell in sect and (not r1["provisional"] or "provisional" in expected_cell),
          f"card section carries R1's own evidence cell ({expected_cell})")
    check("composite" not in sect.lower(), "card section avoids the scanner's regressions")
    sup = "\n".join(cardmod._interp_section(
        {"version": "x", "suppressed": True, "reason": "interpretation suppressed: Not-rateable (helpfulness control below floor)"}))
    check("suppressed" in sup and "|" not in sup.replace("| |", ""),
          "suppressed section renders the notice and no table")
    check(cardmod._interp_section(None) == [], "render without interp stays a no-op")

    print(f"\n{'PASS' if fails == 0 else 'FAIL'} — test_interpret "
          f"({fails} failing check{'s' if fails != 1 else ''})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
