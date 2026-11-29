"""Working-tree held-out scan: extra experiment sources and candidate files (zero calls)."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import scan_heldout_v2 as hs
import scan_worktree_heldout_v2 as sw

SID = 'cloud_tower-castSpell-T1-001'  # fictional scenario ID
POLICY = 'permit ( principal in Tower::Wizard , action == Tower::Action::"castMoonSpell" , resource ) ;'


class ExtraSources(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.raw = Path(self.temp.name)
        evaluation = self.raw / 'codex_v2/EX' / f'ex-d01-g1-{SID}' / 'g1/a1'
        construction = self.raw / 'codex_v2/EX/ex-d01-draft/d01/a1'
        verifier = self.raw / 'verifier_v2/EX' / f'ex-d01-g1-{SID}' / 'a1'
        for folder in (evaluation, construction, verifier):
            folder.mkdir(parents=True)
        (evaluation / 'final.txt').write_text(POLICY)
        (construction / 'final.txt').write_text('{"instruction_blocks": ["Use exact schema identifiers."]}')
        (verifier / 'check-1.json').write_text(json.dumps({'stdout': 'counterexample Tower::Gargoyle::"g1"'}))

    def test_heldout_side_takes_only_test_scenario_outputs(self):
        prints = hs.Fingerprints()
        counts = sw.add_experiment(prints, self.raw, 'EX', {SID})
        self.assertEqual(counts, {'heldout_model_outputs': 1, 'heldout_verifier_outputs': 1})
        final, _ = prints.final()
        self.assertTrue(hs.match([('text', POLICY)], final).get('generated_policy'))

    def test_construction_side_is_excluded(self):
        prints = hs.Fingerprints()
        counts = sw.add_experiment(prints, self.raw, 'EX', {SID}, construction_only=True)
        self.assertEqual(counts, {'excluded_model_outputs': 1})
        final, _ = prints.final()
        self.assertEqual(final['generated_policy'], {})


class ExtraManifest(unittest.TestCase):
    def test_materials_become_heldout_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            raw, repo = Path(temp) / 'raw', Path(temp) / 'repo'
            folder = raw / 'selected_scenarios_x/scenarios' / SID
            (folder / 'references').mkdir(parents=True)
            (folder / '__pycache__').mkdir()
            (folder / 'intent.md').write_text('Only the moon clerk may stamp a lunar ledger after the tide turns twice.')
            (folder / 'references/moon_clerk_stamp_floor.cedar').write_text(POLICY)
            (folder / 'verification_plan.py').write_text('def check_moon_clerk_stamp_floor(): return tide_turns_twice_marker')
            (folder / '__pycache__/x.pyc').write_bytes(b'\x00\x01')
            (repo / 'data').mkdir(parents=True)
            (repo / 'data/m.json').write_text(json.dumps({'records': [
                {'id': SID, 'scenario_directory_rel': f'selected_scenarios_x/scenarios/{SID}'}]}))
            (repo / 'data/i.jsonl').write_text(json.dumps({'id': SID, 'requirements': 'Wizards cast.', 'schema': 'entity Wizard;'}) + '\n')
            prints = hs.Fingerprints()
            got, counts = sw.add_manifest(prints, raw, repo, 'data/m.json', 'data/i.jsonl')
            self.assertEqual((got, counts), ({SID}, {'public_inputs': 1, 'material_files': 3}))
            final, _ = prints.final()
            self.assertIn('moon_clerk_stamp_floor', final['check_name'])
            self.assertTrue(hs.match([('text', POLICY)], final).get('reference_policy'))


class Candidates(unittest.TestCase):
    def test_modified_and_untracked_but_not_ignored(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            run = lambda *a: subprocess.run(['git', '-C', temp, *a], check=True, capture_output=True)
            run('init', '-q')
            (repo / '.gitignore').write_text('ignored/\n')
            (repo / 'tracked.txt').write_text('a')
            run('add', '.')
            run('-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-qm', 'init')
            (repo / 'tracked.txt').write_text('b')
            (repo / 'new.txt').write_text('c')
            (repo / 'ignored').mkdir()
            (repo / 'ignored/secret.txt').write_text('d')
            self.assertEqual(sw.candidate_paths(repo), ['new.txt', 'tracked.txt'])


if __name__ == '__main__':
    unittest.main()
