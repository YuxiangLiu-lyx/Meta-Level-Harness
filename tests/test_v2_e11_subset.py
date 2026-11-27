"""E11 G4 amendment: requirement-text subset rule and subset analysis (synthetic data only)."""
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

import analyze_e11_subset_v2 as sub
import e11_subset_rule_v2 as rule

# Obviously fictional fixture (sanitized before push, M3, 2026-11-28): no benchmark scenario uses this domain.
ROLES = ['wizards', 'apprentices', 'gargoyles', 'moon clerks']

SCENARIO = ("The cloud tower manages enchanting spellbooks.\n\n"
            "The people involved are wizards, apprentices, gargoyles, and moon clerks, and a single person may hold both "
            "the wizard and apprentice role at the same time.\n\n"
            "A wizard or apprentice may enchant a dusty spellbook only when the requester has fed the tower dragon today.\n\n"
            "A wizard asking to enchant a dusty spellbook, with nothing above forbidding it, must be able to succeed.")


class Text(unittest.TestCase):
    def test_sentences(self):
        self.assertEqual(rule.split_sentences('One rule. Two rules apply.\n\nA 1.5 limit holds. "Quoted" start.'),
                         ['One rule.', 'Two rules apply.', 'A 1.5 limit holds.', '"Quoted" start.'])

    def test_vocabulary(self):
        self.assertEqual(rule.vocabulary(rule.split_sentences(SCENARIO)), ROLES)
        self.assertEqual(rule.vocabulary(['The people involved are pixies, trolls, unicorn keepers, and cloud herders.',
                                          'One person may hold both roles.']),
                         ['pixies', 'trolls', 'unicorn keepers', 'cloud herders'])
        self.assertEqual(rule.vocabulary(['The people involved are elves and goblins; one may be both.']), ['elves', 'goblins'])
        self.assertEqual(rule.vocabulary(['The people involved are castle bakers, moat inspectors, and ghosts, and one '
                                          'person may hold both the castle baker and moat inspector roles at the same time.']),
                         ['castle bakers', 'moat inspectors', 'ghosts'])
        self.assertEqual(rule.vocabulary(['No such sentence here.']), [])

    def test_singular_and_forms(self):
        cases = {'officers': 'officer', 'nurses': 'nurse', 'witnesses': 'witness', 'attorneys': 'attorney', 'facilities': 'facility',
                 'coaches': 'coach', 'status': 'status', 'ops': 'ops', 'analysis': 'analysis', 'boss': 'boss'}
        for plural, single in cases.items():
            self.assertEqual(rule.singular(plural), single, plural)
        self.assertIn('h r specialist', rule.forms('h r specialists'))
        self.assertIn('instructor of record', rule.forms('instructors of record'))

    def test_longest_mentions(self):
        roles = ['gnomes', 'garden gnomes', 'night gnomes']
        found = rule.mentions('A garden gnome or night gnome may act; a gnome may not.', roles)
        self.assertEqual([m[2] for m in found], ['garden gnomes', 'night gnomes', 'gnomes'])
        self.assertEqual(rule.mentions('The gnomeship changes.', roles), [])

    def test_or_lists(self):
        self.assertEqual(rule.or_lists('A wizard or apprentice may enchant a spellbook only when it is dusty.', ROLES),
                         [['wizards', 'apprentices']])
        self.assertEqual(rule.or_lists('A wizard, an apprentice, or a gargoyle may read it.', ROLES), [['wizards', 'apprentices', 'gargoyles']])
        self.assertEqual(rule.or_lists('Wizards, apprentices, and gargoyles may read it.', ROLES), [])
        self.assertEqual(rule.or_lists('Neither a wizard nor an apprentice may enchant it.', ROLES), [])
        self.assertEqual(rule.or_lists('A wizard or the dragon may enchant it.', ROLES), [])
        self.assertEqual(rule.or_lists('A wizard or wizard may enchant it.', ROLES), [])
        self.assertEqual(rule.or_lists('A wizard may enchant; an apprentice or a gargoyle may read.', ROLES), [['apprentices', 'gargoyles']])

    def test_success_pattern(self):
        yes = ['A request by a wizard must be able to succeed.', 'An apprentice must still be able to enchant.',
               'This spell must always succeed.', 'It must succeed.']
        no = ['A wizard must not be able to enchant it.', 'It must never succeed.', 'The requester must be the one listed.']
        self.assertTrue(all(rule.SUCCESS.search(s) for s in yes))
        self.assertFalse(any(rule.SUCCESS.search(s) for s in no))

    def test_scenario_flags(self):
        flags = rule.scenario_flags(SCENARIO)
        self.assertTrue(flags['in_subset'])
        self.assertEqual(flags['flagging_sentences'][0]['or_listed_roles'], ['wizards', 'apprentices'])
        self.assertEqual(flags['flagging_sentences'][0]['roles_missing_from_success_sentences'], ['apprentices'])
        both = SCENARIO + '\n\nAn apprentice asking to enchant a dusty spellbook must be able to succeed.'
        self.assertFalse(rule.scenario_flags(both)['in_subset'])
        self.assertFalse(rule.scenario_flags(SCENARIO.replace(' or apprentice', ''))['in_subset'])
        self.assertFalse(rule.scenario_flags(SCENARIO.replace('A wizard or apprentice', 'Wizards, apprentices, and gargoyles'))['in_subset'])
        self.assertFalse(rule.scenario_flags(SCENARIO.replace('only when', 'when'))['in_subset'])
        self.assertTrue(rule.scenario_flags(SCENARIO.replace('only when', 'only if'))['in_subset'])
        later = SCENARIO.replace('only when', 'only while')
        self.assertFalse(rule.scenario_flags(later)['in_subset'])
        self.assertTrue(rule.scenario_flags(later, rule.ONLY_EXTENDED)['in_subset'])
        self.assertFalse(rule.scenario_flags(SCENARIO.replace('The people involved are', 'The staff are'))['in_subset'])
        nolist = SCENARIO.replace('A wizard or apprentice may enchant a dusty spellbook', 'A dusty or shiny spellbook may be enchanted')
        self.assertEqual(rule.scenario_flags(nolist)['only_sentences_with_or_but_no_role_list'], 1)

    def test_apply_keeps_text_out_of_summary(self):
        summary, evidence = rule.apply([{'id': 'b', 'requirements': SCENARIO},
                                        {'id': 'a', 'requirements': SCENARIO.replace(' or apprentice', '')}])
        self.assertEqual((summary['subset_ids'], summary['subset_size'], summary['rest_size']), (['b'], 1, 1))
        self.assertEqual(summary['subset_ids_sha256'], rule.digest(b'b'))
        self.assertEqual(summary['per_scenario']['b']['flagging_sentences'], 1)
        flat = repr(summary)
        self.assertNotIn('dragon', flat)
        self.assertNotIn('wizard', flat)
        self.assertIn('dragon', evidence['b']['flagging_sentences'][0]['sentence'])

    def test_rule_hash_covers_patterns(self):
        self.assertEqual(rule.RULE['success'], rule.SUCCESS.pattern)
        self.assertEqual(rule.RULE['only'], rule.ONLY.pattern)
        self.assertEqual(rule.RULE_SHA256, rule.digest(rule.json.dumps(rule.RULE, sort_keys=True).encode()))

    def test_main_refuses_without_freeze(self):
        with mock.patch.object(sys, 'argv', ['e11_subset_rule_v2.py', '--experiment', 'NO-SUCH-EXPERIMENT']):
            with self.assertRaises(SystemExit) as caught:
                rule.main()
        self.assertIn('freeze', str(caught.exception))


