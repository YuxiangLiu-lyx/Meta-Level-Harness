"""Pre-push cleanup (G6 decision item 5): text replacement with raw-store originals and history rewrite."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import prepush_cleanup_v2 as pc

ENV = {'GIT_AUTHOR_NAME': 'T', 'GIT_AUTHOR_EMAIL': 't@example.invalid', 'GIT_COMMITTER_NAME': 'T',
       'GIT_COMMITTER_EMAIL': 't@example.invalid', 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull}
NOTE = 'History note (TEST): rewritten; original {old}.'


def run(repo, *args, date=None):
    env = {**os.environ, **ENV}
    if date:
        env['GIT_AUTHOR_DATE'] = env['GIT_COMMITTER_DATE'] = date
    return subprocess.run(['git', *args], cwd=repo, env=env, capture_output=True, text=True, check=True).stdout.strip()


class Cleanup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo, self.raw = Path(self.temp.name) / 'repo', Path(self.temp.name) / 'raw'
        self.repo.mkdir()
        run(self.repo, 'init', '-q', '-b', 'main')
        (self.repo / 'keep.txt').write_text('public\n')
        run(self.repo, 'add', '-A')
        run(self.repo, 'commit', '-q', '-m', 'base', date='1700000000 +0000')
        self.base = run(self.repo, 'rev-parse', 'HEAD')
        (self.repo / 'other.txt').write_text('unrelated\n')
        run(self.repo, 'add', '-A')
        run(self.repo, 'commit', '-q', '-m', 'unchanged commit', date='1700000100 +0000')
        self.unchanged = run(self.repo, 'rev-parse', 'HEAD')
        (self.repo / 'scores' / 'a').mkdir(parents=True)
        (self.repo / 'scores' / 'a' / 'score.json').write_text('{"check": "zz_secret_check_floor"}\n')
        (self.repo / 'manifest.json').write_text('{"files": ["zz_secret_check_floor.cedar"]}\n')
        (self.repo / 'report.md').write_text('The zz secret requirement sentence.\n')
        run(self.repo, 'add', '-A')
        run(self.repo, 'commit', '-q', '-m', 'add evidence\n\nbody line', date='1700000200 +0800')
        (self.repo / 'later.txt').write_text('later\n')
        run(self.repo, 'add', '-A')
        run(self.repo, 'commit', '-q', '-m', 'later commit', date='1700000300 +0000')
        self.old_head = run(self.repo, 'rev-parse', 'HEAD')
        self.replacement = Path(self.temp.name) / 'report.sanitized.md'
        self.replacement.write_text('An abstract description of the requirement.\n')

    def texts(self):
        return pc.replace_texts([('report.md', self.replacement)], 'record/texts.json', self.repo, self.raw, 'test')

    def test_replace_text_copies_original_and_records_blobs(self):
        original = (self.repo / 'report.md').read_bytes()
        record = self.texts()
        entry = record['texts'][0]
        self.assertEqual((self.raw / entry['external_path_rel']).read_bytes(), original)
        self.assertEqual((self.repo / 'report.md').read_bytes(), self.replacement.read_bytes())
        self.assertEqual(entry['original_blob'], run(self.repo, 'rev-parse', 'HEAD:report.md'))
        self.assertEqual(pc.verify_texts(record, self.repo, self.raw), [])
        (self.repo / 'report.md').write_text('edited again\n')
        self.assertTrue(pc.verify_texts(record, self.repo, self.raw))
        with self.assertRaises(FileExistsError):
            self.texts()

    def test_rewrite_drops_replaces_and_keeps_metadata(self):
        record = pc.rewrite(self.repo, self.base, ['scores', 'manifest.json'], self.texts()['texts'], NOTE)
        commits = record['commits']
        self.assertEqual([c['tree_changed'] for c in commits], [False, True, True])
        self.assertEqual(commits[0]['new'], self.unchanged)  # unchanged tree and parent keep the ID
        new_head = run(self.repo, 'rev-parse', 'HEAD')
        self.assertEqual(new_head, record['new_head'])
        self.assertNotEqual(new_head, self.old_head)
        for c in commits[1:]:
            names = run(self.repo, 'ls-tree', '-r', '--name-only', c['new']).splitlines()
            self.assertNotIn('manifest.json', names)
            self.assertFalse(any(n.startswith('scores/') for n in names))
            self.assertEqual(run(self.repo, 'show', f'{c["new"]}:report.md'), 'An abstract description of the requirement.')
            self.assertIn(f'original {c["old"]}.', run(self.repo, 'log', '-1', '--format=%B', c['new']))
        evidence = commits[1]['new']
        self.assertEqual(run(self.repo, 'log', '-1', '--format=%ad|%cd|%an', '--date=raw', evidence),
                         '1700000200 +0800|1700000200 +0800|T')
        self.assertTrue(run(self.repo, 'log', '-1', '--format=%B', evidence).startswith('add evidence\n\nbody line\n\nHistory note'))
        self.assertEqual(record['removed_blobs_still_reachable'], {})
        objects = run(self.repo, 'rev-list', '--objects', '--all')
        for oid in record['removed_blobs_sha1']:
            self.assertNotIn(oid, objects)
        # The working tree is untouched; the index follows the new HEAD, so the dropped files are now untracked.
        self.assertTrue((self.repo / 'scores' / 'a' / 'score.json').exists())
        status = run(self.repo, 'status', '--porcelain')
        self.assertIn('?? manifest.json', status)
        self.assertIn('?? scores/', status)
        self.assertNotIn('report.md', status)

    def test_dry_run_moves_nothing(self):
        record = pc.rewrite(self.repo, self.base, ['scores'], [], NOTE, dry_run=True)
        self.assertIsNone(record['new_head'])
        self.assertEqual(run(self.repo, 'rev-parse', 'HEAD'), self.old_head)
        self.assertEqual([c['dropped_paths'] for c in record['commits']], [0, 1, 1])

    def test_unrecorded_blob_at_a_replaced_path_fails_closed(self):
        texts = self.texts()['texts']
        texts[0] = {**texts[0], 'original_blob': '0' * 40}
        with self.assertRaises(ValueError):
            pc.rewrite(self.repo, self.base, [], texts, NOTE)
        self.assertEqual(run(self.repo, 'rev-parse', 'HEAD'), self.old_head)

    def test_non_linear_history_is_refused(self):
        run(self.repo, 'checkout', '-q', '-b', 'side', self.unchanged)
        (self.repo / 'side.txt').write_text('side\n')
        run(self.repo, 'add', 'side.txt')
        run(self.repo, 'commit', '-q', '-m', 'side')
        run(self.repo, 'checkout', '-q', 'main')
        run(self.repo, 'merge', '-q', '--no-ff', '-m', 'merge', 'side')
        with self.assertRaises(ValueError):
            pc.rewrite(self.repo, self.base, ['scores'], [], NOTE)

    def test_unsupported_commit_header_is_refused(self):
        with self.assertRaises(ValueError):
            pc.parse_commit(b'tree ' + b'1' * 40 + b'\nparent ' + b'2' * 40 + b'\ngpgsig x\n\nmsg\n')


if __name__ == '__main__':
    unittest.main()
