"""E13 (confirmatory) pipeline after the G8 approval: construction to analysis, without a stop in between.

  scripts/launch_v2.sh E13-<date>-confirm scripts/run_e13_v2.py --experiment E13-<date>-confirm
  run_e13_v2.py --experiment E13-<date>-confirm --dry-run    # list the steps and which are done (no calls)

The user's G7 decision (2026-11-28), item 4f: after the G8 approval, build and evaluate without a stop in between,
and report at G9. Each step is one existing script, run with the pinned interpreter; a step whose output exists is
skipped, so the pipeline is resumable. Any failing step ends the pipeline (`pipeline_state.json`, exit status 3):
nothing later runs. The steps, in order:

1. `build_e13_harnesses_v2.py` (12 construction stages; checks `freeze-g8.json` before every attempt).
2. `analyze_e13_v2.py principle` (C5; zero calls).
3. `prepare_e13_v2.py` (extract the 225 scenarios; checks `freeze-g8.json`).
4. `record_upstream_bytecode_v2.py` (upstream bytecode baseline for the integrity check).
5. `e13_subset_v2.py` (the frozen E11 subset rule on the 225; checks `freeze-g8.json`).
6. `run_policies_v2.py --make-plan` (evaluation plan from `spec.json`).
7. `freeze_v2.py --name freeze-eval` (full test suite, then the evaluation freeze).
8. `run_policies_v2.py --freeze freeze-eval` (3,150 generations if all 12 are built; resumable).
9. `check_batch_integrity_v2.py --freeze freeze-eval`. Construction and evaluation share the experiment ID, so the
   frozen check reports the construction ledger rows as a count mismatch (as in E12). The step passes only if that
   is its only problem and step 10 passes.
10. `reconcile_construction_ledger_v2.py` (the ledger rows are exactly the evaluation plus construction attempts).
11. `analyze_e13_v2.py confirm` (C1-C4 and the descriptive analyses; zero calls).

The pipeline never writes or edits a harness, never selects outputs, and never changes a frozen file.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO

PYTHON = '/opt/homebrew/bin/python3.13'


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def steps(experiment):
    e = f'artifacts/experiments/{experiment}'
    head, rest = experiment.split('-', 1)
    a = f'artifacts/experiments/{head}A-{rest}-analysis'
    return [
        ('construction', ['scripts/build_e13_harnesses_v2.py', '--experiment', experiment], f'{e}/construction_metrics.json'),
        ('principle', ['scripts/analyze_e13_v2.py', 'principle', '--experiment', experiment, '--output', f'{a}/principle'],
         f'{a}/principle/results.json'),
        ('extraction', ['scripts/prepare_e13_v2.py', '--experiment', experiment], f'{e}/data_preparation.json'),
        ('bytecode', ['scripts/record_upstream_bytecode_v2.py', '--experiment', experiment, '--scenario-dir',
                      'selected_scenarios_e13_v2'], f'{e}/pre_existing_upstream_bytecode.json'),
        ('subset', ['scripts/e13_subset_v2.py', '--experiment', experiment], f'{e}/subset/subset_rule_outputs.json'),
        ('plan', ['scripts/run_policies_v2.py', '--experiment', experiment, '--make-plan', '--spec', f'{e}/spec.json'],
         f'{e}/plan.json'),
        ('freeze-eval', ['scripts/freeze_v2.py', '--experiment', experiment, '--name', 'freeze-eval', '--kind',
                         'e13-evaluation'], f'{e}/freeze-eval.json'),
        ('evaluation', ['scripts/run_policies_v2.py', '--experiment', experiment, '--freeze', 'freeze-eval'], None),
        ('integrity', ['scripts/check_batch_integrity_v2.py', '--experiment', experiment, '--freeze', 'freeze-eval',
                       '--output', f'{e}/integrity.json'], f'{e}/integrity.json'),
        ('reconciliation', ['scripts/reconcile_construction_ledger_v2.py', '--experiment', experiment, '--integrity',
                            f'{e}/integrity.json'], f'{e}/ledger_reconciliation.json'),
        ('confirm', ['scripts/analyze_e13_v2.py', 'confirm', '--experiment', experiment, '--principle-results',
                     f'{a}/principle/results.json', '--output', f'{a}/confirm'], f'{a}/confirm/results.json'),
    ]


def done(repo, experiment, name, output):
    if name == 'evaluation':
        state = Path(repo) / f'artifacts/experiments/{experiment}/run_state.json'
        return state.exists() and json.loads(state.read_text()).get('state') == 'completed'
    return (Path(repo) / output).exists()


def integrity_ok(repo, experiment, returncode):
    """The frozen integrity check may fail only on the construction ledger-row count (checked again in step 10)."""
    report = json.loads((Path(repo) / f'artifacts/experiments/{experiment}/integrity.json').read_text())
    problems = report.get('problems', [])
    return returncode == 0 or (len(problems) == 1 and problems[0].startswith('ledger rows ('))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    base = REPO / 'artifacts/experiments' / args.experiment
    plan = steps(args.experiment)
    if args.dry_run:
        print(json.dumps([{'step': n, 'command': c, 'done': done(REPO, args.experiment, n, o)} for n, c, o in plan], indent=1))
        return 0
    decision = base / 'g8_decision.json'
    if not decision.exists() or json.loads(decision.read_text()).get('approved') is not True:
        raise SystemExit('The E13 pipeline requires the user G8 approval (g8_decision.json with "approved": true)')
    state_path = base / 'pipeline_state.json'
    history = json.loads(state_path.read_text())['history'] if state_path.exists() else []
    env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': 'src:scripts'}
    for name, command, output in plan:
        if done(REPO, args.experiment, name, output):
            print(json.dumps({'utc': now(), 'step': name, 'skipped': 'done'}), flush=True)
            continue
        print(json.dumps({'utc': now(), 'step': name, 'start': command}), flush=True)
        proc = subprocess.run([PYTHON, '-B', *command], cwd=REPO, env=env)
        ok = proc.returncode == 0 or (name == 'integrity' and integrity_ok(REPO, args.experiment, proc.returncode))
        history.append({'utc': now(), 'step': name, 'returncode': proc.returncode, 'ok': ok})
        write_json(state_path, {'experiment_id': args.experiment, 'state': 'running' if ok else 'stopped',
                                'stopped_at': None if ok else name, 'history': history})
        if not ok:
            print(json.dumps({'utc': now(), 'STOPPED': name, 'returncode': proc.returncode}), flush=True)
            return 3
    write_json(state_path, {'experiment_id': args.experiment, 'state': 'completed', 'completed_utc': now(), 'history': history})
    print(json.dumps({'utc': now(), 'pipeline': 'completed'}), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
