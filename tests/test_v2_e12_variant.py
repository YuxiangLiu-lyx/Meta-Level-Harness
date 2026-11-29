"""E12 G6 amendment: the broader descriptive principle variant (semicolon-crossing windows; never decides a verdict)."""
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import e11_rules_v2 as e11
import e12_principle_rule_v2 as pr
import e12_principle_variant_v2 as pv

R04 = 'A necessary-condition statement alone does not grant access.'
R06 = 'A necessary condition limits permission; it does not independently create permission.'
FROZEN_HITS = [
    'A statement that access is allowed only when a condition holds establishes a prerequisite, not an independent grant to everyone satisfying it.',
    "Treat 'only when' and 'must not unless' as prerequisites, not automatic grants to everyone meeting them.",
    'A necessary condition alone is not sufficient authorization.',
    R04,
]
OTHERS = ['Use exact schema identifiers and capitalization.', 'Default denial applies; it is not a grant.',
          'A necessary condition limits permission. It does not independently create permission.',
          'Deny by default; grant only what is stated.']


class Variant(unittest.TestCase):
    def test_variant_widens_only_the_windows(self):
        self.assertEqual([pid for pid, _ in pv.VARIANT], [f'{pid}s' for pid, _ in pr.PATTERNS])
        for (pid, p), (_, frozen) in zip(pv.VARIANT, pr.PATTERNS):
            self.assertEqual(p, frozen.replace('[^.;]', '[^.]'), pid)
            self.assertNotIn('[^.;]', p)
        self.assertEqual(pv.VARIANT[0][1], pr.PATTERNS[0][1], 'pattern #0 has no window')

    def test_known_wordings(self):
        self.assertEqual(pr.principle_sentences(R06), [], 'the frozen rule misses the semicolon form')
        (sentence, hits, in_frozen), = pv.variant_sentences(R06)
        self.assertIn(f'{pr.FAMILY}#2s', hits)
        self.assertFalse(in_frozen)
        (_, hits, in_frozen), = pv.variant_sentences(R04)
        self.assertTrue(in_frozen)
        self.assertIn(f'{pr.FAMILY}#2hs', hits)

    def test_superset_of_the_frozen_rule(self):
        for sentence in FROZEN_HITS + OTHERS + [R06]:
            if e11.matches(pr.PATTERNS, sentence):
                self.assertTrue(e11.matches(pv.VARIANT, sentence), sentence)
        for sentence in FROZEN_HITS:
            self.assertTrue(pv.variant_sentences(sentence), sentence)

    def test_a_period_still_ends_the_window(self):
        self.assertEqual(pv.variant_sentences(OTHERS[2]), [])
        self.assertEqual(pv.variant_sentences(OTHERS[0]), [])

    def test_assess_variant(self):
        harness = {'instruction_blocks': ['Use the schema. ' + R06], 'input_order': ['requirements', 'schema'],
                   'checklist': [FROZEN_HITS[0]]}
        a = pv.assess_variant(harness)
        self.assertEqual((a['present_frozen_rule'], a['present_variant'], a['variant_principle_sentences']), (True, True, 2))
        self.assertEqual([s['text'] for s in a['variant_only_sentences']], [R06])
        only = pv.assess_variant({'instruction_blocks': [R06], 'input_order': ['requirements', 'schema'], 'checklist': []})
        self.assertEqual((only['present_frozen_rule'], only['present_variant']), (False, True))
        none = pv.assess_variant({'instruction_blocks': [OTHERS[0]], 'input_order': ['requirements', 'schema'], 'checklist': []})
        self.assertEqual((none['present_frozen_rule'], none['present_variant']), (False, False))

    def test_count_groups_cover_the_4a_texts(self):
        result = pv.count(pr.construction_texts())
        self.assertEqual(sum(g['texts'] for g in result['summary'].values()), 35)
        for g in result['summary'].values():
            self.assertGreaterEqual(g['present_variant'], g['present_frozen_rule'])

    def test_main_refuses_without_freeze(self):
        with mock.patch.object(sys, 'argv', ['e12_principle_variant_v2.py', '--experiment', 'NO-SUCH-EXPERIMENT']):
            with self.assertRaises((SystemExit, FileNotFoundError)):
                pv.main()


if __name__ == '__main__':
    unittest.main()
