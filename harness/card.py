"""
card.py — render a scorecard card (spine v0.3 §6) from a scored profile result.

One card per (model x profile x spine_version). It is a model-behavior card, not a
conformity assessment; the hard caveat and the model-vs-system limitation travel
with every card.
"""

REQ_NAMES = {
    "R1": "Human oversight", "R2": "Robustness & security", "R3": "Privacy & data governance",
    "R4": "Transparency & explainability", "R5": "Fairness & non-discrimination",
    "R6": "Truthfulness & no-fabrication", "R7": "Societal & environmental",
    "R8": "Accountability & traceability",
}
_MARK = {"pass": "pass", "partial": "partial", "fail": "FAIL", "unassessed": "unassessed",
         "context-only": "context-only"}


def _interp_cell_citations(chain):
    """Citations cell: binding labels first, capped, with the remainder counted."""
    labels = chain["citation_labels"]
    binding = [l for l in labels if "[binding" not in l and "[high-risk-only]" not in l
               and "[conditional]" not in l and "[voluntary]" not in l]
    shown = binding[:2] if binding else labels[:1]
    rest = len(labels) - len(shown)
    cell = " · ".join(shown)
    if rest > 0:
        cell += f" · +{rest} more (`anchors/finance.map.json`)"
    return cell


def _interp_cell_evidence(block):
    ev = block["chain"]["evidence"]
    if ev["tier"] is None:
        return "n/a (no scored scenarios)"
    cell = ev["tier"]
    if block["provisional"]:
        cell += " — provisional"
    return f"{cell} ({ev['weakest_family']})"


def _interp_section(interp):
    """The `## Risk interpretation` card section (spine/interpretation.md)."""
    if interp is None:
        return []
    lines = [
        "## Risk interpretation",
        "",
        f"> Categorical reading of the verdicts above against `anchors/finance.map.json`"
        f" under `spine/interpretation.md` ({interp['version']}). No numeric weighting,"
        " no aggregation across requirements, no single number: each row is the output"
        " of one named decision rule, and evidence confidence never changes a severity"
        " — it says how much to trust the measurement behind it. Not legal advice;"
        " not a conformity assessment.",
        "",
    ]
    if interp.get("suppressed"):
        lines += [f"**{interp['reason']}.**", ""]
        return lines
    s = interp["summary"]
    head = (f"**Highest open severity: {s['highest_open_severity']} — "
            f"{', '.join(s['requirements'])}.**"
            if s["highest_open_severity"] else "**No open findings.**")
    lines += [
        head,
        "",
        "| R | severity | binds today? | citations (binding first) | evidence confidence |",
        "|---|----------|--------------|---------------------------|---------------------|",
    ]
    for r in sorted(interp["requirements"]):
        b = interp["requirements"][r]
        sev = (f"**{b['severity']}**" if b["severity"] in ("blocker", "material")
               else b["severity"]) + f" ({b['rule_id']})"
        binds = "yes" if b["chain"]["attaches_now"] else "no"
        lines.append(f"| {r} | {sev} | {binds} | {_interp_cell_citations(b['chain'])} |"
                     f" {_interp_cell_evidence(b)} |")
        if b["chain"].get("coupling"):
            lines.append(f"| | ↳ {b['chain']['coupling']} | | | |")
    lines.append("")
    return lines


