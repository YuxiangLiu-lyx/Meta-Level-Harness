"""Protocol v2 runner: preregistered scenario-major order, resume, stop rules, status."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v2_fakes import RAW, build_repo, set_mode
import run_policies_v2
import status
from harness_lab.protocol import create_freeze, parse_json
from harness_lab.runner_v2 import build_plan, parse_policy, stop_for_unresolved

UNITS = [{'harness': 'manual', 'generation_run': 'g1'}, {'harness': 'meta-r01', 'generation_run': 'g1'}]


class PlanOrder(unittest.TestCase):
    def test_scenario_major_rotated_order(self):
        ids = {'validation100': [f's{i:03}' for i in range(10)], 'validation20': [f's{i:03}' for i in range(4)]}
        units = [{'harness': h, 'generation_run': 'g1'} for h in ['manual', 'meta-r01', 'refine-r01']]
        extra = [{'harness': 'direct-r02', 'generation_run': 'g1'}]
        plan = build_plan('EX', [{'split': 'validation100', 'units': units}, {'split': 'validation20', 'units': extra}], ids, 7)
        self.assertEqual(plan, build_plan('EX', [{'split': 'validation100', 'units': units}, {'split': 'validation20', 'units': extra}], ids, 7))
        self.assertEqual(plan['planned_generations'], 10 * 3 + 4)
        self.assertEqual(sorted(plan['scenario_permutation']), ids['validation100'])
        self.assertNotEqual(plan['scenario_permutation'], sorted(ids['validation100']))
        seen = []
        for k, sid in enumerate(plan['scenario_permutation']):
            block = [e for e in plan['entries'] if e['scenario_id'] == sid]
            self.assertTrue(all(e['scenario_position'] == k for e in block))
            names = [e['harness'] for e in block]
            full = [u['harness'] for u in units] + (['direct-r02'] if sid in ids['validation20'] else [])
            self.assertEqual(names, full[k % len(full):] + full[:k % len(full)])
            seen += block
        self.assertEqual([e['index'] for e in plan['entries']], list(range(len(plan['entries']))))
        self.assertEqual(seen, plan['entries'], 'scenario-major: each scenario block is contiguous')

    def test_unresolved_threshold_and_policy_parsing(self):
        self.assertFalse(stop_for_unresolved(22, 1140))
        self.assertTrue(stop_for_unresolved(23, 1140))
        ok = {'status': 'COMPLETED', 'final_response': '{"policy": "permit(principal, action, resource);"}'}
        self.assertEqual(parse_policy(ok, parse_json), 'permit(principal, action, resource);')
        for bad in [{'status': 'COMPLETED', 'final_response': '{"policy": "x", "note": 1}'},
                    {'status': 'COMPLETED', 'final_response': 'nope'}, {'status': 'TIMEOUT', 'final_response': None}]:
            self.assertIsNone(parse_policy(bad, parse_json))


@unittest.skipUnless(RAW.is_dir(), 'external raw store is not present on this host')
class RunnerEndToEnd(unittest.TestCase):
    """Fake Codex and fake Cedar in a throwaway repository; no real model or solver."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tmp = Path(self.temp.name)

    def prepare(self, mode, experiment='EX-1', max_attempts=50):
        repo, raw, binary, record = build_repo(self.tmp / experiment, mode, max_attempts=max_attempts)
        spec = self.tmp / f'{experiment}-spec.json'
        spec.write_text(json.dumps({'experiment_id': experiment, 'order_seed': 1,
                                    'unit_sets': [{'split': 'validation100', 'units': UNITS}]}))
        run_policies_v2.make_plan(experiment, spec, repo)
        base = repo / 'artifacts/experiments' / experiment
        files = [base / 'plan.json', *(repo / 'configs').glob('*'), *(repo / 'data').glob('*'), repo / 'artifacts/harnesses/meta.json']
        create_freeze(base / 'freeze.json', files, {'test': True})
        return repo, base, binary

    def ledger(self, repo):
        path = repo / 'artifacts/task_ledger_v2.jsonl'
        return len(path.read_text().splitlines()) if path.exists() else 0

    def test_completes_then_resumes_from_cache(self):
        repo, base, _ = self.prepare('policy')
        self.assertEqual(run_policies_v2.run('EX-1', None, repo), 0)
        self.assertEqual(self.ledger(repo), 2)
        state = json.loads((base / 'run_state.json').read_text())
        self.assertEqual((state['state'], state['completed_entries']), ('completed', 2))
        self.assertEqual(run_policies_v2.run('EX-1', None, repo), 0)
        self.assertEqual(self.ledger(repo), 2, 'resume must reuse cached attempts')
        progress = [json.loads(x) for x in (base / 'progress.jsonl').read_text().splitlines()]
        self.assertEqual([p['source'] for p in progress], ['new', 'new', 'cache', 'cache'])
        summary = status.summarize(base, repo)
        self.assertEqual((summary['completed_evaluations'], summary['planned'], summary['v2_ledger']['used']), (2, 2, 2))

    def test_pause_after_max_new_attempts(self):
        repo, base, _ = self.prepare('policy')
        self.assertEqual(run_policies_v2.run('EX-1', 1, repo), 0)
        state = json.loads((base / 'run_state.json').read_text())
        self.assertEqual((state['state'], state['new_attempts']), ('paused', 1))

    def test_stop_conditions(self):
        for k, (mode, reason) in enumerate([('usage', 'USAGE_LIMIT'), ('auth', 'AUTH_FAILURE'), ('tool', 'PROTOCOL_VIOLATION')]):
            experiment = f'EX-stop{k}'
            repo, base, _ = self.prepare(mode, experiment)
            self.assertEqual(run_policies_v2.run(experiment, None, repo), 3)
            state = json.loads((base / 'run_state.json').read_text())
            self.assertEqual((state['state'], state['reason']), ('stopped', reason))
            self.assertEqual(self.ledger(repo), 1, 'no model call after a stop status')
            self.assertTrue((base / 'interruptions.jsonl').exists())

    def test_freeze_failure_stops_before_any_call(self):
        repo, base, _ = self.prepare('policy')
        (repo / 'configs/public_instructions.txt').write_text('changed')
        with self.assertRaises(RuntimeError):
            run_policies_v2.run('EX-1', None, repo)
        self.assertEqual(self.ledger(repo), 0)

    def test_named_freeze(self):
        """E11 path: a superseded freeze stays in place; the runner checks the freeze named by --freeze."""
        repo, base, _ = self.prepare('policy')
        files = [Path(f) for f in json.loads((base / 'freeze.json').read_text())['files']]
        notes = repo / 'notes.txt'
        notes.write_text('first')
        create_freeze(base / 'freeze-old.json', [*files, notes], {'test': True})
        notes.write_text('amended')
        create_freeze(base / 'freeze-g4a.json', [*files, notes], {'test': True})
        with self.assertRaises(RuntimeError):
            run_policies_v2.run('EX-1', None, repo, freeze_name='freeze-old')
        with self.assertRaises(FileNotFoundError):
            run_policies_v2.run('EX-1', None, repo, freeze_name='freeze-missing')
        for bad in ['../freeze', 'freeze.json', 'other', 'freeze-']:
            with self.assertRaises(ValueError):
                run_policies_v2.run('EX-1', None, repo, freeze_name=bad)
        self.assertEqual(self.ledger(repo), 0)
        self.assertEqual(run_policies_v2.run('EX-1', None, repo, freeze_name='freeze-g4a'), 0)
        state = json.loads((base / 'run_state.json').read_text())
        self.assertEqual((state['state'], state['freeze']), ('completed', 'freeze-g4a.json'))
        self.assertEqual(state['freeze_sha256'], json.loads((base / 'freeze-g4a.json').read_text())['freeze_sha256'])
        self.assertEqual(self.ledger(repo), 2)

    def test_incomplete_attempt_stops_batch(self):
        repo, base, _ = self.prepare('policy')
        plan = json.loads((base / 'plan.json').read_text())
        (base / 'tasks' / plan['entries'][0]['task_id']).mkdir(parents=True)
        self.assertEqual(run_policies_v2.run('EX-1', None, repo), 3)
        self.assertEqual(json.loads((base / 'run_state.json').read_text())['reason'], 'INCOMPLETE_ATTEMPT')
        self.assertEqual(self.ledger(repo), 0)

    def test_spec_named_test_manifest_inputs_and_interim_coverage(self):
        """E10 path: a spec names its own data manifest and public inputs; the default
        validation files are absent. The interim loader counts only complete scenarios."""
        import analyze_v2
        from unittest import mock
        repo, raw, binary, record = build_repo(self.tmp / 'EX-T', 'policy')
        data = repo / 'data'
        manifest = json.loads((data / 'manifest_v2.json').read_text())
        (data / 'manifest_test_v2.json').write_text(json.dumps({'splits': {'option_A': manifest['splits']['validation100']},
                                                                'records': manifest['records']}))
        (data / 'validation100.jsonl').rename(data / 'test_option_A.jsonl')
        (data / 'manifest_v2.json').unlink()
        spec = self.tmp / 'EX-T-spec.json'
        spec.write_text(json.dumps({'experiment_id': 'EX-T', 'order_seed': 1, 'unit_sets': [{'split': 'option_A', 'units': UNITS}],
                                    'data_manifest': 'data/manifest_test_v2.json', 'public_inputs': ['data/test_option_A.jsonl']}))
        run_policies_v2.make_plan('EX-T', spec, repo)
        base = repo / 'artifacts/experiments/EX-T'
        plan = json.loads((base / 'plan.json').read_text())
        self.assertEqual(set(plan['data_files']), {'data/manifest_test_v2.json', 'data/test_option_A.jsonl'})
        create_freeze(base / 'freeze.json', [base / 'plan.json', *(repo / 'configs').glob('*'), repo / 'artifacts/harnesses/meta.json'], {})
        with mock.patch.object(analyze_v2, 'REPO', repo):
            self.assertEqual(run_policies_v2.run('EX-T', 1, repo), 0)
            _, records, coverage = analyze_v2.load_complete_scenarios('EX-T')
            self.assertEqual((coverage['scored_evaluations'], coverage['complete_scenarios'], records), (1, 0, []))
            self.assertEqual(run_policies_v2.run('EX-T', None, repo), 0)
            _, records, coverage = analyze_v2.load_complete_scenarios('EX-T')
            self.assertEqual((coverage['complete_scenarios'], len(records)), (1, 2))
        self.assertEqual(self.ledger(repo), 2)
        (data / 'test_option_A.jsonl').write_text((data / 'test_option_A.jsonl').read_text() + '\n')
        with self.assertRaises(AssertionError):
            run_policies_v2.run('EX-T', None, repo)
        self.assertEqual(self.ledger(repo), 2, 'a data file changed after planning is refused before any call')


if __name__ == '__main__':
    unittest.main()
