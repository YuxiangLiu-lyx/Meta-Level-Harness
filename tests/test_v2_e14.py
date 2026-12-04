"""E14 (Direct r01-r08 from the Refine drafts): registry, draft identity, plan, preregistration, and the analysis on
synthetic outcomes. No model call."""
import json
from pathlib import Path
import random
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import analyze_e14_v2 as an
import analyze_v2
import e14_drafts_v2 as drafts
from harness_lab.analysis_v2 import two_level_bootstrap
from harness_lab.backend import digest
from harness_lab.construction_v2 import harness_path
from harness_lab.protocol import parse_json
from harness_lab.runner_v2 import build_plan

E14 = 'E14-20261203-direct8'
BASE = ROOT / 'artifacts/experiments' / E14


class Registry(unittest.TestCase):
    def test_e14_ids(self):
        for h in ['e14-draft-r01', 'e14-draft-r08']:
            self.assertEqual(harness_path(h), Path(f'artifacts/harnesses_v2/{h}.json'))
        for bad in ['e14-draft-r00', 'e14-draft-r09', 'e14-direct-r01', 'e14-draft-01']:
            with self.assertRaises(ValueError):
                harness_path(bad)

    def test_earlier_ids_unchanged(self):
        expected = {'direct-r01': 'artifacts/harnesses/direct.json', 'refine-r01': 'artifacts/harnesses/refine.json',
                    'refine-r08': 'artifacts/harnesses_v2/refine-r08.json', 'manual': 'configs/manual.json',
                    'meta-compressed': 'artifacts/harnesses_v2/meta-compressed.json',
                    'e13-n06': 'artifacts/harnesses_v2/e13-n06.json', 'e12-d01': 'artifacts/harnesses_v2/e12-d01.json'}
        for h, path in expected.items():
            self.assertEqual(harness_path(h), Path(path))


class Drafts(unittest.TestCase):
    def test_saved_files_are_the_draft_outputs(self):
        record = json.loads((BASE / 'zero_call/draft_identity.json').read_text())
        self.assertEqual(sorted(record['drafts']), an.DIRECT)
        for h, info in record['drafts'].items():
            _, draft_dir, _, _ = drafts.sources(info['repeat'])
            result = json.loads((ROOT / draft_dir / 'result.json').read_text())
            path = ROOT / harness_path(h)
            self.assertEqual(json.loads(path.read_text()), parse_json(result['final_response']))
            self.assertEqual(digest(path.read_bytes()), info['harness_file']['sha256'])
            self.assertEqual(info['prompt_sha256'], record['direct_prompt_sha256'])
        self.assertEqual({info['construction_batch'] for info in record['drafts'].values()}, {'E3', 'E7'})
        self.assertEqual(record['drafts']['e14-draft-r01']['construction_batch'], 'E3')

    def test_identity_check_reproduces(self):
        raw_root = Path(json.loads((ROOT / 'configs/runtime_v2.json').read_text())['raw_root'])
        if not raw_root.exists():
            self.skipTest('the external raw store is not available')
        record, parsed = drafts.check(ROOT)
        saved = json.loads((BASE / 'zero_call/draft_identity.json').read_text())
        for info in saved['drafts'].values():
            info.pop('harness_file')
        self.assertEqual(record, saved)
        self.assertEqual(sorted(parsed), an.DIRECT)

    def test_a_changed_direct_prompt_refuses(self):
        real = drafts.load_stage

        def altered(repo, rel):
            inp, res = real(repo, rel)
            if rel.endswith('direct-r03-direct/a1'):
                inp = {**inp, 'prompt': inp['prompt'] + ' '}
            return inp, res
        with mock.patch.object(drafts, 'load_stage', altered), self.assertRaises(ValueError) as caught:
            drafts.check(ROOT, raw_root='/nonexistent-raw-root')
        self.assertIn('prompt differs from the Direct prompt in ' + drafts.E7 + '/tasks/direct-r03-direct/a1', str(caught.exception))
        self.assertIn('Direct prompt differs from the reconstruction', str(caught.exception))

    def test_write_never_overwrites(self):
        with self.assertRaises(SystemExit):
            drafts.write(BASE, {'drafts': {}}, {'e14-draft-r01': {}})


