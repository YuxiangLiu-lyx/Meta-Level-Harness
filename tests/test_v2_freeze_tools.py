"""Protocol v2 freeze tools: snapshot verification and the check of a test spec against the approved proposal."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import check_freeze_snapshot
import prepare_test_v2

PROPOSAL = ROOT / 'artifacts/experiments/E8A-20261126-validation-analysis/test_configuration_proposed.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class SnapshotCheck(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        (self.repo / 'exp').mkdir()
        for name in ['a.txt', 'b.txt']:
            (self.repo / name).write_text(name)
        files = {name: sha((self.repo / name).read_bytes()) for name in ['a.txt', 'b.txt']}
        (self.repo / 'exp/freeze-x.json').write_text(json.dumps({'files': files, 'metadata': {'protocol': 'v2'}, 'freeze_sha256': 'f'}))
        with zipfile.ZipFile(self.repo / 'exp/snapshot-x.zip', 'w') as z:
            for name in files:
                z.write(self.repo / name, name)

    def test_snapshot_names(self):
        self.assertEqual(check_freeze_snapshot.snapshot_for(Path('e/freeze.json')), Path('e/snapshot.zip'))
        self.assertEqual(check_freeze_snapshot.snapshot_for(Path('e/freeze-g0.json')), Path('e/snapshot-g0.zip'))
        self.assertEqual(check_freeze_snapshot.snapshot_for(Path('e/freeze-config.json')), Path('e/snapshot-config.zip'))

    def test_later_working_tree_change_is_reported_but_snapshot_still_verifies(self):
        (self.repo / 'b.txt').write_text('changed later')
        r = check_freeze_snapshot.check(Path('exp/freeze-x.json'), self.repo)
        self.assertTrue(r['snapshot_matches_all'])
        self.assertEqual((r['working_tree_matches'], r['working_tree_changed']), (False, ['b.txt']))

    def test_snapshot_mismatch_or_missing_file_fails(self):
        with zipfile.ZipFile(self.repo / 'exp/snapshot-x.zip', 'w') as z:
            z.writestr('a.txt', 'tampered')
        r = check_freeze_snapshot.check(Path('exp/freeze-x.json'), self.repo)
        self.assertFalse(r['snapshot_matches_all'])
        self.assertEqual((r['snapshot_mismatch'], r['snapshot_missing']), (['a.txt'], ['b.txt']))


@unittest.skipUnless(PROPOSAL.exists(), 'validation analysis not present')
class TestConfigurationCheck(unittest.TestCase):
    def setUp(self):
        self.proposal = json.loads(PROPOSAL.read_text())
        self.samples = json.loads((ROOT / 'data/test_samples_v2.json').read_text())
        units = [{'harness': u['harness'], 'generation_run': u['generation_run']} for u in self.proposal['harness_units']]
        self.option = self.proposal['option']
        self.spec = {'test_option': self.option, 'unit_sets': [{'split': self.option, 'units': units}]}

    def test_spec_matching_the_proposal_passes(self):
        option, ids = prepare_test_v2.check_configuration(None, self.spec, {'approved': True, 'option': self.option},
                                                          self.proposal, self.samples)
        self.assertEqual((option, len(ids)), (self.option, self.proposal['test_ids']['count']))

    def test_missing_approval_or_changed_units_are_refused(self):
        with self.assertRaises(SystemExit):
            prepare_test_v2.check_configuration(None, self.spec, {'approved': False, 'option': self.option}, self.proposal, self.samples)
        changed = json.loads(json.dumps(self.spec))
        changed['unit_sets'][0]['units'].pop()
        with self.assertRaises(SystemExit):
            prepare_test_v2.check_configuration(None, changed, {'approved': True, 'option': self.option}, self.proposal, self.samples)
        other = 'option_B' if self.option == 'option_A' else 'option_A'
        with self.assertRaises(SystemExit):
            prepare_test_v2.check_configuration(None, {**self.spec, 'test_option': other}, {'approved': True, 'option': other},
                                                self.proposal, self.samples)


if __name__ == '__main__':
    unittest.main()
