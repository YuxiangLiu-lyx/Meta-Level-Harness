"""E12 (H-note1) design: packet without note 1, prompt identity, construction runner (fake CLI), primary statistics."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_fakes import fake_codex, runtime_config, set_mode
import analyze_e12_v2 as an
import build_e12_harnesses_v2 as build
from build_harness_repeats import Stop
import e12_packet_v2 as pk
from harness_lab.backend_v2 import CodexBackendV2
from harness_lab.construction_v2 import FIRST_INSTRUCTION, harness_path, stage_prompt
from harness_lab.protocol import create_freeze


class Packet(unittest.TestCase):
    def test_single_line_removal(self):
        self.assertEqual(pk.single_line_removal('a\nb\nc\n', 'a\nc\n'), (1, 'b\n'))
        for before, after in [('a\nb\n', 'a\nb\n'), ('a\nb\nc\n', 'x\nc\n'), ('a\nb\nc\nd\n', 'a\nd\n')]:
            with self.assertRaises(ValueError):
                pk.single_line_removal(before, after)

    def test_real_packet_and_prompt_identity(self):
        new_text, report = pk.check(ROOT)
        packet = json.loads((ROOT / 'artifacts/design_packet.json').read_text())
        new = json.loads(new_text)
        self.assertEqual(new['sanitized_error_notes'], packet['sanitized_error_notes'][1:])
        self.assertEqual({k: v for k, v in new.items() if k != 'sanitized_error_notes'},
                         {k: v for k, v in packet.items() if k != 'sanitized_error_notes'})
        self.assertEqual(report['remaining_notes'] if 'remaining_notes' in report else report['e12_packet']['remaining_notes'], 2)
        self.assertEqual(len(report['matches_recorded_prompts']), 9, '7 E7 refine drafts and 2 E7 direct stages')
        self.assertNotIn('organization-unit exception', stage_prompt(new, FIRST_INSTRUCTION))

    def test_registry(self):
        self.assertEqual(harness_path('e12-d01'), Path('artifacts/harnesses_v2/e12-d01.json'))
        for bad in ['e12-d09', 'e12-d00', 'e12-r01']:
            with self.assertRaises(ValueError):
                harness_path(bad)


class Construction(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / 'repo'
        self.base = self.repo / 'artifacts/experiments/E12X'
        (self.base / 'zero_call').mkdir(parents=True)
        new_text, identity = pk.check(ROOT)
        (self.base / 'packet').mkdir()
        (self.base / 'packet/design_packet_no_note1.json').write_text(new_text)
        identity['e12_packet']['path'] = 'artifacts/experiments/E12X/packet/design_packet_no_note1.json'
        (self.base / 'zero_call/prompt_identity.json').write_text(json.dumps(identity))
        self.binary = fake_codex(Path(self.temp.name) / 'bin')
        self.backend = CodexBackendV2(runtime_config(self.binary, Path(self.temp.name) / 'raw'), Path(self.temp.name) / 'ledger.jsonl')
        create_freeze(self.base / 'freeze.json', [self.base / 'packet/design_packet_no_note1.json'], {})
        self.packet, identity = build.load_packet(self.repo, self.base)
        self.plan = build.make_plan('E12X', identity)
        self.rows = []

    def test_plan(self):
        self.assertEqual([t['task_id'] for t in self.plan['tasks']], [f'e12-d0{i}-draft' for i in range(1, 9)])
        self.assertEqual(self.plan['prompt_sha256'], json.loads((self.base / 'zero_call/prompt_identity.json').read_text())['e12_prompt_sha256'])

    def test_builds_all_harnesses_and_spec(self):
        set_mode(self.binary, 'harness')
        outcomes = build.construct(self.backend, 'E12X', self.base, self.repo, self.packet, self.plan, self.rows.append)
        built = [o['harness_id'] for o in outcomes if o['status'] == 'VALID']
        self.assertEqual(built, [f'e12-d0{i}' for i in range(1, 9)])
        self.assertTrue(all((self.repo / harness_path(h)).exists() for h in built))
        self.assertEqual(self.backend.attempts_used(), 8)
        spec = build.evaluation_spec('E12X', built, self.plan['evaluation'], build.CONTROLS)
        self.assertEqual([u['harness'] for u in spec['unit_sets'][0]['units']], built + build.CONTROLS)
        self.assertEqual(build.CONTROLS, ['direct-r01', 'direct-r02', 'direct-r03', 'manual'])
        self.assertEqual(spec['same_batch_controls'], build.CONTROLS)
        self.assertEqual(spec['order_seed'], 2026112812)
        with self.assertRaises(ValueError):
            build.evaluation_spec('E12X', ['manual'], self.plan['evaluation'], build.CONTROLS)

    def test_named_freeze_is_checked_before_every_attempt(self):
        set_mode(self.binary, 'harness')
        with self.assertRaises(FileNotFoundError):
            build.construct(self.backend, 'E12X', self.base, self.repo, self.packet, self.plan, self.rows.append,
                            freeze=self.base / 'freeze-g6.json')
        self.assertEqual(self.backend.attempts_used(), 0)
        create_freeze(self.base / 'freeze-g6.json', [self.base / 'packet/design_packet_no_note1.json'], {})
        outcomes = build.construct(self.backend, 'E12X', self.base, self.repo, self.packet, self.plan, self.rows.append,
                                   freeze=self.base / 'freeze-g6.json')
        self.assertEqual(len(outcomes), 8)

    def test_controls_must_match_the_amendment(self):
        (self.base / 'preregistration_g6_amendment.json').write_text(json.dumps({'secondary': {'same_batch_controls': build.CONTROLS}}))
        build.check_controls(self.base)
        (self.base / 'preregistration_g6_amendment.json').write_text(json.dumps({'secondary': {'same_batch_controls': ['manual']}}))
        with self.assertRaises(SystemExit):
            build.check_controls(self.base)

    def test_real_amendment_lists_the_controls(self):
        amendment = ROOT / 'artifacts/experiments/E12-20261128-hnote1/preregistration_g6_amendment.json'
        self.assertEqual(json.loads(amendment.read_text())['secondary']['same_batch_controls'], build.CONTROLS)
        self.assertEqual(build.CONTROLS, an.CONTROLS)

    def test_invalid_outputs_build_nothing(self):
        set_mode(self.binary, 'invalid')
        outcomes = build.construct(self.backend, 'E12X', self.base, self.repo, self.packet, self.plan, self.rows.append)
        self.assertTrue(all(o['status'] == 'STAGE_FAILED' for o in outcomes))
        self.assertEqual(self.backend.attempts_used(), 16, 'one replacement per stage, no substitute')

    def test_stop_status_stops(self):
        set_mode(self.binary, 'usage')
        with self.assertRaises(Stop):
            build.construct(self.backend, 'E12X', self.base, self.repo, self.packet, self.plan, self.rows.append)
        self.assertEqual(self.backend.attempts_used(), 1)


class Statistics(unittest.TestCase):
    def test_newcombe_published_example(self):
        d, (lo, hi) = an.newcombe(56, 70, 48, 80)  # Newcombe (1998), method 10: 0.0524 to 0.3339
        self.assertAlmostEqual(d, 0.2)
        self.assertAlmostEqual(lo, 0.0524, places=4)
        self.assertAlmostEqual(hi, 0.3339, places=4)

    def test_verdict_and_fisher(self):
        self.assertEqual(an.verdict(an.newcombe(0, 8, 8, 8)[1]), 'supported')
        self.assertEqual(an.verdict(an.newcombe(8, 8, 8, 8)[1]), 'inconclusive')
        self.assertAlmostEqual(an.fisher_one_sided_less(0, 8, 8, 8), 1 / 12870)
        self.assertAlmostEqual(an.fisher_one_sided_less(8, 8, 8, 8), 1.0)

    def test_g6_decision_table(self):
        table = {k: an.table_verdict(k, 8) for k in range(9)}
        self.assertEqual([k for k, v in table.items() if v == 'supported'], [0, 1, 2, 3, 4])
        self.assertEqual([k for k, v in table.items() if v == 'inconclusive'], [5, 6])
        self.assertEqual([k for k, v in table.items() if v == an.NOT_SUPPORTED], [7, 8])
        self.assertTrue(an.NOT_SUPPORTED.startswith('not supported'))
        self.assertEqual([an.table_verdict(k, 7) for k in (3, 4, 6, 7)], ['supported', 'inconclusive', 'inconclusive', an.NOT_SUPPORTED])
        self.assertEqual([an.table_verdict(k, 6) for k in (3, 4, 5, 6)], ['supported', 'inconclusive', 'inconclusive', an.NOT_SUPPORTED])
        self.assertEqual(an.table_verdict(0, 0), 'not estimable')

    def test_secondary_effect_weights(self):
        units = [f'e12-d0{i}' for i in range(1, 9)]
        present = {h: i % 2 == 0 for i, h in enumerate(units)}
        effects = an.secondary_effects(units, present, e10_automatic=['meta-r01', 'refine-r01'])
        for name, weights in effects.items():
            if name.startswith('e12_') or name.startswith('same_batch_'):
                self.assertAlmostEqual(sum(weights.values()), 0.0, msg=name)
        direct = effects['e12_mean_minus_same_batch_direct_mean']
        self.assertEqual({u for u, w in direct.items() if w < 0}, {('E12', h) for h in an.DIRECT})
        self.assertAlmostEqual(direct[('E12', 'direct-r01')], -1 / 3)
        self.assertEqual(effects['e12_mean_minus_same_batch_manual'][('E12', 'manual')], -1)
        self.assertNotIn(('E12', 'manual'), effects['e12_mean_minus_e10_manual'])
        self.assertIn('e12_with_principle_minus_without', effects)
        self.assertNotIn('e12_with_principle_minus_without', an.secondary_effects(units, {h: True for h in units}))


if __name__ == '__main__':
    unittest.main()
