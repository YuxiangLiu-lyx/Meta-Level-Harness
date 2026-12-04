"""A moved raw store must be read through explicit roots, never by rewriting records."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'scripts'))
from harness_lab.raw_store import RawStore, from_configs

OLD = '/Users/liuyuxiang/Documents/USA/599/harness_experiment_raw'
NEW = '/Users/liuyuxiang/developer/harness_experiment_raw'
PACKAGE = ROOT / 'artifacts/posthoc/P1-20261111-midreport/review_bundle'


class RawStoreResolution(unittest.TestCase):
    def test_recorded_path_maps_to_current_root(self):
        store = RawStore(NEW, [OLD])
        self.assertEqual(store.resolve(OLD + '/codex/smoke-01'), Path(NEW) / 'codex/smoke-01')
        self.assertEqual(store.resolve(NEW + '/verifier/abc'), Path(NEW) / 'verifier/abc')
        self.assertEqual(store.resolve(OLD), Path(NEW))

    def test_unknown_relative_or_escaping_paths_are_rejected(self):
        store = RawStore(NEW, [OLD])
        for bad in ['/tmp/codex/smoke-01', 'codex/smoke-01', OLD + '/../secret', OLD + '_other/codex',
                    '/Users/liuyuxiang/Documents/USA/599']:
            with self.assertRaises(ValueError):
                store.resolve(bad)

    def test_roots_come_from_runtime_configs(self):
        store = from_configs(ROOT)
        self.assertEqual(store.current_root, Path(NEW))
        self.assertEqual([str(r) for r in store.recorded_roots], [OLD])
        self.assertEqual(from_configs(ROOT, current_root='/x/raw').current_root, Path('/x/raw'))

    def test_v2_runtime_changes_only_protocol_raw_root_and_attempt_cap(self):
        # At M0 only protocol and raw_root differed; Phase 0 (E6) replaced the v1 cap key
        # with the v2 attempt cap and ledger. All experimental runtime fields are unchanged.
        v1 = json.loads((ROOT / 'configs/runtime.json').read_text())
        v2 = json.loads((ROOT / 'configs/runtime_v2.json').read_text())
        self.assertEqual(set(v1) - set(v2), {'max_logical_tasks'})
        # The E14R amendment (2026-12-03) added the 429 rate-limit retry rule.
        self.assertEqual(set(v2) - set(v1), {'max_attempts', 'attempt_cap_scope', 'ledger',
                                             'rate_limit_retry_waits_seconds', 'rate_limit_retry_rule'})
        self.assertEqual({k for k in v1 if k in v2 and v1[k] != v2[k]}, {'protocol', 'raw_root'})
        self.assertEqual(v1['raw_root'], OLD)
        self.assertEqual(v2['raw_root'], NEW)


@unittest.skipUnless(Path(NEW).is_dir(), 'external raw store is not present on this host')
class ExportFromMovedStore(unittest.TestCase):
    def test_export_from_moved_store_reproduces_p1_package_bytes(self):
        from export_review_bundle import export
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'package'
            summary = export(ROOT, out, Path(NEW))
            self.assertEqual(summary['missing'], [])
            self.assertEqual(summary['historical_evidence_gaps'], 61)
            self.assertEqual((out / 'manifest.json').read_bytes(), (PACKAGE / 'manifest.json').read_bytes())
            self.assertEqual((out / 'index.json').read_bytes(), (PACKAGE / 'index.json').read_bytes())
            exported = sorted(p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file())
            original = sorted(p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob('*') if p.is_file())
            self.assertEqual(exported, original)
            for name in exported:
                self.assertEqual((out / name).read_bytes(), (PACKAGE / name).read_bytes(), name)


if __name__ == '__main__':
    unittest.main()
