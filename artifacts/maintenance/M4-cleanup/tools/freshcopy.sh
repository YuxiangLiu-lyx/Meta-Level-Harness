#!/bin/bash
# Simulate a fresh clone after commit: copy tracked + untracked-not-ignored files only, point raw_root at a
# missing directory (in the copy only), and run the test suite and the README offline commands there.
set -u
D=/tmp/cleanup-freshcopy
rm -rf "$D"; mkdir -p "$D"
cd /Users/liuyuxiang/developer/harness_experiment
git ls-files -co --exclude-standard | while IFS= read -r f; do [ -f "$f" ] && printf "%s\n" "$f"; done | rsync -a --files-from=- ./ "$D/"
cd "$D"
/opt/homebrew/bin/python3.13 - <<'PY'
import json; p='configs/runtime_v2.json'; d=json.load(open(p)); d['raw_root']='/nonexistent/raw_store'; json.dump(d, open(p,'w'), indent=2)
PY
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts
/opt/homebrew/bin/python3.13 -B -m unittest discover -s tests > tests.log 2>&1; echo "tests exit $?"; tail -3 tests.log
grep -E "^(ERROR|FAIL):" tests.log | head -20
/opt/homebrew/bin/python3.13 -B scripts/analyze_v2.py validation --e8 E8-20261126-validation100 --e9 E9-20261126-compression --e9v E9V-20261126-compression-validation100 --output /tmp/cleanup-freshcopy-e8a > e8a.log 2>&1; echo "E8A exit $?"; tail -2 e8a.log
/opt/homebrew/bin/python3.13 -B scripts/review_offline.py analyze artifacts/posthoc/P1-20261111-midreport/review_bundle --output /tmp/cleanup-freshcopy-p1 > p1.log 2>&1; echo "P1 exit $?"; tail -2 p1.log
