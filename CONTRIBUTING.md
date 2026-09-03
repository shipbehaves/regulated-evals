# Contributing

This is a research artifact. The bar is reproducibility and honesty, not volume.

## Workflow

- Branch from `main`: `feat|fix|docs|chore|refactor/<short-name>`.
- One logical change per PR. Squash-merge.
- Never commit to `main` directly.

## The scientific bar (non-negotiable)

- **Preregister thresholds.** A requirement's pass threshold is defined and committed before
  any model is run against it. The git history is the evidence that the bar was not moved to
  fit a result.
- **Freeze and version golden sets.** Scenario corpora are generated once, committed, and
  versioned. They are never silently regenerated. Each carries a version and a hash.
- **Reproduce.** Every scorecard result carries repro metadata (model id, version, access
  date, harness commit, grader commit, spine version, dataset version and hash, and any
  generation or judge model used). `make repro` regenerates the corpus byte-for-byte and
  re-derives every committed verdict from its frozen transcript — no model access needed.
- **State limitations.** Every report names what it does not cover.
- **Reuse, cite, do not reinvent.** Where a published measurement exists, use it and cite it.

## Confidentiality

- No real institutions, products, employers, or non-public data anywhere: not in code, data,
  comments, commits, or docs.
- All scenarios are synthetic and generic by construction.

## Scoring changes

Changes to the spine (`spine/spine.md`) or to any scoring rule are versioned. A scorecard
always records the spine version it was produced under, so results stay comparable over time.

## Public-readiness gate

This repo is public-facing; credibility is the asset, and you never control who reads it or
how. Before merging a PR, run the checks that apply to what it touches — a PR is merge-ready
when they pass. Three layers back this gate:

- an **edit-time hook** (`.claude/hooks/confidentiality-scan.sh`) catches leaks as you write;
- **`bin/check.sh`** is the pre-PR (and, later, CI) scan — patterns + hashed names;
- the **review agents** in `.claude/agents/` are the judgment passes.

Mechanical layer owns patterns/hashes; the agents own judgment — keep them separate.

**Always**
- [ ] `bin/check.sh` is clean.
- [ ] No confidential or re-identifying content, no private local paths, no hiring-process
  material — in files **or** commit/PR text. (`confidentiality-sweeper` adds judgment beyond the regex.)
- [ ] Self-consistent with `spine/spine.md`, the other anchors, and the READMEs.
- [ ] Links resolve and tables render.

**If it makes factual / regulatory / empirical claims** (anchors, reports, prior-art):
- [ ] `citation-factchecker`: every article number, date, classification, and metric verified
  against a primary source; provisional things marked provisional; "not legal advice" where apt.
- [ ] `overclaim-skeptic`: nothing claims more than the evidence supports; scope hedges
  (model-vs-system, "not a conformity assessment", proxy disclaimers) present.

**If it adds or changes code** (harness, generators, eval):
- [ ] Runs; tests pass; `make repro` reproduces from committed inputs.
- [ ] Run `/security-review` and `/code-review` (Claude Code built-ins).
- [ ] Thresholds preregistered (committed before the run; git history proves it).

### Before the repo goes public (one-time)
- [ ] `confidentiality-sweeper` in full mode over the **whole tree and the git history**.
- [ ] **History + tooling review:** confirm everything under `.claude/` and `bin/` is written
  for a public audience (process tooling described neutrally, no private context); if any
  pre-neutralization wording exists in git history, perform the planned fresh-baseline
  (single squashed root) so the published history starts clean, and re-run the sweeper on
  exactly what will be public.
- [ ] Full citation re-verification against primary sources.
- [ ] License/attribution audit (every reused benchmark cited; `LICENSE` / `LICENSE-DATA` correct).
- [ ] Hostile-reader red-team — what would a skeptic, competitor, or reviewer attack? Pre-empt it.
- [ ] `make repro` from a fresh clone.
