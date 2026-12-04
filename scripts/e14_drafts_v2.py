"""E14: check that the saved Refine r01-r08 drafts were built exactly like Direct, then save them unchanged as
the Direct harnesses e14-draft-r01..r08 (zero model calls).

  e14_drafts_v2.py --experiment E14-20261203-direct8 [--check-only]

Sources: the draft of Refine r01 is the E3 refine-draft stage (Refine r01 is the E3 harness); r02-r08 are the
E7 refine-draft stages. Every check runs before anything is written. Any difference stops the script with a
non-zero exit and writes nothing. For every draft it checks:
- the prompt is byte-identical to every saved Direct prompt (E3 direct, E7 direct-r02 and direct-r03) and to
  stage_prompt(artifacts/design_packet.json, FIRST_INSTRUCTION);
- the packet bytes equal those in the E3 and E7 snapshots, and the prompt's design_packet equals the packet;
- the stage instruction is FIRST_INSTRUCTION, there is no previous artifact, and the output schema is Direct's;
- the runtime equals that of the Direct stage in the same construction batch;
- the stage was recorded VALID, the attempt completed with no tool event, its raw files re-hash, and the raw
  final.txt equals the saved final response;
- the output is a valid harness of at most 500 words (the E7 rule);
- the matching Refine revision received exactly this draft, and its output is the saved Refine harness.
Writes artifacts/harnesses_v2/e14-draft-rNN.json (the parsed final response, saved with write_json as E7 saved its
harnesses) and <experiment>/zero_call/draft_identity.json. Never overwrites.
"""
import argparse
import json
from pathlib import Path
import sys
import zipfile

from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import FIRST_INSTRUCTION, PACKET, harness_path, stage_prompt, validate_stage_output
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import HARNESS_SCHEMA, parse_json
from harness_lab.raw_store import from_configs

E3 = 'artifacts/experiments/E3-20261110-construction'
E3R = 'artifacts/experiments/E3R-20261110-recovery'
E7 = 'artifacts/experiments/E7-20261126-construction'
REPEATS = [f'r{i:02}' for i in range(1, 9)]
MAX_WORDS = 500


def draft_id(repeat):
    return f'e14-draft-{repeat}'


def sources(repeat):
    """(batch, draft stage dir, revision stage dir, Direct stage dirs of the same batch) for one repeat."""
    if repeat == 'r01':
        return 'E3', f'{E3}/tasks/refine-draft', f'{E3}/tasks/refine-revision', [f'{E3}/tasks/direct']
    return ('E7', f'{E7}/tasks/refine-{repeat}-refine-draft/a1', f'{E7}/tasks/refine-{repeat}-refine-revision/a1',
            [f'{E7}/tasks/direct-r02-direct/a1', f'{E7}/tasks/direct-r03-direct/a1'])


def load_stage(repo, rel):
    folder = Path(repo) / rel
    return json.loads((folder / 'input.json').read_text()), json.loads((folder / 'result.json').read_text())


def recorded_valid(repo):
    """Stage name -> recorded status, from the E3R stage record (r01) and the E7 attempt log (r02-r08)."""
    status = {('E3', s['stage']): s['status'] for s in json.loads((Path(repo) / E3R / 'successful-stages.json').read_text())}
    for line in (Path(repo) / E7 / 'construction_attempts.jsonl').read_text().splitlines():
        row = json.loads(line)
        status[('E7', row['task_id'])] = (row['status'], row['final_attempt_id'])
    return status


