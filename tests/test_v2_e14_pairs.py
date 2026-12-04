"""E14RA supplement (post hoc): Direct draft (E14R) vs the Refine revision built from it (E10). Synthetic outcomes; no
model call."""
import json
from pathlib import Path
import random
import shutil
import statistics
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_e14_v2 as e14
import analyze_v2
import posthoc_e14_pairs_v2 as pairs
from test_v2_e14 import synthetic_records

PARTS = {'subset': list(range(0, 12)), 'rest': list(range(12, 40))}


def rows(seed, count, p=0.4, n=40):
    rng = random.Random(seed)
    return [[int(rng.random() < p) for _ in range(n)] for _ in range(count)]


def rate(row, idx):
    return 100 * sum(row[i] for i in idx) / len(idx)


class PairedBootstrap(unittest.TestCase):
    def setUp(self):
        self.drafts, self.revisions, self.anchors = rows(1, 8, 0.3), rows(2, 8, 0.5), tuple(rows(3, 2))
        self.out = pairs.paired_bootstrap(self.drafts, self.revisions, PARTS, anchors=self.anchors, repetitions=400, seed=5)

    def test_point_estimates(self):
        for scope, idx in [('all', range(40)), ('subset', PARTS['subset']), ('rest', PARTS['rest'])]:
            diffs = [rate(d, idx) - rate(r, idx) for d, r in zip(self.drafts, self.revisions)]
            for i, d in enumerate(diffs):
                self.assertAlmostEqual(self.out[f'pair_{i + 1}'][scope]['estimate_pp'], d)
            self.assertAlmostEqual(self.out['pooled'][scope]['estimate_pp'], statistics.fmean(diffs))
            anchor = rate(self.anchors[0], idx) - rate(self.anchors[1], idx)
            self.assertAlmostEqual(self.out['pooled_anchored'][scope]['estimate_pp'], statistics.fmean(diffs) - anchor)
        for name, v in self.out.items():
            self.assertAlmostEqual(v['difference']['estimate_pp'], v['subset']['estimate_pp'] - v['rest']['estimate_pp'])

    def test_intervals_are_ordered_and_reproducible(self):
        for v in self.out.values():
            for r in v.values():
                self.assertLessEqual(r['interval_pp'][0], r['interval_pp'][1])
        again = pairs.paired_bootstrap(self.drafts, self.revisions, PARTS, anchors=self.anchors, repetitions=400, seed=5)
        self.assertEqual(again, self.out)

    def test_identical_sides_give_zero(self):
        out = pairs.paired_bootstrap(self.drafts, [list(r) for r in self.drafts], PARTS, repetitions=200, seed=1)
        self.assertNotIn('pooled_anchored', out)
        for v in out.values():
            for r in v.values():
                self.assertEqual((r['estimate_pp'], r['interval_pp']), (0, [0, 0]))

    def test_pairs_move_together(self):
        # Each pair has the same difference on every scenario resample, so the pooled interval shrinks to the point.
        n = 40
        drafts = [[1] * n, [0] * n, [1] * n]
        revisions = [[0] * n, [0] * n, [1] * n]
        out = pairs.paired_bootstrap(drafts, revisions, PARTS, repetitions=300, seed=2)
        self.assertEqual(out['pair_1']['all']['interval_pp'], [100, 100])
        lo, hi = out['pooled']['all']['interval_pp']
        self.assertGreaterEqual(lo, 0)
        self.assertLessEqual(hi, 100)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            pairs.paired_bootstrap(self.drafts, self.revisions[:7], PARTS, repetitions=10)
        with self.assertRaises(ValueError):
            pairs.paired_bootstrap(self.drafts, self.revisions, {'subset': [], 'rest': PARTS['rest']}, repetitions=10)


class Pairing(unittest.TestCase):
    def test_repository_pairs(self):
        base = ROOT / 'artifacts/experiments' / pairs.E14R
        self.assertEqual(pairs.pairs_checked(base), list(zip(e14.DIRECT, e14.REFINE)))

    def test_a_changed_revision_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            (base / 'zero_call').mkdir()
            record = json.loads((ROOT / 'artifacts/experiments' / pairs.E14R / 'zero_call/draft_identity.json').read_text())
            record['drafts']['e14-draft-r03']['paired_refine_harness']['sha256'] = '0' * 64
            (base / 'zero_call/draft_identity.json').write_text(json.dumps(record))
            with self.assertRaises(ValueError):
                pairs.pairs_checked(base)
            record['drafts']['e14-draft-r03']['paired_refine_harness']['id'] = 'refine-r04'
            (base / 'zero_call/draft_identity.json').write_text(json.dumps(record))
            with self.assertRaises(ValueError):
                pairs.pairs_checked(base)


class Analysis(unittest.TestCase):
    def test_structure_on_synthetic_outcomes(self):
        plan = json.loads((ROOT / 'artifacts/experiments' / pairs.E14R / 'plan.json').read_text())
        scenarios = sorted(plan['scenario_permutation'])
        data = {pairs.E14R: synthetic_records([*e14.DIRECT, e14.MANUAL], scenarios, {**{h: 0.3 for h in e14.DIRECT}, e14.MANUAL: 0.37}, 1),
                e14.E10: synthetic_records([*e14.REFINE, e14.MANUAL], scenarios, {**{h: 0.27 for h in e14.REFINE}, e14.MANUAL: 0.37}, 2)}
        with mock.patch.object(analyze_v2, 'load_records', lambda e: (None, data[e])), mock.patch.object(pairs, 'REPLICATES', 200):
            out = pairs.analyze()
        self.assertEqual((out['scenarios'], out['subset_size'], out['rest_size']), (150, 37, 113))
        self.assertEqual(out['pairs'], [{'draft': d, 'revision': r} for d, r in zip(e14.DIRECT, e14.REFINE)])
        for outcome in e14.OUTCOMES:
            c = out['contrasts'][outcome]
            self.assertEqual(len(c), 10)
            pooled = c['pooled_draft_minus_revision']['all']['estimate_pp']
            per_pair = [c[f'{d}_minus_{r}']['all']['estimate_pp'] for d, r in zip(e14.DIRECT, e14.REFINE)]
            self.assertAlmostEqual(pooled, statistics.fmean(per_pair))
            means = out['mean_rates_pct']
            self.assertAlmostEqual(pooled, means['drafts_E14R']['all'][f'{outcome}_rate_pct'] - means['revisions_E10']['all'][f'{outcome}_rate_pct'])
            manual = out['rates_pct']['manual_E14R']['all'][f'{outcome}_rate_pct'] - out['rates_pct']['manual_E10']['all'][f'{outcome}_rate_pct']
            self.assertAlmostEqual(c['pooled_anchored_draft_minus_revision']['all']['estimate_pp'], pooled - manual)
        self.assertEqual(len(out['rates_pct']), 18)


if __name__ == '__main__':
    unittest.main()
