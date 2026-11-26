"""Protocol v2 preregistered analysis on simulated data."""
import math
import random
import statistics
import unittest

from harness_lab.analysis_v2 import (IncompleteData, decide, family_exposure, outcome_matrix, quantile, select_compression_source,
                                     sigma_h, sigma_h_bootstrap, two_level_bootstrap, variance_components)

META = [(f'meta-r{i:02}', 'g1') for i in range(1, 5)]
REFINE = [(f'refine-r{i:02}', 'g1') for i in range(1, 5)]
MPAIR = [('meta-r01', 'g1'), ('meta-r01', 'g2')]
RPAIR = [('refine-r01', 'g1'), ('refine-r01', 'g2')]


def simulate(harness_sd, n=100, seed=3, base=0.5):
    """Each harness has a latent rate base + N(0, harness_sd); each run draws scenario outcomes."""
    rng = random.Random(seed)
    latent = {u[0]: min(0.95, max(0.05, base + rng.gauss(0, harness_sd))) for u in META + REFINE}
    difficulty = [rng.gauss(0, 1) for _ in range(n)]

    def run(p):
        return [int(rng.random() < 1 / (1 + math.exp(-(math.log(p / (1 - p)) - 0.5 * d)))) for d in difficulty]
    matrix = {u: run(latent[u[0]]) for u in META + REFINE}
    matrix[MPAIR[1]] = run(latent['meta-r01'])
    matrix[RPAIR[1]] = run(latent['refine-r01'])
    return matrix


class VarianceComponents(unittest.TestCase):
    def test_formulas_on_exact_rates(self):
        c = variance_components({'Meta': [0.5, 0.6, 0.4, 0.5], 'Refine': [0.5, 0.5, 0.5, 0.5]},
                                {'Meta': (0.5, 0.48), 'Refine': (0.5, 0.52)})
        self.assertAlmostEqual(c['S2']['Meta'], statistics.variance([0.5, 0.6, 0.4, 0.5]))
        self.assertAlmostEqual(c['S2']['Refine'], 0.0)
        self.assertAlmostEqual(c['V_gen'], ((0.02 ** 2) / 2 + (0.02 ** 2) / 2) / 2)
        expected = 100 * math.sqrt(statistics.fmean([statistics.variance([0.5, 0.6, 0.4, 0.5]), 0.0]) - c['V_gen'])
        self.assertAlmostEqual(c['sigma_h_pp'], expected)
        self.assertFalse(c['truncated_at_zero'])

    def test_negative_component_truncates_to_zero(self):
        c = variance_components({'Meta': [0.5] * 4, 'Refine': [0.5] * 4}, {'Meta': (0.4, 0.6), 'Refine': (0.5, 0.5)})
        self.assertEqual(c['sigma_h_pp'], 0.0)
        self.assertTrue(c['truncated_at_zero'])
        self.assertEqual(decide(c['sigma_h_pp']), 'B')

    def test_decision_threshold(self):
        self.assertEqual(decide(4.0), 'A')
        self.assertEqual(decide(3.999), 'B')

    def test_simulated_large_harness_variance_selects_option_a(self):
        matrix = simulate(harness_sd=0.15)
        c = sigma_h(matrix, META, REFINE, MPAIR, RPAIR)
        self.assertGreater(c['sigma_h_pp'], 4)
        self.assertEqual(decide(c['sigma_h_pp']), 'A')

    def test_simulated_no_harness_variance_is_mostly_generation_noise(self):
        estimates = [sigma_h(simulate(harness_sd=0.0, seed=s), META, REFINE, MPAIR, RPAIR)['sigma_h_pp'] for s in range(20)]
        self.assertLess(statistics.median(estimates), 4)

    def test_sigma_bootstrap_is_deterministic(self):
        matrix = simulate(harness_sd=0.1)
        a = sigma_h_bootstrap(matrix, META, REFINE, MPAIR, RPAIR, repetitions=200, seed=9)
        self.assertEqual(a, sigma_h_bootstrap(matrix, META, REFINE, MPAIR, RPAIR, repetitions=200, seed=9))
        self.assertLessEqual(a['interval_pp'][0], a['interval_pp'][1])


