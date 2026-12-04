"""E12 principle rule (the frozen E11 pattern family plus hyphenated twins) and its count over the construction texts."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import e11_rules_v2 as e11
import e12_principle_rule_v2 as pr

R04 = 'A necessary-condition statement alone does not grant access.'
R06 = 'A necessary condition limits permission; it does not independently create permission.'
BLOCK = [
    'A statement that access is allowed only when a condition holds establishes a prerequisite, not an independent grant to everyone satisfying it.',
    "Preserve the direction of each implication: 'only when' establishes a necessary condition, not a universal grant to everyone satisfying it.",
    "Treat 'only when' and 'must not unless' as prerequisites, not automatic grants to everyone meeting them.",
    'A necessary condition alone is not sufficient authorization.',
]


class Rule(unittest.TestCase):
    def test_amendment_is_only_the_hyphen_twins(self):
        self.assertEqual([p for p, _ in pr.ORIGINAL], [p for p, _ in e11.CONSERVATIVE_IDS if p.startswith(pr.FAMILY)])
        self.assertEqual([p for p, _ in pr.AMENDED], [f'{pr.FAMILY}#1h', f'{pr.FAMILY}#2h'])
        for (pid, p), (_, original) in zip(pr.AMENDED, [x for x in pr.ORIGINAL if 'necessary condition' in x[1]]):
            self.assertEqual(p, original.replace('necessary condition', 'necessary-condition'))

    def test_known_cases(self):
        hit = pr.principle_sentences(R04)
        self.assertEqual(len(hit), 1)
        self.assertEqual(hit[0][1], [], 'the frozen E11 family misses the hyphenated form')
        self.assertTrue(hit[0][2])
        self.assertEqual(pr.principle_sentences(R06), [], 'known miss, reported and not widened')
        for sentence in BLOCK:
            self.assertTrue(pr.principle_sentences(sentence), sentence)
        self.assertEqual(pr.principle_sentences('Use exact schema identifiers and capitalization.'), [])

    def test_mixed_sentences_still_count(self):
        s = "Treat 'only when' as a prerequisite, and do not invent restrictions that are not stated."
        (_, original, _, label), = pr.principle_sentences(s)
        self.assertTrue(original)
        self.assertEqual(label, 'mixed')

    def test_assess_units_and_transitions(self):
        harness = {'instruction_blocks': [BLOCK[0] + ' Use the schema.'], 'input_order': ['requirements', 'schema'], 'checklist': [R04]}
        a = pr.assess(harness)
        self.assertEqual((a['sentences'], a['principle_sentences'], a['present'], a['present_original_rule']), (3, 2, True, True))
        g = pr.assess({'guidance': 'Keep exceptions local. ' + R04})
        self.assertEqual((g['principle_sentences'], g['present'], g['present_original_rule']), (1, True, False))
        empty = pr.assess({'instruction_blocks': ['Use the schema.'], 'input_order': ['requirements', 'schema'], 'checklist': []})
        self.assertEqual(pr.transition(a, empty)['transition'], 'disappears')
        self.assertEqual(pr.transition(empty, a)['transition'], 'appears')
        self.assertEqual(pr.transition(empty, empty)['transition'], 'stays_absent')
        t = pr.transition(a, pr.assess({'instruction_blocks': [BLOCK[0]], 'input_order': ['requirements', 'schema'], 'checklist': [BLOCK[3]]}))
        self.assertEqual((t['transition'], t['carried_verbatim'], t['dropped'], t['new']), ('stays', 1, 1, 1))

    def test_construction_texts_load(self):
        texts = pr.construction_texts()
        self.assertEqual(len(texts), 35)
        self.assertEqual(sum(k.endswith('-guidance') for k in texts), 8)
        self.assertTrue(all(set(v) == {'guidance'} for k, v in texts.items() if k.endswith('-guidance')))


if __name__ == '__main__':
    unittest.main()
