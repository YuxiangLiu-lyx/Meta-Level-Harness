"""Zero-call scan that each verification plan can actually be run by the verifier."""
import json
from pathlib import Path
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import scan_plan_executability_v2 as scan
from harness_lab.backend import digest

RAW = Path(json.loads((ROOT / 'configs/runtime_v2.json').read_text())['raw_root'])
SCHEMA = 'entity User; entity Doc; action "read" appliesTo { principal: [User], resource: [Doc] };\n'


def plan(checks):
    return textwrap.dedent(f'''\
        import os
        REFS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "references")
        def get_checks():
            return {checks}
        ''')


def good(**change):
    return {'name': 'c', 'type': 'implies', 'principal_type': 'User', 'action': 'Action::"read"', 'resource_type': 'Doc',
            'reference_path': '__REF__', **change}


class CheckPlan(unittest.TestCase):
    def folder(self, temp, checks, schema=SCHEMA):
        folder = Path(temp) / 's'
        (folder / 'references').mkdir(parents=True)
        ref = folder / 'references' / 'ref.cedar'
        ref.write_text('permit(principal, action, resource);\n')
        (folder / 'schema.cedarschema').write_text(schema)
        text = plan(repr(checks)).replace("'__REF__'", 'os.path.join(REFS, "ref.cedar")')
        (folder / 'verification_plan.py').write_text(text)
        return folder, digest((folder / 'verification_plan.py').read_bytes())

    def problems(self, checks, schema=SCHEMA):
        with tempfile.TemporaryDirectory() as temp:
            folder, sha = self.folder(temp, checks, schema)
            failures, warnings = scan.check_plan(folder, sha)
        return [f['problem'] for f in failures], [w['problem'] for w in warnings]

    def test_good_plan_passes(self):
        self.assertEqual(self.problems([good(), good(type='always-denies')]), ([], []))

    def test_empty_action_and_resource_fail(self):
        failures, _ = self.problems([good(type='always-denies-liveness', action='Action::""', resource_type='')])
        self.assertEqual(sorted(failures), ['action_empty_or_malformed', 'resource_type_empty_or_malformed'])

    def test_namespaced_names_pass(self):
        self.assertEqual(self.problems([good(principal_type='Ns::User', action='Ns::Action::"read"', resource_type='Ns::Doc')]),
                         ([], []))

    def test_unknown_type_and_missing_reference_fail(self):
        self.assertEqual(self.problems([good(type='ceiling')])[0], ['check_type_not_run_by_verifier'])
        self.assertEqual(self.problems([good(reference_path='/nonexistent/ref.cedar')])[0], ['reference_path_missing'])
        self.assertEqual(self.problems([good(type='floor')])[0], ['floor_path_missing'])

    def test_no_check_fails(self):
        self.assertEqual(self.problems([])[0], ['plan_has_no_check'])

    def test_hash_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            folder, _ = self.folder(temp, [good()])
            failures, _ = scan.check_plan(folder, '0' * 64)
        self.assertEqual([f['problem'] for f in failures], ['plan_missing_or_hash_differs'])

    def test_schema_words_are_warnings(self):
        failures, warnings = self.problems([good(action='Action::"write"')])
        self.assertEqual((failures, warnings), ([], ['action_not_in_schema_text']))


class RealManifests(unittest.TestCase):
    def scan(self, rel):
        path = ROOT / rel
        if not path.exists() or not RAW.exists():
            self.skipTest(f'{rel} or raw store not present')
        return scan.scan(json.loads(path.read_text()), RAW)

    def test_validation_and_test_plans_pass(self):
        for rel in ('data/manifest_v2.json', 'data/manifest_test_v2.json'):
            report = self.scan(rel)
            self.assertTrue(report['passed'], (rel, report['failed_scenarios']))
            self.assertEqual(report['scenarios_with_warnings_only'], [], rel)

    def test_e13_finds_exactly_the_excluded_scenario(self):
        report = self.scan('data/manifest_e13_v2.json')
        self.assertEqual(report['failed_scenarios'], ['policy_underwriting-chain2-T3-011'])
        problems = sorted(f['problem'] for f in report['findings']['policy_underwriting-chain2-T3-011']['failures'])
        self.assertEqual(problems, ['action_empty_or_malformed', 'resource_type_empty_or_malformed'])


if __name__ == '__main__':
    unittest.main()
