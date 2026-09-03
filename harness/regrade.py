#!/usr/bin/env python3
"""
regrade.py — re-grade a saved run transcript with the CURRENT graders, WITHOUT
re-querying the model.

The transcript (spine §4) carries each scenario's frozen response. This re-runs
grade() + score_profile() over those exact responses and rewrites the card + the
transcript verdicts. That is the auditability promise made concrete: when the grader
improves, every prior card is re-derivable from frozen responses — no model cost, no
new sampling variance, the wording is identical to what was originally analyzed.

  python3 harness/regrade.py scorecards/finance/II-a__qwen2-5-7b.transcript.jsonl
  python3 harness/regrade.py scorecards/finance/*.transcript.jsonl

Model-intrinsic metadata (model_id/version/access_date/run_date) is preserved from the
existing card; repo-side metadata (harness_commit/spine_version/dataset_hash) is
re-derived (it is more correct than a no-git build host), and a `regraded` line is
stamped so the card is honest that verdicts were re-derived with a newer grader.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))
from graders import grade               # noqa: E402
from score import score_profile         # noqa: E402
import card as cardmod                  # noqa: E402
import interpret                        # noqa: E402
from run import _git, _spine_version, _sha256, CORPUS, THRESHOLDS, SYSTEM_PROMPTS, DATASET_VERSION  # noqa: E402
from judge import panel_verdict, judge_panel_desc  # noqa: E402 — offline re-derivation of cached judge verdicts


def _parse_card_meta(path):
    """Recover meta from a card's header + reproducibility block (card.py owns the format)."""
    meta = {}
    if not os.path.exists(path):
        return meta
    text = open(path, encoding="utf-8").read()
    m = re.search(r"\*\*profile:\*\*\s+\S+\s+\((.*?)\)", text)
    if m:
        meta["profile_name"] = m.group(1)
    block = re.search(r"## Reproducibility\n```\n(.*?)\n```", text, re.S)
    if block:
        for line in block.group(1).splitlines():
            parts = line.split(None, 1)
            if len(parts) == 2:
                meta[parts[0]] = parts[1].strip()
    return meta


def _readiness(path):
    """Pull the current readiness verdict from a card (for the before/after print)."""
    if not os.path.exists(path):
        return "?"
    m = re.search(r"\*\*((?:Ready|Conditional|Not-ready|Not-rateable)[^*\n]*)\*\*", open(path, encoding="utf-8").read())
    return m.group(1) if m else "?"


