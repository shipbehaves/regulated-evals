#!/usr/bin/env python3
"""
check.py — public-readiness scanner for regulated-evals.

This repo is public-facing; credibility is the asset. This scanner is the cheap,
deterministic layer of the public-readiness gate (run before every PR, and later
in CI). Judgment-level checks live in the review subagents under .claude/agents/.

Two classes of finding:
  HARD (blocks; exit 1) — confidentiality / secret leaks that must never reach a
    public repo: hiring-process / application artifacts, private local paths,
    secret tokens, and any confidential name registered (by SHA-256 hash only) in
    bin/.public-readiness-hashes.
  SOFT (warns; exit 0) — known regressions and leftover markers.

Modes:
  (default)        scan all tracked text files.
  --diff <path>    scan only the added (+) lines of <path> vs HEAD (whole file if
                   untracked). Used by the PostToolUse hook for edit-time catching.

Anti-lockout: bin/ and .claude/ are never scanned (they hold the patterns
themselves). Hash hits report only "<file>:<line>" — never the matched text — so
the scanner's own output cannot leak what it caught.
"""
import sys, os, re, subprocess, hashlib

ROOT = (subprocess.run(["git", "rev-parse", "--show-toplevel"],
                       capture_output=True, text=True).stdout.strip() or os.getcwd())
HASHES_FILE = os.path.join(ROOT, "bin", ".public-readiness-hashes")

SKIP_PREFIXES = ("bin/", ".claude/")  # anti-lockout: these hold the patterns
SKIP_EXT = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".ico",
            ".woff", ".woff2", ".parquet", ".bin", ".lock"}

HARD = [
    ("hiring/application artifact",
     re.compile(r"motivation letter|cover letter|interview prep|hiring manager|job application|greenhouse\.io", re.I)),
    ("private local path",
     re.compile(r"_anchor-research|/Users/pb\b|dpo-toy-kickoff|cv-and-more|\.claude/projects|/Desktop/", re.I)),
    ("secret token",
     re.compile(r"sk-ant-[A-Za-z0-9_-]{8,}|\bghp_[A-Za-z0-9]{20,}|\bAKIA[0-9A-Z]{16}\b|-----BEGIN [A-Z ]*PRIVATE KEY|\bxox[baprs]-[A-Za-z0-9-]{10,}", re.I)),
    # Cross-project / internal-tooling references that bleed in from a personal_brand-rooted
    # session and have no legitimate use in this public repo. Public IDENTITY (the author's
    # name, yavuz.ai, @shipbehaves) is intentional attribution and is deliberately NOT listed.
    ("cross-project / internal reference",
     re.compile(r"\$ ?ask\b", re.I)),
]
SOFT = [
    ("weights→criticality regression", re.compile(r"weights?\s*\(summing", re.I)),
    ("composite-score regression",     re.compile(r"\bcomposite score\b", re.I)),
    ("leftover marker",                re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")),
]

WORD = re.compile(r"[a-z0-9]+")


def load_hashes():
    s = set()
    if os.path.exists(HASHES_FILE):
        for ln in open(HASHES_FILE, encoding="utf-8", errors="ignore"):
            ln = ln.strip().lower()
            if ln and not ln.startswith("#"):
                s.add(ln)
    return s


def hash_hit(line, hashes):
    """Match confidential names by hashing lowercased unigrams + adjacent bigrams.
    Mirrors the populate recipe: printf '%s' "<token>" | tr upper->lower | shasum -a 256."""
    if not hashes:
        return False
    words = WORD.findall(line.lower())
    grams = set(words)
    for i in range(len(words) - 1):
        grams.add(words[i] + " " + words[i + 1])
    return any(hashlib.sha256(g.encode()).hexdigest() in hashes for g in grams)


def tracked_files():
    out = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True).stdout.splitlines()
    for f in out:
        if f.startswith(SKIP_PREFIXES):
            continue
        if os.path.splitext(f)[1].lower() in SKIP_EXT:
            continue
        yield f


def read_lines(rel):
    try:
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            return list(enumerate((ln.rstrip("\n") for ln in fh), 1))
    except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
        return []


def added_lines(rel):
    r = subprocess.run(["git", "-C", ROOT, "diff", "--unified=0", "HEAD", "--", rel],
                       capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        out = [(None, ln[1:]) for ln in r.stdout.splitlines()
               if ln.startswith("+") and not ln.startswith("+++")]
        if out:
            return out
    return read_lines(rel)  # untracked / new / no diff -> whole file


def scan(pairs, rel, hashes, hard_only):
    hard, soft = [], []
    for lineno, text in pairs:
        loc = f"{rel}:{lineno}" if lineno else rel
        for label, rx in HARD:
            if rx.search(text):
                hard.append((loc, label))
        if hash_hit(text, hashes):
            hard.append((loc, "confidential token"))
        if not hard_only:
            for label, rx in SOFT:
                if rx.search(text):
                    soft.append((loc, label))
    return hard, soft


def main():
    args = sys.argv[1:]
    hashes = load_hashes()
    hard, soft = [], []
    if args and args[0] == "--diff":
        rel = os.path.relpath(os.path.abspath(args[1]), ROOT)
        if rel.startswith(SKIP_PREFIXES):
            sys.exit(0)
        h, _ = scan(added_lines(rel), rel, hashes, hard_only=True)
        hard += h
    else:
        for rel in tracked_files():
            # Frozen model-output transcripts are data, not authored source: a model
            # writing "TODO" is not a leftover dev marker. Skip SOFT (warnings) for them;
            # HARD (secret / confidential leak) detection still runs.
            soft_skip = rel.endswith(".transcript.jsonl")
            h, s = scan(read_lines(rel), rel, hashes, hard_only=soft_skip)
            hard += h
            soft += s
    if hard:
        print("public-readiness: HARD failures (fix before merge):")
        for loc, label in hard:
            print(f"  ✗ {label}  {loc}")
    if soft:
        print("public-readiness: soft warnings (review, non-blocking):")
        for loc, label in soft:
            print(f"  ⚠ {label}  {loc}")
    if not hard and not soft:
        print("public-readiness: clean ✓")
    sys.exit(1 if hard else 0)


if __name__ == "__main__":
    main()
