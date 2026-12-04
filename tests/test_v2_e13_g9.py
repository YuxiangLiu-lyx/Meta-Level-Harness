"""E13 under deviation E13-D1 (one unresolved scenario excluded): primary analysis, the all-225 sensitivity
check (S225), and ledger reconciliation."""
import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import analyze_e11_v2 as e11
import analyze_e13_g9_v2 as g9
import analyze_e13_v2 as frozen
import reconcile_e13_g9_v2 as rc

E13 = ROOT / 'artifacts/experiments/E13-20261128-confirm'
E13_PRINCIPLE = ROOT / 'artifacts/experiments/E13A-20261128-confirm-analysis/principle/results.json'
RAW = Path(json.loads((ROOT / 'configs/runtime_v2.json').read_text())['raw_root'])
METHODS = {'f': ['e13-f01', 'e13-f02', 'e13-f03'], 'n': ['e13-n01', 'e13-n02', 'e13-n03']}
UNITS = [*METHODS['f'], *METHODS['n'], 'manual', 'e11-manual-tp-conservative']
PRESENT = {h: {'present': h != 'e13-n02'} for h in [*METHODS['f'], *METHODS['n']]}


def synthetic(scenarios=10, seed=7, unresolved=()):
    rng = random.Random(seed)
    sids = [f'domain_x-act-T3-{i:03}' for i in range(scenarios)]
    records = []
    for h in UNITS:
        for s in sids:
            status = 'EVALUATION_UNRESOLVED' if s in unresolved else rng.choice(['PASS', 'PASS', 'SEMANTIC_FAIL', 'SCHEMA_FAIL'])
            records.append({'harness': h, 'generation_run': 'g1', 'scenario_id': s, 'task_id': f'{h}-g1-{s}',
                            'score_status': status,
                            'confirmed_overdeny': status == 'SEMANTIC_FAIL' and rng.random() < 0.7,
                            'confirmed_overgrant': status == 'SEMANTIC_FAIL' and rng.random() < 0.3})
    return sids, records


class CoreEqualsFrozenConfirm(unittest.TestCase):
    def test_core_is_the_frozen_confirm_body(self):
        sids, records = synthetic()
        subset = sids[:4]
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp) / 'E13-x'
            (base / 'subset').mkdir(parents=True)
            (base / 'spec.json').write_text(json.dumps({'methods': METHODS}))
            (base / 'subset/subset_rule_outputs.json').write_text(json.dumps({'subset_ids': subset}))
            principle = Path(temp) / 'principle.json'
            principle.write_text(json.dumps({'analysis': 'E13 C5 (principle presence)', 'per_harness': PRESENT}))
            with mock.patch.object(frozen, 'REPLICATES', 300), \
                    mock.patch.object(frozen.analyze_v2, 'load_records', return_value=(None, records)), \
                    mock.patch.object(frozen, 'preregistered_ids', return_value=sids):
                expected = frozen.confirm(base, principle)
                rows = e11.indicator_rows(records, sorted(sids), frozen.EXPERIMENT_KEY)
                got = g9.core(rows, sorted(sids), subset, METHODS, PRESENT)
        self.assertEqual(set(got), set(expected) - {'analysis', 'status', 'experiment'})
        for key in got:
            self.assertEqual(got[key], expected[key], key)


class SplitRecords(unittest.TestCase):
    def test_drops_exactly_the_unresolved_excluded_scenario(self):
        sids, records = synthetic(unresolved=('domain_x-act-T3-002',))
        kept, dropped = g9.split_records(records, len(UNITS), excluded=('domain_x-act-T3-002',))
        self.assertEqual(len(dropped), len(UNITS))
        self.assertEqual(len(kept), len(records) - len(UNITS))
        self.assertNotIn('domain_x-act-T3-002', {r['scenario_id'] for r in kept})

    def test_refuses_a_resolved_record_in_the_excluded_scenario(self):
        sids, records = synthetic(unresolved=('domain_x-act-T3-002',))
        next(r for r in records if r['scenario_id'] == 'domain_x-act-T3-002')['score_status'] = 'PASS'
        with self.assertRaises(ValueError):
            g9.split_records(records, len(UNITS), excluded=('domain_x-act-T3-002',))

    def test_refuses_a_missing_unit(self):
        sids, records = synthetic(unresolved=('domain_x-act-T3-002',))
        records.remove(next(r for r in records if r['scenario_id'] == 'domain_x-act-T3-002'))
        with self.assertRaises(ValueError):
            g9.split_records(records, len(UNITS), excluded=('domain_x-act-T3-002',))

    def test_unresolved_elsewhere_still_stops(self):
        sids, records = synthetic(unresolved=('domain_x-act-T3-002', 'domain_x-act-T3-005'))
        kept, _ = g9.split_records(records, len(UNITS), excluded=('domain_x-act-T3-002',))
        with self.assertRaises(ValueError):
            e11.indicator_rows(kept, sorted({r['scenario_id'] for r in kept}), frozen.EXPERIMENT_KEY)