def rows_for(values):
    """values: {harness: (success list, overdeny list)} -> E11 indicator rows."""
    return {('E11', h): {'success': s, 'overdeny': d, 'overgrant': [0] * len(s)} for h, (s, d) in values.items()}


class SubsetAnalysis(unittest.TestCase):
    def test_partition(self):
        parts = sub.partition(['a', 'b', 'c', 'd'], ['b', 'd'])
        self.assertEqual(parts, {'subset': [1, 3], 'rest': [0, 2]})
        with self.assertRaises(ValueError):
            sub.partition(['a', 'b'], ['z'])

    def test_effect_weights(self):
        selected = ['meta-r05', 'meta-r07', 'refine-r04', 'refine-r08']
        w = sub.effects(selected)
        self.assertEqual(len(w['nh_minus_auto_mean']), 17)
        self.assertAlmostEqual(sum(w['nh_minus_auto_mean'].values()), 0.0)
        self.assertEqual(w['rm_pooled'][('E11', 'e11-refine-r04-rm')], 0.25)
        self.assertEqual(w['rm_pooled'][('E11', 'meta-r05')], -0.25)
        self.assertEqual(w['tp_conservative_minus_manual_rerun'], {('E11', 'e11-manual-tp-conservative'): 1, ('E11', 'manual'): -1})
        for parts in sub.PREDICTIONS.values():
            for effect, outcome, scope, sign in parts:
                self.assertIn(effect, w)
                self.assertIn(outcome, sub.OUTCOMES)
                self.assertIn(scope, ('subset', 'rest', 'difference'))
                self.assertIn(sign, (+1, -1))

    def test_bootstrap_estimates(self):
        rows = rows_for({'x': ([1, 1, 1, 1, 0, 1], [0, 0, 0, 0, 1, 0]), 'y': ([0, 0, 1, 1, 0, 1], [1, 1, 0, 0, 1, 0])})
        parts = {'subset': [0, 1, 2], 'rest': [3, 4, 5]}
        weights = {'d': {('E11', 'x'): 1, ('E11', 'y'): -1}}
        out = sub.bootstrap(rows, parts, weights, repetitions=400, seed=3)
        cell = out['d']['success']
        self.assertAlmostEqual(cell['subset']['estimate_pp'], 200 / 3)
        self.assertAlmostEqual(cell['rest']['estimate_pp'], 0.0)
        self.assertAlmostEqual(cell['difference']['estimate_pp'], 200 / 3)
        self.assertEqual(cell['rest']['interval_pp'], [0.0, 0.0])  # x and y agree on every rest scenario
        lo, hi = cell['subset']['interval_pp']
        self.assertTrue(0.0 <= lo <= 200 / 3 <= hi <= 100.0)
        self.assertEqual(cell['difference']['interval_pp'], cell['subset']['interval_pp'])
        self.assertAlmostEqual(out['d']['overdeny']['subset']['estimate_pp'], -200 / 3)
        again = sub.bootstrap(rows, parts, weights, repetitions=400, seed=3)
        self.assertEqual(again, out)

    def test_empty_partition_is_not_estimable(self):
        rows = rows_for({'x': ([1, 0], [0, 1]), 'y': ([0, 0], [1, 1])})
        out = sub.bootstrap(rows, {'subset': [], 'rest': [0, 1]}, {'e': {('E11', 'x'): 1, ('E11', 'y'): -1}}, repetitions=20, seed=1)
        self.assertIsNone(out['e']['success']['subset']['estimate_pp'])
        self.assertIsNone(out['e']['success']['difference']['interval_pp'])
        self.assertEqual(out['e']['success']['rest']['estimate_pp'], 50.0)
        ev = sub.evaluate(out, {'P': [('e', 'success', 'difference', +1)], 'Q': [('e', 'success', 'rest', +1)]})
        self.assertEqual(ev['P']['verdict'], 'not estimable')
        self.assertIn(ev['Q']['verdict'], ('supported', 'inconclusive'))

    def test_evaluate(self):
        def cell(lo, hi):
            return {'estimate_pp': (lo + hi) / 2, 'interval_pp': [lo, hi]}
        results = {'e': {'overdeny': {'subset': cell(2, 9), 'rest': cell(-1, 1), 'difference': cell(1, 8)},
                         'success': {'subset': cell(-9, -2), 'rest': cell(-1, 1), 'difference': cell(-3, 2)}}}
        preds = {'A': [('e', 'overdeny', 'subset', +1), ('e', 'overdeny', 'difference', +1)],
                 'B': [('e', 'overdeny', 'difference', +1), ('e', 'success', 'difference', -1)],
                 'C': [('e', 'overdeny', 'difference', -1)]}
        ev = sub.evaluate(results, preds)
        self.assertEqual((ev['A']['verdict'], ev['B']['verdict'], ev['C']['verdict']), ('supported', 'inconclusive', 'not supported'))
        self.assertEqual(ev['A']['components'][0]['predicted_sign'], '+')

    def test_unit_rates(self):
        rows = {('E10', h): {'success': [1, 0, 0, 0], 'overdeny': [0, 1, 1, 0], 'overgrant': [0, 0, 0, 1]} for h in sub.AUTOMATIC}
        rows[('E10', 'meta-r01')] = {'success': [1, 1, 0, 0], 'overdeny': [0, 0, 1, 0], 'overgrant': [0] * 4}
        table = sub.unit_rates(rows, [('E10', 'meta-r01')], {'subset': [0, 1], 'rest': [2, 3]})
        self.assertEqual(table['E10:meta-r01']['subset']['success_rate_pct'], 100.0)
        self.assertEqual(table['E10:meta-r01']['rest']['overdeny_count'], 1)
        self.assertEqual(table['E10:meta-r01']['all']['scenarios'], 4)
        self.assertAlmostEqual(table['E10:automatic_mean']['subset']['success_rate_pct'], (15 * 50 + 100) / 16)


if __name__ == '__main__':
    unittest.main()
