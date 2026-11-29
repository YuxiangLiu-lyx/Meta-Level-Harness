"""E12 (H-note1) construction: harnesses d01-d08 from the design packet without note 1 (model calls).

  build_e12_harnesses_v2.py --experiment E12-<date>-hnote1 --plan      # write construction_plan.json (no calls)
  build_e12_harnesses_v2.py --experiment E12-<date>-hnote1 --dry-run   # print the plan (no calls)
  build_e12_harnesses_v2.py --experiment E12-<date>-hnote1 --freeze freeze-g6   # execute (requires that freeze)

The user's G5 decision (2026-11-28), item 4b, amended by the G6 decision (2026-11-28) before any call.

- **Prompt.** Each harness is one fresh, tool-free session with the stage instruction shared by Direct and
  refine-draft (`construction_v2.FIRST_INSTRUCTION`, no previous artifact). The design packet is
  `<experiment>/packet/design_packet_no_note1.json`. The prompt is the E7 refine-draft/direct prompt with the
  note-1 line removed (`<experiment>/zero_call/prompt_identity.json`, checked here before any call). The repeat
  identity (d01-d08) enters only the task identity and cache key, never the prompt.
- **Order.** d01, d02, ..., d08, serially.
- **Failure rule.** The E7 rule, preregistered:
  - a completed output that is invalid JSON, violates the harness schema, or exceeds 500 words is DESIGN_INVALID;
    it is kept and replaced once (attempt a2);
  - a timeout or transport failure without a final response gets one same-input retry (v1.1);
  - a stage that fails twice yields no harness, and no substitute is drawn.
- **Stops.** Any stop status ends construction at once (interruption.json, exit status 3): authentication failure,
  usage or quota limit, a tool event, or an unrecovered infrastructure failure. The freeze is checked before every
  attempt.
- **Freeze.** `--freeze NAME` names the run freeze in the experiment directory (default `freeze`, the G5 run freeze).
  The G6 run is `--freeze freeze-g6`; that freeze is checked before every attempt.
- **After construction.** The script writes `construction_metrics.json` and the evaluation `spec.json`. The units are
  the built harnesses in d order, followed by the same-batch controls of the G6 amendment (`CONTROLS`: Direct
  r01-r03 and Manual, generation run g1), all interleaved by the runner's scenario-major order. The order seed is
  2026112812; option_A with the test manifest and public inputs. `CONTROLS` must equal
  `preregistration_g6_amendment.json`. It refuses to overwrite any output; existing harness files must be identical.
"""
import argparse
import json
from pathlib import Path
import sys

from build_harness_repeats import Stop, run_stage
from harness_lab.backend import digest, write_json
from harness_lab.backend_v2 import CodexBackendV2
from harness_lab.construction_v2 import FIRST_INSTRUCTION, harness_path, stage_prompt
from harness_lab.env_v2 import LEDGER, REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import HARNESS_SCHEMA, check_freeze
from harness_lab.runner_v2 import freeze_file

REPEATS = [f'd{i:02}' for i in range(1, 9)]
METHOD, STAGE = 'e12', 'draft'
EVALUATION = {'order_seed': 2026112812, 'test_option': 'option_A', 'data_manifest': 'data/manifest_test_v2.json',
              'public_inputs': ['data/test_option_A.jsonl']}
CONTROLS = ['direct-r01', 'direct-r02', 'direct-r03', 'manual']  # G6 amendment: same-batch controls (600 generations)


def load_packet(repo, base):
    identity = json.loads((base / 'zero_call/prompt_identity.json').read_text())
    text = (repo / identity['e12_packet']['path']).read_text()
    if digest(text.encode()) != identity['e12_packet']['sha256']:
        raise ValueError('E12 packet differs from the prompt identity record')
    packet = json.loads(text)
    if digest(stage_prompt(packet, FIRST_INSTRUCTION).encode()) != identity['e12_prompt_sha256']:
        raise ValueError('E12 prompt differs from the prompt identity record')
    return packet, identity


def make_plan(experiment, identity):
    return {'experiment_id': experiment, 'method': METHOD, 'stage': STAGE,
            'tasks': [{'harness_id': f'{METHOD}-{d}', 'repeat_id': d, 'task_id': f'{METHOD}-{d}-{STAGE}'} for d in REPEATS],
            'planned_logical_stages': len(REPEATS),
            'stage_instruction_sha256': digest(FIRST_INSTRUCTION.encode()),
            'packet': identity['e12_packet']['path'], 'packet_sha256': identity['e12_packet']['sha256'],
            'prompt_sha256': identity['e12_prompt_sha256'],
            'failure_rule': 'E7: DESIGN_INVALID kept and replaced once (a2); v1.1 single infrastructure retry; no substitute',
            'evaluation': EVALUATION}


