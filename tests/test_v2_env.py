"""Protocol v2 environment pin and unchanged experimental runtime."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

from harness_lab.env_v2 import interpreter_status, require_v2_environment

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTAL = ['binary', 'requested_model', 'reasoning_effort', 'task_timeout_seconds', 'overrides', 'disabled_features',
                'enabled_features', 'wrapper_retries', 'infrastructure_retry_limit']


class Environment(unittest.TestCase):
    def test_tests_run_under_the_pinned_interpreter(self):
        status = interpreter_status()
        self.assertTrue(status['same_interpreter'], status)
        self.assertEqual(status['version'], '3.13.7')
        require_v2_environment()
        self.assertTrue(sys.dont_write_bytecode)

    def test_experimental_runtime_is_unchanged_from_v1_1(self):
        v1 = json.loads((ROOT / 'configs/runtime.json').read_text())
        v2 = json.loads((ROOT / 'configs/runtime_v2.json').read_text())
        for key in EXPERIMENTAL:
            self.assertEqual(v1[key], v2[key], key)
        # Cap amended from 4,500 to 6,500 for E11, from 6,500 to 7,500 for E12 (G5), and from 7,500 to 8,000 for the E12
        # same-batch controls (G6); disclosed amendments, docs/RESEARCH_PROTOCOL.md. Every other experimental runtime key
        # stays equal to v1.1 (loop above).
        self.assertEqual((v2['protocol'], v2['max_attempts'], v2['ledger']), ('v2', 11000, 'artifacts/task_ledger_v2.jsonl'))
        e0 = json.loads((ROOT / 'artifacts/experiments/E0-20261110-preflight/environment.json').read_text())
        self.assertEqual(hashlib.sha256(Path(v2['binary']).read_bytes()).hexdigest(), e0['cli_sha256'])

    def test_v2_verifier_uses_moved_pinned_binaries(self):
        v1 = json.loads((ROOT / 'configs/verifier.json').read_text())
        v2 = json.loads((ROOT / 'configs/verifier_v2.json').read_text())
        self.assertEqual(v1['downloads'], v2['downloads'])
        self.assertEqual(v1['timeout_seconds'], v2['timeout_seconds'])
        for name in ['cedar', 'cvc5']:
            self.assertTrue(v1[name].startswith('/Users/liuyuxiang/Documents/USA/599/harness_experiment_raw/'))
            self.assertTrue(v2[name].startswith('/Users/liuyuxiang/developer/harness_experiment_raw/'))
            self.assertEqual(v1[name].split('/dependencies/')[1], v2[name].split('/dependencies/')[1])
            self.assertEqual(hashlib.sha256(Path(v2[name]).read_bytes()).hexdigest(), v2['binary_sha256'][name])


if __name__ == '__main__':
    unittest.main()
