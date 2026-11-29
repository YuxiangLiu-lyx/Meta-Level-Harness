"""E13 (confirmatory) construction: e13-f01..f06 (full packet) and e13-n01..n06 (packet without note 1).

  build_e13_harnesses_v2.py --experiment E13-<date>-confirm --plan      # packet copy, prompt identity, plan (no calls)
  build_e13_harnesses_v2.py --experiment E13-<date>-confirm --dry-run   # print the plan (no calls)
  build_e13_harnesses_v2.py --experiment E13-<date>-confirm             # execute (after G8 approval; checks freeze-g8.json)

The user's G7 decision (2026-11-28), item 4b.

- **Prompt.** Each harness is one fresh, tool-free Codex session with the stage instruction shared by Direct and
  refine-draft (`construction_v2.FIRST_INSTRUCTION`, no previous artifact).
  - `f`: the full design packet `artifacts/design_packet.json`. The prompt must equal the recorded E7 refine-draft
    and Direct prompt (sha256 `12517183…`).
  - `n`: the E12 packet without note 1, copied byte for byte to `<experiment>/packet/design_packet_no_note1.json`
    (sha256 `d8c04302…`). The prompt must equal the E12 prompt (sha256 `c213afbe…`).
  - The repeat identity enters only the task identity and the cache key, never the prompt.
- **Order (one batch, interleaved).** ABBA by pair: f01 n01 n02 f02 f03 n03 n04 f04 f05 n05 n06 f06. Each method is
  first in three pairs, and both methods have the same mean position (6.5).
- **Failure rule.** The E7 rule, unchanged: a completed output that is invalid JSON, violates the harness schema, or
  exceeds 500 words is DESIGN_INVALID; it is kept and replaced once (a2). A timeout or transport failure without a
  final response gets one same-input retry (v1.1). A stage that fails twice yields no harness, and no substitute is
  drawn.
- **Stops.** Any stop status ends construction at once (interruption.json, exit status 3). The run freeze
  `<experiment>/freeze-g8.json` (RUN_FREEZE) is checked before every attempt. It supersedes `freeze.json`, under
  which no call was made, because the G8 decision added a C5 rule. Execution also requires the user's G8 approval
  (`<experiment>/g8_decision.json` with `"approved": true`).
- **After construction.** `construction_metrics.json` and the evaluation `spec.json`. The units are the built `f`
  harnesses (f01..f06), the built `n` harnesses (n01..n06), `manual`, and `e11-manual-tp-conservative` (Manual plus
  the frozen E11 conservative block), all with generation run g1 on the split `unused225`, interleaved by the
  runner's scenario-major order with order seed 2026112820. The two control harness files must have their frozen
  hashes. Nothing is overwritten.
"""
import argparse
import json
from pathlib import Path
import sys

from build_harness_repeats import Stop, run_stage
from harness_lab.backend import digest, write_json
from harness_lab.backend_v2 import CodexBackendV2
from harness_lab.construction_v2 import FIRST_INSTRUCTION, PACKET, harness_path, stage_prompt
from harness_lab.env_v2 import LEDGER, REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import HARNESS_SCHEMA, check_freeze

METHOD, STAGE = 'e13', 'draft'
ORDER = ['f01', 'n01', 'n02', 'f02', 'f03', 'n03', 'n04', 'f04', 'f05', 'n05', 'n06', 'f06']
E12_PACKET = 'artifacts/experiments/E12-20261128-hnote1/packet/design_packet_no_note1.json'
PACKET_SHA256 = {'f': 'f4dc079b1cfff5462d01dd8b8520ebdea85ac410d7a1474b38eed71f99d9813b',
                 'n': 'd8c0430223662040834b8cec3f5c39ddec81aec774693c54ea16ce1c0a463b40'}
PROMPT_SHA256 = {'f': '125171830baf3ba9f17efb86e9f948b49b459fd49ad6f51f7853be72a78c035e',
                 'n': 'c213afbe752dc4a17eeff810e0a7aa97833ffa1c3cbfe98b10b36c6a1b23be84'}
CONTROLS = {'manual': '5c5f32c9fad523a5563f5d69f0da1d150ec814713f6456d5736a47999bb8a92f',
            'e11-manual-tp-conservative': 'cc9bcd1a09012e3004e598609fd7720129ff6857e96177613e467faf05b0d567'}
SPLIT = 'unused225'
RUN_FREEZE = 'freeze-g8.json'  # G8 decision (2026-11-28); supersedes freeze.json (no call under it)
EVALUATION = {'order_seed': 2026112820, 'split': SPLIT, 'data_manifest': 'data/manifest_e13_v2.json',
              'public_inputs': ['data/e13_unused225.jsonl']}


def packet_paths(experiment):
    return {'f': PACKET, 'n': f'artifacts/experiments/{experiment}/packet/design_packet_no_note1.json'}


def load_packets(repo, experiment):
    """{'f': packet, 'n': packet}; checks the file and prompt hashes."""
    packets = {}
    for kind, rel in packet_paths(experiment).items():
        data = (Path(repo) / rel).read_bytes()
        if digest(data) != PACKET_SHA256[kind]:
            raise ValueError(f'{kind} packet differs from its recorded hash')
        packets[kind] = json.loads(data)
        if digest(stage_prompt(packets[kind], FIRST_INSTRUCTION).encode()) != PROMPT_SHA256[kind]:
            raise ValueError(f'{kind} prompt differs from its recorded hash')
    return packets


