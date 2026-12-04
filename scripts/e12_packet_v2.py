"""Build the E12 design packet without sanitized_error_notes item 1 and check prompt identity (zero model calls).

  e12_packet_v2.py --experiment E12-<date>-hnote1

Removes note 1 (index 0) and nothing else, then checks that:
- artifacts/design_packet.json round-trips as `json.dumps(packet, indent=2) + "\n"`, and the new packet in the same
  serialization equals it minus exactly the note-1 line;
- the full-packet stage prompt shared by Direct and refine-draft (FIRST_INSTRUCTION, no previous artifact) has the
  prompt_sha256 recorded for every E7 refine-draft and direct stage and for the E3 reconstruction;
- the E12 prompt equals that prompt minus exactly the note-1 line, and the note text occurs nowhere else in it.

Writes `<experiment>/packet/design_packet_no_note1.json` and `<experiment>/zero_call/prompt_identity.json`; refuses
to overwrite either.
"""
import argparse
import json
import sys

from harness_lab.backend import digest
from harness_lab.construction_v2 import FIRST_INSTRUCTION, PACKET, stage_prompt, verify_against_e3
from harness_lab.env_v2 import REPO, require_v2_environment

E7 = 'artifacts/experiments/E7-20261126-construction'
NOTE_INDEX = 0


def serialize(packet):
    return json.dumps(packet, indent=2) + '\n'


def remove_note(packet):
    out = json.loads(json.dumps(packet))
    del out['sanitized_error_notes'][NOTE_INDEX]
    return out


def single_line_removal(before, after):
    """Index of the one line of `before` whose removal gives `after`, or raise."""
    a, b = before.splitlines(keepends=True), after.splitlines(keepends=True)
    if len(a) != len(b) + 1:
        raise ValueError(f'Expected exactly one removed line, got {len(a)} -> {len(b)} lines')
    i = next((k for k in range(len(b)) if a[k] != b[k]), len(b))
    if a[:i] + a[i + 1:] != b:
        raise ValueError('The difference is not a single removed line')
    return i, a[i]


def check(repo):
    original_text = (repo / PACKET).read_text()
    packet = json.loads(original_text)
    if serialize(packet) != original_text:
        raise ValueError('The packet serialization is not json.dumps(indent=2) + newline')
    note = packet['sanitized_error_notes'][NOTE_INDEX]
    new_packet = remove_note(packet)
    new_text = serialize(new_packet)
    packet_line, removed = single_line_removal(original_text, new_text)
    if note not in removed or note in new_text:
        raise ValueError('The removed packet line is not exactly the note-1 line')
    full_prompt, e12_prompt = stage_prompt(packet, FIRST_INSTRUCTION), stage_prompt(new_packet, FIRST_INSTRUCTION)
    prompt_line, removed_prompt = single_line_removal(full_prompt, e12_prompt)
    if json.dumps(note, ensure_ascii=True) not in removed_prompt or json.dumps(note, ensure_ascii=True)[1:-1] in e12_prompt:
        raise ValueError('The removed prompt line is not exactly the note-1 line')
    rows = [json.loads(x) for x in (repo / E7 / 'construction_attempts.jsonl').read_text().splitlines()]
    recorded = {r['task_id']: r['prompt_sha256'] for r in rows if r['stage'] in ('refine-draft', 'direct')}
    full_sha = digest(full_prompt.encode())
    if not recorded or set(recorded.values()) != {full_sha}:
        raise ValueError('The full-packet prompt does not match the recorded E7 refine-draft/direct prompts')
    e3 = verify_against_e3(repo)
    e3_sha = {s: e3['reconstructed_prompt_sha256'][s] for s in ('refine-draft', 'direct')}
    if set(e3_sha.values()) != {full_sha}:
        raise ValueError('The full-packet prompt does not match the E3 reconstruction')
    return new_text, {
        'check': 'E12 packet and prompt identity (zero calls)',
        'original_packet': {'path': PACKET, 'sha256': digest(original_text.encode()), 'lines': len(original_text.splitlines())},
        'e12_packet': {'sha256': digest(new_text.encode()), 'lines': len(new_text.splitlines()),
                       'removed_line_number': packet_line + 1, 'removed_note_index': NOTE_INDEX,
                       'removed_note_sha256': digest(note.encode()), 'remaining_notes': len(new_packet['sanitized_error_notes'])},
        'stage_instruction_sha256': digest(FIRST_INSTRUCTION.encode()),
        'full_packet_prompt_sha256': full_sha,
        'matches_recorded_prompts': sorted(recorded), 'matches_e3_reconstruction': sorted(e3_sha),
        'e12_prompt_sha256': digest(e12_prompt.encode()), 'e12_prompt_removed_line_number': prompt_line + 1,
        'e12_prompt_bytes': len(e12_prompt.encode()), 'full_prompt_bytes': len(full_prompt.encode()),
        'other_bytes_identical': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    packet_out, report_out = base / 'packet/design_packet_no_note1.json', base / 'zero_call/prompt_identity.json'
    if packet_out.exists() or report_out.exists():
        raise SystemExit('Output exists; never overwrite')
    new_text, report = check(REPO)
    packet_out.parent.mkdir(parents=True, exist_ok=True)
    packet_out.write_text(new_text)
    report['e12_packet']['path'] = packet_out.relative_to(REPO).as_posix()
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
