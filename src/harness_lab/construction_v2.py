"""Protocol v2 harness construction: the E3 procedure, byte for byte, with repeat identity.

The common block, stage instructions, output schemas, and design packet are those of
E3 (scripts/build_harnesses.py in the E3 frozen snapshot). `verify_against_e3()` asserts
byte equality against that snapshot and reconstructs every saved E3/E3R stage prompt.
Repeat identity (r01..r08) enters the task identity and cache key, never the prompt.
"""
import ast
import json
import math
from pathlib import Path
import re
import zipfile

from .backend import digest
from .protocol import HARNESS_SCHEMA, parse_json, validate_harness

E3 = 'artifacts/experiments/E3-20261110-construction'
E3R = 'artifacts/experiments/E3R-20261110-recovery'
PACKET = 'artifacts/design_packet.json'
REPEAT_IDS = [f'r{i:02}' for i in range(1, 9)]

GUIDANCE_SCHEMA = {"type": "object", "properties": {"guidance": {"type": "string"}}, "required": ["guidance"], "additionalProperties": False}
STUDY = "Construct one reusable task harness for translating natural-language requirements and a Cedar schema into Cedar policies under a fixed Codex runtime."
CONSTRAINTS = [
    "Use English only. Do not use tools, files, search, extra model calls, or external feedback.",
    "Final harness JSON has only instruction_blocks (array of static strings), input_order (requirements and schema, each exactly once), and checklist (array of static strings).",
    "The complete requirements and schema will be inserted without edits. Do not include input placeholders or copies in the static instructions.",
    "Editable instruction_blocks plus checklist must total at most 500 whitespace-delimited words. They may describe mental checks but may not specify execution, retrieval, candidate evaluation, extra model calls, or repair loops.",
    "The common public instructions and final policy-output format are fixed and cannot be changed.",
    "Produce a general reusable harness, not solutions to individual development examples. No candidate execution or new feedback is available between design stages.",
]
FIRST_INSTRUCTION = "Generate a final reusable harness now using the common frozen design packet. Return only the required harness JSON."
META_GUIDANCE_INSTRUCTION = "Produce guidance about how to design a good reusable harness for this task. Focus on design principles, tradeoffs, and failure prevention. Do not produce the final harness or any scenario solution. Return exactly the guidance string in the required JSON, at most 500 words."
META_HARNESS_INSTRUCTION = "Generate the final reusable harness using the common design packet and the explicitly supplied design guidance. Return only the required harness JSON."
REFINE_REVISION_INSTRUCTION = "Directly revise the supplied draft harness to improve its usefulness based on the same common design packet. Return the entire revised final harness JSON. No new evaluation or feedback is available."

# (stage name, instruction, output schema, name of the stage whose artifact is passed on)
STAGES = {
    'direct': [('direct', FIRST_INSTRUCTION, HARNESS_SCHEMA, None)],
    'meta': [('meta-guidance', META_GUIDANCE_INSTRUCTION, GUIDANCE_SCHEMA, None),
             ('meta-harness', META_HARNESS_INSTRUCTION, HARNESS_SCHEMA, 'meta-guidance')],
    'refine': [('refine-draft', FIRST_INSTRUCTION, HARNESS_SCHEMA, None),
               ('refine-revision', REFINE_REVISION_INSTRUCTION, HARNESS_SCHEMA, 'refine-draft')],
}

# Item 6. Drafted in Phase 0 and approved verbatim by the user at gate G0 (2026-11-26).
# Frozen: any change requires a new protocol version. {max_words} = floor(0.5 * input words).
COMPRESSION_INSTRUCTION = (
    "Compress the supplied final harness into a shorter final reusable harness for the same task, using the same common "
    "design packet. Keep the instructions and checks that matter most for producing correct policies, and remove "
    "redundancy. The editable instruction_blocks plus checklist must total at most {max_words} whitespace-delimited "
    "words, which is half of the supplied harness's {input_words} words. Return the entire compressed final harness "
    "JSON. No new evaluation or feedback is available.")
