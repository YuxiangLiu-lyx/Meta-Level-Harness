"""Protocol v2 E9: one compression call with the instruction approved verbatim at G0.

  compress_harness_v2.py --experiment E9-<date>-compression --e8 E8-ID --plan   # no calls
  compress_harness_v2.py --experiment E9-<date>-compression --dry-run           # no calls
  compress_harness_v2.py --experiment E9-<date>-compression                     # execute (requires freeze.json)

The source is selected mechanically from complete E8 validation100 results (generation
run g1): the Meta harness among r01-r03 with the highest success; ties go to fewer
schema/type failures, then the lower repeat number (G0 amendment). The stage input is the
E3 common block and design packet plus the selected harness as allowed_previous_artifact.
The output must have at most floor(0.5 * input words) editable words. DESIGN_INVALID and
v1.1 retry rules apply. The compressed harness is saved, never edited.
"""
import argparse
import json
import sys

import analyze_v2
from build_harness_repeats import Stop, run_stage
from harness_lab.analysis_v2 import COMPRESSION_CANDIDATES, select_compression_source
from harness_lab.backend import digest, write_json
from harness_lab.backend_v2 import CodexBackendV2
from harness_lab.construction_v2 import (COMPRESSION_INSTRUCTION, COMPRESSION_INSTRUCTION_SHA256, PACKET, compression_limit,
                                         harness_path, stage_prompt, verify_against_e3)
from harness_lab.env_v2 import LEDGER, REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import HARNESS_SCHEMA, check_freeze, validate_harness

TASK = ('meta', 'c01', 'compression')


def instruction_for(harness):
    return COMPRESSION_INSTRUCTION.format(max_words=compression_limit(harness), input_words=validate_harness(harness))


def make_plan(experiment, e8):
    base = REPO / 'artifacts/experiments' / experiment
    if (base / 'plan.json').exists():
        raise SystemExit('plan.json exists; never overwrite')
    _, records = analyze_v2.load_records(e8)
    rows = [r for r in analyze_v2.table(records) if r['generation_run'] == 'g1' and r['harness'] in COMPRESSION_CANDIDATES]
    for r in rows:
        if r['scenarios'] != 100 or r['unresolved']:
            raise SystemExit(f"Incomplete validation100 results for {r['harness']}")
    source = select_compression_source(rows)
    harness = json.loads((REPO / harness_path(source)).read_text())
    packet = json.loads((REPO / PACKET).read_text())
    prompt = stage_prompt(packet, instruction_for(harness), harness)
    base.mkdir(parents=True, exist_ok=True)
    plan = {'experiment_id': experiment, 'e8': e8, 'candidates': [{k: r[k] for k in ['harness', 'pass', 'schema_fail', 'scenarios']} for r in rows],
            'selection_rule': 'highest validation100 success among Meta r01-r03 (g1); ties: fewer schema/type failures, then lower repeat',
            'source_harness': source, 'source_sha256': digest((REPO / harness_path(source)).read_bytes()),
            'input_words': validate_harness(harness), 'max_words': compression_limit(harness),
            'instruction_sha256': COMPRESSION_INSTRUCTION_SHA256, 'prompt_sha256': digest(prompt.encode()), 'planned_logical_stages': 1}
    write_json(base / 'plan.json', plan)
    print(json.dumps({k: plan[k] for k in ['source_harness', 'input_words', 'max_words', 'prompt_sha256']}))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--e8')
    parser.add_argument('--plan', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    require_v2_environment()
    assert digest(COMPRESSION_INSTRUCTION.encode()) == COMPRESSION_INSTRUCTION_SHA256, 'approved instruction changed'
    verify_against_e3(REPO)
    if args.plan:
        return make_plan(args.experiment, args.e8)
    base = REPO / 'artifacts/experiments' / args.experiment
    plan = json.loads((base / 'plan.json').read_text())
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0
    check_freeze(base / 'freeze.json')
    data = (REPO / harness_path(plan['source_harness'])).read_bytes()
    assert digest(data) == plan['source_sha256'], 'source harness changed after planning'
    harness = json.loads(data)
    packet = json.loads((REPO / PACKET).read_text())
    instruction = instruction_for(harness)
    assert digest(stage_prompt(packet, instruction, harness).encode()) == plan['prompt_sha256']
    backend = CodexBackendV2(load(RUNTIME), REPO / LEDGER)

    def log(row):
        with (base / 'construction_attempts.jsonl').open('a') as stream:
            stream.write(json.dumps(row, ensure_ascii=True) + '\n')
        print(json.dumps({k: row.get(k) for k in ['task_id', 'attempt_id', 'status']}), flush=True)

    try:
        parsed, attempts = run_stage(backend, args.experiment, base, packet, *TASK, instruction, HARNESS_SCHEMA, harness, log,
                                     max_words=plan['max_words'])
    except Stop as exc:
        write_json(base / 'interruption.json', {'reason': str(exc)})
        print('STOPPED: ' + str(exc), flush=True)
        return 3
    rows = [json.loads(x) for x in (base / 'construction_attempts.jsonl').read_text().splitlines()]
    record = {'source_harness': plan['source_harness'], 'input_words': plan['input_words'], 'max_words': plan['max_words'],
              'status': 'VALID' if parsed is not None else 'STAGE_FAILED', 'output_words': validate_harness(parsed) if parsed else None,
              'word_ratio': validate_harness(parsed) / plan['input_words'] if parsed else None,
              'design_invalid_attempts': sum(r['status'] == 'DESIGN_INVALID' for r in rows),
              'actual_attempts': sum(len(r['attempts']) for r in rows), 'harness_id': 'meta-compressed' if parsed else None}
    if parsed is not None:
        target = REPO / harness_path('meta-compressed')
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert json.loads(target.read_text()) == parsed, 'existing compressed harness differs; never overwrite'
        else:
            write_json(target, parsed)
    write_json(base / 'compression_record.json', record)
    print(json.dumps(record))
    return 0


if __name__ == '__main__':
    sys.exit(main())
