#!/bin/sh
# Launch a protocol v2 script detached with the pinned interpreter and no bytecode writes.
# Usage: scripts/launch_v2.sh <experiment-id> <script.py> [args...]
# Output goes to artifacts/experiments/<experiment-id>/runner-<UTC timestamp>.log (never overwritten).
set -eu
cd "$(dirname "$0")/.."
experiment="$1"; shift
script="$1"; shift
mkdir -p "artifacts/experiments/$experiment"
log="artifacts/experiments/$experiment/runner-$(date -u +%Y%m%dT%H%M%SZ).log"
if [ -e "$log" ]; then echo "log exists: $log" >&2; exit 1; fi
nohup caffeinate -i env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src /opt/homebrew/bin/python3.13 -B "$script" "$@" > "$log" 2>&1 &
echo "pid=$! log=$log"
