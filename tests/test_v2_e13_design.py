"""E13 (confirmatory) design: IDs, packets and prompts, construction (fake CLI), extraction and subset guards,
the analysis (C1-C5), and the pipeline. No model call; the held-out scenarios are never opened here."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_fakes import fake_codex, runtime_config, set_mode
import analyze_e12_v2 as e12
import analyze_e13_v2 as an
import analyze_v2
import build_e13_harnesses_v2 as build
from build_harness_repeats import Stop
import e13_ids_v2 as ids
import e13_subset_v2 as subset
import prepare_e13_v2 as prep
import run_e13_v2 as pipeline
from harness_lab.backend import digest
from harness_lab.backend_v2 import CodexBackendV2
from harness_lab.construction_v2 import harness_path
from harness_lab.protocol import create_freeze

E13 = 'E13-20261128-confirm'
BASE = ROOT / 'artifacts/experiments' / E13


class Ids(unittest.TestCase):
    def test_derivation_and_record(self):
        manifest = json.loads((ROOT / 'data/manifest.json').read_text())
        samples = json.loads((ROOT / ids.SAMPLES).read_text())
        got = ids.derive(manifest, samples)
        self.assertEqual(len(got), 225)
        self.assertEqual(got, sorted(got))
        self.assertFalse(set(got) & set(samples['option_A']['ids']))
        self.assertEqual(set(got) | set(samples['option_A']['ids']), set(manifest['heldout_ids']))
        prereg = json.loads((BASE / 'preregistration.json').read_text())
        self.assertEqual(prereg['data']['ids_sha256'], digest(got))
        self.assertNotIn('ids', prereg['data'], 'G8: the committed preregistration holds ID hashes only')
        if not (ROOT / ids.RECORD).exists():
            self.skipTest('the ID record is kept out of git; run scripts/e13_ids_v2.py to reproduce it')
        record = json.loads((ROOT / ids.RECORD).read_text())
        self.assertEqual((record['ids'], record['ids_sha256']), (got, digest(got)))
        self.assertEqual(subset.preregistered_ids(BASE), got)

    def test_wrong_test150_refuses(self):
        manifest = json.loads((ROOT / 'data/manifest.json').read_text())
        samples = json.loads((ROOT / ids.SAMPLES).read_text())
        samples['option_A']['ids'] = samples['option_A']['ids'][1:]
        with self.assertRaises(ValueError):
            ids.derive(manifest, samples)

    def test_never_opened_detects_directory_names(self):
        with tempfile.TemporaryDirectory() as temp:
            raw, repo = Path(temp) / 'raw', Path(temp) / 'repo'
            (repo / 'data').mkdir(parents=True)
            (raw / 'selected_scenarios_x/scenarios/alpha-T1-001').mkdir(parents=True)
            self.assertEqual(ids.never_opened(['beta-T1-001'], repo, raw), [])
            self.assertTrue(ids.never_opened(['alpha-T1-001'], repo, raw))
            (repo / 'data/x.jsonl').write_text(json.dumps({'id': 'beta-T1-001'}) + '\n')
            self.assertTrue(ids.never_opened(['beta-T1-001'], repo, raw))


class PacketsAndPlan(unittest.TestCase):
    def test_registry(self):
        for h in ['e13-f01', 'e13-f06', 'e13-n01', 'e13-n06']:
            self.assertEqual(harness_path(h), Path(f'artifacts/harnesses_v2/{h}.json'))
        for bad in ['e13-f07', 'e13-n00', 'e13-d01', 'e13-x01']:
            with self.assertRaises(ValueError):
                harness_path(bad)

    def test_abba_order(self):
        self.assertEqual(sorted(build.ORDER), sorted([f'f0{i}' for i in range(1, 7)] + [f'n0{i}' for i in range(1, 7)]))
        pos = {k: [i + 1 for i, r in enumerate(build.ORDER) if r[0] == k] for k in 'fn'}
        self.assertEqual(sum(pos['f']), sum(pos['n']))
        firsts = [build.ORDER[i][0] for i in range(0, 12, 2)]
        self.assertEqual(firsts.count('f'), 3)
        self.assertTrue(all({build.ORDER[i][0], build.ORDER[i + 1][0]} == {'f', 'n'} for i in range(0, 12, 2)))

    def test_real_packets_prompts_and_plan(self):
        packets = build.load_packets(ROOT, E13)
        full = json.loads((ROOT / 'artifacts/design_packet.json').read_text())
        self.assertEqual(packets['n']['sanitized_error_notes'], full['sanitized_error_notes'][1:])
        self.assertEqual(json.loads((BASE / 'construction_plan.json').read_text()), build.make_plan(E13))
        identity = json.loads((ROOT / 'artifacts/experiments/E12-20261128-hnote1/zero_call/prompt_identity.json').read_text())
        self.assertEqual(build.PROMPT_SHA256, {'f': identity['full_packet_prompt_sha256'], 'n': identity['e12_prompt_sha256']})
        for h, sha in build.CONTROLS.items():
            self.assertEqual(digest((ROOT / harness_path(h)).read_bytes()), sha)

    def test_preregistration_matches_code(self):
        prereg = json.loads((BASE / 'preregistration.json').read_text())
        self.assertEqual(prereg['construction']['order'], build.ORDER)
        self.assertEqual(prereg['evaluation']['order_seed'], build.EVALUATION['order_seed'])
        self.assertEqual(prereg['evaluation']['planned_generations_if_all_built'], 14 * 225)
        self.assertEqual((prereg['bootstrap']['seed'], prereg['bootstrap']['replicates']), (an.SEED, an.REPLICATES))
        self.assertEqual(prereg['subset']['rule_script_sha256'], subset.FROZEN_SCRIPT_SHA256)


class Construction(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / 'repo'
        self.base = self.repo / 'artifacts/experiments' / E13
        for rel in ['artifacts/design_packet.json', f'artifacts/experiments/{E13}/packet/design_packet_no_note1.json',
                    'configs/manual.json', 'artifacts/harnesses_v2/e11-manual-tp-conservative.json']:
            (self.repo / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, self.repo / rel)
        self.binary = fake_codex(Path(self.temp.name) / 'bin')
        self.backend = CodexBackendV2(runtime_config(self.binary, Path(self.temp.name) / 'raw'), Path(self.temp.name) / 'ledger.jsonl')
        self.freeze = self.base / 'freeze.json'
        create_freeze(self.freeze, [self.base / 'packet/design_packet_no_note1.json'], {})
        self.packets = build.load_packets(self.repo, E13)
        self.plan = build.make_plan(E13)
        self.rows = []

    def test_builds_all_in_abba_order_and_spec(self):
        set_mode(self.binary, 'harness')
        outcomes = build.construct(self.backend, E13, self.base, self.repo, self.packets, self.plan, self.rows.append, self.freeze)
        self.assertEqual([o['repeat_id'] for o in outcomes], build.ORDER)
        self.assertEqual([r['task_id'] for r in self.backend.ledger_rows()], [f'e13-{r}-draft' for r in build.ORDER])
        built = [o['harness_id'] for o in outcomes if o['status'] == 'VALID']
        spec = build.evaluation_spec(E13, built, self.repo)
        units = [u['harness'] for u in spec['unit_sets'][0]['units']]
        self.assertEqual(units, [f'e13-f0{i}' for i in range(1, 7)] + [f'e13-n0{i}' for i in range(1, 7)] + list(build.CONTROLS))
        self.assertEqual((spec['order_seed'], spec['unit_sets'][0]['split']), (2026112820, 'unused225'))
        prompts = {r['task_id']: r['prompt_sha256'] for r in self.rows}
        self.assertEqual(prompts['e13-f01-draft'], build.PROMPT_SHA256['f'])
        self.assertEqual(prompts['e13-n01-draft'], build.PROMPT_SHA256['n'])

    def test_control_hash_is_checked(self):
        (self.repo / 'configs/manual.json').write_text('{}')
        with self.assertRaises(ValueError):
            build.evaluation_spec(E13, ['e13-f01'], self.repo)

    def test_invalid_outputs_build_nothing(self):
        set_mode(self.binary, 'invalid')
        outcomes = build.construct(self.backend, E13, self.base, self.repo, self.packets, self.plan, self.rows.append, self.freeze)
        self.assertTrue(all(o['status'] == 'STAGE_FAILED' for o in outcomes))
        self.assertEqual(self.backend.attempts_used(), 24, 'one replacement per stage, no substitute')

    def test_stop_status_stops(self):
        set_mode(self.binary, 'usage')
        with self.assertRaises(Stop):
            build.construct(self.backend, E13, self.base, self.repo, self.packets, self.plan, self.rows.append, self.freeze)
        self.assertEqual(self.backend.attempts_used(), 1)

    def test_run_freeze_is_the_g8_freeze(self):
        self.assertEqual(build.RUN_FREEZE, 'freeze-g8.json')
        self.assertEqual(prep.RUN_FREEZE, build.RUN_FREEZE)
        self.assertEqual(subset.RUN_FREEZE, build.RUN_FREEZE)

    def test_freeze_is_checked_before_every_attempt(self):
        set_mode(self.binary, 'harness')
        with self.assertRaises(FileNotFoundError):
            build.construct(self.backend, E13, self.base, self.repo, self.packets, self.plan, self.rows.append,
                            self.base / 'freeze-missing.json')
        self.assertEqual(self.backend.attempts_used(), 0)


class Guards(unittest.TestCase):
    @unittest.skipUnless((ROOT / ids.RECORD).exists(), 'the ID record is kept out of git (scripts/e13_ids_v2.py)')
    def test_g8_approval_required(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            with self.assertRaises(SystemExit):
                build.require_g8_approval(base)
            (base / 'g8_decision.json').write_text(json.dumps({'approved': False}))
            with self.assertRaises(SystemExit):
                build.require_g8_approval(base)
            with self.assertRaises(SystemExit):
                prep.require_approval_and_ids(base)
            (base / 'g8_decision.json').write_text(json.dumps({'approved': True}))
            build.require_g8_approval(base)
            (base / 'preregistration.json').write_text(json.dumps({'data': {'ids_sha256': 'other'}}))
            with self.assertRaises(SystemExit):
                prep.require_approval_and_ids(base)
            shutil.copy2(BASE / 'preregistration.json', base / 'preregistration.json')
            self.assertEqual(len(prep.require_approval_and_ids(base)), 225)

    def test_pipeline_refuses_without_approval(self):
        if (BASE / 'g8_decision.json').exists():
            self.skipTest('G8 already approved')
        with mock.patch.object(sys, 'argv', ['run_e13_v2.py', '--experiment', E13]):
            with self.assertRaises(SystemExit):
                pipeline.main()

    def test_pipeline_steps(self):
        names = [n for n, _, _ in pipeline.steps(E13)]
        self.assertEqual(names, ['construction', 'principle', 'extraction', 'bytecode', 'subset', 'plan', 'freeze-eval',
                                 'evaluation', 'integrity', 'reconciliation', 'confirm'])
        self.assertTrue(all('E13A-20261128-confirm-analysis' in ' '.join(c) for n, c, _ in pipeline.steps(E13)
                            if n in ('principle', 'confirm')))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / f'artifacts/experiments/{E13}/integrity.json'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'problems': ['ledger rows (3162) do not match recorded attempts (3150)']}))
            self.assertTrue(pipeline.integrity_ok(temp, E13, 1))
            path.write_text(json.dumps({'problems': ['ledger rows (3162) do not match recorded attempts (3150)', '1 tool events']}))
            self.assertFalse(pipeline.integrity_ok(temp, E13, 1))


class Subset(unittest.TestCase):
    ROWS = [{'id': 'tower-castSpell-T1-001', 'requirements': 'The people involved are wizards, apprentices, and gargoyles. '
             'A wizard or an apprentice may cast spells only when the moon is full. A wizard must be able to cast spells.',
             'schema': 'ignored'},
            {'id': 'tower-castSpell-T1-002', 'requirements': 'The people involved are wizards and gargoyles. '
             'A wizard may cast spells. A wizard must be able to cast spells.', 'schema': 'ignored'}]

    def test_frozen_rule_is_unchanged(self):
        self.assertEqual(subset.check_rule_unchanged(ROOT), subset.FROZEN_SCRIPT_SHA256)

    def test_applies_the_rule_to_the_given_ids_only(self):
        summary, _ = subset.run(self.ROWS, ['tower-castSpell-T1-001', 'tower-castSpell-T1-002'])
        self.assertEqual(summary['subset_ids'], ['tower-castSpell-T1-001'])
        with self.assertRaises(SystemExit):
            subset.run(self.ROWS, ['tower-castSpell-T1-001'])


class C5(unittest.TestCase):
    def test_reduces_to_the_e12_table(self):
        for k in range(9):
            self.assertEqual(an.c5_verdict(k, 8, 8, 8), e12.table_verdict(k, 8), k)
        self.assertEqual([an.c5_verdict(k, 6, 6, 6) for k in range(7)], ['supported'] * 4 + ['inconclusive'] * 2 + [an.NOT_SUPPORTED_C5])

    def test_relative_to_f(self):
        self.assertEqual([an.c5_verdict(k, 6, 4, 6) for k in range(7)],
                         ['supported'] * 3 + ['inconclusive'] + [an.NOT_SUPPORTED_C5] * 3)
        self.assertEqual([an.c5_verdict(k, 6, 3, 6) for k in range(7)],
                         ['supported'] * 2 + ['inconclusive'] + [an.NOT_SUPPORTED_C5] * 4)
        for args in [(0, 0, 6, 6), (0, 6, 0, 0)]:
            self.assertEqual(an.c5_verdict(*args), 'not estimable')

    def test_g8_floor_rule(self):
        for k_f in (0, 1, 2):
            self.assertEqual({an.c5_verdict(k, 6, k_f, 6) for k in range(7)}, {'inconclusive'}, k_f)
        self.assertEqual(an.c5_verdict(0, 5, 1, 3), 'inconclusive')
        self.assertEqual(an.c5_verdict(0, 5, 2, 5), 'supported')


class Bootstrap(unittest.TestCase):
    def test_stratified_estimate_and_direction(self):
        parts = {'subset': list(range(0, 10)), 'rest': list(range(10, 30))}
        n_rows = [[1] * 10 + [i % 2 for i in range(20)] for _ in range(3)]
        f_rows = [[0] * 10 + [i % 2 for i in range(20)] for _ in range(3)]
        r = an.two_level_stratified(n_rows, f_rows, parts, repetitions=300, seed=1)
        self.assertAlmostEqual(r['subset']['estimate_pp'], 100.0)
        self.assertAlmostEqual(r['rest']['estimate_pp'], 0.0)
        self.assertAlmostEqual(r['difference']['estimate_pp'], 100.0)
        self.assertGreater(r['difference']['interval_pp'][0], 0)
        self.assertEqual(r, an.two_level_stratified(n_rows, f_rows, parts, repetitions=300, seed=1))
        with self.assertRaises(ValueError):
            an.two_level_stratified(n_rows, f_rows, {'subset': [], 'rest': list(range(30))}, repetitions=10)

    def test_confirm_end_to_end_on_synthetic_records(self):
        scenarios = [f's{i:02}' for i in range(30)]
        f = [f'e13-f0{i}' for i in range(1, 4)]
        n = [f'e13-n0{i}' for i in range(1, 4)]

        def outcome(h, i):
            if h in n or h == 'manual':
                ok = i % 3 != 0
            elif h in f:
                ok = i >= 10 and i % 3 != 0
            else:  # Manual + conservative block
                ok = i >= 10 and i % 3 != 0
            return {'score_status': 'PASS' if ok else 'SEMANTIC_FAIL', 'confirmed_overdeny': not ok, 'confirmed_overgrant': False}

        records = [{'scenario_id': s, 'harness': h, 'generation_run': 'g1', **outcome(h, i)}
                   for i, s in enumerate(scenarios) for h in [*f, *n, 'manual', an.TP]]
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp) / E13
            (base / 'subset').mkdir(parents=True)
            (base / 'spec.json').write_text(json.dumps({'methods': {'f': f, 'n': n}}))
            (base / 'subset/subset_rule_outputs.json').write_text(json.dumps({'subset_ids': scenarios[:10]}))
            principle = Path(temp) / 'principle.json'
            principle.write_text(json.dumps({'analysis': 'E13 C5 (principle presence)',
                                             'per_harness': {h: {'present': h in f} for h in f + n}}))
            with mock.patch.object(analyze_v2, 'load_records', return_value=(None, records)), \
                    mock.patch.object(an, 'preregistered_ids', return_value=scenarios), \
                    mock.patch.object(an, 'REPLICATES', 400):
                result = an.confirm(base, principle)
        p = result['predictions']
        self.assertEqual({k: p[k]['verdict'] for k in ('C1', 'C2', 'C3', 'C4')},
                         {'C1': 'supported', 'C2': 'supported', 'C3': 'supported', 'C4': 'supported'})
        self.assertEqual((result['subset_size'], result['rest_size']), (10, 20))
        self.assertIn('with_principle_minus_without_success', result['descriptive']['paired_scenario_contrasts'])


if __name__ == '__main__':
    unittest.main()