class Plan(unittest.TestCase):
    def test_plan_from_spec(self):
        spec = json.loads((BASE / 'spec.json').read_text())
        plan = json.loads((BASE / 'plan.json').read_text())
        samples = json.loads((ROOT / 'data/test_samples_v2.json').read_text())
        rebuilt = build_plan(E14, spec['unit_sets'], {'option_A': samples['option_A']['ids']}, spec['order_seed'])
        self.assertEqual(rebuilt['plan_sha256'], plan['plan_sha256'])
        self.assertEqual(plan['planned_generations'], 9 * 150)
        self.assertEqual([u['harness'] for u in spec['unit_sets'][0]['units']], [*an.DIRECT, an.MANUAL])
        self.assertEqual(digest(sorted(plan['scenario_permutation'])), an.OPTION_A_IDS_SHA256)
        for h, info in plan['harness_files'].items():
            self.assertEqual(digest((ROOT / info['path']).read_bytes()), info['sha256'])

    def test_preregistration_matches_code(self):
        prereg = json.loads((BASE / 'preregistration.json').read_text())
        plan = json.loads((BASE / 'plan.json').read_text())
        self.assertEqual((prereg['bootstrap']['seed'], prereg['bootstrap']['replicates']), (an.SEED, an.REPLICATES))
        self.assertEqual(prereg['evaluation']['units'], [*an.DIRECT, an.MANUAL])
        self.assertEqual((prereg['evaluation']['order_seed'], prereg['evaluation']['plan_sha256']),
                         (plan['order_seed'], plan['plan_sha256']))
        self.assertEqual(prereg['evaluation']['generations'], 1350)
        frozen = json.loads((BASE / 'freeze.json').read_text())
        self.assertEqual(prereg['budget']['cap_after'], frozen['metadata']['attempt_cap'], 'the cap in force at the E14 freeze')
        self.assertEqual(prereg['budget']['ledger_at_freeze'] + prereg['budget']['planned_generations']
                         + prereg['budget']['margin_for_retries'], prereg['budget']['cap_after'])
        scan = json.loads((BASE / 'plan_executability_scan.json').read_text())
        self.assertTrue(scan['passed'])
        self.assertEqual(scan['scenarios_scanned'], 150)

    def test_inputs_check(self):
        _, scenarios, subset_ids = an.check_inputs(BASE)
        self.assertEqual((len(scenarios), len(subset_ids)), (150, 37))


class AnchoredBootstrap(unittest.TestCase):
    def test_estimates_and_identity(self):
        rng = random.Random(1)
        rows = [[rng.randrange(2) for _ in range(40)] for _ in range(4)]
        anchor = [rng.randrange(2) for _ in range(40)]
        out = an.anchored_bootstrap([('a', rows, anchor), ('b', rows, anchor)], repetitions=300, seed=5)
        self.assertAlmostEqual(out['a']['estimate_pp'], 100 * (sum(map(sum, rows)) / 160 - sum(anchor) / 40))
        self.assertEqual(out['a_minus_b']['estimate_pp'], 0)
        self.assertLessEqual(out['a']['interval_pp'][0], out['a']['interval_pp'][1])
        again = an.anchored_bootstrap([('a', rows, anchor), ('b', rows, anchor)], repetitions=300, seed=5)
        self.assertEqual(out, again)

    def test_anchor_equal_to_single_row_gives_zero(self):
        row = [1, 0, 1, 1, 0, 0, 1, 0]
        out = an.anchored_bootstrap([('x', [row], row)], repetitions=200, seed=3)
        self.assertEqual(out['x'], {'estimate_pp': 0.0, 'interval_pp': [0.0, 0.0]})

    def test_rejects_ragged_rows(self):
        with self.assertRaises(ValueError):
            an.anchored_bootstrap([('x', [[1, 0]], [1, 0, 1])], repetitions=10)


