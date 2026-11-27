"""E11 (exploratory) rule script and protocol v2.1 null-harness case. Synthetic sentences only:
these tests never read the real automatic harness texts, so they can run before the rule freeze."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import analyze_e11_v2 as ana
import e11_rules_v2 as rules
from harness_lab.construction_v2 import harness_path
from harness_lab.harness_v21 import NULL_HARNESS, generation_input_v21, is_null_harness, validate_harness_v21
from harness_lab.protocol import generation_input, validate_harness


class Splitter(unittest.TestCase):
    def check(self, text, expected):
        pieces = rules.split_sentences(text)
        self.assertEqual([s for s, _ in pieces], expected)
        self.assertEqual(''.join(s + w for s, w in pieces), text)

    def test_basic_and_reconstruction(self):
        self.check('First sentence. Second one! Third? Yes.', ['First sentence.', 'Second one!', 'Third?', 'Yes.'])
        self.check('Only one sentence here', ['Only one sentence here'])
        self.check('Ends with space.  ', ['Ends with space.'])

    def test_no_split_cases(self):
        self.check('Use e.g. Cedar syntax. Next.', ['Use e.g. Cedar syntax.', 'Next.'])
        self.check('Values like 3.5 stay. Done.', ['Values like 3.5 stay.', 'Done.'])
        self.check('a lowercase. continuation stays. Then split.', ['a lowercase. continuation stays.', 'Then split.'])
        self.check('Semicolons do not split; Even with capitals.', ['Semicolons do not split; Even with capitals.'])

    def test_quotes_and_brackets(self):
        self.check('He wrote "stop." Then left.', ['He wrote "stop."', 'Then left.'])
        self.check('Use `has` first. (Then read.) "Quoted" next.', ['Use `has` first.', '(Then read.)', '"Quoted" next.'])


class Classification(unittest.TestCase):
    def label(self, sentence):
        return rules.classify(sentence)['label']

    def test_conservative_examples(self):
        examples = {
            'Requests are denied by default.': 'default_deny',
            'Apply a default-deny posture.': 'default_deny',
            'The absence of a prohibition never grants access.': 'absence_not_grant',
            'Never infer permission from silence.': 'do_not_infer_permission',
            'Do not extend a guarantee written for one role to other roles.': 'do_not_infer_permission',
            'Leave any request the text does not cover denied.': 'leave_denied',
            "Treat 'only when' as a prerequisite rather than a grant.": 'only_when_necessary_condition',
            'Permit an action only when every listed condition holds.': 'only_when_necessary_condition',
            'Do not grant access unless the requirements state it.': 'grant_only_stated',
            'A guarantee authorizes requests within its stated scope.': 'grant_only_stated',
            'When in doubt, deny the request.': 'ambiguity_toward_restriction',
            'Prefer the narrower reading.': 'ambiguity_toward_restriction',
        }
        for sentence, category in examples.items():
            c = rules.classify(sentence)
            self.assertEqual(c['label'], 'conservative', sentence)
            self.assertTrue(any(p.startswith(category + '#') for p in c['conservative_patterns']), (sentence, c))

    def test_counter_mixed_neutral_other(self):
        self.assertEqual(self.label('Do not invent role restrictions that the text does not state.'), 'counter')
        self.assertEqual(self.label('Never omit a required permission path.'), 'counter')
        self.assertEqual(self.label('Avoid unnecessary restrictions.'), 'counter')
        self.assertEqual(self.label('Default denial does not justify omitting required permissions.'), 'mixed')
        self.assertEqual(self.label('Use the exact identifiers from the schema.'), 'neutral')
        self.assertEqual(self.label('Guard optional attribute reads with has.'), 'neutral')
        self.assertEqual(self.label('Return one JSON object with the policy text.'), 'neutral')
        self.assertEqual(self.label('Return only the JSON object.'), 'other')  # 'only' is an authorization word
        self.assertEqual(self.label('Guard reads before granting access.'), 'other')
        self.assertEqual(self.label('Identify each action.'), 'other')
        self.assertEqual(self.label('Grant the owner access to the record.'), 'other')
        self.assertEqual(self.label('Use has only when the attribute is optional.'), 'other')

    def test_rule_hash_is_stable(self):
        self.assertEqual(len(rules.RULE_SHA256), 64)
        self.assertEqual(rules.RULE_SHA256, rules.digest({'conservative': rules.CONSERVATIVE, 'counter': rules.COUNTER,
                                                          'neutral_topic': rules.NEUTRAL_TOPIC,
                                                          'authorization_words': rules.AUTHORIZATION_WORDS,
                                                          'abbreviations': sorted(rules.ABBREVIATIONS)}))


def harness(blocks, checklist=()):
    return {'instruction_blocks': list(blocks), 'input_order': ['requirements', 'schema'], 'checklist': list(checklist)}


class Ablation(unittest.TestCase):
    def test_deletes_only_conservative_and_keeps_bytes(self):
        h = harness(['Keep conditions intact. Requests are denied by default.  Use schema names.',
                     'Leave other requests denied.',
                     'Default denial does not justify omitting required permissions. Check syntax.'],
                    ['Requests are denied by default.', 'Syntax is valid.'])
        out = rules.ablate(h)
        self.assertEqual(out['instruction_blocks'], ['Keep conditions intact. Use schema names.',
                                                     'Default denial does not justify omitting required permissions. Check syntax.'])
        self.assertEqual(out['checklist'], ['Syntax is valid.'])
        self.assertEqual(list(out), list(h))
        self.assertEqual(out['input_order'], h['input_order'])

    def test_last_sentence_removed_and_whitespace(self):
        h = harness(['Use schema names.   Leave other requests denied.'])
        self.assertEqual(rules.ablate(h)['instruction_blocks'], ['Use schema names.'])
        h = harness(['Leave other requests denied. Use schema names. Check syntax.'])
        self.assertEqual(rules.ablate(h)['instruction_blocks'], ['Use schema names. Check syntax.'])


def inst(h, order, text, patterns):
    return {'harness': h, 'order': order, 'text': text, 'patterns': patterns}


class Ranking(unittest.TestCase):
    def test_rank_keys(self):
        ids = [('a#0', ''), ('b#0', '')]
        instances = [inst('meta-r01', (0, 0, 0, 0), 'Alpha one.', ['a#0']),
                     inst('refine-r01', (1, 0, 0, 0), 'Beta two.', ['b#0']),
                     inst('meta-r02', (2, 0, 0, 0), 'alpha  ONE', ['a#0']),
                     inst('refine-r02', (3, 0, 0, 0), 'Gamma three.', ['a#0']),
                     inst('meta-r03', (4, 0, 0, 0), 'Delta four.', ['b#0'])]
        ranked = rules.rank(instances, ids)
        self.assertEqual([g['text'] for g in ranked], ['Alpha one.', 'Gamma three.', 'Beta two.', 'Delta four.'])
        self.assertEqual(ranked[0]['occurrences'], 2)
        self.assertEqual(ranked[0]['harnesses'], ['meta-r01', 'meta-r02'])
        self.assertEqual(ranked[1]['pattern_harness_count'], 3)
        self.assertEqual(ranked[2]['pattern_harness_count'], 2)

    def test_neutral_fill(self):
        groups = [{'text': ' '.join(['w'] * n) + '.'} for n in (12, 9, 5, 3)]
        chosen, total = rules.neutral_fill(groups, 20)
        self.assertEqual(([rules.words(g['text']) for g in chosen], total), ([12, 9], 21))
        chosen, total = rules.neutral_fill(groups, 10)
        self.assertEqual(([rules.words(g['text']) for g in chosen], total), ([9], 9))
        with self.assertRaises(ValueError):
            rules.neutral_fill(groups, 100)

    def test_terminal_and_selection(self):
        self.assertEqual(rules.terminal('No period'), 'No period.')
        self.assertEqual(rules.terminal('Has one.'), 'Has one.')
        self.assertEqual(rules.terminal('Quoted "end."'), 'Quoted "end."')
        counts = {h: 0 for h in rules.AUTOMATIC}
        counts.update({'meta-r05': 4, 'meta-r02': 3, 'meta-r07': 3, 'refine-r08': 2, 'refine-r03': 2, 'refine-r01': 2})
        self.assertEqual(rules.select_for_removal(counts), ['meta-r05', 'meta-r02', 'refine-r01', 'refine-r03'])


class BuildEndToEnd(unittest.TestCase):
    def synthetic(self):
        conservative = ['Requests are denied by default.', 'Leave other requests denied.', 'Never infer permission from silence.',
                        'Prefer the narrower reading.', 'When in doubt, deny the request.', 'Apply a default-deny posture.']
        neutral = ['Use the exact identifiers from the schema.', 'Guard optional attribute reads with has.',
                   'Return one JSON object with the policy text.', 'Keep the Cedar syntax valid and parseable.',
                   'Use enum literals exactly as written in the schema.']
        counts = {'meta-r01': 1, 'meta-r02': 3, 'meta-r03': 2, 'meta-r04': 0, 'meta-r05': 4, 'meta-r06': 1, 'meta-r07': 3, 'meta-r08': 2,
                  'refine-r01': 2, 'refine-r02': 1, 'refine-r03': 2, 'refine-r04': 4, 'refine-r05': 0, 'refine-r06': 1,
                  'refine-r07': 2, 'refine-r08': 3}
        hs = {}
        for h in rules.AUTOMATIC:
            checklist = ['Syntax is valid.'] + (['Do not grant access unless the requirements state it.'] if h == 'refine-r08' else [])
            hs[h] = harness([' '.join(conservative[:counts[h]] + ['Identify each action.']), ' '.join(neutral)], checklist)
        manual = harness(['Translate the requirements.'], ['Every action is covered.'])
        return hs, manual

    def test_build(self):
        hs, manual = self.synthetic()
        outputs, derived = rules.build(hs, manual)
        self.assertEqual(outputs['selected_for_removal'], ['meta-r05', 'meta-r02', 'refine-r04', 'refine-r08'])
        self.assertEqual(set(derived), {'e11-null', 'e11-meta-r05-rm', 'e11-meta-r02-rm', 'e11-refine-r04-rm', 'e11-refine-r08-rm',
                                        'e11-manual-tp-conservative', 'e11-manual-tp-neutral'})
        self.assertEqual(derived['e11-refine-r08-rm']['checklist'], ['Syntax is valid.'])
        self.assertEqual(outputs['transplant']['block'],
                         'Requests are denied by default. Leave other requests denied. Never infer permission from silence. '
                         'Prefer the narrower reading. Do not grant access unless the requirements state it.')
        self.assertEqual(outputs['transplant']['block_words'], 27)
        self.assertEqual(outputs['neutral_control']['block'],
                         'Use the exact identifiers from the schema. Guard optional attribute reads with has. '
                         'Return one JSON object with the policy text. Keep the Cedar syntax valid and parseable.')
        self.assertTrue(is_null_harness(derived['e11-null']))
        self.assertEqual(derived['e11-meta-r05-rm']['instruction_blocks'][0], 'Identify each action.')
        block = derived['e11-manual-tp-conservative']['instruction_blocks'][-1]
        self.assertEqual(block, outputs['transplant']['block'])
        self.assertEqual(block.split('. ')[0], 'Requests are denied by default')
        self.assertEqual(derived['e11-manual-tp-conservative']['instruction_blocks'][:-1], manual['instruction_blocks'])
        lo, hi = outputs['neutral_control']['target_range_words']
        self.assertTrue(lo <= outputs['neutral_control']['block_words'] <= hi)
        self.assertEqual(outputs['per_harness_summary']['manual']['conservative'], 0)
        s = outputs['per_harness_summary']['meta-r05']
        self.assertEqual(s['words'] - s['words_removed_if_deleted'], s['words_if_conservative_deleted'])
        self.assertEqual(s['conservative'], 4)


class NullHarnessV21(unittest.TestCase):
    scenario = {'id': 'x', 'requirements': 'R text', 'schema': 'S text'}

    def test_null_accepted_only_exactly(self):
        self.assertEqual(validate_harness_v21(dict(NULL_HARNESS)), 0)
        with self.assertRaises(ValueError):
            validate_harness(dict(NULL_HARNESS))
        for bad in [harness([''], []), {'instruction_blocks': [], 'input_order': ['schema', 'requirements'], 'checklist': []},
                    {'input_order': ['requirements', 'schema'], 'instruction_blocks': [], 'checklist': []}]:
            self.assertFalse(is_null_harness(bad))
            with self.assertRaises(ValueError):
                validate_harness_v21(bad)

    def test_null_input_and_delegation(self):
        text = generation_input_v21(self.scenario, dict(NULL_HARNESS), 'PUBLIC')
        value = json.loads(text)
        self.assertEqual(list(value), ['public_instructions', 'harness', 'requirements', 'schema'])
        self.assertEqual(value['harness'], NULL_HARNESS)
        h = harness(['Translate the requirements.'], ['Every action is covered.'])
        self.assertEqual(generation_input_v21(self.scenario, h, 'PUBLIC'), generation_input(self.scenario, h, 'PUBLIC'))
        self.assertEqual(validate_harness_v21(h), validate_harness(h))

    def test_saved_e8_prompts_reproduce_byte_for_byte(self):
        base = ROOT / 'artifacts/experiments/E8-20261126-validation100'
        plan = json.loads((base / 'plan.json').read_text())
        scenarios = {}
        for line in (ROOT / 'data/validation100.jsonl').read_text().splitlines():
            row = json.loads(line)
            scenarios[row['id']] = row
        for line in (ROOT / 'data/validation20.jsonl').read_text().splitlines():
            row = json.loads(line)
            scenarios.setdefault(row['id'], row)
        public = (ROOT / 'configs/public_instructions.txt').read_text()
        checked = set()
        for entry in plan['entries']:
            if entry['harness'] in checked:
                continue
            saved = json.loads((base / 'tasks' / entry['task_id'] / 'input.json').read_text())['prompt']
            h = json.loads((ROOT / harness_path(entry['harness'])).read_text())
            self.assertEqual(generation_input_v21(scenarios[entry['scenario_id']], h, public), saved, entry['task_id'])
            checked.add(entry['harness'])
        self.assertGreaterEqual(len(checked), 10)

    def test_e11_harness_ids(self):
        self.assertEqual(harness_path('e11-null'), Path('artifacts/harnesses_v2/e11-null.json'))
        self.assertEqual(harness_path('e11-refine-r08-rm'), Path('artifacts/harnesses_v2/e11-refine-r08-rm.json'))
        self.assertEqual(harness_path('meta-r01'), Path('artifacts/harnesses/meta.json'))
        self.assertEqual(harness_path('manual'), Path('configs/manual.json'))
        for bad in ['e11-meta-r09-rm', 'e11-other', 'e11-manual-tp-x']:
            with self.assertRaises(ValueError):
                harness_path(bad)


def record(h, sid, status, od=False, og=False, run='g1'):
    return {'harness': h, 'scenario_id': sid, 'generation_run': run, 'score_status': status, 'confirmed_overdeny': od,
            'confirmed_overgrant': og}


class E11Analysis(unittest.TestCase):
    def test_verdicts(self):
        self.assertEqual(ana.verdict([0.5, 3.0], +1), 'supported')
        self.assertEqual(ana.verdict([-3.0, -0.5], +1), 'not supported')
        self.assertEqual(ana.verdict([-1.0, 2.0], +1), 'inconclusive')
        self.assertEqual(ana.verdict([0.0, 2.0], +1), 'inconclusive')
        self.assertEqual(ana.verdict([-3.0, -0.5], -1), 'supported')
        self.assertEqual(ana.verdict([0.5, 3.0], -1), 'not supported')
        self.assertEqual(ana.combine(['supported', 'supported']), 'supported')
        self.assertEqual(ana.combine(['supported', 'inconclusive']), 'inconclusive')
        self.assertEqual(ana.combine(['supported', 'not supported']), 'not supported')

    def test_indicator_rows_and_errors(self):
        recs = [record('a', 's1', 'PASS'), record('a', 's2', 'SEMANTIC_FAIL', od=True), record('b', 's1', 'SCHEMA_FAIL'),
                record('b', 's2', 'SEMANTIC_FAIL', og=True)]
        rows = ana.indicator_rows(recs, ['s1', 's2'], 'E11')
        self.assertEqual(rows[('E11', 'a')], {'success': [1, 0], 'overdeny': [0, 1], 'overgrant': [0, 0]})
        self.assertEqual(rows[('E11', 'b')]['overgrant'], [0, 1])
        with self.assertRaises(ValueError):
            ana.indicator_rows(recs[:3], ['s1', 's2'], 'E11')
        with self.assertRaises(ValueError):
            ana.indicator_rows(recs + [record('a', 's1', 'PASS')], ['s1', 's2'], 'E11')
        with self.assertRaises(ValueError):
            ana.indicator_rows([record('a', 's1', 'EVALUATION_UNRESOLVED')], ['s1'], 'E11')
        with self.assertRaises(ValueError):
            ana.indicator_rows([record('a', 's1', 'PASS', run='g2')], ['s1'], 'E11')

    def test_bootstrap_estimates_and_identity(self):
        rows = {('E11', 'x'): {'success': [1, 1, 0, 0, 1], 'overdeny': [0, 0, 1, 1, 0], 'overgrant': [0] * 5},
                ('E11', 'y'): {'success': [1, 0, 0, 0, 1], 'overdeny': [0, 1, 1, 1, 0], 'overgrant': [0] * 5}}
        contrasts = {'d': ('success', {('E11', 'x'): 1, ('E11', 'y'): -1}),
                     'mean': ('success', {('E11', 'x'): 0.5, ('E11', 'y'): 0.5})}
        out = ana.bootstrap(rows, contrasts, repetitions=300, seed=1)
        self.assertAlmostEqual(out['d']['estimate_pp'], 20.0)
        self.assertAlmostEqual(out['mean']['estimate_pp'], 50.0)
        lo, hi = out['d']['interval_pp']
        self.assertTrue(0.0 <= lo <= 20.0 <= hi <= 100.0)  # per-scenario differences are 0 or +1
        again = ana.bootstrap(rows, contrasts, repetitions=300, seed=1)
        self.assertEqual(out['d']['interval_pp'], again['d']['interval_pp'])
        rows[('E11', 'z')] = rows[('E11', 'x')]
        zero = ana.bootstrap(rows, {'z': ('success', {('E11', 'x'): 1, ('E11', 'z'): -1})}, repetitions=50, seed=2)
        self.assertEqual(zero['z']['interval_pp'], [0.0, 0.0])

    def test_design_and_evaluate(self):
        selected = ['meta-r05', 'meta-r07', 'refine-r04', 'refine-r08']
        contrasts, predictions = ana.design(selected)
        self.assertEqual(set(predictions), {'P1', 'P2_pooled', 'P3a', 'P3b', *[f'P2_{h}' for h in selected]})
        w = contrasts['P1_nh_minus_auto_mean_success'][1]
        self.assertAlmostEqual(sum(w.values()), 0.0)
        self.assertEqual(len(w), 17)
        pooled = contrasts['P2_pooled_rm_minus_control_overdeny'][1]
        self.assertEqual(pooled[('E11', 'e11-meta-r05-rm')], 0.25)
        self.assertEqual(pooled[('E11', 'refine-r08')], -0.25)
        self.assertEqual(contrasts['noise_manual_e11_minus_e10_success'][1], {('E11', 'manual'): 1, ('E10', 'manual'): -1})
        fake = {name: {'estimate_pp': 1.0, 'interval_pp': [0.5, 1.5]} for name in contrasts}
        fake['P1_nh_minus_auto_mean_overdeny'] = {'estimate_pp': -2.0, 'interval_pp': [-3.0, -1.0]}
        ev = ana.evaluate(fake, predictions)
        self.assertEqual(ev['P1']['verdict'], 'supported')
        self.assertEqual(ev['P2_pooled']['verdict'], 'not supported')  # overdeny predicted to fall, but rose
        self.assertEqual(ev['P3a']['verdict'], 'not supported')


if __name__ == '__main__':
    unittest.main()
