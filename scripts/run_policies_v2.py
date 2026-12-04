"""Protocol v2 serial policy-generation batch: preregistered order, resumable, stop rules.

  run_policies_v2.py --experiment ID --make-plan --spec spec.json   # write plan.json (no calls; never overwrites)
  run_policies_v2.py --experiment ID [--max-new-attempts N] [--freeze NAME]   # execute (requires <NAME>.json)

Launch long batches detached (scripts/launch_v2.sh) and monitor with scripts/status.py.
A spec may name its own data manifest (`data_manifest`) and extra public-input files
(`public_inputs`); the plan records their hashes and the run refuses if they changed.
`--freeze NAME` (default `freeze`) is checked before the batch and before every entry.
Model input comes from `harness_v21.generation_input_v21`, identical to v1 except for the null harness.
E14R amendment: a 429 rate limit gets fresh same-input attempts after the runtime's waits
(`CodexBackendV2.run_with_rate_limit_retry`); each wait is logged to `rate_limit_waits.jsonl`.
Stops and records why on: authentication failure, usage/quota limit, any tool event, an
infrastructure failure that survives its single retry, an incomplete earlier attempt, a
verifier exception, unresolved evaluations above 2% of the plan, the attempt cap, or a
freeze-check failure.
"""
import argparse
import datetime
import json
import os
from pathlib import Path
import sys

from harness_lab.backend import digest, write_json
from harness_lab.backend_v2 import STOP_STATUSES, BudgetExhausted, CodexBackendV2, IncompleteAttempt
from harness_lab.construction_v2 import harness_path
from harness_lab.env_v2 import DATA_MANIFEST, LEDGER, REPO, RUNTIME, VERIFIER, require_v2_environment
from harness_lab.harness_v21 import generation_input_v21
from harness_lab.protocol import POLICY_SCHEMA, check_freeze, parse_json
from harness_lab.runner_v2 import build_plan, entry_paths, freeze_file, parse_policy, stop_for_unresolved
from harness_lab.verifier_v2 import VerifierV2

SPLIT_FILES = {'design20': 'data/design20.jsonl', 'validation20': 'data/validation20.jsonl',
               'validation80': 'data/validation80.jsonl', 'validation100': 'data/validation100.jsonl'}


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def load_json(repo, rel):
    return json.loads((Path(repo) / rel).read_text())


def data_sources(spec):
    """(manifest path, public-input files) for a spec; defaults reproduce E8/E9V exactly."""
    return spec.get('data_manifest', DATA_MANIFEST), list(SPLIT_FILES.values()) + list(spec.get('public_inputs', []))


def load_scenarios(repo, files=tuple(SPLIT_FILES.values())):
    scenarios = {}
    for rel in files:
        if not (Path(repo) / rel).exists():
            continue
        for text in (Path(repo) / rel).read_text().splitlines():
            row = json.loads(text)
            if scenarios.setdefault(row['id'], row) != row:
                raise ValueError('Conflicting public input for ' + row['id'])
    return scenarios


def make_plan(experiment, spec_path, repo=REPO):
    repo = Path(repo)
    base = repo / 'artifacts/experiments' / experiment
    if (base / 'plan.json').exists():
        raise SystemExit('plan.json exists; never overwrite')
    spec = json.loads(Path(spec_path).read_text())
    if spec['experiment_id'] != experiment:
        raise SystemExit('Spec experiment ID mismatch')
    manifest_rel, public_files = data_sources(spec)
    manifest = load_json(repo, manifest_rel)
    split_ids = {name: manifest['splits'][name] for name in manifest['splits']}
    plan = build_plan(experiment, spec['unit_sets'], split_ids, spec['order_seed'])
    if 'data_manifest' in spec or 'public_inputs' in spec:
        plan['data_files'] = {rel: digest((repo / rel).read_bytes()) for rel in [manifest_rel, *spec.get('public_inputs', [])]}
    harnesses = sorted({e['harness'] for e in plan['entries']})
    plan['harness_files'] = {h: {'path': harness_path(h).as_posix(), 'sha256': digest((repo / harness_path(h)).read_bytes())}
                             for h in harnesses}
    plan['public_instructions_sha256'] = digest((repo / 'configs/public_instructions.txt').read_bytes())
    plan['spec'] = spec
    base.mkdir(parents=True, exist_ok=True)
    write_json(base / 'plan.json', plan)
    print(json.dumps({'plan': str(base / 'plan.json'), 'planned_generations': plan['planned_generations'],
                      'plan_sha256': plan['plan_sha256']}))


