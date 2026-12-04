"""P2 post hoc reviewer-response analyses (zero calls): pure helpers and checks against earlier results."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import posthoc_reviewer_p2_v2 as p2


def rec(status, og=False, od=False, sid='s', harness='h', run='g1'):
    return {'score_status': status, 'confirmed_overgrant': og, 'confirmed_overdeny': od, 'scenario_id': sid,
            'harness': harness, 'generation_run': run, 'task_id': f'{harness}-{run}-{sid}'}


class Categories(unittest.TestCase):
    def test_categories(self):
        self.assertEqual(p2.category(rec('PASS')), 'pass')
        self.assertEqual(p2.category(rec('SYNTAX_FAIL')), 'syntax')
        self.assertEqual(p2.category(rec('SCHEMA_FAIL')), 'schema')
        self.assertEqual(p2.category(rec('SEMANTIC_FAIL', og=True)), 'semantic_overgrant_only')
        self.assertEqual(p2.category(rec('SEMANTIC_FAIL', od=True)), 'semantic_overdeny_only')
        self.assertEqual(p2.category(rec('SEMANTIC_FAIL', og=True, od=True)), 'semantic_overgrant_and_overdeny')
        self.assertEqual(p2.category(rec('SEMANTIC_FAIL')), 'semantic_no_confirmed_direction')
        with self.assertRaises(ValueError):
            p2.category(rec('EVALUATION_UNRESOLVED'))


class Overlap(unittest.TestCase):
    def test_counts_agreement_kappa(self):
        a = {'s1': True, 's2': True, 's3': False, 's4': False}
        b = {'s1': True, 's2': False, 's3': True, 's4': False}
        o = p2.overlap(a, b)
        self.assertEqual((o['both_pass'], o['a_only'], o['b_only'], o['both_fail']), (1, 1, 1, 1))
        self.assertAlmostEqual(o['agreement'], 0.5)
        self.assertAlmostEqual(o['cohen_kappa'], 0.0)
        self.assertAlmostEqual(o['jaccard_of_pass_sets'], 1 / 3)
        self.assertEqual(o['ids']['a_only'], ['s2'])

    def test_identical_sets_required(self):
        with self.assertRaises(ValueError):
            p2.overlap({'s1': True}, {'s2': True})


class Flips(unittest.TestCase):
    def test_counts_and_shares(self):
        a = {'s1': True, 's2': True, 's3': False, 's4': False, 's5': True}
        b = {'s1': True, 's2': False, 's3': True, 's4': False, 's5': True}
        f = p2.flips(a, b)
        self.assertEqual((f['pass_pass'], f['pass_to_fail'], f['fail_to_pass'], f['fail_fail']), (2, 1, 1, 1))
        self.assertAlmostEqual(f['pass_to_fail_among_first_passes']['rate'], 1 / 3)
        self.assertAlmostEqual(f['fail_to_pass_among_first_failures']['rate'], 1 / 2)
        self.assertAlmostEqual(f['discordant_share']['rate'], 2 / 5)
        self.assertAlmostEqual(f['net_change_pp'], 0.0)

    def test_wilson(self):
        low, high = p2.wilson(0, 10)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.2775, places=3)
        self.assertIsNone(p2.wilson(0, 0))
        low, high = p2.wilson(5, 10)
        self.assertAlmostEqual(low + high, 1.0)

    def test_pooled_bootstrap_point_matches_counts(self):
        ids = [f's{i}' for i in range(20)]
        a = {s: i % 2 == 0 for i, s in enumerate(ids)}
        b = {s: i % 3 == 0 for i, s in enumerate(ids)}
        pooled = p2.pooled_flip_bootstrap([(a, b), (b, a)], replicates=200, seed=1)
        single = [p2.flips(a, b), p2.flips(b, a)]
        pf = sum(f['pass_to_fail'] for f in single)
        first = sum(f['first_pass'] for f in single)
        self.assertAlmostEqual(pooled['pass_to_fail_among_first_passes']['estimate'], pf / first)
        low, high = pooled['discordant_share']['bootstrap95']
        self.assertLessEqual(low, pooled['discordant_share']['estimate'])
        self.assertGreaterEqual(high, pooled['discordant_share']['estimate'])


class AllFail(unittest.TestCase):
    def test_all_fail_and_dominant(self):
        units = [('u1', 'g1'), ('u2', 'g1')]
        cells = {
            'x-T1-001': {units[0]: rec('SEMANTIC_FAIL', od=True), units[1]: rec('SCHEMA_FAIL')},
            'x-T2-002': {units[0]: rec('PASS'), units[1]: rec('SCHEMA_FAIL')},
            'x-T2-003': {units[0]: rec('SEMANTIC_FAIL', og=True), units[1]: rec('SEMANTIC_FAIL', og=True)},
        }
        out = p2.all_fail(cells, units)
        self.assertEqual(out['all_fail_ids'], ['x-T1-001', 'x-T2-003'])
        self.assertEqual(out['by_tier']['2'], {'scenarios': 2, 'all_fail': 1, 'failing_cell_categories': {'semantic_overgrant_only': 2},
                                               'scenarios_by_dominant_category': {'semantic_overgrant_only': 1}})
        # Tie between schema and semantic_overdeny_only: the earlier category in CATEGORIES wins.
        self.assertEqual(out['per_scenario']['x-T1-001']['dominant_category'], 'schema')


class Example(unittest.TestCase):
    def cells(self, manual, auto):
        out = {('manual', 'g1'): rec(manual)}
        for h, (status, od) in zip(p2.AUTO8, auto):
            out[(h, 'g1')] = rec(status, od=od)
        return out

    def test_selection_rule(self):
        fail5 = [('SEMANTIC_FAIL', False)] * 5 + [('PASS', False)] * 3
        e8 = {'b': self.cells('PASS', fail5), 'a': self.cells('PASS', fail5), 'c': self.cells('SCHEMA_FAIL', fail5),
              'd': self.cells('PASS', [('SEMANTIC_FAIL', False)] * 4 + [('PASS', False)] * 4)}
        candidates, chosen = p2.select_example(e8, {'b', 'c', 'd'})
        self.assertEqual([c['scenario_id'] for c in candidates], ['a', 'b'])
        self.assertEqual(chosen, 'b')
        self.assertEqual(p2.select_example(e8, set())[1], None)

    def test_harness_choice(self):
        auto = [('SEMANTIC_FAIL', False), ('PASS', False), ('SEMANTIC_FAIL', True)] + [('PASS', False)] * 5
        self.assertEqual(p2.choose_harness(self.cells('PASS', auto))[0], p2.AUTO8[2])
        auto = [('PASS', False), ('SCHEMA_FAIL', False)] + [('PASS', False)] * 6
        self.assertEqual(p2.choose_harness(self.cells('PASS', auto))[0], p2.AUTO8[1])

    def test_schema_excerpt(self):
        schema = ('entity A {\n x: Long,\n};\n\nentity B in [A];\n\nentity C, D {\n y: Set<String>,\n};\n\n'
                  'action read appliesTo {\n principal: [A],\n resource: [C],\n};\n\naction "write" appliesTo {\n principal: [A],\n'
                  ' resource: [D],\n};')
        self.assertEqual(len(p2.declarations(schema)), 5)
        out = p2.schema_excerpt(schema, ['read', 'write'], ['A', 'D'])
        self.assertEqual(out.count('entity A'), 1)
        self.assertIn('entity C, D', out)
        self.assertNotIn('entity B', out)
        self.assertIn('action read', out)
        self.assertIn('action "write"', out)


class Runtime(unittest.TestCase):
    def test_command_shape_blanks_paths(self):
        cmd = ['codex', 'exec', '--cd', '/tmp/x', '--model', 'm', '--output-last-message', '/r/final.txt',
               '--output-schema', '/r/schema.json', '-']
        self.assertEqual(p2.command_shape(cmd), ['codex', 'exec', '--cd', '<path>', '--model', 'm', '--output-last-message', '<path>',
                                                 '--output-schema', '<path>', '-'])

    def test_ols(self):
        fit = p2.ols([(0, 10.0), (10, 12.0), (20, 14.0)])
        self.assertAlmostEqual(fit['intercept_tokens'], 10.0)
        self.assertAlmostEqual(fit['tokens_per_prompt_character'], 0.2)
        self.assertAlmostEqual(fit['r_squared'], 1.0)


class EarlierResults(unittest.TestCase):
    """The new loaders reproduce numbers already reported (skipped where gitignored evidence is absent)."""

    def test_e4_validation20_matches_midterm_counts(self):
        e4 = p2.e4_statuses()
        self.assertEqual(sum(v == 'PASS' for v in e4['Manual'].values()), 12)
        self.assertEqual(sum(v == 'PASS' for v in e4['Refine'].values()), 11)

    def test_e10_majority_failure_count_matches_e10p(self):
        if not (ROOT / 'artifacts/experiments/E10-20261126-test/scores').exists():
            self.skipTest('E10 scores are kept out of git')
        e10 = p2.grid(p2.analyze_v2.load_records(p2.E10)[1], p2.E10_UNITS)
        out = p2.item1(self.e8_stub(), e10)
        e10p = json.loads((ROOT / 'artifacts/experiments/E10P-20261127-test-posthoc/analysis/results.json').read_text())
        self.assertEqual(out['test150_manual_pass_majority_automatic_fail']['count'], e10p['f_case_selection']['candidates'])

    @staticmethod
    def e8_stub():
        return p2.grid(p2.analyze_v2.load_records(p2.E8)[1], p2.E8_FULL_UNITS)


if __name__ == '__main__':
    unittest.main()