class TwoLevelBootstrap(unittest.TestCase):
    def test_identical_methods_have_zero_estimate(self):
        rng = random.Random(1)
        rows = [[int(rng.random() < 0.5) for _ in range(60)] for _ in range(4)]
        r = two_level_bootstrap(rows, rows, repetitions=2000, seed=2)
        self.assertEqual(r['estimate_pp'], 0)
        self.assertLessEqual(r['interval_pp'][0], 0)
        self.assertGreaterEqual(r['interval_pp'][1], 0)
        self.assertEqual(r, two_level_bootstrap(rows, rows, repetitions=2000, seed=2))

    def test_constant_outcomes_have_degenerate_interval(self):
        ones, zeros = [[1] * 30] * 3, [[0] * 30] * 3
        r = two_level_bootstrap(ones, zeros, repetitions=500)
        self.assertEqual((r['estimate_pp'], r['interval_pp']), (100, [100, 100]))

    def test_matches_naive_implementation(self):
        rng = random.Random(4)
        meta = [[int(rng.random() < 0.6) for _ in range(25)] for _ in range(3)]
        refine = [[int(rng.random() < 0.4) for _ in range(25)] for _ in range(3)]
        fast = two_level_bootstrap(meta, refine, repetitions=3000, seed=11)
        naive_rng, diffs = random.Random(11), []
        for _ in range(3000):
            pm = [naive_rng.randrange(3) for _ in range(3)]
            pr = [naive_rng.randrange(3) for _ in range(3)]
            idx = [naive_rng.randrange(25) for _ in range(25)]
            m = statistics.fmean(statistics.fmean(meta[h][s] for s in idx) for h in pm)
            r = statistics.fmean(statistics.fmean(refine[h][s] for s in idx) for h in pr)
            diffs.append(100 * (m - r))
        ordered = sorted(diffs)
        for got, want in zip(fast['interval_pp'], [quantile(ordered, 0.025), quantile(ordered, 0.975)]):
            self.assertAlmostEqual(got, want, places=9)

    def test_harness_variance_widens_interval(self):
        rng = random.Random(5)
        flat = [[int(rng.random() < 0.5) for _ in range(100)] for _ in range(4)]
        varied = [[int(rng.random() < p) for _ in range(100)] for p in [0.2, 0.4, 0.6, 0.8]]
        narrow = two_level_bootstrap(flat, flat, repetitions=2000, seed=3)['interval_pp']
        wide = two_level_bootstrap(varied, flat, repetitions=2000, seed=3)['interval_pp']
        self.assertGreater(wide[1] - wide[0], narrow[1] - narrow[0])


class Bookkeeping(unittest.TestCase):
    def test_missing_or_unresolved_outcomes_are_never_dropped(self):
        units = [('meta-r01', 'g1')]
        rec = lambda s, st: {'harness': 'meta-r01', 'generation_run': 'g1', 'scenario_id': s, 'score_status': st}
        self.assertEqual(outcome_matrix([rec('a', 'PASS'), rec('b', 'SCHEMA_FAIL')], units, ['a', 'b']), {units[0]: [1, 0]})
        with self.assertRaises(IncompleteData):
            outcome_matrix([rec('a', 'PASS')], units, ['a', 'b'])
        with self.assertRaises(IncompleteData):
            outcome_matrix([rec('a', 'PASS'), rec('b', 'EVALUATION_UNRESOLVED')], units, ['a', 'b'])
        with self.assertRaises(IncompleteData):
            outcome_matrix([rec('a', 'PASS'), rec('a', 'PASS')], units, ['a'])

    def test_compression_source_tie_breaks_and_r01_r03_only(self):
        rows = [{'harness': 'meta-r03', 'pass': 60, 'schema_fail': 2}, {'harness': 'meta-r02', 'pass': 60, 'schema_fail': 2},
                {'harness': 'meta-r01', 'pass': 60, 'schema_fail': 5}, {'harness': 'meta-r04', 'pass': 99, 'schema_fail': 0}]
        self.assertEqual(select_compression_source(rows), 'meta-r02', 'r04 is never eligible (G0)')
        rows[0]['schema_fail'] = 1
        self.assertEqual(select_compression_source(rows), 'meta-r03')
        self.assertEqual(select_compression_source([r for r in rows if r['harness'] != 'meta-r03']), 'meta-r02')
        with self.assertRaises(IncompleteData):
            select_compression_source([rows[3]])

    def test_family_exposure_categories(self):
        design, validation = {'iam_access-modifyResource'}, {'ad_campaigns-chain2'}
        self.assertEqual(family_exposure('iam_access-modifyResource-T3-001', design, validation), 'design20_family')
        self.assertEqual(family_exposure('ad_campaigns-chain2-T6-999', design, validation), 'validation100_family')
        self.assertEqual(family_exposure('iam_access-deleteResource-T3-001', design, validation), 'unseen_family')


