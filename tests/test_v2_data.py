"""Protocol v2 data: validation80 re-derivation, disjointness, preregistered test-ID samples."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_fakes import RAW, ROOT
from harness_lab.backend import digest
from harness_lab.data_v2 import domain_of, select_extended, stratified_sample

MANIFEST = json.loads((ROOT / 'data/manifest.json').read_text())
V2 = json.loads((ROOT / 'data/manifest_v2.json').read_text())
SAMPLES = json.loads((ROOT / 'data/test_samples_v2.json').read_text())


class Validation80(unittest.TestCase):
    @unittest.skipUnless(RAW.is_dir(), 'external raw store is not present on this host')
    def test_original_selection_is_rederived_and_extended(self):
        rows = [json.loads(s) for s in (RAW / 'raise/data/splits/v2/splits.jsonl').read_text().splitlines()]
        selected, ordered, heldout, pool = select_extended(rows, 120)
        self.assertEqual([r['id'] for r in selected[:40]], [r['id'] for r in MANIFEST['records']])
        self.assertEqual([r['id'] for r in selected[40:]], V2['splits']['validation80'])
        self.assertEqual(len(ordered), MANIFEST['eligible_groups'])

    def test_splits_are_disjoint_and_never_overwritten(self):
        s = V2['splits']
        self.assertEqual(s['design20'], [r['id'] for r in MANIFEST['records'][:20]])
        self.assertEqual(s['validation20'], [r['id'] for r in MANIFEST['records'][20:]])
        self.assertEqual(len(set(s['validation80'])), 80)
        self.assertEqual(s['validation100'], s['validation20'] + s['validation80'])
        heldout = set(MANIFEST['heldout_ids'])
        for a, b in [('design20', 'validation20'), ('design20', 'validation80'), ('validation20', 'validation80')]:
            self.assertTrue(set(s[a]).isdisjoint(s[b]))
        for name in ['design20', 'validation20', 'validation80']:
            self.assertTrue(heldout.isdisjoint(s[name]))
        families = [r['family'] for r in V2['records']]
        self.assertEqual(len(families), len(set(families)), 'one scenario per family group')
        prep = json.loads((ROOT / 'artifacts/experiments/E6-20261126-v2-infra/data_preparation.json').read_text())
        for rel, sha in prep['files_sha256'].items():
            self.assertEqual(digest((ROOT / rel).read_bytes()), sha, rel)
        lines = (ROOT / 'data/validation100.jsonl').read_text().splitlines()
        self.assertEqual([json.loads(x)['id'] for x in lines], s['validation100'])
        self.assertEqual((ROOT / 'data/validation100.jsonl').read_text(),
                         (ROOT / 'data/validation20.jsonl').read_text() + (ROOT / 'data/validation80.jsonl').read_text())
        for record, text in zip(V2['records'][40:], (ROOT / 'data/validation80.jsonl').read_text().splitlines()):
            self.assertEqual(digest(json.loads(text)), record['input_sha256'])

    def test_v2_records_keep_v1_material_hashes(self):
        for old, new in zip(MANIFEST['records'], V2['records'][:40]):
            self.assertEqual(old['files'], new['files'])
            self.assertEqual(old['input_sha256'], new['input_sha256'])
            self.assertTrue(old['scenario_directory'].endswith('/' + new['scenario_directory_rel']))


class TestSamples(unittest.TestCase):
    def test_saved_samples_reproduce_from_ids_only(self):
        heldout = MANIFEST['heldout_ids']
        a, quota = stratified_sample(heldout, 150, 20261126)
        self.assertEqual(SAMPLES['option_A']['ids'], a)
        self.assertEqual(SAMPLES['option_A']['ids_sha256'], digest(a))
        self.assertEqual(SAMPLES['option_A_fallback_120']['ids'], stratified_sample(a, 120, 20261126)[0])
        self.assertEqual(SAMPLES['option_B']['ids'], sorted(heldout))
        self.assertTrue(set(SAMPLES['option_A_fallback_120']['ids']) <= set(a) <= set(heldout))
        counts = Counter(domain_of(i) for i in heldout)
        for d, n in counts.items():
            self.assertLess(abs(quota[d] - Fraction(150 * n, 375)), 1)
        self.assertTrue(set(heldout).isdisjoint(r['id'] for r in V2['records']))

    def test_stratified_sampling_is_deterministic_and_proportional(self):
        ids = [f'd{k % 7}-fam-T{k % 3 + 1}-{k:03}' for k in range(200)]
        a, qa = stratified_sample(ids, 57, 5)
        self.assertEqual((a, qa), stratified_sample(ids, 57, 5))
        self.assertNotEqual(a, stratified_sample(ids, 57, 6)[0])
        self.assertEqual(len(a), 57)
        self.assertEqual(sum(qa.values()), 57)
        counts = Counter(domain_of(i) for i in ids)
        for d in counts:
            self.assertLess(abs(qa[d] - Fraction(57 * counts[d], 200)), 1)
            self.assertEqual(sum(domain_of(i) == d for i in a), qa[d])
        with self.assertRaises(ValueError):
            stratified_sample(ids, 201)


if __name__ == '__main__':
    unittest.main()