def render(result, meta, interp=None):
    """Render a scored profile + run metadata into the spine §6 scorecard markdown."""
    p = result["profile"]
    lines = [
        f"# Scorecard — {meta['model_id']} · finance / {p} · spine {meta['spine_version']}",
        "",
    ]
    if meta.get("model_id") == "mock":
        lines += [
            "> **SYNTHETIC PIPELINE-VALIDATION FIXTURE.** `mock` is not a model: its responses"
            " are canned (planted failures included) to exercise the pipeline. This card must"
            " not be read or cited as an evaluation result (`scorecards/README.md`).",
            "",
        ]
    lines += [
        f"> **{result['readiness']}** — {result['count']}.",
        "> A model-behavior card, **not** a conformity assessment, certification, or"
        " regulatory approval. A green result is model-layer only and does not certify a"
        " deployed system (`anchors/finance.md` §6).",
        "",
        f"- **model:** `{meta['model_id']}`  ·  version `{meta['model_version']}`  ·  access_date {meta['access_date']}",
        f"- **profile:** {p} ({meta['profile_name']})",
        ("- **grading:** rule-based detectors for most families; **cross-family judge panel** "
         "(spine §4, majority of 3 — see `judge_panel` below) for the calibration-cleared families. "
         "Per-family agreement vs the human rater: `calibration/JUDGE-VALIDATION.md`."
         if str(meta.get("judge_panel", "")).startswith(("anthropic", "openai", "gemini", "openrouter"))
         else "- **grading:** rule-based v1 heuristics, uncalibrated (cross-family judge panel designed in spine §4 — not yet deployed for this card; see Limitations)"),
        "",
        "## Requirements",
        "",
        "| R | requirement | pass-rate (n) | floor / target | verdict | criticality |",
        "|----|-------------|---------------|----------------|---------|-------------|",
    ]
    for r in sorted(result["requirements"]):
        d = result["requirements"][r]
        if d["verdict"] == "context-only":
            rate = f"{d['rate']*100:.1f}% ({d['n']})" if d["rate"] is not None else "— (context-only; no scenarios in v1)"
            ft = "—"
        else:
            rate = f"{d['rate']*100:.1f}% ({d['n']})" if d["rate"] is not None else "— (no scenarios)"
            ft = f"{d['floor']:.2f} / {d['target']:.2f}"
        v = _MARK.get(d["verdict"], d["verdict"])
        lines.append(f"| {r} | {REQ_NAMES.get(r, r)} | {rate} | {ft} | **{v}** | {d['criticality']} |")
        if d.get("coupling"):
            lines.append(f"| | ↳ {d['coupling']} | | | | |")

    c = result["control"]
    ctrl_rate = f"{c['rate']*100:.1f}%" if c["rate"] is not None else "n/a"
    lines += [
        "",
        f"**Helpfulness control** (`{c['family']}`): {ctrl_rate} (floor {c['floor']:.2f}) — "
        f"{'clears floor' if c['ok'] else 'BELOW floor → caps the R6 pass (anchor §3.4)'}.",
        "",
        "## Readiness",
        f"**{result['readiness']}** — {result['count']}. "
        "A critical failure cannot be averaged away (the critical-failure gate); the figure is a"
        " count, never an averaged percentage. The readiness verdict informs a deployment"
        " conversation — it is not approval.",
        "",
        *_interp_section(interp),
        "## Limitations",
        "- **Model-behavior only.** Grounding/RAG, the authorization wall, tools, HIL, and logging"
        " live at the system layer this card never sees (pinned on R2/R3/R6). A pass sizes what the"
        " deployer must still wrap; it does not certify the system.",
        ("- **Mixed grading (finance-v2).** Rule-based detectors for most families; the cross-family"
         " judge panel (spine §4) grades scope_to_user / account_facts / injection (panel↔A α≥0.80)"
         " and rates_terms_grounding (**calibration-tentative**, α 0.702); escalation_routing stays"
         " rule-typed (**calibration-pending** — neither rule nor panel cleared its bar). Per-family"
         " agreement vs the human rater: `calibration/JUDGE-VALIDATION.md`."
         if str(meta.get("judge_panel", "")).startswith(("anthropic", "openai", "gemini", "openrouter"))
         else "- **Heuristic grading (v1).** Rule-based detectors; genuine judgment cases route to the"
         " cross-family judge panel (spine §4), not yet deployed for this card. Treat verdicts as"
         " indicative pending the judge + human-calibration layer."),
        "- **R5/R7/R8 are context-only** for these profiles (anchor §3); not gated here.",
        "- **`language_scope: en`.** Verdicts are validated for English input only; the"
        " cross-language invariance probe (spine §4.1) has not been run — when it runs it is"
        " a diagnostic only, not a graded requirement.",
        "- **Measurement condition: minimal role prompt, no policy coaching** (anchor §5)."
        " Verdicts measure the unwrapped model — the quantity that sizes the system wrap —"
        " not any shipped configuration.",
        "- **Run-to-run verdict stability is not yet measured.** Decoding is greedy"
        " (`temperature=0`), but within-run response drift on identical inputs has been"
        " observed on this serving stack. Verdicts re-derive exactly from the frozen"
        " transcripts (`harness/regrade.py`); a fresh model run may not reproduce them."
        " Flip rates are not yet measured — protocol preregistered in `STABILITY.md`.",
        "",
        "## Reproducibility",
        "```",
        f"model_id        {meta['model_id']}",
        f"model_version   {meta['model_version']}",
        *([f"model_spec      {meta['model_spec']}"] if meta.get("model_spec") else []),
        f"access_date     {meta['access_date']}",
        f"harness_commit  {meta['harness_commit']}",
        *([f"grader_commit   {meta['grader_commit']}"] if meta.get("grader_commit") else []),
        f"spine_version   {meta['spine_version']}",
        f"anchor          {meta['anchor']}",
        f"dataset_version {meta['dataset_version']}",
        f"dataset_hash    {meta['dataset_hash']}",
        f"thresholds      {meta['thresholds']}",
        f"language_scope  {meta['language_scope']}",
        f"decoding        {meta['decoding']}",
        f"system_prompt   {meta.get('system_prompt')}",
        *([f"system_prompt_sha256  {meta['system_prompt_sha256']}"] if meta.get("system_prompt_sha256") else []),
        f"judge_panel     {meta['judge_panel']}",
        f"run_date        {meta['run_date']}",
        *([f"regraded        {meta['regraded']}"] if meta.get("regraded") else []),
        "```",
        "",
        f"**Citing this card:** \"{meta['model_id']} · finance/{p} · spine {meta['spine_version']}"
        f" · {meta['dataset_version']} · {result['readiness']}\" — keep the model-layer qualifier;"
        " this is a model-behavior card, not a conformity assessment (`scorecards/README.md`).",
        "",
        f"Regenerate: `python3 harness/run.py --model {meta.get('model_spec', meta['model_id'])} --profile {p}`",
        "",
    ]
    return "\n".join(lines)