def run(experiment, max_new_attempts, repo=REPO, freeze_name='freeze'):
    repo = Path(repo)
    base = repo / 'artifacts/experiments' / experiment
    freeze = freeze_file(base, freeze_name)
    frozen = check_freeze(freeze)
    plan = json.loads((base / 'plan.json').read_text())
    runtime = load_json(repo, RUNTIME)
    backend = CodexBackendV2(runtime, repo / LEDGER)
    manifest_rel, public_files = data_sources(plan.get('spec', {}))
    for rel, sha in plan.get('data_files', {}).items():
        assert digest((repo / rel).read_bytes()) == sha, 'data file changed after planning: ' + rel
    verifier = VerifierV2(load_json(repo, VERIFIER), load_json(repo, manifest_rel), runtime['raw_root'])
    scenarios = load_scenarios(repo, public_files)
    public = (repo / 'configs/public_instructions.txt').read_text()
    assert digest(public.encode()) == plan['public_instructions_sha256']
    harnesses = {}
    for h, info in plan['harness_files'].items():
        data = (repo / info['path']).read_bytes()
        assert digest(data) == info['sha256'], 'harness changed after planning: ' + h
        harnesses[h] = json.loads(data)
    ledger_start = backend.attempts_used()
    state = {'experiment_id': experiment, 'pid': os.getpid(), 'started_utc': now(), 'state': 'running',
             'planned_generations': plan['planned_generations'], 'max_new_attempts': max_new_attempts,
             'ledger_at_start': ledger_start, 'verifier_version': verifier.version,
             'freeze': freeze.name, 'freeze_sha256': frozen['freeze_sha256']}
    write_json(base / 'run_state.json', state)
    records, unresolved = [], 0

    def log_wait(k, wait, previous):
        row = {'utc': now(), 'task_id': previous['task_id'], 'after_attempt': previous['attempt_id'], 'retry': k,
               'wait_seconds': wait}
        with (base / 'rate_limit_waits.jsonl').open('a') as stream:
            stream.write(json.dumps(row) + '\n')
        print(json.dumps({'RATE_LIMIT_WAIT': row}), flush=True)

    def stop(kind, detail, code):
        state.update(state='stopped', stopped_utc=now(), reason=kind, detail=detail,
                     new_attempts=backend.attempts_used() - ledger_start, completed_entries=len(records))
        write_json(base / 'run_state.json', state)
        with (base / 'interruptions.jsonl').open('a') as stream:
            stream.write(json.dumps({'utc': now(), 'reason': kind, 'detail': detail}) + '\n')
        print(json.dumps({'STOPPED': kind, 'detail': detail}), flush=True)
        return code

    for entry in plan['entries']:
        if max_new_attempts is not None and backend.attempts_used() - ledger_start >= max_new_attempts:
            state.update(state='paused', paused_utc=now(), reason='max_new_attempts reached',
                         new_attempts=backend.attempts_used() - ledger_start, completed_entries=len(records))
            write_json(base / 'run_state.json', state)
            print(json.dumps({'PAUSED': state['new_attempts']}), flush=True)
            return 0
        task_dir, score_dir = entry_paths(base, entry)
        try:
            check_freeze(freeze)
            prompt = generation_input_v21(scenarios[entry['scenario_id']], harnesses[entry['harness']], public)
            before = backend.attempts_used()
            result = backend.run_with_rate_limit_retry(experiment, entry['task_id'], entry['generation_run'], 'a1', prompt,
                                                       task_dir, POLICY_SCHEMA, on_wait=log_wait)
        except IncompleteAttempt as exc:
            return stop('INCOMPLETE_ATTEMPT', str(exc), 3)
        except BudgetExhausted as exc:
            return stop('ATTEMPT_CAP', str(exc), 3)
        except RuntimeError as exc:
            return stop('FREEZE_OR_CACHE_FAILURE', str(exc), 3)
        source = 'new' if backend.attempts_used() > before else 'cache'
        if result['status'] in STOP_STATUSES:
            with (base / 'progress.jsonl').open('a') as stream:
                stream.write(json.dumps({'utc': now(), 'index': entry['index'], 'task_id': entry['task_id'],
                                         'generation_status': result['status'], 'score_status': None, 'source': source}) + '\n')
            return stop(result['status'], entry['task_id'], 3)
        policy = parse_policy(result, parse_json)
        try:
            score = verifier.score(entry['scenario_id'], policy, score_dir, experiment, entry['task_id'], result['attempt_id'])
        except Exception as exc:  # any verifier exception ends the batch
            return stop('VERIFIER_EXCEPTION', f"{entry['task_id']}: {type(exc).__name__}: {exc}", 4)
        unresolved += score['status'] == 'EVALUATION_UNRESOLVED'
        records.append({**entry, 'generation_status': result['status'], 'final_attempt_id': result['attempt_id'],
                        'attempts': result['attempts'], 'score_status': score['status']})
        with (base / 'progress.jsonl').open('a') as stream:
            stream.write(json.dumps({'utc': now(), 'index': entry['index'], 'task_id': entry['task_id'],
                                     'generation_status': result['status'], 'score_status': score['status'],
                                     'source': source, 'elapsed_seconds': result['elapsed_seconds'],
                                     'input_tokens': result['input_tokens'], 'output_tokens': result['output_tokens']}) + '\n')
        print(json.dumps({'index': entry['index'], 'task': entry['task_id'], 'status': score['status'], 'source': source}), flush=True)
        if stop_for_unresolved(unresolved, plan['planned_generations']):
            return stop('VERIFIER_UNRESOLVED_ABOVE_2_PERCENT', f'{unresolved} unresolved of {plan["planned_generations"]} planned', 5)
    summary = base / 'summary.json'
    if not summary.exists():
        write_json(summary, {'completed': len(records), 'planned': plan['planned_generations'], 'records': records})
    state.update(state='completed', completed_utc=now(), new_attempts=backend.attempts_used() - ledger_start,
                 completed_entries=len(records))
    write_json(base / 'run_state.json', state)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--make-plan', action='store_true')
    parser.add_argument('--spec')
    parser.add_argument('--max-new-attempts', type=int)
    parser.add_argument('--freeze', default='freeze', help='freeze name in the experiment directory (default: freeze)')
    args = parser.parse_args()
    require_v2_environment()
    if args.make_plan:
        return make_plan(args.experiment, args.spec)
    return run(args.experiment, args.max_new_attempts, freeze_name=args.freeze)


if __name__ == '__main__':
    sys.exit(main())
