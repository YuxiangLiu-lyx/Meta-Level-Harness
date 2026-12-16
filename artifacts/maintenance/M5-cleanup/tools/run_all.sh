#!/bin/bash
# Usage: run_all.sh <output root>. Runs the test suite and every offline analysis entry point into <output root>.
set -u
R="$1"
SP="$(cd "$(dirname "$0")" && pwd)"
cd /Users/liuyuxiang/developer/harness_experiment
mkdir -p "$R"
PY=(env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:scripts /opt/homebrew/bin/python3.13 -B)
run() { local name=$1; shift; echo "== $name $(date -u +%H:%M:%S)"; "${PY[@]}" "$@" > "$R/$name.stdout" 2> "$R/$name.stderr"; echo $? > "$R/$name.exit"; cat "$R/$name.exit"; }
run tests -m unittest discover -s tests -v
run E8A scripts/analyze_v2.py validation --e8 E8-20261126-validation100 --e9 E9-20261126-compression --e9v E9V-20261126-compression-validation100 --output "$R/E8A"
run E8A-variance-intervals scripts/variance_intervals_v2.py --e8 E8-20261126-validation100 --output "$R/E8A-variance-intervals"
run E8A-design-precision scripts/design_precision_v2.py --e8 E8-20261126-validation100 --output "$R/E8A-design-precision"
run E8-S1-drift scripts/drift_check_v2.py --e8 E8-20261126-validation100 --output "$R/E8-S1-drift"
run E8-S2-content scripts/harness_content_v2.py --outcomes E8-20261126-validation100 --output "$R/E8-S2-content"
run E10A scripts/analyze_v2.py test --e10 E10-20261126-test --e9 E9-20261126-compression --output "$R/E10A"
run E10A-tokens-spread scripts/test_supplement_v2.py --e10 E10-20261126-test --e10a E10A-20261127-test-analysis --output "$R/E10A-tokens-spread"
run E10A-content scripts/harness_content_v2.py --outcomes E10-20261126-test --output "$R/E10A-content"
run E10P scripts/posthoc_test_v2.py --e10 E10-20261126-test --e10a E10A-20261127-test-analysis --e8a E8A-20261126-validation-analysis --output "$R/E10P"
run E11A-main scripts/analyze_e11_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output "$R/E11A-main"
run E11A-subset scripts/analyze_e11_subset_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output "$R/E11A-subset"
run E11P scripts/analyze_e11_posthoc_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output "$R/E11P"
run E12-principle-counts "$SP/drivers.py" e12-principle "$R/E12-principle-counts"
run E12A-primary scripts/analyze_e12_v2.py primary --experiment E12-20261128-hnote1 --output "$R/E12A-primary"
run E12A-secondary scripts/analyze_e12_v2.py secondary --experiment E12-20261128-hnote1 --e10 E10-20261126-test --e11 E11-20261127-mechanism --primary-results artifacts/experiments/E12A-20261128-hnote1-analysis/primary/results.json --output "$R/E12A-secondary"
run E13A-principle scripts/analyze_e13_v2.py principle --experiment E13-20261128-confirm --output "$R/E13A-principle"
run E13A-confirm-g9-cli scripts/analyze_e13_g9_v2.py --principle-results artifacts/experiments/E13A-20261128-confirm-analysis/principle/results.json --reconciliation artifacts/experiments/E13-20261128-confirm/ledger_reconciliation-g9.json --output "$R/E13A-confirm-g9-cli"
run E13A-confirm-g9-core "$SP/drivers.py" e13a-confirm-g9 "$R/E13A-confirm-g9-core"
run P1-analyze scripts/review_offline.py analyze artifacts/posthoc/P1-20261111-midreport/review_bundle --output "$R/P1-analyze"
run P1-audit scripts/review_offline.py audit artifacts/posthoc/P1-20261111-midreport/review_bundle --output "$R/P1-audit"
run P1-validate scripts/validate_review_bundle.py artifacts/posthoc/P1-20261111-midreport/review_bundle --output "$R/P1-validate.json"
run P1-audit-evidence scripts/audit_evidence.py
run P2 scripts/posthoc_reviewer_p2_v2.py --output "$R/P2"
run E14RA scripts/analyze_e14_v2.py --experiment E14R-20261203-direct8 --output "$R/E14RA"
run E14RA-draft-vs-revision scripts/posthoc_e14_pairs_v2.py --output "$R/E14RA-draft-vs-revision"
echo "== done $(date -u +%H:%M:%S)"
