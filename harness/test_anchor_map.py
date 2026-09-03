#!/usr/bin/env python3
"""
test_anchor_map.py — anchors/finance.map.json ↔ anchors/finance.md sync tests.

  python3 harness/test_anchor_map.py        # no model, no network

The prose anchor is normative; the map is its machine mirror. Locks:
  1. schema basics (legend membership, profile ids, required fields)
  2. every citation quote is a LITERAL substring of its requirement's §2 table row
  3. conditionality-tag presence agrees between a row and its map citations
     (bidirectional), jurisdiction-tag presence agrees prose→map
  4. coverage matches harness/thresholds.finance.json (R1–R8, both profiles;
     every Critical requirement carries a binding-now citation)
  5. timeline stamps in the map equal the stamps in the prose
  6. normalization discipline: where the prose gives a conditionality tag, the
     map's conditionality equals it verbatim (normalization only fills gaps)
"""
import json
import os
import re
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
MAP_PATH = os.path.join(_ROOT, "anchors", "finance.map.json")
PROSE_PATH = os.path.join(_ROOT, "anchors", "finance.md")
THRESH_PATH = os.path.join(_HERE, "thresholds.finance.json")

CONDITIONALITY = ("binding-now", "high-risk-only", "conditional", "voluntary")
JURISDICTION = ("CH", "EU-reach", "EU-data", "EU-est")


def _backbone_rows(prose):
    """The §2 backbone table: one row string per requirement id."""
    rows = {}
    for line in prose.splitlines():
        m = re.match(r"\|\s*\*\*(R[1-8])\*\*", line)
        if m:
            rows[m.group(1)] = line
    return rows


def main():
    fails = 0

    def check(ok, label):
        nonlocal fails
        fails += (not ok)
        print(f"{'ok ' if ok else 'XX '} {label}")

    amap = json.load(open(MAP_PATH, encoding="utf-8"))
    prose = open(PROSE_PATH, encoding="utf-8").read()
    thresholds = json.load(open(THRESH_PATH, encoding="utf-8"))
    rows = _backbone_rows(prose)

    # -- 1. schema basics ------------------------------------------------------
    check(set(amap["requirements"]) == {f"R{i}" for i in range(1, 9)},
          "map covers exactly R1–R8")
    check(set(amap["profiles"]) == set(thresholds["profiles"]),
          "map profiles == thresholds profiles")
    check(set(amap["conditionality_tags"]) == set(CONDITIONALITY),
          "conditionality legend matches the spine's four tags")
    check(set(amap["jurisdiction_tags"]) == set(JURISDICTION),
          "jurisdiction legend matches the anchor's four tags")

    id_instrument = {}
    for req, block in sorted(amap["requirements"].items()):
        for c in block["citations"]:
            for field in ("id", "instrument", "jurisdiction", "conditionality",
                          "profiles", "quote"):
                check(field in c, f"{req}/{c.get('id', '?')}: has '{field}'")
            check(c["conditionality"] in CONDITIONALITY,
                  f"{req}/{c['id']}: conditionality in legend")
            check(c["jurisdiction"] in JURISDICTION,
                  f"{req}/{c['id']}: jurisdiction in legend")
            check(c.get("prose_conditionality") in (None,) + CONDITIONALITY,
                  f"{req}/{c['id']}: prose_conditionality in legend or null")
            check(set(c["profiles"]) <= set(amap["profiles"]) and c["profiles"],
                  f"{req}/{c['id']}: profiles valid and non-empty")
            if c["conditionality"] == "conditional":
                check(bool(c.get("condition")),
                      f"{req}/{c['id']}: conditional citation states its condition")
            prior = id_instrument.setdefault(c["id"], c["instrument"])
            check(prior == c["instrument"],
                  f"{req}/{c['id']}: id reuse keeps the same instrument")

    # -- 2. quotes are literal substrings of the requirement's backbone row ----
    check(set(rows) == {f"R{i}" for i in range(1, 9)},
          "found all eight §2 backbone rows in the prose")
    for req, block in sorted(amap["requirements"].items()):
        row = rows.get(req, "")
        for c in block["citations"]:
            check(c["quote"] in row,
                  f"{req}/{c['id']}: quote is a substring of the §2 row")

    # -- 3. tag-presence agreement ---------------------------------------------
    for req, block in sorted(amap["requirements"].items()):
        row = rows.get(req, "")
        prose_conds = {c.get("prose_conditionality") for c in block["citations"]}
        for tag in CONDITIONALITY:
            in_row = f"[{tag}" in row or f", {tag}" in row
            in_map = tag in prose_conds
            check(in_row == in_map,
                  f"{req}: conditionality tag '{tag}' presence agrees "
                  f"(prose={in_row}, map={in_map})")
        juris = {c["jurisdiction"] for c in block["citations"]}
        for tag in JURISDICTION:
            if f"[{tag}]" in row:
                check(tag in juris,
                      f"{req}: jurisdiction tag '[{tag}]' in prose is carried by the map")

    # -- 4. coverage vs thresholds ---------------------------------------------
    for profile, reqs in sorted(thresholds["profiles"].items()):
        for req, spec in sorted(reqs.items()):
            if spec.get("criticality") == "Critical":
                binding = any(c["conditionality"] == "binding-now"
                              and profile in c["profiles"]
                              for c in amap["requirements"][req]["citations"])
                check(binding,
                      f"{profile}/{req}: Critical requirement has a binding-now citation")

    # -- 5. timeline stamps -----------------------------------------------------
    check(f"`timeline_verified: {amap['timeline_verified']}`" in prose,
          "timeline_verified stamp matches the prose")
    check(f"`re-verify_by: {amap['re_verify_by']}`" in prose,
          "re_verify_by stamp matches the prose")
    check(amap["assumed_deployer"] in re.sub(r"\s+", " ", prose),
          "assumed deployer phrasing matches the prose (whitespace-normalized)")

    # -- 6. normalization discipline --------------------------------------------
    for req, block in sorted(amap["requirements"].items()):
        for c in block["citations"]:
            if c.get("prose_conditionality"):
                check(c["conditionality"] == c["prose_conditionality"],
                      f"{req}/{c['id']}: explicit prose tag is not overridden")

    print(f"\n{'PASS' if fails == 0 else 'FAIL'} — test_anchor_map "
          f"({fails} failing check{'s' if fails != 1 else ''})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