COMPRESSION_INSTRUCTION_SHA256 = '5cb87500a531d16e14c41907fee6267de18acd2c31be02612172aa53bcad339a'


def common_block(packet):
    return {"study": STUDY, "constraints": CONSTRAINTS, "design_packet": packet}


def stage_prompt(packet, instruction, previous=None):
    """Exactly the E3 construction: {**common, "stage_instruction": ...} then the optional
    allowed_previous_artifact, serialized with ensure_ascii and indent=2."""
    value = {**common_block(packet), "stage_instruction": instruction}
    if previous is not None:
        value["allowed_previous_artifact"] = previous
    return json.dumps(value, ensure_ascii=True, indent=2)


def validate_stage_output(final_text, schema, max_words=None):
    """Return (parsed, words) or raise ValueError/TypeError/KeyError (=> DESIGN_INVALID)."""
    parsed = parse_json(final_text)
    if schema == HARNESS_SCHEMA:
        words = validate_harness(parsed)
        if max_words is not None and words > max_words:
            raise ValueError(f"Harness has {words} words; limit {max_words}")
        return parsed, words
    if schema == GUIDANCE_SCHEMA:
        if not isinstance(parsed, dict) or set(parsed) != {"guidance"} or not isinstance(parsed["guidance"], str) \
                or not 1 <= len(parsed["guidance"].split()) <= 500:
            raise ValueError("Invalid guidance or word budget")
        return parsed, len(parsed["guidance"].split())
    raise ValueError("Unknown stage schema")


def compression_limit(harness):
    return math.floor(0.5 * validate_harness(harness))


def compression_prompt(packet, harness, template):
    words = validate_harness(harness)
    instruction = template.format(max_words=compression_limit(harness), input_words=words)
    return stage_prompt(packet, instruction, harness)


E11_HARNESS_ID = re.compile(r'e11-(null|(meta|refine)-r0[1-8]-rm|manual-tp-(conservative|neutral))')
E12_HARNESS_ID = re.compile(r'e12-d0[1-8]')
E13_HARNESS_ID = re.compile(r'e13-[fn]0[1-6]')


def harness_path(harness_id):
    """Registry: r01 harnesses are the existing E3/E3R files; later repeats live in harnesses_v2.

    E11 (exploratory, protocol v2.1) adds script-derived harnesses, all in harnesses_v2 under an
    explicit allowlist of IDs. E12 (H-note1) adds the model-built e12-d01..e12-d08 the same way, and
    E13 (confirmatory) adds e13-f01..e13-f06 (full packet) and e13-n01..e13-n06 (packet without note 1).
    Every earlier ID maps exactly as before."""
    if any(p.fullmatch(harness_id) for p in (E11_HARNESS_ID, E12_HARNESS_ID, E13_HARNESS_ID)):
        return Path('artifacts/harnesses_v2') / f'{harness_id}.json'
    if harness_id == 'manual':
        return Path('configs/manual.json')
    if harness_id == 'meta-compressed':
        return Path('artifacts/harnesses_v2/meta-compressed.json')
    method, _, repeat = harness_id.partition('-')
    if method not in STAGES or repeat not in REPEAT_IDS:
        raise ValueError('Unknown harness ID: ' + harness_id)
    if repeat == 'r01':
        return Path('artifacts/harnesses') / f'{method}.json'
    return Path('artifacts/harnesses_v2') / f'{harness_id}.json'