class Sensitivity(unittest.TestCase):
    def check(self, excluded, subset_full):
        sids, records = synthetic(scenarios=12, unresolved=(excluded,))
        kept, _ = g9.split_records(records, len(UNITS), excluded=(excluded,))
        scenarios = sorted(set(sids) - {excluded})
        rows = e11.indicator_rows(kept, scenarios, frozen.EXPERIMENT_KEY)
        with mock.patch.object(frozen, 'REPLICATES', 200):
            primary = g9.core(rows, scenarios, [s for s in subset_full if s != excluded], METHODS, PRESENT)
            s225 = g9.sensitivity(rows, scenarios, subset_full, METHODS, primary, excluded=(excluded,))
        self.assertTrue(all(s225['identities_checked'].values()))
        self.assertEqual(s225['scenarios'], 12)
        for unit, rates in s225['unit_success_rates_pct'].items():
            self.assertAlmostEqual(rates['all'], primary['unit_rates'][unit]['all']['success_rate_pct'] * 11 / 12)
        return s225

    def test_excluded_in_subset(self):
        s225 = self.check('domain_x-act-T3-001', ['domain_x-act-T3-000', 'domain_x-act-T3-001', 'domain_x-act-T3-004'])
        self.assertEqual((s225['subset_size'], s225['rest_size']), (3, 9))

    def test_excluded_in_rest(self):
        s225 = self.check('domain_x-act-T3-007', ['domain_x-act-T3-000', 'domain_x-act-T3-001', 'domain_x-act-T3-004'])
        self.assertEqual((s225['subset_size'], s225['rest_size']), (3, 9))


class OverdenyOnSubset(unittest.TestCase):
    def test_rates_and_groups(self):
        sids, records = synthetic()
        rows = e11.indicator_rows(records, sorted(sids), frozen.EXPERIMENT_KEY)
        subset = sorted(sids)[:5]
        with mock.patch.object(frozen, 'REPLICATES', 200):
            out = g9.n_overdeny_on_subset(rows, sorted(sids), subset, METHODS, PRESENT)
        self.assertEqual(out['without_principle'], ['e13-n02'])
        expected = {h: 100 * sum(rows[('E13', h)]['overdeny'][:5]) / 5 for h in METHODS['n']}
        self.assertEqual(out['per_harness_overdeny_pct'], expected)
        self.assertAlmostEqual(out['with_minus_without']['estimate_pp'],
                               (expected['e13-n01'] + expected['e13-n03']) / 2 - expected['e13-n02'])


@unittest.skipUnless((E13 / g9.DEVIATION).exists(), 'E13 deviation record not present')
class PinnedRecords(unittest.TestCase):
    def test_deviation_is_pinned(self):
        deviation = g9.check_deviation(E13)
        self.assertEqual(deviation['deviation']['excluded_scenarios'], list(g9.EXCLUDED))
        self.assertEqual((deviation['deviation']['subset_primary'], deviation['deviation']['rest_primary']), (52, 172))

    @unittest.skipUnless(E13_PRINCIPLE.exists() and (ROOT / g9.E12_PRINCIPLE).exists(), 'principle results not present')
    def test_pooled_principle_table(self):
        table = g9.principle_table(json.loads((ROOT / g9.E12_PRINCIPLE).read_text()), json.loads(E13_PRINCIPLE.read_text()))
        self.assertEqual((table['E12']['n'], table['E12']['f']), ([3, 8], [8, 8]))
        self.assertEqual((table['E13']['n'], table['E13']['f']), ([5, 6], [6, 6]))
        self.assertEqual((table['pooled']['n'], table['pooled']['f']), ([8, 14], [14, 14]))


@unittest.skipUnless((E13 / 'integrity.json').exists() and (E13 / g9.DEVIATION).exists()
                     and (RAW / 'verifier_v2/E13-20261128-confirm').exists() and (ROOT / rc.DATA_MANIFEST).exists(),
                     'E13 run records, data manifest, or raw store not present')
class Reconcile(unittest.TestCase):
    def test_e13_reconciles_under_the_deviation(self):
        report = rc.reconcile('E13-20261128-confirm', E13 / 'integrity.json')
        self.assertTrue(report['passed'], report['problems'])
        self.assertEqual(report['excluded_units'], 14)
        self.assertEqual((report['evaluation_attempts'], report['construction_attempts']), (3153, 12))
        self.assertEqual(report['ledger_rows_for_experiment'], 3165)

    def tampered(self, change):
        integrity = json.loads((E13 / 'integrity.json').read_text())
        change(integrity)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'integrity.json'
            path.write_text(json.dumps(integrity))
            return rc.reconcile('E13-20261128-confirm', path)

    def test_an_extra_problem_fails(self):
        self.assertFalse(self.tampered(lambda d: d['problems'].append('1 tool events'))['passed'])

    def test_a_missing_unresolved_line_fails(self):
        self.assertFalse(self.tampered(lambda d: d['problems'].pop(0))['passed'])

    def test_an_unresolved_count_outside_the_scenario_fails(self):
        self.assertFalse(self.tampered(lambda d: d.update(unresolved_evaluations=15))['passed'])


if __name__ == '__main__':
    unittest.main()
