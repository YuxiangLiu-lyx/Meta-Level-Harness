"""E11 post hoc analyses (G5): generation variance, exact reproduction of the frozen bootstraps."""
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import analyze_e11_posthoc_v2 as ph
import analyze_e11_subset_v2 as sub
import analyze_e11_v2 as ana


def toy_rows(n=24, seed=5):
    rng = random.Random(seed)
    rows = {}
    for exp in ('E10', 'E11'):
        for h in ('manual', 'h1', 'h2'):
            rows[(exp, h)] = {o: [int(rng.random() < 0.4) for _ in range(n)] for o in ana.OUTCOMES}
    return rows


class Noise(unittest.TestCase):
    def test_tau2_from_rerun_pairs(self):
        rows = {('E10', 'a'): {'success': [1, 0, 1, 0]}, ('E11', 'a'): {'success': [1, 1, 0, 0]},
                ('E10', 'b'): {'success': [0, 0, 0, 0]}, ('E11', 'b'): {'success': [0, 0, 0, 1]}}
        # 3 discordant cells of 8 -> tau^2 = 3 / (2 * 2 * 4)
        self.assertAlmostEqual(ph.tau2(rows, ['a', 'b'], 'success', range(4)), 3 / 16)
        self.assertAlmostEqual(ph.tau2(rows, ['a'], 'success', [0, 3]), 0.0)

    def test_generation_sd(self):
        self.assertAlmostEqual(ph.gen_sd_pp({'x': 1, 'y': -1}, 0.05, 100), 100 * (0.05 * 2 / 100) ** 0.5)
        auto = {f'a{i}': -1 / 16 for i in range(16)}
        self.assertAlmostEqual(ph.gen_sd_pp({'nh': 1, **auto}, 0.04, 150), 100 * (0.04 * (1 + 1 / 16) / 150) ** 0.5)

    def test_zero_sd_leaves_draws_unchanged(self):
        values = [1.0, -2.5, 3.25]
        self.assertEqual(list(ph.noisy(values, 0.0, random.Random(1))), values)


class Reproduction(unittest.TestCase):
    def test_main_draws_match_frozen_bootstrap(self):
        rows = toy_rows()
        contrasts = {'d_success': ('success', {('E11', 'h1'): 1, ('E11', 'manual'): -1}),
                     'm_overdeny': ('overdeny', {('E11', 'h2'): 1, ('E10', 'h1'): -0.5, ('E10', 'h2'): -0.5})}
        frozen = ana.bootstrap(rows, contrasts, repetitions=300, seed=11)
        draws = ph.main_draws(rows, contrasts, repetitions=300, seed=11)
        for name in contrasts:
            self.assertEqual(ph.interval(draws[name]), frozen[name]['interval_pp'])

    def test_subset_draws_match_frozen_bootstrap(self):
        rows = toy_rows()
        parts = {'subset': [0, 3, 5, 7, 11, 13], 'rest': [i for i in range(24) if i not in (0, 3, 5, 7, 11, 13)]}
        weights = {'e': {('E11', 'h1'): 1, ('E11', 'manual'): -1}, 'f': {('E11', 'h2'): 0.5, ('E11', 'h1'): 0.5, ('E10', 'manual'): -1}}
        frozen = sub.bootstrap(rows, parts, weights, repetitions=300, seed=13)
        draws = ph.subset_draws(rows, parts, weights, repetitions=300, seed=13)
        for e in weights:
            for o in ana.OUTCOMES:
                for p in sub.PARTS:
                    self.assertEqual(ph.interval(draws[(e, o, p)]), frozen[e][o][p]['interval_pp'])
                diff = [a - b for a, b in zip(draws[(e, o, 'subset')], draws[(e, o, 'rest')])]
                self.assertEqual(ph.interval(diff), frozen[e][o]['difference']['interval_pp'])


if __name__ == '__main__':
    unittest.main()