def _snapshot_constants(source):
    tree = ast.parse(source)
    names, stages = {}, {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            target = node.targets[0].id
            if target in {'guidance_schema', 'first_instruction'}:
                names[target] = ast.literal_eval(node.value)
            elif target == 'common' and isinstance(node.value, ast.Dict):
                for k, v in zip(node.value.keys, node.value.values):
                    key = ast.literal_eval(k)
                    names['common.' + key] = '<name:' + v.id + '>' if isinstance(v, ast.Name) else ast.literal_eval(v)
        if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'stage':
            stage = ast.literal_eval(node.args[0])
            arg = node.args[1]
            stages[stage] = ('<name:' + arg.id + '>') if isinstance(arg, ast.Name) else ast.literal_eval(arg)
            stages[stage + '.schema'] = node.args[2].id
    for stage, value in list(stages.items()):
        if value == '<name:first_instruction>':
            stages[stage] = names['first_instruction']
    return names, stages


def _snapshot_harness_schema(source):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', None) == 'HARNESS_SCHEMA':
            return ast.literal_eval(node.value)
    raise ValueError('HARNESS_SCHEMA not found in snapshot')


def verify_against_e3(repo):
    """Assert byte equality with the E3 frozen snapshot and every saved E3/E3R stage prompt."""
    repo = Path(repo)
    checks = {}
    with zipfile.ZipFile(repo / E3 / 'snapshot.zip') as snapshot:
        packet_bytes = snapshot.read(PACKET)
        build = snapshot.read('scripts/build_harnesses.py').decode()
        protocol = snapshot.read('src/harness_lab/protocol.py').decode()
    current_packet = (repo / PACKET).read_bytes()
    assert packet_bytes == current_packet, 'design packet bytes differ from the E3 snapshot'
    packet = json.loads(current_packet)
    e3r = json.loads((repo / E3R / 'manifest.json').read_text())
    assert digest(packet) == e3r['packet_sha256'], 'design packet digest differs from E3R manifest'
    checks['packet_sha256'] = digest(current_packet)
    names, stages = _snapshot_constants(build)
    expected = {'guidance_schema': GUIDANCE_SCHEMA, 'first_instruction': FIRST_INSTRUCTION, 'common.study': STUDY,
                'common.constraints': CONSTRAINTS, 'common.design_packet': '<name:packet>'}
    for key, value in expected.items():
        assert names.get(key) == value, 'E3 snapshot constant differs: ' + key
    ours = {name: instruction for method in STAGES.values() for name, instruction, _, _ in method}
    ours_schema = {name: ('HARNESS_SCHEMA' if schema == HARNESS_SCHEMA else 'guidance_schema')
                   for method in STAGES.values() for name, _, schema, _ in method}
    assert {k for k in stages if not k.endswith('.schema')} == set(ours)
    for name in ours:
        assert stages[name] == ours[name], 'E3 stage instruction differs: ' + name
        assert stages[name + '.schema'] == ours_schema[name], 'E3 stage schema differs: ' + name
    assert _snapshot_harness_schema(protocol) == HARNESS_SCHEMA, 'HARNESS_SCHEMA differs from the E3 snapshot'
    checks['instruction_sha256'] = {name: digest(text.encode()) for name, text in ours.items()}

    # Reconstruct every saved prompt byte for byte, passing E3's own first-stage artifacts.
    previous_of = {name: prev for method in STAGES.values() for name, _, _, prev in method}
    schema_of = {name: schema for method in STAGES.values() for name, _, schema, _ in method}
    saved = {}
    for name in ours:
        task = repo / E3 / 'tasks' / name
        saved[name] = (json.loads((task / 'input.json').read_text()), json.loads((task / 'result.json').read_text()))
    reconstructed = {}
    for name in ours:
        previous = None
        if previous_of[name]:
            previous = parse_json(saved[previous_of[name]][1]['final_response'])
        prompt = stage_prompt(packet, ours[name], previous)
        assert prompt == saved[name][0]['prompt'], 'E3 prompt not reproduced: ' + name
        assert saved[name][0]['output_schema'] == schema_of[name], 'E3 output schema differs: ' + name
        reconstructed[name] = digest(prompt.encode())
    recovery = json.loads((repo / E3R / 'tasks/meta-harness/input.json').read_text())
    assert recovery['prompt'] == saved['meta-harness'][0]['prompt'], 'E3R recovery prompt differs'
    checks['reconstructed_prompt_sha256'] = reconstructed
    checks['e3r_recovery_prompt_identical'] = True
    return checks
