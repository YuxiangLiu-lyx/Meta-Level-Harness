"""Protocol v2 batch integrity check (read-only; zero model calls, zero solver runs).

  check_batch_integrity_v2.py --experiment ID [--output FILE] [--freeze NAME]

For a completed scripts/run_policies_v2.py batch, checks that:

- every planned entry has its attempt chain (a1, plus a1-retry-1 only after a retryable
  infrastructure failure) bound to the entry's identity, ending in COMPLETED;
- every entry has one resolved score bound to the same scenario, task, and final attempt,
  under a single verifier version equal to the current v2 verifier version;
- every raw model file and every raw verifier file re-hashes to its recorded SHA-256;
- verifier raw directories are distinct (one per evaluation);
- the v2 ledger rows for the experiment match the recorded attempts one to one
  (task, repeat, attempt, cache key), with no duplicates;
- there are no tool events and no incomplete attempt directories;
- evaluation materials of every scenario used still match the data manifest named by the
  plan's spec (default data/manifest_v2.json);
- the bytecode files in the raw scenario directories are exactly the 40 listed in M0 plus
  the upstream-archive bytecode recorded before evaluation in any
  `<experiment>/pre_existing_upstream_bytecode.json`, with unchanged hashes for the latter
  (nothing new was written);
- the experiment freeze still checks (`--freeze NAME`, default `freeze`, i.e. `<experiment>/freeze.json`;
  E11 uses `freeze-g4a`), and the runner state names the same freeze when it records one.

Writes a JSON report to a new file (default <experiment>/integrity.json); never overwrites.
Exit status 0 only when every check passes.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from harness_lab.analysis_v2 import RESOLVED
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import DATA_MANIFEST, LEDGER, REPO, VERIFIER, load, require_v2_environment
from harness_lab.protocol import check_freeze
from harness_lab.raw_store import from_configs
from harness_lab.runner_v2 import entry_paths, freeze_file
from harness_lab.verifier_v2 import VerifierV2

TOKENS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')
M0_BYTECODE = 'artifacts/maintenance/M0-20261126-raw-store-migration/pre_existing_bytecode.json'


def rehash(folder, recorded):
    """Names whose bytes are missing or differ from the recorded SHA-256."""
    bad = []
    for name, sha in recorded.items():
        path = Path(folder) / name
        if not path.is_file() or digest(path.read_bytes()) != sha:
            bad.append(name)
    return bad


def check(experiment, freeze_name='freeze'):
    base = REPO / 'artifacts/experiments' / experiment
    plan = json.loads((base / 'plan.json').read_text())
    store = from_configs(REPO)
    verifier = VerifierV2(load(VERIFIER), load(plan.get('spec', {}).get('data_manifest', DATA_MANIFEST)), store.current_root)
    problems = []
    attempts, scores = [], []
    for entry in plan['entries']:
        task_dir, score_dir = entry_paths(base, entry)
        chain = []
        for folder in [task_dir, Path(str(task_dir) + '-retry-1')]:
            if (folder / 'result.json').exists():
                chain.append(json.loads((folder / 'result.json').read_text()))
        if not chain:
            problems.append(f"{entry['task_id']}: no attempt result")
            continue
        expected_ids = ['a1', 'a1-retry-1'][:len(chain)]
        for result, attempt_id in zip(chain, expected_ids):
            identity = (result.get('experiment_id'), result.get('task_id'), result.get('repeat_id'), result.get('attempt_id'))
            if identity != (experiment, entry['task_id'], entry['generation_run'], attempt_id):
                problems.append(f"{entry['task_id']}: attempt identity mismatch {identity}")
            bad = rehash(store.resolve(result['raw_directory']), result.get('raw_sha256') or {})
            if bad or not result.get('raw_sha256'):
                problems.append(f"{entry['task_id']}/{attempt_id}: raw model files missing or changed {bad}")
        if len(chain) == 2 and chain[0]['status'] == 'COMPLETED':
            problems.append(f"{entry['task_id']}: a completed attempt was retried")
        final = chain[-1]
        if final['status'] != 'COMPLETED':
            problems.append(f"{entry['task_id']}: final generation status {final['status']}")
        attempts.extend(chain)
        if not (score_dir / 'score.json').exists():
            problems.append(f"{entry['task_id']}: no score")
            continue
        score = json.loads((score_dir / 'score.json').read_text())
        if (score['experiment_id'], score['task_id'], score['attempt_id'], score['scenario_id']) != \
                (experiment, entry['task_id'], final['attempt_id'], entry['scenario_id']):
            problems.append(f"{entry['task_id']}: score identity mismatch")
        if score['status'] not in RESOLVED:
            problems.append(f"{entry['task_id']}: unresolved score {score['status']}")
        bad = rehash(store.current_root / score['raw_directory_rel'], score.get('raw_sha256') or {})
        if bad or not score.get('raw_sha256'):
            problems.append(f"{entry['task_id']}: raw verifier files missing or changed {bad}")
        scores.append(score)
    incomplete = [p.parent.name for p in (base / 'tasks').rglob('input.json') if not (p.parent / 'result.json').exists()]
    problems += [f'incomplete attempt directory: {name}' for name in incomplete]
    verifier_dirs = [s['raw_directory_rel'] for s in scores]
    if len(set(verifier_dirs)) != len(verifier_dirs):
        problems.append('verifier raw directories are not distinct')
    versions = sorted({s['verifier_version'] for s in scores})
    if versions != [verifier.version]:
        problems.append(f'verifier versions {versions} differ from current {verifier.version}')
    tool_events = sum(a.get('tool_events', 0) for a in attempts)
    if tool_events:
        problems.append(f'{tool_events} tool events')
    ledger = [json.loads(x) for x in (REPO / LEDGER).read_text().splitlines()]
    rows = [r for r in ledger if r['experiment_id'] == experiment]
    keys = Counter((r['task_id'], r['repeat_id'], r['attempt_id'], r['cache_key']) for r in rows)
    recorded = Counter((a['task_id'], a['repeat_id'], a['attempt_id'], a['cache_key']) for a in attempts)
    if keys != recorded:
        problems.append(f'ledger rows ({sum(keys.values())}) do not match recorded attempts ({sum(recorded.values())})')
    if any(n > 1 for n in keys.values()):
        problems.append('duplicate ledger rows')
    scenarios = sorted({e['scenario_id'] for e in plan['entries']})
    materials_changed = [sid for sid in scenarios
                         if rehash(verifier.folder(sid), verifier.records[sid]['files'])]
    problems += [f'evaluation materials changed: {sid}' for sid in materials_changed]
    listed = {f['path'] for f in json.loads((REPO / M0_BYTECODE).read_text())['files']}
    upstream = {}
    for record_path in sorted((REPO / 'artifacts/experiments').glob('*/pre_existing_upstream_bytecode.json')):
        upstream.update({f['path']: f['sha256'] for f in json.loads(record_path.read_text())['files']})
    found = {p.relative_to(store.current_root).as_posix()
             for top in sorted(store.current_root.glob('selected_scenarios*')) for p in top.rglob('*.pyc')}
    expected = listed | set(upstream)
    if found != expected:
        problems.append(f'bytecode in raw scenario directories differs from the recorded baseline: '
                        f'+{len(found - expected)} -{len(expected - found)}')
    changed_upstream = [p for p, h in upstream.items() if p in found and digest((store.current_root / p).read_bytes()) != h]
    problems += [f'upstream bytecode changed: {p}' for p in changed_upstream]
    try:
        frozen = check_freeze(freeze_file(base, freeze_name))
        freeze = {'name': freeze_name, 'valid': True, 'freeze_sha256': frozen['freeze_sha256'], 'files': len(frozen['files'])}
    except RuntimeError as exc:
        freeze = {'valid': False, 'error': str(exc)}
        problems.append('freeze check failed: ' + str(exc))
    state = json.loads((base / 'run_state.json').read_text())
    if state.get('state') != 'completed':
        problems.append(f"runner state {state.get('state')}")
    if 'freeze' in state and state['freeze'] != f'{freeze_name}.json':
        problems.append(f"runner used {state['freeze']}, not {freeze_name}.json")
    status = Counter(a['status'] for a in attempts)
    elapsed = [a['elapsed_seconds'] for a in attempts if a.get('elapsed_seconds') is not None]
    drift = [abs(a['wall_minus_monotonic_seconds']) for a in attempts if a.get('wall_minus_monotonic_seconds') is not None]
    report = {
        'check': 'protocol v2 batch integrity (read-only)', 'experiment': experiment,
        'planned_entries': len(plan['entries']), 'scored_entries': len(scores), 'scenarios': len(scenarios),
        'model_attempts': len(attempts), 'attempt_status': dict(status),
        'infrastructure_retries': sum(a['attempt_id'].endswith('-retry-1') for a in attempts),
        'timeouts': status.get('TIMEOUT', 0), 'tool_events': tool_events,
        'score_status': dict(Counter(s['status'] for s in scores)),
        'unresolved_evaluations': sum(s['status'] not in RESOLVED for s in scores),
        'verifier_version': verifier.version, 'verifier_versions_in_scores': versions,
        'distinct_verifier_directories': len(set(verifier_dirs)),
        'ledger_rows_for_experiment': len(rows), 'ledger_rows_total': len(ledger),
        'materials_changed': materials_changed, 'bytecode_files_found': len(found), 'bytecode_files_listed_in_m0': len(listed),
        'bytecode_files_recorded_from_upstream_archive': len(upstream),
        'incomplete_attempt_directories': incomplete, 'freeze': freeze, 'runner_state': state.get('state'),
        'elapsed_seconds_monotonic': {'total': sum(elapsed), 'max': max(elapsed) if elapsed else None},
        'max_abs_wall_minus_monotonic_seconds': max(drift) if drift else None,
        'process_group_stragglers_killed': sum(bool(a.get('process_group_stragglers_killed')) for a in attempts),
        'tokens': {k: {'known_total': sum(a[k] for a in attempts if a.get(k) is not None),
                       'attempts_missing': sum(a.get(k) is None for a in attempts)} for k in TOKENS},
        'problems': problems, 'passed': not problems,
    }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--output')
    parser.add_argument('--freeze', default='freeze', help='freeze name in the experiment directory (default: freeze)')
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output) if args.output else REPO / 'artifacts/experiments' / args.experiment / 'integrity.json'
    if out.exists():
        parser.error('Output exists; never overwrite')
    report = check(args.experiment, args.freeze)
    write_json(out, report)
    print(json.dumps({k: v for k, v in report.items() if k != 'problems'} | {'problems': report['problems'][:20]}, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