def synthetic_records(units, scenarios, pass_rate, seed):
    rng = random.Random(seed)
    records = []
    for h in units:
        for sid in scenarios:
            ok = rng.random() < pass_rate[h]
            records.append({'harness': h, 'generation_run': 'g1', 'scenario_id': sid,
                            'score_status': 'PASS' if ok else 'SEMANTIC_FAIL',
                            'confirmed_overdeny': (not ok) and rng.random() < 0.5,
                            'confirmed_overgrant': (not ok) and rng.random() < 0.3})
    return records


class Analysis(unittest.TestCase):
    def run_analysis(self, direct_rate, manual_rate):
        plan = json.loads((BASE / 'plan.json').read_text())
        scenarios = sorted(plan['scenario_permutation'])
        data = {
            E14: synthetic_records([*an.DIRECT, an.MANUAL], scenarios, {**{h: direct_rate for h in an.DIRECT}, an.MANUAL: manual_rate}, 1),
            an.E10: synthetic_records([*an.META, *an.REFINE, an.MANUAL], scenarios,
                                      {**{h: 0.3 for h in an.META + an.REFINE}, an.MANUAL: 0.37}, 2),
            an.E11: synthetic_records([an.MANUAL], scenarios, {an.MANUAL: 0.37}, 3),
            an.E12: synthetic_records([*an.E12_DIRECT, an.MANUAL], scenarios, {**{h: 0.3 for h in an.E12_DIRECT}, an.MANUAL: 0.37}, 4),
        }
        with mock.patch.object(analyze_v2, 'load_records', lambda e: (None, data[e])), mock.patch.object(an, 'REPLICATES', 300):
            return an.analyze(E14)

    def test_verdicts_follow_the_interval(self):
        low = self.run_analysis(0.05, 0.9)
        self.assertEqual(low['predictions']['P1']['verdict'], 'supported')
        high = self.run_analysis(0.9, 0.05)
        self.assertEqual(high['predictions']['P1']['verdict'], 'not supported')

    def test_output_structure(self):
        out = self.run_analysis(0.3, 0.37)
        p1 = out['predictions']['P1']
        self.assertEqual((out['scenarios'], out['subset_size'], out['rest_size']), (150, 37, 113))
        self.assertIn(p1['verdict'], {'supported', 'not supported', 'inconclusive'})
        self.assertEqual(p1['harnesses'], {'Direct': 8, 'Manual': 1})
        p2 = out['descriptive']['P2_cross_batch_anchored']['success']
        self.assertEqual(set(p2), {'direct_minus_manual_E14', 'meta_minus_manual_E10', 'refine_minus_manual_E10',
                                   'e12_direct_r01_r03_minus_manual_E12', 'direct_minus_manual_E14_minus_meta_minus_manual_E10',
                                   'direct_minus_manual_E14_minus_refine_minus_manual_E10',
                                   'direct_minus_manual_E14_minus_e12_direct_r01_r03_minus_manual_E12'})
        self.assertAlmostEqual(p2['direct_minus_manual_E14']['estimate_pp'], p1['estimate_pp'])
        self.assertEqual(sorted(out['descriptive']['per_harness']), an.DIRECT)
        self.assertTrue(all(v['principle_present_e12_rule'] for v in out['descriptive']['per_harness'].values()))
        self.assertEqual(set(out['unit_rates']), {*an.DIRECT, an.MANUAL})
        self.assertEqual(set(out['descriptive']['manual_across_batches']['rates_pct']), {'E10', 'E11', 'E12', 'E14'})

    def test_p1_uses_the_e10_procedure(self):
        rng = random.Random(9)
        direct = [[rng.randrange(2) for _ in range(30)] for _ in range(8)]
        manual = [rng.randrange(2) for _ in range(30)]
        b = two_level_bootstrap(direct, [manual], repetitions=200, seed=an.SEED)
        self.assertAlmostEqual(b['estimate_pp'], 100 * (sum(map(sum, direct)) / 240 - sum(manual) / 30))

    def test_unresolved_outcome_stops(self):
        plan = json.loads((BASE / 'plan.json').read_text())
        scenarios = sorted(plan['scenario_permutation'])
        records = synthetic_records([*an.DIRECT, an.MANUAL], scenarios, {**{h: 0.3 for h in an.DIRECT}, an.MANUAL: 0.4}, 1)
        records[0]['score_status'] = 'EVALUATION_UNRESOLVED'
        with mock.patch.object(analyze_v2, 'load_records', lambda e: (None, records)), self.assertRaises(ValueError):
            an.analyze(E14)


