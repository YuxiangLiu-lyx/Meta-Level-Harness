"""Protocol v2 construction repeats: exact E3 procedure, repeat identity, failure rule."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_harness_repeats import DEFAULT_SCOPE, Stop, plan_tasks, run_stage
from compress_harness_v2 import instruction_for
from v2_fakes import fake_codex, runtime_config, set_mode
from harness_lab.backend_v2 import CodexBackendV2
from harness_lab.construction_v2 import (COMPRESSION_INSTRUCTION, COMPRESSION_INSTRUCTION_SHA256, GUIDANCE_SCHEMA, REPEAT_IDS, STAGES, compression_limit,
                                         harness_path, stage_prompt, validate_stage_output, verify_against_e3)
from harness_lab.protocol import HARNESS_SCHEMA, create_freeze


class ExactE3Procedure(unittest.TestCase):
    def test_packet_instructions_schemas_and_prompts_match_e3_snapshot(self):
        checks = verify_against_e3(ROOT)
        self.assertEqual(set(checks['reconstructed_prompt_sha256']), {'direct', 'meta-guidance', 'meta-harness', 'refine-draft', 'refine-revision'})
        self.assertTrue(checks['e3r_recovery_prompt_identical'])

    def test_repeat_identity_is_not_in_the_prompt(self):
        packet = json.loads((ROOT / 'artifacts/design_packet.json').read_text())
        prompt = stage_prompt(packet, STAGES['direct'][0][1])
        self.assertNotIn('r02', json.loads(prompt).get('stage_instruction'))
        saved = json.loads((ROOT / 'artifacts/experiments/E3-20261110-construction/tasks/direct/input.json').read_text())
        self.assertEqual(prompt, saved['prompt'])

    def test_preregistered_scope(self):
        plan = plan_tasks(DEFAULT_SCOPE)
        self.assertEqual(sum(len(p['stages']) for p in plan), 30)
        self.assertFalse(any(p['repeat_id'] == 'r01' for p in plan))
        count = lambda m: sorted(p['repeat_id'] for p in plan if p['method'] == m)
        self.assertEqual(count('meta'), REPEAT_IDS[1:])
        self.assertEqual(count('refine'), REPEAT_IDS[1:])
        self.assertEqual(count('direct'), ['r02', 'r03'])
        with self.assertRaises(ValueError):
            plan_tasks({'meta': ['r01']})

    def test_harness_registry_keeps_r01_as_existing_files(self):
        self.assertEqual(harness_path('meta-r01'), Path('artifacts/harnesses/meta.json'))
        self.assertEqual(harness_path('refine-r05'), Path('artifacts/harnesses_v2/refine-r05.json'))
        self.assertEqual(harness_path('manual'), Path('configs/manual.json'))
        for bad in ['meta-r09', 'meta', 'other-r02']:
            with self.assertRaises(ValueError):
                harness_path(bad)

    def test_output_validation_rules(self):
        harness = {'instruction_blocks': ['one two three four'], 'input_order': ['requirements', 'schema'], 'checklist': ['five six']}
        self.assertEqual(validate_stage_output(json.dumps(harness), HARNESS_SCHEMA)[1], 6)
        with self.assertRaises(ValueError):
            validate_stage_output(json.dumps(harness), HARNESS_SCHEMA, max_words=5)
        long = {**harness, 'checklist': ['w'] * 501}
        with self.assertRaises(ValueError):
            validate_stage_output(json.dumps(long), HARNESS_SCHEMA)
        self.assertEqual(validate_stage_output('{"guidance": "a b c"}', GUIDANCE_SCHEMA)[1], 3)
        for bad in ['not json', '{"guidance": ""}', '{"guidance": "x", "extra": 1}']:
            with self.assertRaises(ValueError):
                validate_stage_output(bad, GUIDANCE_SCHEMA)

    def test_approved_compression_instruction_is_the_reviewed_draft(self):
        import ast, hashlib, re, zipfile
        e6 = ROOT / 'artifacts/experiments/E6-20261126-v2-infra'
        self.assertEqual(hashlib.sha256(COMPRESSION_INSTRUCTION.encode()).hexdigest(), COMPRESSION_INSTRUCTION_SHA256)
        quote = re.search(r'^> (.*)$', (e6 / 'compression_instruction_DRAFT.md').read_text(), re.M).group(1)
        self.assertEqual(quote, COMPRESSION_INSTRUCTION)
        with zipfile.ZipFile(e6 / 'snapshot.zip') as z:
            tree = ast.parse(z.read('src/harness_lab/construction_v2.py').decode())
        draft = next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign)
                     and getattr(n.targets[0], 'id', '') == 'COMPRESSION_INSTRUCTION_DRAFT')
        self.assertEqual(draft, COMPRESSION_INSTRUCTION)

    def test_compression_limit_is_half_of_input_words(self):
        harness = json.loads((ROOT / 'artifacts/harnesses/meta.json').read_text())
        packet = json.loads((ROOT / 'artifacts/design_packet.json').read_text())
        limit = compression_limit(harness)
        value = json.loads(stage_prompt(packet, instruction_for(harness), harness))  # as compress_harness_v2.py builds it
        self.assertIn(f'at most {limit} whitespace-delimited words', value['stage_instruction'])
        self.assertEqual(value['allowed_previous_artifact'], harness)
        self.assertEqual({k: v for k, v in value.items() if k not in {'stage_instruction', 'allowed_previous_artifact'}},
                         {k: v for k, v in json.loads(stage_prompt(packet, 'x')).items() if k != 'stage_instruction'})


class DesignInvalidRule(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)
        self.binary = fake_codex(self.tmp / 'bin')
        self.backend = CodexBackendV2(runtime_config(self.binary, self.tmp / 'raw'), self.tmp / 'ledger.jsonl')
        self.base = self.tmp / 'E7'
        self.base.mkdir()
        (self.tmp / 'frozen.txt').write_text('frozen')
        create_freeze(self.base / 'freeze.json', [self.tmp / 'frozen.txt'], {})
        self.rows = []
        self.packet = json.loads((ROOT / 'artifacts/design_packet.json').read_text())

    def stage(self, schema=HARNESS_SCHEMA):
        return run_stage(self.backend, 'E7X', self.base, self.packet, 'direct', 'r02', 'direct', 'instruction', schema, None,
                         self.rows.append)

    def test_valid_first_attempt(self):
        set_mode(self.binary, 'harness')
        parsed, attempts = self.stage()
        self.assertIsNotNone(parsed)
        self.assertEqual([r['status'] for r in self.rows], ['VALID'])

    def test_invalid_output_is_kept_and_replaced_once(self):
        set_mode(self.binary, 'invalid')
        parsed, attempts = self.stage()
        self.assertIsNone(parsed)
        self.assertEqual([(r['attempt_id'], r['status']) for r in self.rows], [('a1', 'DESIGN_INVALID'), ('a2', 'DESIGN_INVALID')])
        self.assertEqual(self.backend.attempts_used(), 2, 'at most one replacement per stage')
        for attempt in ['a1', 'a2']:
            self.assertTrue((self.base / 'tasks/direct-r02-direct' / attempt / 'result.json').exists())

    def test_word_limit_makes_an_otherwise_valid_harness_invalid(self):
        set_mode(self.binary, 'harness')
        parsed, _ = run_stage(self.backend, 'E9X', self.base, self.packet, 'meta', 'c01', 'compression', 'instruction',
                              HARNESS_SCHEMA, {'previous': True}, self.rows.append, max_words=3)
        self.assertIsNone(parsed)
        self.assertEqual([r['status'] for r in self.rows], ['DESIGN_INVALID', 'DESIGN_INVALID'])

    def test_stop_statuses_end_construction(self):
        set_mode(self.binary, 'usage')
        with self.assertRaises(Stop):
            self.stage()
        self.assertEqual(self.rows[-1]['status'], 'STOPPED_USAGE_LIMIT')
        self.assertEqual(self.backend.attempts_used(), 1)


if __name__ == '__main__':
    unittest.main()
