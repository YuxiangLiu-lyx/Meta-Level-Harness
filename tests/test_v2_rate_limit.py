"""E14R amendment: 429 rate-limit retries, with a fake Codex CLI. No model call."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_fakes import RAW, build_repo, fake_codex, runtime_config
import check_batch_integrity_v2 as integrity
import run_policies_v2
from harness_lab.backend_v2 import CodexBackendV2, rate_limited_429
from harness_lab.protocol import create_freeze

WAITS = [600, 1200, 1800, 2400]
E14_429 = [{'type': 'error', 'message': 'exceeded retry limit, last status: 429 Too Many Requests'},
           {'type': 'turn.failed', 'error': {'message': 'exceeded retry limit, last status: 429 Too Many Requests'}}]
E14_TASK = ROOT / 'artifacts/experiments/E14-20261203-direct8/tasks/e14-draft-r06-g1-iot_fleet-readTelemetry-T3-003'


def outcome(status, errors=(), final=None, tools=0):
    return {'status': status, 'errors': list(errors), 'final_response': final, 'tool_events': tools}


RATE_LIMITED = outcome('USAGE_LIMIT', E14_429)
DONE = outcome('COMPLETED', final='{"policy": "x"}')


class Detection(unittest.TestCase):
    def test_the_e14_error_is_a_rate_limit(self):
        self.assertTrue(rate_limited_429(RATE_LIMITED))
        self.assertTrue(rate_limited_429(outcome('USAGE_LIMIT'), 'HTTP 429 Too Many Requests\n'))

    def test_the_saved_e14_attempt(self):
        if not (E14_TASK / 'result.json').exists():
            self.skipTest('E14 task records are kept out of git')
        self.assertTrue(rate_limited_429(json.loads((E14_TASK / 'result.json').read_text())))

    def test_explicit_limits_errors_and_answers_are_not(self):
        for result in [outcome('USAGE_LIMIT', [{'message': "You've hit your usage limit. Try again later."}]),
                       outcome('USAGE_LIMIT', [{'message': '429 Too Many Requests: You exceeded your current quota'}]),
                       outcome('USAGE_LIMIT', [{'message': '429 Too Many Requests'}, {'message': '401 Unauthorized'}]),
                       outcome('AUTH_FAILURE', E14_429), outcome('TIMEOUT'), DONE,
                       outcome('USAGE_LIMIT', E14_429, final='{"policy": "x"}'), outcome('USAGE_LIMIT', E14_429, tools=1)]:
            self.assertFalse(rate_limited_429(result), result)


class BackendRetries(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)

    def backend(self, mode, **overrides):
        binary = fake_codex(self.tmp / 'bin', mode)
        config = {**runtime_config(binary, self.tmp / 'raw'), **overrides}
        (self.tmp / 'raw').mkdir(parents=True, exist_ok=True)
        return CodexBackendV2(config, self.tmp / 'ledger.jsonl')

    def run_task(self, backend, sleeps, waits_seen=None):
        on_wait = (lambda k, w, prev: waits_seen.append((k, w, prev['attempt_id']))) if waits_seen is not None else None
        return backend.run_with_rate_limit_retry('EXR', 'task-1', 'g1', 'a1', 'prompt', self.tmp / 'tasks/task-1', None,
                                                 sleep=sleeps.append, on_wait=on_wait)

    def test_config_holds_the_rule(self):
        config = json.loads((ROOT / 'configs/runtime_v2.json').read_text())
        self.assertEqual(config['rate_limit_retry_waits_seconds'], WAITS)

    def test_two_rate_limits_then_an_answer(self):
        backend, sleeps, seen = self.backend('ratelimit-then-policy:2'), [], []
        result = self.run_task(backend, sleeps, seen)
        self.assertEqual(result['status'], 'COMPLETED')
        self.assertEqual([a['attempt_id'] for a in result['attempts']], ['a1', 'a1-rl1', 'a1-rl2'])
        self.assertEqual(sleeps, [600, 1200])
        self.assertEqual(seen, [(1, 600, 'a1'), (2, 1200, 'a1-rl1')])
        self.assertEqual(backend.attempts_used(), 3)
        for folder in ['task-1', 'task-1-rl1']:
            kept = json.loads((self.tmp / 'tasks' / folder / 'result.json').read_text())
            self.assertEqual(kept['status'], 'USAGE_LIMIT', 'failed attempts stay on disk')

    def test_still_rate_limited_after_four_retries_stops(self):
        backend, sleeps = self.backend('ratelimit'), []
        result = self.run_task(backend, sleeps)
        self.assertEqual(result['status'], 'USAGE_LIMIT')
        self.assertEqual([a['attempt_id'] for a in result['attempts']], ['a1', 'a1-rl1', 'a1-rl2', 'a1-rl3', 'a1-rl4'])
        self.assertEqual(sleeps, WAITS)
        self.assertEqual(backend.attempts_used(), 5)

    def test_explicit_quota_usage_and_auth_errors_are_not_retried(self):
        for mode in ['usage', 'quota429', 'auth']:
            with self.subTest(mode=mode):
                self.tmp = Path(self.temp.name) / mode
                backend, sleeps = self.backend(mode), []
                result = self.run_task(backend, sleeps)
                self.assertNotEqual(result['status'], 'COMPLETED')
                self.assertEqual((len(result['attempts']), sleeps, backend.attempts_used()), (1, [], 1))

    def test_without_the_config_key_nothing_changes(self):
        backend, sleeps = self.backend('ratelimit', rate_limit_retry_waits_seconds=None), []
        result = self.run_task(backend, sleeps)
        self.assertEqual((result['status'], len(result['attempts']), sleeps), ('USAGE_LIMIT', 1, []))

    def test_resume_reuses_saved_retries_without_waiting(self):
        backend, sleeps = self.backend('ratelimit-then-policy:1'), []
        first = self.run_task(backend, sleeps)
        sleeps_again = []
        again = self.run_task(backend, sleeps_again)
        self.assertEqual(again['attempt_id'], first['attempt_id'])
        self.assertEqual((sleeps, sleeps_again, backend.attempts_used()), ([600], [], 2))


@unittest.skipUnless(RAW.is_dir(), 'external raw store is not present on this host')
class Runner(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)

    def prepare(self, mode):
        repo, raw, binary, record = build_repo(self.tmp / 'EX', mode)
        spec = self.tmp / 'spec.json'
        spec.write_text(json.dumps({'experiment_id': 'EX-RL', 'order_seed': 1, 'unit_sets': [
            {'split': 'validation100', 'units': [{'harness': 'manual', 'generation_run': 'g1'},
                                                 {'harness': 'meta-r01', 'generation_run': 'g1'}]}]}))
        run_policies_v2.make_plan('EX-RL', spec, repo)
        base = repo / 'artifacts/experiments/EX-RL'
        files = [base / 'plan.json', *(repo / 'configs').glob('*'), *(repo / 'data').glob('*'), repo / 'artifacts/harnesses/meta.json']
        create_freeze(base / 'freeze.json', files, {'test': True})
        return repo, base

    def test_runner_retries_a_rate_limit_and_logs_the_wait(self):
        repo, base = self.prepare('ratelimit-then-policy:1')
        with mock.patch('harness_lab.backend_v2.wait_seconds') as sleep:
            self.assertEqual(run_policies_v2.run('EX-RL', None, repo), 0)
        self.assertEqual([c.args for c in sleep.call_args_list], [(600,)])
        state = json.loads((base / 'run_state.json').read_text())
        self.assertEqual((state['state'], state['completed_entries'], state['new_attempts']), ('completed', 2, 3))
        waits = [json.loads(x) for x in (base / 'rate_limit_waits.jsonl').read_text().splitlines()]
        self.assertEqual([(w['retry'], w['wait_seconds'], w['after_attempt']) for w in waits], [(1, 600, 'a1')])
        summary = json.loads((base / 'summary.json').read_text())
        self.assertEqual([len(r['attempts']) for r in summary['records']], [2, 1])

    def test_runner_stops_when_still_rate_limited(self):
        repo, base = self.prepare('ratelimit')
        with mock.patch('harness_lab.backend_v2.wait_seconds') as sleep:
            self.assertEqual(run_policies_v2.run('EX-RL', None, repo), 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], WAITS)
        state = json.loads((base / 'run_state.json').read_text())
        self.assertEqual((state['state'], state['reason'], state['new_attempts']), ('stopped', 'USAGE_LIMIT', 5))


class ChainRules(unittest.TestCase):
    def test_valid_chains(self):
        for chain in [[('a1', DONE)], [('a1', RATE_LIMITED), ('a1-rl1', DONE)],
                      [('a1', outcome('TIMEOUT')), ('a1-retry-1', RATE_LIMITED), ('a1-rl1', DONE)],
                      [('a1', RATE_LIMITED), ('a1-rl1', RATE_LIMITED), ('a1-rl2', outcome('TIMEOUT')), ('a1-rl2-retry-1', DONE)]]:
            self.assertEqual(integrity.chain_problems('t', chain), [], chain)

    def test_invalid_chains(self):
        cases = {'not a 429 rate limit': [('a1', DONE), ('a1-rl1', DONE)],
                 'gap in the attempt chain': [('a1', RATE_LIMITED), ('a1-rl2', DONE)],
                 'a completed attempt was retried': [('a1', DONE), ('a1-retry-1', DONE)],
                 'final generation status USAGE_LIMIT': [('a1', RATE_LIMITED)],
                 'retry without its first attempt': [('a1', RATE_LIMITED), ('a1-rl1-retry-1', DONE)]}
        for expected, chain in cases.items():
            self.assertTrue(any(expected in p for p in integrity.chain_problems('t', chain)), (expected, chain))
        explicit = [('a1', outcome('USAGE_LIMIT', [{'message': 'usage limit'}])), ('a1-rl1', DONE)]
        self.assertTrue(any('not a 429' in p for p in integrity.chain_problems('t', explicit)))

    def test_attempt_chain_order_on_disk(self):
        with tempfile.TemporaryDirectory() as temp:
            task = Path(temp) / 'tasks/x'
            for suffix in ['-rl1', '', '-retry-1', '-rl1-retry-1', '-rl2']:
                folder = Path(f'{task}{suffix}')
                folder.mkdir(parents=True)
                (folder / 'result.json').write_text(json.dumps({'suffix': suffix}))
            self.assertEqual([a for a, _ in integrity.attempt_chain(task)],
                             ['a1', 'a1-retry-1', 'a1-rl1', 'a1-rl1-retry-1', 'a1-rl2'])


if __name__ == '__main__':
    unittest.main()
