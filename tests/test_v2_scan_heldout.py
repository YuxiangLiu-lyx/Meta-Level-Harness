"""History-wide held-out scan (G5 decision): fingerprints, exclusions, blob decoding, git history walk."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import scan_heldout_v2 as sh

REQ = 'A night shift auditor or a deputy warden may unlock the vault only when the alarm panel is disarmed and logged.'
SHARED = 'The people involved are listed below and each person may hold more than one role at a time today.'
POLICY = 'permit(principal, action == Action::"unlockVault", resource) when { principal.vaultClearanceTier >= 3 && context.alarmPanelState == "off" };'


def prints():
    p = sh.Fingerprints()
    p.add('heldout', 'requirements', REQ + ' ' + SHARED, 'fam-unlockVault-T3-001')
    p.add('excluded', 'requirements', SHARED)
    p.add('heldout', 'reference_policy', POLICY, 'fam-unlockVault-T3-001')
    p.add('heldout', 'identifier', POLICY, 'fam-unlockVault-T3-001')
    p.add_features('heldout', 'check_name', {'deputy_warden_unlock_floor'}, 'fam-unlockVault-T3-001')
    return p.final(sh.id_tokens(['fam-unlockVault-T3-001']))


class Features(unittest.TestCase):
    def test_exclusions_and_allowed_id_tokens(self):
        final, stats = prints()
        self.assertTrue(final['requirements'])
        self.assertFalse(sh.prose_shingles(SHARED) & final['requirements'].keys(), 'shared template text is dropped')
        self.assertIn('vaultClearanceTier', final['identifier'])
        self.assertNotIn('unlockVault', final['identifier'], 'tokens of scenario IDs are allowed')
        self.assertEqual(stats['requirements']['used'], len(final['requirements']))

    def test_exclusions_are_pooled_across_kinds(self):
        p = sh.Fingerprints()
        plan = 'def check(): """the deputy warden may unlock the vault after review""" return floor(policy)'
        p.add('heldout', 'verification_plan', plan, 's1')
        p.add('excluded', 'requirements', 'Rule: the deputy warden may unlock the vault after review by the board.')
        final, _ = p.final()
        self.assertFalse(sh.code_shingles('the deputy warden may unlock the vault after review') & final['verification_plan'].keys())
        self.assertTrue(final['verification_plan'], 'plan-only code shingles remain')

    def test_blob_decoding_json_zip_and_binary(self):
        final, _ = prints()
        escaped = json.dumps({'final_response': json.dumps({'policy': POLICY})}).encode()
        texts, reason = sh.blob_texts(escaped, 'x.json')
        self.assertIsNone(reason)
        self.assertIn('reference_policy', sh.match(texts, final))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            z.writestr('inner/notes.md', 'see deputy_warden_unlock_floor')
        texts, reason = sh.blob_texts(buf.getvalue(), 'a.zip')
        self.assertEqual(sh.match(texts, final), {'check_name': {'deputy_warden_unlock_floor'}})
        self.assertEqual(sh.blob_texts(b'\x00\x01binary', 'b.bin'), ([], 'binary'))
        self.assertEqual(sh.match([('t', 'An unrelated sentence about nothing at all in this repository file here.')], final), {})


class History(unittest.TestCase):
    def test_scan_walks_all_commits_and_marks_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            run = lambda *a: subprocess.run(['git', '-C', str(repo), *a], check=True, capture_output=True)
            run('init', '-q')
            run('config', 'user.email', 't@example.invalid')
            run('config', 'user.name', 't')
            (repo / 'leak.md').write_text('Quote: ' + REQ)
            (repo / 'clean.md').write_text('nothing here')
            run('add', '.')
            run('commit', '-q', '-m', 'first')
            (repo / 'leak.md').write_text('removed')
            run('commit', '-q', '-am', 'second')
            final, _ = prints()
            result = sh.scan(repo, final)
            report, evidence = sh.summarize(result, final)
            self.assertEqual([r['path'] for r in report], ['leak.md'])
            row = report[0]
            self.assertEqual((len(row['commits']), row['in_head'], row['in_pushed_history']), (1, False, False))
            self.assertEqual(row['test_scenarios_implicated'], 1)
            self.assertTrue(row['pre_extraction_only'], 'no commit holds the extraction marker')
            self.assertNotIn('vault', json.dumps(report), 'the report holds no matched text')
            self.assertTrue(evidence[0]['features']['requirements'])
            (repo / 'data').mkdir()
            (repo / sh.EXTRACTION_MARKER).write_text('{}')
            (repo / 'notes.md').write_text('Copied: ' + REQ)
            run('add', '.')
            run('commit', '-q', '-m', 'third')
            report, _ = sh.summarize(sh.scan(repo, final), final)
            rows = {r['path']: r for r in report}
            self.assertFalse(rows['notes.md']['pre_extraction_only'])
            self.assertTrue(rows['notes.md']['in_head'])
            self.assertTrue(rows['leak.md']['pre_extraction_only'])

    def test_escaped_and_unescaped_copies_give_the_same_features(self):
        p = sh.Fingerprints()
        p.add('excluded', 'generated_policy', json.dumps({'policy': POLICY + '\nforbid(principal, action, resource) unless { principal.isActiveMember };'}))
        p.add('heldout', 'generated_policy', POLICY + '\npermit(principal, action, resource) when { resource.vaultHasSecondLock };', 's1')
        final, _ = p.final()
        self.assertFalse(sh.code_shingles(POLICY) & final['generated_policy'].keys(), 'shared policy text is dropped through JSON escaping')
        self.assertTrue(final['generated_policy'])


if __name__ == '__main__':
    unittest.main()
