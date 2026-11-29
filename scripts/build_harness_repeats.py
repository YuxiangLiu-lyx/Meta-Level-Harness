"""Protocol v2: independent construction repeats with the exact E3 procedure.

Each repeat is a fresh session per stage: same common block, same stage instructions,
same design packet bytes, same schemas, no evaluation between stages. Byte equality
with the E3 frozen snapshot is asserted before any call. Repeat identity is part of the
task identity and cache key; existing E3/E3R harnesses are r01 and are never rebuilt.

Construction failure rule (preregistered): a completed output that is invalid JSON,
violates the harness schema, or exceeds the word limit is DESIGN_INVALID, is kept, and
is replaced by one fresh attempt with a new attempt ID (a2); at most one replacement per
stage. Timeouts/transport failures without a final response follow the v1.1 rule (one
same-input retry per attempt). If a stage fails twice, that repeat yields no harness and
its dependent stage is not run; no further substitute is drawn.

Usage:
  build_harness_repeats.py --experiment E7-<date>-construction --plan        # write plan.json (no calls)
  build_harness_repeats.py --experiment E7-<date>-construction --dry-run     # print the plan
  build_harness_repeats.py --experiment E7-<date>-construction               # execute (requires freeze.json)
"""
import argparse
import json
from pathlib import Path
import sys

from harness_lab.backend import digest, write_json
from harness_lab.backend_v2 import STOP_STATUSES, CodexBackendV2
from harness_lab.construction_v2 import PACKET, REPEAT_IDS, STAGES, harness_path, stage_prompt, validate_stage_output, verify_against_e3
from harness_lab.env_v2 import LEDGER, REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import check_freeze

# Preregistered E7 scope: Meta r02-r08, Refine r02-r08, Direct r02-r03 (about 30 calls).
DEFAULT_SCOPE = {'meta': REPEAT_IDS[1:], 'refine': REPEAT_IDS[1:], 'direct': REPEAT_IDS[1:3]}
METHOD_ROTATION = ['meta', 'refine', 'direct']


def plan_tasks(scope):
    """Repeat-major order; method order rotates by repeat to spread time-position effects."""
    plan = []
    repeats = sorted({r for rs in scope.values() for r in rs})
    for k, repeat in enumerate(repeats):
        if repeat == 'r01':
            raise ValueError('r01 already exists (E3/E3R) and is never rebuilt')
        rotation = METHOD_ROTATION[k % 3:] + METHOD_ROTATION[:k % 3]
        for method in rotation:
            if repeat in scope.get(method, []):
                plan.append({'method': method, 'repeat_id': repeat,
                             'stages': [s[0] for s in STAGES[method]], 'harness_id': f'{method}-{repeat}'})
    return plan


class Stop(Exception):
    pass