def check(repo=REPO, raw_root=None):
    """Run every check; return (record, {harness id: parsed draft}). Raises ValueError on the first difference."""
    repo = Path(repo)
    problems = []

    def need(ok, message):
        if not ok:
            problems.append(message)
        return ok

    packet_bytes = (repo / PACKET).read_bytes()
    packet = json.loads(packet_bytes)
    for snapshot in (E3, E7):
        with zipfile.ZipFile(repo / snapshot / 'snapshot.zip') as z:
            need(z.read(PACKET) == packet_bytes, f'packet bytes differ from the {snapshot} snapshot')
    expected_prompt = stage_prompt(packet, FIRST_INSTRUCTION)
    direct_dirs = sorted({d for r in REPEATS for d in sources(r)[3]})
    direct = {d: load_stage(repo, d) for d in direct_dirs}
    for d, (inp, _) in direct.items():
        need(inp['prompt'] == expected_prompt, f'Direct prompt differs from the reconstruction: {d}')
        need(inp['output_schema'] == HARNESS_SCHEMA, f'Direct output schema differs: {d}')
    store = from_configs(repo, current_root=raw_root)
    status = recorded_valid(repo)
    per, drafts = {}, {}
    for repeat in REPEATS:
        batch, draft_dir, revision_dir, batch_direct = sources(repeat)
        inp, res = load_stage(repo, draft_dir)
        tag = f'{repeat} ({draft_dir})'
        for d in direct_dirs:
            need(inp['prompt'] == direct[d][0]['prompt'], f'{tag}: prompt differs from the Direct prompt in {d}')
        need(inp['prompt'] == expected_prompt, f'{tag}: prompt differs from the reconstruction')
        prompt = json.loads(inp['prompt'])
        need(prompt.get('design_packet') == packet, f'{tag}: design_packet differs from the packet')
        need(prompt.get('stage_instruction') == FIRST_INSTRUCTION, f'{tag}: stage instruction differs')
        need('allowed_previous_artifact' not in prompt, f'{tag}: has a previous artifact')
        need(inp['output_schema'] == HARNESS_SCHEMA, f'{tag}: output schema differs')
        for d in batch_direct:
            need(inp['runtime'] == direct[d][0]['runtime'], f'{tag}: runtime differs from the same-batch Direct stage {d}')
        if batch == 'E3':
            need(status.get(('E3', 'refine-draft')) == 'VALID', f'{tag}: not recorded VALID')
        else:
            need(status.get(('E7', f'refine-{repeat}-refine-draft')) == ('VALID', 'a1'), f'{tag}: not recorded VALID on a1')
        need(res['status'] == 'COMPLETED' and res['tool_events'] == 0, f'{tag}: not COMPLETED without tool events')
        try:
            raw_dir = store.resolve(res['raw_directory'])
        except ValueError as exc:
            raw_dir = need(False, f'{tag}: raw directory not found: {exc}') or None
        if raw_dir is not None:
            bad = [n for n, sha in res['raw_sha256'].items()
                   if not (raw_dir / n).is_file() or digest((raw_dir / n).read_bytes()) != sha]
            need(not bad, f'{tag}: raw files missing or changed: {bad}')
            if (raw_dir / 'final.txt').is_file():
                need((raw_dir / 'final.txt').read_text() == res['final_response'], f'{tag}: raw final.txt differs from the result')
        try:
            parsed, words = validate_stage_output(res['final_response'], HARNESS_SCHEMA, max_words=MAX_WORDS)
        except (ValueError, TypeError, KeyError) as exc:
            need(False, f'{tag}: not a valid harness: {exc}')
            continue
        rev_in, rev_res = load_stage(repo, revision_dir)
        need(json.loads(rev_in['prompt']).get('allowed_previous_artifact') == parsed,
             f'{tag}: the Refine revision did not receive this draft')
        refine_file = repo / harness_path(f'refine-{repeat}')
        need(json.loads(refine_file.read_text()) == parse_json(rev_res['final_response']),
             f'{tag}: the saved Refine harness is not this revision output')
        drafts[draft_id(repeat)] = parsed
        per[draft_id(repeat)] = {
            'repeat': repeat, 'construction_batch': batch, 'draft_stage': draft_dir, 'revision_stage': revision_dir,
            'prompt_sha256': digest(inp['prompt'].encode()), 'output_schema_sha256': digest(inp['output_schema']),
            'runtime_sha256': digest(inp['runtime']), 'final_response_sha256': digest(res['final_response'].encode()),
            'raw_files_rehashed': sorted(res['raw_sha256']), 'words': words,
            'paired_refine_harness': {'id': f'refine-{repeat}', 'path': harness_path(f'refine-{repeat}').as_posix(),
                                      'sha256': digest(refine_file.read_bytes())}}
    if problems:
        raise ValueError('E14 draft check failed:\n- ' + '\n- '.join(problems))
    record = {
        'analysis': 'E14 draft identity (zero model calls)',
        'result': 'PASS: every draft prompt, packet, instruction, schema, and same-batch runtime equals the Direct one',
        'packet': {'path': PACKET, 'sha256': digest(packet_bytes), 'equal_to_snapshots': [E3, E7]},
        'stage_instruction_sha256': digest(FIRST_INSTRUCTION.encode()),
        'direct_prompt_sha256': digest(expected_prompt.encode()),
        'direct_stages_compared': direct_dirs,
        'output_schema_sha256': digest(HARNESS_SCHEMA),
        'word_limit': MAX_WORDS,
        'drafts': per,
    }
    return record, drafts


def write(base, record, drafts, repo=REPO):
    repo = Path(repo)
    out = Path(base) / 'zero_call' / 'draft_identity.json'
    targets = {h: repo / harness_path(h) for h in drafts}
    existing = [str(p) for p in [out, *targets.values()] if p.exists()]
    if existing:
        raise SystemExit('Output exists; never overwrite: ' + ', '.join(existing))
    for h, path in targets.items():
        write_json(path, drafts[h])
        if json.loads(path.read_text()) != drafts[h]:
            raise SystemExit(f'{h}: saved file does not parse back to the draft')
        record['drafts'][h]['harness_file'] = {'path': harness_path(h).as_posix(), 'sha256': digest(path.read_bytes())}
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, record)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    require_v2_environment()
    try:
        record, drafts = check()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    summary = {h: (d['construction_batch'], d['words']) for h, d in record['drafts'].items()}
    if args.check_only:
        print(json.dumps({'result': record['result'], 'drafts': summary}, indent=1))
        return 0
    out = write(REPO / 'artifacts/experiments' / args.experiment, record, drafts)
    print(json.dumps({'record': str(out.relative_to(REPO)), 'drafts': summary}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