class AnalyzeScript(unittest.TestCase):
    """End-to-end analyze_v2 validation on a synthetic experiment directory (no model or solver)."""

    def test_validation_analysis_from_saved_records(self):
        import json, sys, tempfile
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root / 'scripts'))
        import analyze_v2
        from harness_lab.runner_v2 import build_plan
        matrix = simulate(harness_sd=0.1, n=100, seed=8)
        ids = [f'dom{k % 5}-fam{k}-T{k % 4 + 1}-{k:03}' for k in range(100)]
        units = [{'harness': h, 'generation_run': g} for h, g in [('manual', 'g1')] + META + REFINE + [MPAIR[1], RPAIR[1]]]
        matrix[('manual', 'g1')] = [1] * 100
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            base = repo / 'artifacts/experiments/E8X'
            plan = build_plan('E8X', [{'split': 'validation100', 'units': units}], {'validation100': ids}, 1)
            base.mkdir(parents=True)
            (base / 'plan.json').write_text(json.dumps(plan))
            for e in plan['entries']:
                passed = matrix[(e['harness'], e['generation_run'])][ids.index(e['scenario_id'])]
                (base / 'scores' / e['task_id']).mkdir(parents=True)
                (base / 'scores' / e['task_id'] / 'score.json').write_text(json.dumps(
                    {'status': 'PASS' if passed else 'SEMANTIC_FAIL', 'syntax_valid': True, 'schema_valid': True}))
            saved = analyze_v2.REPO
            analyze_v2.REPO = repo
            try:
                args = type('A', (), {'e8': 'E8X', 'e9': None, 'output': str(repo / 'out')})()
                analyze_v2.validation(args)
            finally:
                analyze_v2.REPO = saved
            result = json.loads((repo / 'out/results.json').read_text())
            ordered = sorted(ids)
            want = sigma_h({u: [matrix[u][ids.index(s)] for s in ordered] for u in matrix}, META, REFINE, MPAIR, RPAIR)
            self.assertAlmostEqual(result['variance_components']['sigma_h_pp'], want['sigma_h_pp'])
            self.assertEqual(result['decision'], decide(want['sigma_h_pp']))
            self.assertTrue(result['compression_source'].startswith('meta-r0'))
            self.assertEqual(result['validation100_scenarios'], 100)


    def test_test_analysis_reports_family_exposure_and_compression_retention(self):
        import json, sys, tempfile
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        sys.path.insert(0, str(root / 'scripts'))
        import analyze_v2
        from harness_lab.runner_v2 import build_plan
        rng = random.Random(12)
        ids = [f'dom{k % 3}-fam{k % 9}-T2-{k:03}' for k in range(60)]
        harnesses = ['manual', 'meta-compressed'] + [f'meta-r0{i}' for i in (1, 2, 3)] + [f'refine-r0{i}' for i in (1, 2, 3)]
        outcome = {h: [int(rng.random() < 0.5) for _ in ids] for h in harnesses}
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / 'data').mkdir()
            (repo / 'data/manifest_v2.json').write_text(json.dumps({'splits': {'design20': ['dom0-fam0-T1-900'],
                                                                              'validation100': ['dom1-fam1-T1-901', 'dom2-fam2-T1-902']}}))
            plan = build_plan('E10X', [{'split': 'test', 'units': [{'harness': h, 'generation_run': 'g1'} for h in harnesses]}],
                              {'test': ids}, 2)
            base = repo / 'artifacts/experiments/E10X'
            base.mkdir(parents=True)
            (base / 'plan.json').write_text(json.dumps(plan))
            for e in plan['entries']:
                (base / 'scores' / e['task_id']).mkdir(parents=True)
                passed = outcome[e['harness']][ids.index(e['scenario_id'])]
                (base / 'scores' / e['task_id'] / 'score.json').write_text(json.dumps(
                    {'status': 'PASS' if passed else 'SCHEMA_FAIL', 'syntax_valid': True, 'schema_valid': not passed}))
            (repo / 'artifacts/experiments/E9X').mkdir()
            (repo / 'artifacts/experiments/E9X/compression_record.json').write_text(json.dumps({'source_harness': 'meta-r02'}))
            saved = analyze_v2.REPO
            analyze_v2.REPO = repo
            try:
                analyze_v2.test(type('A', (), {'e10': 'E10X', 'e9': 'E9X', 'output': str(repo / 'out')})())
            finally:
                analyze_v2.REPO = saved
            result = json.loads((repo / 'out/results.json').read_text())
            mean = lambda hs: statistics.fmean(statistics.fmean(outcome[h]) for h in hs)
            self.assertAlmostEqual(result['primary']['estimate_pp'],
                                   100 * (mean([f'meta-r0{i}' for i in (1, 2, 3)]) - mean([f'refine-r0{i}' for i in (1, 2, 3)])))
            groups = {g['category']: g['scenarios'] for g in result['by_family_exposure']['groups']}
            self.assertEqual(groups, {'design20_family': sum(i.split('-')[1] == 'fam0' for i in ids),
                                      'validation100_family': sum(i.split('-')[1] in {'fam1', 'fam2'} for i in ids),
                                      'unseen_family': sum(i.split('-')[1] not in {'fam0', 'fam1', 'fam2'} for i in ids)})
            self.assertIn('structural signature', result['by_family_exposure']['note'])
            c = result['compression']
            self.assertAlmostEqual(c['retention_difference_pp'],
                                   100 * (statistics.fmean(outcome['meta-compressed']) - statistics.fmean(outcome['meta-r02'])))


if __name__ == '__main__':
    unittest.main()