def construct(backend, experiment, base, repo, packet, plan, log, freeze=None):
    """Run every planned stage; returns per-repeat outcomes. Raises Stop on a stop status."""
    outcomes = []
    for task in plan['tasks']:
        parsed, attempts = run_stage(backend, experiment, base, packet, METHOD, task['repeat_id'], STAGE, FIRST_INSTRUCTION,
                                     HARNESS_SCHEMA, None, log, freeze=freeze)
        outcomes.append({**task, 'status': 'VALID' if parsed is not None else 'STAGE_FAILED', 'attempts': len(attempts),
                         'design_invalid_attempts': sum(a['status'] == 'DESIGN_INVALID' for a in attempts)})
        if parsed is not None:
            target = repo / harness_path(task['harness_id'])
            if target.exists():
                if json.loads(target.read_text()) != parsed:
                    raise RuntimeError(f'{target} exists and differs; never overwrite')
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                write_json(target, parsed)
    return outcomes


def evaluation_spec(experiment, built, evaluation, controls=()):
    if set(built) & set(controls):
        raise ValueError('A control is also a built harness')
    return {'experiment_id': experiment,
            'status': ('EXPLORATORY (H-note1, post hoc hypothesis); units fixed by the frozen construction rule: every built '
                       'harness, in d order, then the same-batch controls of the G6 amendment'),
            'order_seed': evaluation['order_seed'], 'test_option': evaluation['test_option'],
            'unit_sets': [{'split': evaluation['test_option'],
                           'units': [{'harness': h, 'generation_run': 'g1'} for h in [*built, *controls]]}],
            'same_batch_controls': list(controls),
            'data_manifest': evaluation['data_manifest'], 'public_inputs': evaluation['public_inputs']}


def check_controls(base):
    amendment = json.loads((base / 'preregistration_g6_amendment.json').read_text())
    if amendment['secondary']['same_batch_controls'] != CONTROLS:
        raise SystemExit('CONTROLS differ from preregistration_g6_amendment.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--plan', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--freeze', default='freeze', help='run freeze name in the experiment directory (G6 run: freeze-g6)')
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    packet, identity = load_packet(REPO, base)
    plan = make_plan(args.experiment, identity)
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0
    if args.plan:
        if (base / 'construction_plan.json').exists():
            raise SystemExit('construction_plan.json exists; never overwrite')
        write_json(base / 'construction_plan.json', plan)
        print(json.dumps({'plan': str(base / 'construction_plan.json'), 'planned_logical_stages': plan['planned_logical_stages']}))
        return 0
    freeze = freeze_file(base, args.freeze)
    check_freeze(freeze)
    check_controls(base)
    if json.loads((base / 'construction_plan.json').read_text()) != plan:
        raise SystemExit('construction_plan.json differs from the frozen plan')
    for name in ('construction_metrics.json', 'spec.json', 'interruption.json'):
        if (base / name).exists():
            raise SystemExit(f'{name} exists; never overwrite')
    backend = CodexBackendV2(load(RUNTIME), REPO / LEDGER)
    attempts_path = base / 'construction_attempts.jsonl'

    def log(row):
        with attempts_path.open('a') as stream:
            stream.write(json.dumps(row, ensure_ascii=True) + '\n')
        print(json.dumps({k: row.get(k) for k in ('task_id', 'attempt_id', 'status')}), flush=True)

    try:
        outcomes = construct(backend, args.experiment, base, REPO, packet, plan, log, freeze=freeze)
    except Stop as exc:
        write_json(base / 'interruption.json', {'reason': str(exc)})
        print('STOPPED: ' + str(exc), flush=True)
        return 3
    built = [o['harness_id'] for o in outcomes if o['status'] == 'VALID']
    rows = [json.loads(x) for x in attempts_path.read_text().splitlines()]
    write_json(base / 'construction_metrics.json', {
        'planned': len(plan['tasks']), 'built': built, 'not_built': [o['harness_id'] for o in outcomes if o['status'] != 'VALID'],
        'design_invalid_attempts': sum(r['status'] == 'DESIGN_INVALID' for r in rows),
        'actual_attempts': sum(len(r['attempts']) for r in rows),
        'infrastructure_retries': sum(len(r['attempts']) - 1 for r in rows),
        'harness_sha256': {h: digest((REPO / harness_path(h)).read_bytes()) for h in built}, 'outcomes': outcomes,
        'freeze': freeze.name})
    if built:
        write_json(base / 'spec.json', evaluation_spec(args.experiment, built, plan['evaluation'], CONTROLS))
    print(json.dumps({'done': True, 'built': built}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
