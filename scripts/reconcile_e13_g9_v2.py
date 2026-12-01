"""E13 integrity reconciliation under deviation E13-D1 (the user's G9 decision, 2026-11-29); read-only, zero calls.

  reconcile_e13_g9_v2.py --experiment E13-20261128-confirm --integrity FILE [--output FILE]

The frozen batch integrity check (`check_batch_integrity_v2.py`) reported two kinds of problem for E13:

1. the 14 unresolved scores of policy_underwriting-chain2-T3-011, the scenario excluded by deviation E13-D1
   (`g9_deviation.json`, pinned by SHA-256 as in `analyze_e13_g9_v2.py`);
2. the ledger-row count mismatch caused by the 12 construction attempts that share the experiment ID (as in E12).

This script changes neither that check nor its report. It passes only if:

- the integrity report's problems are exactly the unresolved-score lines of the excluded scenario's planned units plus
  that count mismatch, and the report's unresolved count equals the number of those units;
- every score of the excluded scenario is EVALUATION_UNRESOLVED, its only unresolved check is check 0
  (always-denies-liveness), that check's raw verifier record re-hashes to the recorded SHA-256 and shows the Cedar
  CLI rejecting the empty resource type (returncode 1, no timeout), and the plan's check 0 has an empty action and
  resource type, with the plan file hash equal to the data manifest;
- the ledger reconciles exactly as in E12 (`reconcile_construction_ledger_v2`): every ledger row of the experiment is
  an evaluation attempt or a construction attempt, never both, none duplicated or left over; every construction
  attempt has the experiment identity, a cache key equal to the digest of its input identity, zero tool events, and
  raw model files that re-hash.

From the command line, the analysis freeze (`freeze-analysis-g9.json`) must check. Writes a new report (default
<experiment>/ledger_reconciliation-g9.json); never overwrites. Exit status 0 only when every check passes.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from analyze_e13_g9_v2 import DEVIATION_SHA256, EXCLUDED, check_deviation
from reconcile_construction_ledger_v2 import KEY, construction_attempts, evaluation_attempts, relative
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import LEDGER, REPO, RUNTIME, load
from harness_lab.protocol import check_freeze
from harness_lab.raw_store import from_configs
from harness_lab.verifier_v2 import load_plan_no_bytecode

ANALYSIS_FREEZE = 'freeze-analysis-g9.json'
CEDAR_REJECTION = "Invalid --resource-type ''"
DATA_MANIFEST = 'data/manifest_e13_v2.json'


def excluded_units(plan, excluded=EXCLUDED):
    return sorted(e['task_id'] for e in plan['entries'] if e['scenario_id'] in excluded)


def check_excluded(base, plan, raw_root, manifest, excluded=EXCLUDED):
    """Problems with the evidence that the excluded scenario cannot be evaluated by the pinned verifier."""
    problems = []
    records = {r['id']: r for r in manifest['records']}
    for sid in excluded:
        folder = Path(raw_root) / records[sid]['scenario_directory_rel']
        if digest((folder / 'verification_plan.py').read_bytes()) != records[sid]['files']['verification_plan.py']:
            problems.append(f'{sid}: verification plan differs from the data manifest')
        check = load_plan_no_bytecode(folder)[0]
        if (check['type'], check['action'], check['resource_type']) != ('always-denies-liveness', 'Action::""', ''):
            problems.append(f'{sid}: plan check 0 is not the empty always-denies-liveness check')
    for task in excluded_units(plan, excluded):
        score = json.loads((base / 'scores' / task / 'score.json').read_text())
        unresolved = [i for i, c in enumerate(score['checks']) if c['status'] == 'UNRESOLVED']
        if score['status'] != 'EVALUATION_UNRESOLVED' or unresolved != [0] or score['checks'][0]['type'] != 'always-denies-liveness':
            problems.append(f'{task}: unresolved pattern differs from check 0 only')
            continue
        raw = Path(raw_root) / score['raw_directory_rel'] / 'check-00.json'
        record = json.loads(raw.read_text())
        if digest(raw.read_bytes()) != score['raw_sha256'].get('check-00.json'):
            problems.append(f'{task}: raw check-00 record changed')
        if record['returncode'] != 1 or record['timeout'] or CEDAR_REJECTION not in record['stderr']:
            problems.append(f'{task}: raw check-00 record is not the Cedar rejection of the empty resource type')
    return problems


def reconcile(experiment, integrity_path, repo=REPO):
    base = Path(repo) / 'artifacts/experiments' / experiment
    deviation = check_deviation(base)
    store = from_configs(repo)
    raw_root = Path(load(RUNTIME)['raw_root'])
    integrity = json.loads(Path(integrity_path).read_text())
    plan = json.loads((base / 'plan.json').read_text())
    manifest = json.loads((Path(repo) / DATA_MANIFEST).read_text())
    evaluation = evaluation_attempts(base, plan)
    logged, construction, problems = construction_attempts(base, experiment, store)
    ledger = [json.loads(x) for x in (Path(repo) / LEDGER).read_text().splitlines()]
    rows = Counter(tuple(r[k] for k in KEY) for r in ledger if r['experiment_id'] == experiment)
    e_keys = Counter(tuple(a[k] for k in KEY) for a in evaluation)
    c_keys = Counter(tuple(a[k] for k in KEY) for a in construction)
    units = excluded_units(plan)
    allowed = sorted([f'{t}: unresolved score EVALUATION_UNRESOLVED' for t in units] +
                     [f"ledger rows ({sum(rows.values())}) do not match recorded attempts ({sum(e_keys.values())})"])
    if integrity.get('experiment') != experiment:
        problems.append('integrity report is for another experiment')
    if sorted(integrity.get('problems') or []) != allowed:
        problems.append('integrity problems are not exactly the excluded units plus the construction count mismatch: '
                        f"{sorted(set(integrity.get('problems') or []) ^ set(allowed))}")
    if integrity.get('unresolved_evaluations') != len(units):
        problems.append('unresolved evaluations outside the excluded scenario')
    problems += check_excluded(base, plan, raw_root, manifest)
    if set(e_keys) & set(c_keys):
        problems.append('an attempt is both an evaluation and a construction attempt')
    if any(n > 1 for n in rows.values()):
        problems.append('duplicate ledger rows')
    if rows != e_keys + c_keys:
        problems.append('ledger rows differ from evaluation plus construction attempts')
    return {
        'check': 'E13 integrity reconciliation under deviation E13-D1 (read-only)',
        'experiment': experiment, 'deviation_id': deviation['deviation_id'], 'deviation_sha256': DEVIATION_SHA256,
        'integrity_report': relative(integrity_path), 'integrity_report_sha256': digest(Path(integrity_path).read_bytes()),
        'integrity_problems': integrity.get('problems'),
        'excluded_scenarios': list(EXCLUDED), 'excluded_units': len(units),
        'ledger_rows_for_experiment': sum(rows.values()), 'evaluation_attempts': sum(e_keys.values()),
        'construction_logical_stages': len(logged), 'construction_attempts': sum(c_keys.values()),
        'construction_status': dict(Counter(a['status'] for a in construction)),
        'construction_tool_events': sum(a.get('tool_events', 0) for a in construction),
        'unmatched_ledger_rows': sum((rows - (e_keys + c_keys)).values()),
        'attempts_without_ledger_row': sum(((e_keys + c_keys) - rows).values()),
        'passed': not problems, 'problems': problems}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--integrity', required=True)
    parser.add_argument('--output')
    args = parser.parse_args()
    base = REPO / 'artifacts/experiments' / args.experiment
    output = Path(args.output or base / 'ledger_reconciliation-g9.json')
    if output.exists():
        raise SystemExit(f'{output} exists; never overwrite')
    frozen = check_freeze(base / ANALYSIS_FREEZE)
    report = {**reconcile(args.experiment, args.integrity), 'analysis_freeze_sha256': frozen['freeze_sha256']}
    write_json(output, report)
    print(json.dumps({k: v for k, v in report.items() if k != 'integrity_problems'}, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