def make_plan(experiment):
    return {'experiment_id': experiment, 'method': METHOD, 'stage': STAGE,
            'tasks': [{'harness_id': f'{METHOD}-{r}', 'repeat_id': r, 'packet_kind': r[0], 'task_id': f'{METHOD}-{r}-{STAGE}'}
                      for r in ORDER],
            'order_rule': 'ABBA by pair: f01 n01 n02 f02 f03 n03 n04 f04 f05 n05 n06 f06',
            'planned_logical_stages': len(ORDER),
            'stage_instruction_sha256': digest(FIRST_INSTRUCTION.encode()),
            'packets': {k: {'path': p, 'sha256': PACKET_SHA256[k], 'prompt_sha256': PROMPT_SHA256[k]}
                        for k, p in packet_paths(experiment).items()},
            'failure_rule': 'E7: DESIGN_INVALID kept and replaced once (a2); v1.1 single infrastructure retry; no substitute',
            'controls': CONTROLS, 'evaluation': EVALUATION}


def construct(backend, experiment, base, repo, packets, plan, log, freeze):
    """Run every planned stage in plan order; returns per-task outcomes. Raises Stop on a stop status."""
    outcomes = []
    for task in plan['tasks']:
        parsed, attempts = run_stage(backend, experiment, base, packets[task['packet_kind']], METHOD, task['repeat_id'], STAGE,
                                     FIRST_INSTRUCTION, HARNESS_SCHEMA, None, log, freeze=freeze)
        outcomes.append({**task, 'status': 'VALID' if parsed is not None else 'STAGE_FAILED', 'attempts': len(attempts),
                         'design_invalid_attempts': sum(a['status'] == 'DESIGN_INVALID' for a in attempts)})
        if parsed is not None:
            target = Path(repo) / harness_path(task['harness_id'])
            if target.exists():
                if json.loads(target.read_text()) != parsed:
                    raise RuntimeError(f'{target} exists and differs; never overwrite')
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                write_json(target, parsed)
    return outcomes


def evaluation_spec(experiment, built, repo=REPO):
    """Units: built f (f01..f06), built n (n01..n06), then the two controls with their frozen hashes."""
    for h, sha in CONTROLS.items():
        if digest((Path(repo) / harness_path(h)).read_bytes()) != sha:
            raise ValueError(f'control harness {h} differs from its frozen hash')
    f = sorted(h for h in built if h.startswith(f'{METHOD}-f'))
    n = sorted(h for h in built if h.startswith(f'{METHOD}-n'))
    if sorted(built) != sorted(f + n):
        raise ValueError('Unexpected built harness ID')
    return {'experiment_id': experiment,
            'status': ('CONFIRMATORY (preregistered before any E13 call and before the 225 scenarios were opened); units '
                       'fixed by the frozen construction rule: every built f harness, every built n harness, then the controls'),
            'order_seed': EVALUATION['order_seed'],
            'unit_sets': [{'split': SPLIT, 'units': [{'harness': h, 'generation_run': 'g1'} for h in [*f, *n, *CONTROLS]]}],
            'methods': {'f': f, 'n': n}, 'controls': list(CONTROLS),
            'data_manifest': EVALUATION['data_manifest'], 'public_inputs': EVALUATION['public_inputs']}


def require_g8_approval(base):
    path = Path(base) / 'g8_decision.json'
    if not path.exists() or json.loads(path.read_text()).get('approved') is not True:
        raise SystemExit('E13 calls require the user G8 approval (g8_decision.json with "approved": true)')


def write_plan(repo, experiment, base):
    targets = [base / 'packet/design_packet_no_note1.json', base / 'zero_call/prompt_identity.json', base / 'construction_plan.json']
    if any(t.exists() for t in targets):
        raise SystemExit('A plan output exists; never overwrite')
    source = (Path(repo) / E12_PACKET).read_bytes()
    if digest(source) != PACKET_SHA256['n']:
        raise SystemExit('The E12 packet differs from its recorded hash')
    targets[0].parent.mkdir(parents=True)
    targets[0].write_bytes(source)
    packets = load_packets(repo, experiment)
    prompts = {k: stage_prompt(p, FIRST_INSTRUCTION) for k, p in packets.items()}
    identity = {'check': 'E13 packets and prompt identity (zero calls)',
                'f': {'packet': PACKET, 'packet_sha256': PACKET_SHA256['f'], 'prompt_sha256': digest(prompts['f'].encode()),
                      'equals': 'the recorded E7 refine-draft and Direct prompt (E12 zero_call/prompt_identity.json full_packet_prompt_sha256)'},
                'n': {'packet': packet_paths(experiment)['n'], 'packet_sha256': PACKET_SHA256['n'], 'copied_from': E12_PACKET,
                      'prompt_sha256': digest(prompts['n'].encode()), 'equals': 'the E12 prompt (e12_prompt_sha256)'},
                'stage_instruction_sha256': digest(FIRST_INSTRUCTION.encode())}
    targets[1].parent.mkdir(parents=True, exist_ok=True)
    write_json(targets[1], identity)
    write_json(targets[2], make_plan(experiment))
    return identity


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--plan', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    if args.dry_run:
        print(json.dumps(make_plan(args.experiment), indent=2))
        return 0
    if args.plan:
        print(json.dumps(write_plan(REPO, args.experiment, base), indent=2))
        return 0
    freeze = base / RUN_FREEZE
    check_freeze(freeze)
    require_g8_approval(base)
    packets = load_packets(REPO, args.experiment)
    plan = make_plan(args.experiment)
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
        outcomes = construct(backend, args.experiment, base, REPO, packets, plan, log, freeze)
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
        write_json(base / 'spec.json', evaluation_spec(args.experiment, built))
    print(json.dumps({'done': True, 'built': built}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
