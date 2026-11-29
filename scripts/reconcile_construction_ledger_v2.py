"""Reconcile the v2 ledger of an experiment that ran construction and evaluation under one ID (read-only; zero calls).

  reconcile_construction_ledger_v2.py --experiment ID --integrity FILE [--output FILE]

E12 (G6 decision, 2026-11-28) is the first experiment whose construction stages and evaluation batch share one
experiment ID. The frozen batch integrity check (`check_batch_integrity_v2.py`) compares the ledger rows of the
experiment with the evaluation attempts only, so the construction rows appear as a count mismatch. This script does
not change that check or its report. It checks, separately, that:

- the integrity report's only problem is that count mismatch;
- every ledger row of the experiment is either an evaluation attempt (plan entries, `tasks/<task>/result.json` and
  its retry folder) or a construction attempt (`construction_attempts.jsonl`, `tasks/<task>/<attempt>/result.json`),
  never both, with no duplicates and none left over, matched on (task, repeat, attempt, cache key);
- every construction attempt record has the experiment identity, a cache key equal to the digest of its recorded
  `input.json` identity, zero tool events, and raw model files that re-hash to their recorded SHA-256;
- the construction log and the attempt results agree on the status of every attempt.

Writes a JSON report to a new file (default <experiment>/ledger_reconciliation.json); never overwrites.
Exit status 0 only when every check passes.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from check_batch_integrity_v2 import rehash
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import LEDGER, REPO
from harness_lab.raw_store import from_configs
from harness_lab.runner_v2 import entry_paths

KEY = ('task_id', 'repeat_id', 'attempt_id', 'cache_key')


def relative(path):
    path = Path(path).resolve()
    return str(path.relative_to(REPO)) if path.is_relative_to(REPO) else str(path)


def evaluation_attempts(base, plan):
    out = []
    for entry in plan['entries']:
        task_dir, _ = entry_paths(base, entry)
        for folder in [task_dir, Path(str(task_dir) + '-retry-1')]:
            if (folder / 'result.json').exists():
                out.append(json.loads((folder / 'result.json').read_text()))
    return out


def construction_attempts(base, experiment, store):
    """Attempt results named by construction_attempts.jsonl, with per-attempt problems."""
    problems, results = [], []
    rows = [json.loads(x) for x in (base / 'construction_attempts.jsonl').read_text().splitlines()]
    for row in rows:
        for logged in row['attempts']:
            folder = base / 'tasks' / row['task_id'] / logged['attempt_id']
            result = json.loads((folder / 'result.json').read_text())
            identity = json.loads((folder / 'input.json').read_text())
            name = f"{row['task_id']}/{logged['attempt_id']}"
            if (result['experiment_id'], result['task_id'], result['repeat_id']) != (experiment, row['task_id'], row['repeat_id']):
                problems.append(f'{name}: identity mismatch')
            if digest(identity) != result['cache_key']:
                problems.append(f'{name}: cache key differs from the recorded input identity')
            if result.get('tool_events', 0):
                problems.append(f"{name}: {result['tool_events']} tool events")
            if result['status'] != logged['status']:
                problems.append(f'{name}: log status {logged["status"]} differs from result {result["status"]}')
            bad = rehash(store.resolve(result['raw_directory']), result.get('raw_sha256') or {})
            if bad or not result.get('raw_sha256'):
                problems.append(f'{name}: raw model files missing or changed {bad}')
            results.append(result)
    return rows, results, problems


def reconcile(experiment, integrity_path):
    base = REPO / 'artifacts/experiments' / experiment
    store = from_configs(REPO)
    integrity = json.loads(Path(integrity_path).read_text())
    plan = json.loads((base / 'plan.json').read_text())
    evaluation = evaluation_attempts(base, plan)
    logged, construction, problems = construction_attempts(base, experiment, store)
    ledger = [json.loads(x) for x in (REPO / LEDGER).read_text().splitlines()]
    rows = Counter(tuple(r[k] for k in KEY) for r in ledger if r['experiment_id'] == experiment)
    e_keys = Counter(tuple(a[k] for k in KEY) for a in evaluation)
    c_keys = Counter(tuple(a[k] for k in KEY) for a in construction)
    expected_problem = f"ledger rows ({sum(rows.values())}) do not match recorded attempts ({sum(e_keys.values())})"
    if integrity.get('experiment') != experiment:
        problems.append('integrity report is for another experiment')
    if integrity.get('problems') != [expected_problem]:
        problems.append(f"integrity problems are not exactly the construction count mismatch: {integrity.get('problems')}")
    if set(e_keys) & set(c_keys):
        problems.append('an attempt is both an evaluation and a construction attempt')
    if any(n > 1 for n in rows.values()):
        problems.append('duplicate ledger rows')
    if rows != e_keys + c_keys:
        problems.append('ledger rows differ from evaluation plus construction attempts')
    return {
        'check': 'v2 ledger reconciliation of construction and evaluation under one experiment ID (read-only)',
        'experiment': experiment, 'integrity_report': relative(integrity_path),
        'integrity_report_sha256': digest(Path(integrity_path).read_bytes()),
        'integrity_problems': integrity.get('problems'),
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
    output = Path(args.output or REPO / 'artifacts/experiments' / args.experiment / 'ledger_reconciliation.json')
    if output.exists():
        raise SystemExit(f'{output} exists; never overwrite')
    report = reconcile(args.experiment, args.integrity)
    write_json(output, report)
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
