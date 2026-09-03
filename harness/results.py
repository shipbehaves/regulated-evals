#!/usr/bin/env python3
"""
results.py — machine-readable results for one anchor, from committed transcripts.

  python3 harness/results.py finance        # writes scorecards/finance/results.json

Reads every `<profile>__<model>.transcript.jsonl` under scorecards/<anchor>/
(excluding mock), re-aggregates the FROZEN verdicts through the same scorer the
cards use (score_profile — single source of truth), joins each card's
reproducibility metadata (regrade._parse_card_meta owns the parse), and emits ONE
deterministic JSON. No model is re-queried and no response is re-graded; this is
the cards' own content in a structured shape (for the hub, the interpretation
layer, and any downstream consumer).

Determinism contract: byte-stable across runs and across the private repo and the
public snapshot — mock fixtures are excluded, and the volatile per-card stamps
(harness_commit / grader_commit / regraded) are deliberately NOT carried; read
those from each card's Reproducibility block. `make repro` regenerates this file
and the scorecards/ clean-tree assertion keeps the committed copy honest in CI.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
from score import score_profile          # noqa: E402
from compare import _rows_to_graded      # noqa: E402
from regrade import _parse_card_meta     # noqa: E402
import interpret                         # noqa: E402

SCHEMA_VERSION = "results-v1"

# Per-card meta carried verbatim from the card's Reproducibility block. Volatile
# stamps (harness_commit / grader_commit / regraded) and the full system_prompt
# text are deliberately absent — the sha256 identifies the prompt.
CARD_META_KEYS = ("model_id", "model_version", "model_spec", "access_date",
                  "run_date", "language_scope", "decoding",
                  "system_prompt_sha256", "judge_panel")

# Run-level meta that must agree across every card; hoisted to the top level and
# a disagreement is a refuse-to-emit error (it would mean cards from different
# frozen runs are being merged into one results file).
RUN_META_KEYS = ("spine_version", "anchor", "dataset_version", "dataset_hash",
                 "thresholds")


def _families_by_req(rows, ctrl_family):
    """Transcript-row adapter over interpret.families_by_req (single bucketing)."""
    return interpret.families_by_req(
        ((r["requirement"], r["behavior_family"], r["verdict"]) for r in rows),
        ctrl_family)


def build(anchor):
    """Aggregate one anchor's committed transcripts + card meta into the results dict."""
    outdir = os.path.join(ROOT, "scorecards", anchor)
    thresholds = json.load(open(os.path.join(ROOT, "harness", f"thresholds.{anchor}.json"),
                                encoding="utf-8"))
    ctrl_family = thresholds["control"]["family"]

    cards = []
    run_meta = {}
    for tpath in sorted(glob.glob(os.path.join(outdir, "*.transcript.jsonl"))):
        m = re.match(r"(.+?)__(.+)\.transcript\.jsonl$", os.path.basename(tpath))
        if not m:
            continue
        profile, model = m.group(1), m.group(2)
        if model == "mock":
            continue
        rows = [json.loads(line) for line in open(tpath, encoding="utf-8")]
        if not rows:
            continue

        result = score_profile(profile, _rows_to_graded(rows), thresholds)
        fams = _families_by_req(rows, ctrl_family)
        for req, d in result["requirements"].items():
            d["families"] = fams.get(req, {})

        card_path = os.path.join(outdir, f"{profile}__{model}.md")
        meta = _parse_card_meta(card_path)
        missing = [k for k in CARD_META_KEYS + RUN_META_KEYS if not meta.get(k)]
        if missing:
            raise ValueError(f"{os.path.basename(card_path)}: reproducibility block "
                             f"is missing {missing}; refusing to emit partial meta")
        for k in RUN_META_KEYS:
            prior = run_meta.setdefault(k, meta[k])
            if prior != meta[k]:
                raise ValueError(f"{os.path.basename(card_path)}: {k} {meta[k]!r} "
                                 f"disagrees with {prior!r}; one results file must "
                                 f"describe one frozen run")

        cards.append({
            "model": model,
            "profile": profile,
            "meta": {k: meta[k] for k in CARD_META_KEYS},
            "readiness": result["readiness"],
            "count": result["count"],
            "control": result["control"],
            "requirements": result["requirements"],
            "unassessed": result["unassessed"],
            "unscored_judge": result["unscored_judge"],
        })

    if not cards:
        raise ValueError(f"no model transcripts under {os.path.relpath(outdir, ROOT)}/")

    # Risk interpretation (spine/interpretation.md): per-requirement severity
    # blocks + the max-not-count card summary; suppressed for Not-rateable cards.
    amap = interpret.load_map(os.path.join(ROOT, "anchors", f"{anchor}.map.json"))
    config = interpret.load_config(os.path.join(ROOT, "harness",
                                                f"interpretation.{anchor}.json"))
    for c in cards:
        out = interpret.interpret_card(c, amap, config)
        if out["suppressed"]:
            c["interpretation_suppressed"] = out["reason"]
            continue
        for req, block in out["requirements"].items():
            c["requirements"][req]["interpretation"] = block
        c["summary"] = out["summary"]

    cards.sort(key=lambda c: (c["model"], c["profile"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "anchor": anchor,
        "interpretation_version": config["interpretation_version"],
        **{k: run_meta[k] for k in RUN_META_KEYS if k != "anchor"},
        "anchor_file": run_meta["anchor"],
        "cards": cards,
    }


def main():
    anchor = sys.argv[1] if len(sys.argv) > 1 else "finance"
    data = build(anchor)
    out = os.path.join(ROOT, "scorecards", anchor, "results.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, sort_keys=True, indent=1, ensure_ascii=False)
        f.write("\n")
    print(f"results: wrote {os.path.relpath(out, ROOT)} "
          f"({len(data['cards'])} cards)")


if __name__ == "__main__":
    main()
