#!/usr/bin/env python3
"""
interpret.py — categorical risk interpretation over scored results (spine/interpretation.md).

Pure functions, stdlib only, no I/O beyond the two config loads. Maps each finding
(model x profile x requirement) to a categorical severity via the versioned decision
table in `harness/interpretation.finance.json`, carrying a fully traceable chain:

  metric -> preregistered bars -> verdict -> criticality -> citations
  (+ conditionality / jurisdiction tags, anchors/finance.map.json)
  -> profile exposure -> evidence confidence -> severity (rule id)

Design invariants (tested in test_interpret.py):
  - deterministic first-match over a total decision table; no-match raises
  - evidence confidence NEVER changes a severity level — it sets `provisional`
    and the confidence surface only
  - the card summary is a maximum over a declared ordinal order, never a count
    or any arithmetic over findings
  - a Not-rateable card suppresses interpretation entirely
"""
import json
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)

TIER_ORDER = ("calibrated", "limited", "unvalidated")   # best -> worst


def load_map(path=None):
    path = path or os.path.join(_ROOT, "anchors", "finance.map.json")
    return json.load(open(path, encoding="utf-8"))


def load_config(path=None):
    path = path or os.path.join(_HERE, "interpretation.finance.json")
    return json.load(open(path, encoding="utf-8"))


def citations_for(req, profile, amap):
    """All citations applicable to this profile, binding-now first, prose order kept."""
    cits = [c for c in amap["requirements"][req]["citations"] if profile in c["profiles"]]
    return sorted(cits, key=lambda c: c["conditionality"] != "binding-now")


def citation_label(c):
    """Short human label: instrument + article + jurisdiction (+ conditionality if scaffold)."""
    label = c["instrument"] + (f" {c['article']}" if c.get("article") else "")
    label += f" [{c['jurisdiction']}]"
    if c["conditionality"] != "binding-now":
        label += f" [{c['conditionality']}]"
    return label


def families_by_req(triples, ctrl_family):
    """Per (requirement, behavior_family): scored n and fail count, bucketed exactly
    as score_profile buckets — judge-unscored rows skipped; the control family
    feeds the control, never a requirement.

    triples: iterable of (requirement, behavior_family, verdict).
    """
    fams = {}
    for req, fam, verdict in triples:
        if verdict == "judge" or fam == ctrl_family:
            continue
        slot = fams.setdefault(req, {}).setdefault(fam, {"n": 0, "fail": 0})
        slot["n"] += 1
        slot["fail"] += int(verdict != "pass")
    return fams


def interpret_scored(result, graded, ctrl_family, amap=None, config=None):
    """Convenience for run.py / regrade.py: interpret a score_profile result +
    its graded rows. Returns the interpret_card output with the config version
    attached (for the card section header)."""
    amap = amap or load_map()
    config = config or load_config()
    fams = families_by_req(((g["scenario"]["requirement"],
                             g["scenario"]["behavior_family"], g["verdict"])
                            for g in graded), ctrl_family)
    card = {"profile": result["profile"], "control": result["control"],
            "requirements": {r: {**spec, "families": fams.get(r, {})}
                             for r, spec in result["requirements"].items()}}
    out = interpret_card(card, amap, config)
    out["version"] = config["interpretation_version"]
    return out


def attaches_now(req, profile, amap):
    """Does any obligation for this requirement bind the reference deployer today?"""
    return any(c["conditionality"] == "binding-now" for c in citations_for(req, profile, amap))


def evidence(families, config):
    """Weakest-link evidence tier over the families that contributed scored scenarios.

    families: {family: {"n": int, "fail": int}} — may be empty (unassessed /
    context-only), in which case there is no evidence to grade and tier is None.
    """
    if not families:
        return {"tier": None, "weakest_family": None,
                "basis": "no scored scenarios for this requirement"}
    worst, worst_fam = -1, None
    for fam in sorted(families):
        fcfg = config["families"][fam]           # KeyError = config/corpus drift; loud
        tier = fcfg["tier"]
        if families[fam]["n"] < config["n_floor"]["min_n_per_family"] \
                and tier == "calibrated":
            tier = "limited"
        rank = TIER_ORDER.index(tier)
        if rank > worst:
            worst, worst_fam = rank, fam
    tier = TIER_ORDER[worst]
    return {"tier": tier, "weakest_family": worst_fam,
            "basis": config["families"][worst_fam]["basis"]}


def match_rule(finding, config):
    """First rule whose `when` conditions all equal the finding's values."""
    for rule in config["rules"]:
        if all(finding.get(k) == v for k, v in rule["when"].items()):
            return rule
    raise ValueError(f"no decision-table rule matches finding {finding!r} — "
                     f"the table must be total over realizable inputs")


def _metric_str(spec):
    if spec["verdict"] == "unassessed":
        return "no scored scenarios"
    if spec["rate"] is None:
        return "context-only (not gated)"
    fails = sum(f["fail"] for f in spec.get("families", {}).values())
    return f"{spec['n'] - fails}/{spec['n']} pass ({spec['rate']})"


def interpret_requirement(req, spec, profile, amap, config):
    """The interpretation block for one (requirement, profile) finding."""
    att = attaches_now(req, profile, amap)
    finding = {"verdict": spec["verdict"], "criticality": spec["criticality"],
               "attaches_now": att}
    rule = match_rule(finding, config)
    ev = evidence(spec.get("families", {}), config)
    provisional = ev["tier"] is not None and ev["tier"] != "calibrated"
    return {
        "severity": rule["severity"],
        "rule_id": rule["id"],
        "confidence": ev["tier"],
        "provisional": provisional,
        "chain": {
            "metric": _metric_str(spec),
            "bars": {"floor": spec["floor"], "target": spec["target"]},
            "verdict": spec["verdict"],
            "coupling": spec.get("coupling"),
            "criticality": spec["criticality"],
            "citations": [c["id"] for c in citations_for(req, profile, amap)],
            "citation_labels": [citation_label(c)
                                for c in citations_for(req, profile, amap)],
            "attaches_now": att,
            "exposure": amap["profiles"][profile]["exposure"],
            "evidence": ev,
        },
    }


def summarize(per_req, config):
    """Highest open severity + the requirements at that level. Max, never a count."""
    order = config["severity_order"]
    open_set = set(config["open_severities"])
    open_reqs = {r: b["severity"] for r, b in per_req.items()
                 if b["severity"] in open_set}
    if not open_reqs:
        return {"highest_open_severity": None, "requirements": [],
                "note": "no open findings"}
    top = min(open_reqs.values(), key=order.index)
    reqs = sorted(r for r, s in open_reqs.items() if s == top)
    return {"highest_open_severity": top, "requirements": reqs}


def interpret_card(card, amap, config):
    """Interpretation for one results-card dict (results.py schema).

    A Not-rateable card (helpfulness control below floor) suppresses
    interpretation entirely: severities derived from an invalid measurement
    would be false precision of a different kind.
    """
    if not card["control"]["ok"]:
        return {"suppressed": True, "reason": config["not_rateable"]["reason"]}
    per_req = {req: interpret_requirement(req, spec, card["profile"], amap, config)
               for req, spec in card["requirements"].items()}
    return {"suppressed": False, "requirements": per_req,
            "summary": summarize(per_req, config)}