if __name__ == '__main__':
    unittest.main()


E14R = 'E14R-20261203-direct8'
BASE_R = ROOT / 'artifacts/experiments' / E14R


class Rerun(unittest.TestCase):
    """E14R reruns the frozen E14 plan, predictions, and analysis from the start; only the ID and the 429 rule differ."""

    def test_same_plan_spec_and_identity_record(self):
        e, r = (json.loads((b / 'plan.json').read_text()) for b in (BASE, BASE_R))
        self.assertEqual((r['experiment_id'], r['entries'], r['plan_sha256']), (E14R, e['entries'], e['plan_sha256']))
        for key in ['scenario_permutation', 'order_seed', 'harness_files', 'data_files', 'public_instructions_sha256']:
            self.assertEqual(r[key], e[key], key)
        es, rs = (json.loads((b / 'spec.json').read_text()) for b in (BASE, BASE_R))
        self.assertEqual({k: v for k, v in rs.items() if k not in ('experiment_id', 'status')},
                         {k: v for k, v in es.items() if k not in ('experiment_id', 'status')})
        self.assertEqual((BASE_R / 'zero_call/draft_identity.json').read_bytes(), (BASE / 'zero_call/draft_identity.json').read_bytes())
        _, scenarios, subset_ids = an.check_inputs(BASE_R)
        self.assertEqual((len(scenarios), len(subset_ids)), (150, 37))

    def test_preregistration_inherits_e14(self):
        prereg = json.loads((BASE_R / 'preregistration.json').read_text())
        for kind, name in [('preregistration_md', 'preregistration.md'), ('preregistration_json', 'preregistration.json')]:
            self.assertEqual(prereg['inherits'][kind]['sha256'], digest((BASE / name).read_bytes()))
        frozen_e14 = json.loads((BASE / 'freeze.json').read_text())['files']
        self.assertEqual(prereg['identical_to_E14']['analysis_script']['sha256'], frozen_e14['scripts/analyze_e14_v2.py'])
        self.assertEqual(digest((ROOT / 'scripts/analyze_e14_v2.py').read_bytes()), frozen_e14['scripts/analyze_e14_v2.py'])
        runtime = json.loads((ROOT / 'configs/runtime_v2.json').read_text())
        budget = prereg['budget']
        self.assertEqual(budget['cap_after'], runtime['max_attempts'])
        self.assertEqual(budget['ledger_at_freeze'] + budget['smoke'] + budget['planned_generations'] + budget['margin_for_retries'],
                         budget['cap_after'])
        self.assertEqual(prereg['rate_limit_rule']['waits_seconds'], runtime['rate_limit_retry_waits_seconds'])

    def test_e14_is_marked_aborted(self):
        record = json.loads((BASE / 'aborted.json').read_text())
        self.assertEqual(record['run']['reason'], 'USAGE_LIMIT')
        self.assertEqual((record['run']['new_attempts'], record['run']['completed_entries']), (6, 5))
