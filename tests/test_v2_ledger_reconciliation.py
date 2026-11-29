"""Ledger reconciliation for an experiment whose construction and evaluation share one ID (E12; read-only)."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import reconcile_construction_ledger_v2 as rc

E12 = ROOT / 'artifacts/experiments/E12-20261128-hnote1'
RAW = Path(json.loads((ROOT / 'configs/runtime_v2.json').read_text())['raw_root'])


@unittest.skipUnless((E12 / 'integrity.json').exists() and (RAW / 'codex_v2/E12-20261128-hnote1').exists(),
                     'E12 run records or raw store not present')
class Reconcile(unittest.TestCase):
    def test_e12_ledger_is_evaluation_plus_construction(self):
        report = rc.reconcile('E12-20261128-hnote1', E12 / 'integrity.json')
        self.assertTrue(report['passed'], report['problems'])
        self.assertEqual((report['evaluation_attempts'], report['construction_attempts']), (1800, 8))
        self.assertEqual(report['ledger_rows_for_experiment'], 1808)

    def test_other_integrity_problems_fail(self):
        integrity = json.loads((E12 / 'integrity.json').read_text())
        integrity['problems'] = integrity['problems'] + ['1 tool events']
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'integrity.json'
            path.write_text(json.dumps(integrity))
            report = rc.reconcile('E12-20261128-hnote1', path)
        self.assertFalse(report['passed'])


if __name__ == '__main__':
    unittest.main()