def run_stage(backend, experiment, base, packet, method, repeat, stage, instruction, schema, previous, log, max_words=None,
              freeze=None):
    """One logical stage (E7 failure rule). `freeze` is the freeze file checked before every attempt; the default,
    `<base>/freeze.json`, is the E7 behaviour. E12 passes its G6 run freeze (G6 decision, 2026-11-28)."""
    task_id = f'{method}-{repeat}-{stage}'
    prompt = stage_prompt(packet, instruction, previous)
    attempts = []
    for attempt_id in ['a1', 'a2']:
        check_freeze(freeze or base / 'freeze.json')
        result = backend.run_with_infra_retry(experiment, task_id, repeat, attempt_id, prompt,
                                              base / 'tasks' / task_id / attempt_id, schema)
        row = {'task_id': task_id, 'method': method, 'repeat_id': repeat, 'stage': stage, 'attempt_id': attempt_id,
               'final_attempt_id': result['attempt_id'], 'generation_status': result['status'],
               'attempts': result['attempts'], 'prompt_sha256': digest(prompt.encode())}
        if result['status'] in STOP_STATUSES:
            row['status'] = 'STOPPED_' + result['status']
            log(row)
            raise Stop(f'{task_id} {attempt_id}: {result["status"]}')
        try:
            parsed, words = validate_stage_output(result['final_response'], schema, max_words)
            row.update(status='VALID', words=words)
            log(row)
            return parsed, attempts + [row]
        except (ValueError, TypeError, KeyError) as exc:
            row.update(status='DESIGN_INVALID', reason=str(exc)[:500])
            log(row)
            attempts.append(row)
    return None, attempts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--plan', action='store_true', help='write plan.json and exit (no model calls)')
    parser.add_argument('--dry-run', action='store_true', help='print planned tasks and exit (no model calls)')
    args = parser.parse_args()
    env = require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    e3 = verify_against_e3(REPO)
    packet = json.loads((REPO / PACKET).read_text())
    plan = plan_tasks(DEFAULT_SCOPE)
    planned_calls = sum(len(p['stages']) for p in plan)
    if args.dry_run:
        print(json.dumps({'experiment': args.experiment, 'planned_logical_stages': planned_calls, 'plan': plan,
                          'e3_byte_equality': e3}, indent=2))
        return 0
    if args.plan:
        if (base / 'plan.json').exists():
            raise SystemExit('plan.json exists; never overwrite')
        base.mkdir(parents=True, exist_ok=True)
        write_json(base / 'plan.json', {'experiment_id': args.experiment, 'scope': DEFAULT_SCOPE, 'tasks': plan,
                                        'planned_logical_stages': planned_calls, 'e3_byte_equality': e3, 'python': env})
        print(json.dumps({'plan': str(base / 'plan.json'), 'planned_logical_stages': planned_calls}))
        return 0

    check_freeze(base / 'freeze.json')
    frozen_plan = json.loads((base / 'plan.json').read_text())
    assert frozen_plan['tasks'] == plan, 'plan.json differs from the preregistered scope'
    runtime = load(RUNTIME)
    backend = CodexBackendV2(runtime, REPO / LEDGER)
    results_path = base / 'construction_attempts.jsonl'

    def log(row):
        with results_path.open('a') as stream:
            stream.write(json.dumps(row, ensure_ascii=True) + '\n')
        print(json.dumps({k: row.get(k) for k in ['task_id', 'attempt_id', 'status']}), flush=True)

    outcomes = []
    try:
        for item in plan:
            previous = {}
            harness = None
            for stage, instruction, schema, previous_stage in STAGES[item['method']]:
                if previous_stage and previous.get(previous_stage) is None:
                    outcomes.append({**item, 'stage': stage, 'status': 'NOT_RUN_PREVIOUS_STAGE_FAILED'})
                    harness = None
                    break
                parsed, attempts = run_stage(backend, args.experiment, base, packet, item['method'], item['repeat_id'],
                                             stage, instruction, schema, previous.get(previous_stage), log)
                previous[stage] = parsed
                outcomes.append({**item, 'stage': stage, 'status': 'VALID' if parsed is not None else 'STAGE_FAILED',
                                 'attempts': len(attempts), 'design_invalid_attempts': sum(a['status'] == 'DESIGN_INVALID' for a in attempts)})
                harness = parsed
            if harness is not None:
                target = REPO / harness_path(item['harness_id'])
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    assert json.loads(target.read_text()) == harness, 'existing harness differs; never overwrite'
                else:
                    write_json(target, harness)
    except Stop as exc:
        write_json(base / 'interruption.json', {'reason': str(exc), 'outcomes': outcomes})
        print('STOPPED: ' + str(exc), flush=True)
        return 3
    rows = [json.loads(x) for x in results_path.read_text().splitlines()]
    stage_rows = [o for o in outcomes if 'attempts' in o]
    # Construction failure is a method-level result (G0): reported per method, never repaired.
    per_method = {}
    for method in sorted({i['method'] for i in plan}):
        items = [i for i in plan if i['method'] == method]
        stages = [o for o in stage_rows if o['method'] == method]
        per_method[method] = {
            'repeats_planned': len(items),
            'repeats_with_harness': sum((REPO / harness_path(i['harness_id'])).exists() for i in items),
            'repeats_without_harness': sum(not (REPO / harness_path(i['harness_id'])).exists() for i in items),
            'stages_attempted': len(stages), 'stages_failed': sum(o['status'] == 'STAGE_FAILED' for o in stages),
            'design_invalid_attempts': sum(r['status'] == 'DESIGN_INVALID' for r in rows if r['method'] == method),
            'replacement_rate': (sum(r['attempt_id'] == 'a2' for r in rows if r['method'] == method) / len(stages)) if stages else None,
            'actual_attempts': sum(len(r['attempts']) for r in rows if r['method'] == method)}
    write_json(base / 'metrics.json', {
        'per_method': per_method,
        'planned_logical_stages': planned_calls, 'stage_outcomes': len(stage_rows),
        'valid_stages': sum(o['status'] == 'VALID' for o in stage_rows),
        'failed_stages': sum(o['status'] == 'STAGE_FAILED' for o in stage_rows),
        'design_invalid_attempts': sum(r['status'] == 'DESIGN_INVALID' for r in rows),
        'replacement_rate': sum(r['attempt_id'] == 'a2' for r in rows) / len(stage_rows) if stage_rows else None,
        'infrastructure_retries': sum(len(r['attempts']) - 1 for r in rows),
        'actual_attempts': sum(len(r['attempts']) for r in rows),
        'harnesses_built': sorted(i['harness_id'] for i in plan if (REPO / harness_path(i['harness_id'])).exists()),
        'outcomes': outcomes})
    print(json.dumps({'done': True, 'valid_stages': sum(o['status'] == 'VALID' for o in stage_rows)}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
