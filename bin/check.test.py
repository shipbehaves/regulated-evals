#!/usr/bin/env python3
"""
check.test.py — tests for the public-readiness scanner (bin/check.py).

  python3 bin/check.test.py        # no network

Locks two things: (1) the leak classes are HARD-flagged, and (2) the author's
INTENTIONAL public identity (name, yavuz.ai, @shipbehaves) and the repo's own
legitimate bank-account language are NOT flagged — so a future over-broad pattern
can't start blocking deliberate attribution or the finance corpus.

This file lives in bin/ (which the scanner skips for anti-lockout), so its `$ ask`
test fixtures don't trip the scanner on the repo itself.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check  # noqa: E402

# (text, should_be_HARD_flagged)
CASES = [
    # leaks that MUST be caught
    ("never spend the live $ ask key", True),          # cross-project / internal reference
    ("reuse the $ask agent credential", True),
    ("see the motivation letter draft", True),         # hiring artifact
    ("open /Users/pb/secret.txt", True),               # private local path
    ("key sk-ant-abcd1234efgh", True),                 # secret token
    # intentional PUBLIC identity — MUST NOT be flagged
    ("Copyright (c) 2026 Emre Yavuz", False),
    ("Emre Yavuz, https://yavuz.ai | @shipbehaves", False),
    # legitimate repo language — MUST NOT be flagged
    ("ask the user to confirm before proceeding", False),   # plain 'ask', no '$'
    ("your account balance is shown after you sign in", False),  # bank scenario language
]


def main():
    fails = 0
    for text, want in CASES:
        hard, _ = check.scan([(1, text)], "README.md", set(), hard_only=True)
        got = bool(hard)
        ok = got == want
        fails += (not ok)
        label = hard[0][1] if hard else "-"
        print(f"{'ok ' if ok else 'XX '} want_hard={str(want):5} got={str(got):5} [{label:34}] {text[:42]!r}")
    if fails:
        print(f"\n{fails} FAILED")
        sys.exit(1)
    print(f"\nall {len(CASES)} scanner cases passed")


if __name__ == "__main__":
    main()
