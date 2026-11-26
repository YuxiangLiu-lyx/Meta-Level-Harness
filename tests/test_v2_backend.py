"""Protocol v2 backend: timeout clock, process-group kill, attempt identity, cap, stop statuses."""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_fakes import fake_codex, pid_alive, runtime_config, set_mode
from harness_lab.backend_v2 import KILL_GRACE_SECONDS, BudgetExhausted, CodexBackendV2, IncompleteAttempt, classify


def wait_dead(pid, seconds=5):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if not pid_alive(pid):
            return True
        time.sleep(0.05)
    return False


class BackendV2(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)
        self.binary = fake_codex(self.tmp / 'bin')
        self.raw = self.tmp / 'raw'

    def backend(self, timeout=5, max_attempts=50):
        return CodexBackendV2(runtime_config(self.binary, self.raw, timeout, max_attempts), self.tmp / 'ledger.jsonl')

    def run_one(self, backend, task='t1', repeat='r01', attempt='a1', prompt='prompt'):
        return backend.run('EX', task, repeat, attempt, prompt, self.tmp / 'out' / task / repeat / attempt)

    def test_fake_binary_sleeping_past_limit_is_killed_with_its_group(self):
        set_mode(self.binary, 'sleep')
        result = self.run_one(self.backend(timeout=1))
        self.assertEqual(result['status'], 'TIMEOUT')
        self.assertEqual(result['elapsed_clock'], 'time.monotonic')
        self.assertGreaterEqual(result['elapsed_seconds'], 1)
        self.assertLess(result['elapsed_seconds'], 1 + KILL_GRACE_SECONDS)
        self.assertLess(result['wall_started_unix'], result['wall_ended_unix'])
        self.assertIn('wall_minus_monotonic_seconds', result)
        child = int((self.binary.parent / 'child.pid').read_text())
        self.assertTrue(wait_dead(child), 'child in the process group survived the timeout')
        self.assertIsNone(result['final_response'])

    def test_sigterm_ignoring_group_is_killed_after_grace(self):
        set_mode(self.binary, 'sleep_ignore_term')
        result = self.run_one(self.backend(timeout=1))
        self.assertEqual(result['status'], 'TIMEOUT')
        self.assertGreaterEqual(result['elapsed_seconds'], 1 + KILL_GRACE_SECONDS)
        self.assertLess(result['elapsed_seconds'], 1 + KILL_GRACE_SECONDS + 3)
        self.assertTrue(wait_dead(int((self.binary.parent / 'child.pid').read_text())))

    def test_stragglers_are_killed_after_normal_exit(self):
        set_mode(self.binary, 'straggler')
        result = self.run_one(self.backend())
        self.assertEqual(result['status'], 'COMPLETED')
        self.assertTrue(result['process_group_stragglers_killed'])
        self.assertTrue(wait_dead(int((self.binary.parent / 'child.pid').read_text())))

    def test_repeat_ids_never_share_a_cache_entry(self):
        backend = self.backend()
        a = self.run_one(backend, repeat='r01')
        b = self.run_one(backend, repeat='r02')
        self.assertNotEqual(a['cache_key'], b['cache_key'])
        self.assertNotEqual(a['raw_directory'], b['raw_directory'])
        self.assertEqual(backend.attempts_used(), 2)
        again = self.run_one(backend, repeat='r01')
        self.assertEqual(again, a)
        self.assertEqual(backend.attempts_used(), 2, 'a cached attempt must not start a new session')
        identity = lambda **k: backend.identity(**{**dict(experiment_id='E', task_id='t', repeat_id='r01', attempt_id='a1',
                                                          prompt='p', output_schema=None), **k})
        base = identity()
        for change in [dict(experiment_id='F'), dict(task_id='u'), dict(repeat_id='r02'), dict(attempt_id='a2'), dict(prompt='q')]:
            self.assertNotEqual(json.dumps(base, sort_keys=True), json.dumps(identity(**change), sort_keys=True))

    def test_attempt_cap_and_no_silent_retry(self):
        backend = self.backend(max_attempts=1)
        self.run_one(backend, task='t1')
        with self.assertRaises(BudgetExhausted):
            self.run_one(backend, task='t2')

    def test_incomplete_attempt_is_refused(self):
        backend = self.backend()
        (self.tmp / 'out/t1/r01/a1').mkdir(parents=True)
        with self.assertRaises(IncompleteAttempt):
            self.run_one(backend)

    def test_single_infrastructure_retry_for_timeout(self):
        set_mode(self.binary, 'sleep')
        backend = self.backend(timeout=1)
        result = backend.run_with_infra_retry('EX', 't1', 'g1', 'a1', 'prompt', self.tmp / 'out/t1')
        self.assertEqual([a['attempt_id'] for a in result['attempts']], ['a1', 'a1-retry-1'])
        self.assertEqual(result['status'], 'TIMEOUT')
        self.assertEqual(backend.attempts_used(), 2)

    def test_completed_answers_are_never_retried(self):
        set_mode(self.binary, 'invalid')
        backend = self.backend()
        result = backend.run_with_infra_retry('EX', 't1', 'g1', 'a1', 'prompt', self.tmp / 'out/t1')
        self.assertEqual(result['status'], 'COMPLETED')
        self.assertEqual(len(result['attempts']), 1)

    def test_usage_auth_and_tool_events_are_stop_statuses(self):
        backend = self.backend()
        for mode, expected in [('usage', 'USAGE_LIMIT'), ('auth', 'AUTH_FAILURE'), ('tool', 'PROTOCOL_VIOLATION')]:
            set_mode(self.binary, mode)
            result = backend.run_with_infra_retry('EX', 'task-' + mode, 'g1', 'a1', 'p', self.tmp / 'out' / mode)
            self.assertEqual(result['status'], expected)
            self.assertEqual(len(result['attempts']), 1, mode + ' must not be retried')

    def test_classification_never_upgrades_failures(self):
        self.assertEqual(classify({'status': 'TIMEOUT', 'errors': []}, 'session 14290 closed'), 'TIMEOUT')
        self.assertEqual(classify({'status': 'INFRA_FAILURE', 'errors': []}, 'stream disconnected'), 'INFRA_FAILURE')
        self.assertEqual(classify({'status': 'COMPLETED', 'errors': []}, '401'), 'COMPLETED')

    def test_v1_runtime_config_is_rejected(self):
        v1 = json.loads((Path(__file__).resolve().parents[1] / 'configs/runtime.json').read_text())
        with self.assertRaises(ValueError):
            CodexBackendV2(v1, self.tmp / 'ledger.jsonl')


if __name__ == '__main__':
    unittest.main()
