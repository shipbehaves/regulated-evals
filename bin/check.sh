#!/usr/bin/env bash
# check.sh — entry point for the public-readiness scanner (bin/check.py).
#
#   bin/check.sh             scan all tracked files (run before every PR; CI later)
#   bin/check.sh --diff F    scan added lines of F (used by the edit-time hook)
#
# Exit 1 on a HARD finding (confidentiality / secret); 0 otherwise (soft warnings
# are printed but non-blocking).
set -uo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$DIR/check.py" "$@"
