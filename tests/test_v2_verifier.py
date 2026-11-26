"""Protocol v2 verifier: per-attempt immutable logs and no writes into scenario directories."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_fakes import RAW, ROOT, copy_scenario, first_validation_scenario, verifier_config
from harness_lab import verifier as v1
from harness_lab.verifier_v2 import MaterialsChanged, VerifierV2, load_plan_no_bytecode, tree_state

POLICY = 'permit(principal, action, resource);'


@unittest.skipUnless(RAW.is_dir(), 'external raw store is not present on this host')
class VerifierV2Evidence(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)
        record, _ = first_validation_scenario()
        self.record = copy_scenario(record, self.tmp / 'raw')
        self.verifier = VerifierV2(verifier_config(self.tmp / 'bin'), {'records': [self.record]}, self.tmp / 'raw')

    def score(self, task, attempt='a1', out=None):
        return self.verifier.score(self.record['id'], POLICY, out or self.tmp / 'scores' / task / attempt, 'EX', task, attempt)

    def test_identical_policies_from_different_tasks_keep_separate_logs(self):
        a = self.score('meta-r01-g1-s')
        b = self.score('refine-r01-g1-s')
        self.assertNotEqual(a['raw_directory'], b['raw_directory'])
        self.assertNotEqual(a['cache_key'], b['cache_key'])
        self.assertGreater(a['semantic_check_count'], 0)
        for result in (a, b):
            raw = Path(result['raw_directory'])
            for name, digest in result['raw_sha256'].items():
                self.assertEqual(hashlib.sha256((raw / name).read_bytes()).hexdigest(), digest)
            self.assertEqual([c['raw_sha256'] for c in result['checks']],
                             [result['raw_sha256'][f'check-{i:02}.json'] for i in range(len(result['checks']))])
        self.assertEqual(self.score('meta-r01-g1-s'), a, 'a saved score is returned unchanged')

    def test_existing_log_directory_is_never_overwritten(self):
        first = self.score('t1')
        before = {p.name: p.read_bytes() for p in Path(first['raw_directory']).iterdir()}
        with self.assertRaisesRegex(RuntimeError, 'refusing to overwrite'):
            self.score('t1', out=self.tmp / 'scores-elsewhere' / 't1')
        self.assertEqual(before, {p.name: p.read_bytes() for p in Path(first['raw_directory']).iterdir()})

    def test_evaluation_leaves_scenario_directory_byte_identical(self):
        folder = self.verifier.folder(self.record['id'])
        before = tree_state(folder)
        saved = sys.dont_write_bytecode
        sys.dont_write_bytecode = False  # the loader itself must not write bytecode
        try:
            self.score('t1')
        finally:
            sys.dont_write_bytecode = saved
        self.assertEqual(tree_state(folder), before)
        self.assertFalse(any(p.name == '__pycache__' for p in folder.rglob('*')))

    def test_modified_scenario_directory_is_detected(self):
        folder = self.verifier.folder(self.record['id'])
        (folder / 'intent.md').write_text('changed')
        with self.assertRaises(MaterialsChanged):
            self.score('t1')

    def test_v2_plan_loader_matches_v1_loader_on_all_development_scenarios(self):
        manifest = json.loads((ROOT / 'data/manifest_v2.json').read_text())
        self.assertEqual(len(manifest['records']), 120)
        saved = sys.dont_write_bytecode
        sys.dont_write_bytecode = True
        try:
            for record in manifest['records']:
                copy = copy_scenario(record, self.tmp / 'plans')
                folder = self.tmp / 'plans' / copy['scenario_directory_rel']
                self.assertEqual(load_plan_no_bytecode(folder), v1.load_plan(folder), record['id'])
        finally:
            sys.dont_write_bytecode = saved


if __name__ == '__main__':
    unittest.main()