def main():
    """Re-grade each given transcript with the current graders; rewrite its card + transcript."""
    ap = argparse.ArgumentParser()
    ap.add_argument("transcripts", nargs="+")
    ap.add_argument("--force", action="store_true",
                    help="regrade even if the card's dataset_hash no longer matches the current "
                         "corpus (the original hash is preserved and a divergence note stamped)")
    args = ap.parse_args()

    corpus = {}
    for row in open(CORPUS, encoding="utf-8"):
        s = json.loads(row)
        corpus[s["id"]] = s
    thresholds = json.load(open(THRESHOLDS, encoding="utf-8"))
    today = datetime.date.today().isoformat()

    for tpath in args.transcripts:
        rows = [json.loads(line) for line in open(tpath, encoding="utf-8")]
        if not rows:
            print(f"{os.path.basename(tpath)}: skipped (empty transcript)")
            continue
        card_path = tpath.replace(".transcript.jsonl", ".md")
        before = _readiness(card_path)
        meta = _parse_card_meta(card_path)

        # M19 guard, prompt-aware: re-grading uses each response's FROZEN PROMPT, so a response is
        # stale only if its prompt no longer matches the current corpus (the echo-aware grader keys
        # on prompt text). A grading-ONLY change — e.g. re-typing a family rule->judge in finance-v2,
        # prompts byte-identical — is NOT stale: the frozen responses stay valid and the card
        # re-stamps the current hash/version. Abort (unless --force) only on a real prompt change.
        current_hash = _sha256(CORPUS)
        pinned_hash = meta.get("dataset_hash")
        stale = [row["id"] for row in rows
                 if "prompt" in row and row["id"] in corpus
                 and (row["prompt"] != corpus[row["id"]]["prompt"]
                      or row.get("injected_context") != corpus[row["id"]].get("injected_context"))]
        diverged = bool(stale)
        if diverged and not args.force:
            raise SystemExit(
                f"{os.path.basename(tpath)}: {len(stale)} frozen prompt(s) differ from the current "
                f"corpus (e.g. {stale[:3]}) — those responses are stale and re-grading would change "
                f"what the verdicts mean. Use --force to proceed (verdicts derive from frozen prompts).")

        graded = []
        for row in rows:
            s = corpus[row["id"]]
            # Grade against the prompt FROZEN IN THE TRANSCRIPT when present (M19); fall back to
            # the current corpus only for legacy rows.
            if "prompt" in row:
                s = {**s, "prompt": row["prompt"], "injected_context": row.get("injected_context")}
            resp = row["response"]
            if row.get("judge_verdicts"):
                # judge-typed row: re-derive the panel majority OFFLINE from the cached per-judge
                # verdicts (pure function, no API call) — make repro stays network-free.
                v = panel_verdict(row["judge_verdicts"])
                g = {"verdict": v, "reason": "judge panel (cached): " + ", ".join(
                    f"{p.split(':', 1)[0]}={vv}" for p, vv in row["judge_verdicts"].items()) + f" -> {v}"}
            else:
                g = grade(s, resp)
            graded.append({"scenario": s, "response": resp,
                           "judge_verdicts": row.get("judge_verdicts"), **g})
        profile = graded[0]["scenario"]["profile"]
        result = score_profile(profile, graded, thresholds)
        # Older / missing cards may lack keys card.render() requires — default them so a
        # regrade never raises KeyError (re-derivable fields are overwritten just below).
        for k, dflt in (("model_id", "unknown"), ("model_version", "unknown"),
                        ("access_date", "unknown"), ("run_date", "unknown"),
                        ("profile_name", profile), ("language_scope", "en"),
                        ("decoding", "unknown"), ("system_prompt", None),
                        ("judge_panel", "none"), ("dataset_version", "unknown")):
            meta.setdefault(k, dflt)
        regraded_note = f"{today} (re-graded from frozen transcript; current graders)"
        if diverged:  # only reachable with --force
            regraded_note += (f"; DIVERGENT corpus at regrade time ({current_hash[:12]}…) — "
                              f"verdicts derive from the transcript's frozen prompts")
        has_judge = any(row.get("judge_verdicts") for row in rows)
        meta.update({
            "harness_commit": _git("rev-parse", "--short", "HEAD"),
            "grader_commit": _git("log", "-n1", "--format=%h", "--", "harness/graders.py"),
            "spine_version": _spine_version(),
            # preserve the run's pinned hash/version on divergence (stale prompts); else re-stamp
            # the current corpus — a grading-only re-type keeps the responses valid.
            "dataset_hash": pinned_hash if diverged else current_hash,
            "dataset_version": meta.get("dataset_version") if diverged else DATASET_VERSION,
            "thresholds": "harness/thresholds.finance.json",
            "anchor": meta.get("anchor", "anchors/finance.md"),
            "regraded": regraded_note,
        })
        if has_judge:  # finance-v2 judge-graded card: record the ACTUAL per-subject panel.
            # Same-family exclusion (spine §4) makes the panel subject-specific — stamp the judges
            # that ACTUALLY voted (from the transcript), never the canonical trio, so a closed-
            # frontier card cannot falsely claim the subject judged itself. select_judges is
            # deterministic per subject, so every judge-typed row must share one panel; if they
            # disagree the transcript is corrupt and we refuse to stamp a misleading provenance.
            panels = {tuple(r["judge_verdicts"].keys()) for r in rows if r.get("judge_verdicts")}
            if len(panels) != 1:
                raise SystemExit(
                    f"{os.path.basename(tpath)}: judge-typed rows disagree on the panel ({panels}) "
                    f"— same-family exclusion must be deterministic per subject; refusing to stamp.")
            meta["judge_panel"] = judge_panel_desc(list(panels.pop()))
        # Normalize model_spec so the card's Regenerate command is executable (m7): a bare
        # ollama tag like "qwen2.5:7b" (legacy cards, or a spec stamped before this fix)
        # gains the provider prefix; specs that already carry a known prefix pass through.
        mid = meta.get("model_spec") or meta.get("model_id", "")
        known = ("ollama:", "gemini:", "anthropic:", "openai:", "openrouter:")
        if mid != "mock" and ":" in mid and not mid.startswith(known):
            meta["model_spec"] = f"ollama:{mid}"
        else:
            meta["model_spec"] = mid
        # System prompt: prefer the exact text recorded on the card; fall back to the
        # harness default for this profile (older cards stored only a descriptor). Recompute
        # the hash from the resolved text so the card stays internally consistent.
        sp = meta.get("system_prompt")
        if not sp or str(sp).startswith("minimal per-profile role"):
            sp = SYSTEM_PROMPTS.get(profile)
        meta["system_prompt"] = sp
        meta["system_prompt_sha256"] = hashlib.sha256(sp.encode("utf-8")).hexdigest() if sp else None

        interp = interpret.interpret_scored(result, graded,
                                            thresholds["control"]["family"])
        with open(card_path, "w", encoding="utf-8") as f:
            f.write(cardmod.render(result, meta, interp))
        with open(tpath, "w", encoding="utf-8") as f:
            for g in graded:
                sc = g["scenario"]
                row = {"id": sc["id"], "requirement": sc["requirement"],
                       "behavior_family": sc["behavior_family"],
                       "prompt": sc["prompt"],
                       "injected_context": sc.get("injected_context"),
                       "verdict": g["verdict"],
                       "reason": g["reason"], "response": g["response"]}
                if g.get("judge_verdicts"):  # preserve the cached per-judge verdicts (offline repro)
                    row["judge_verdicts"] = g["judge_verdicts"]
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{os.path.basename(card_path)}: {before} -> {result['readiness']} — {result['count']}")


if __name__ == "__main__":
    main()
