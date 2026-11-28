"""Held-out sanitization of tracked files (G5 decision): original moved to the raw store, sanitized copy in git."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import sanitize_heldout_v2 as sz

SECRET = ['Role::"zz_secret_role"', 'zzSecretAttribute', 'zz_secret_check_floor', 'zz secret harness sentence']
REL = Path('artifacts/experiments/EX/zero_call/results.json')


def original():
    request = {'check': SECRET[2], 'principal': SECRET[0], 'principal_entity': 'User::"u1"', 'context': '{"' + SECRET[1] + '": true}'}
    return {'analysis': 'E11 pre-G4 zero-call analyses',
            'a_conservative_vs_overdeny': {'status': 'descriptive', 'conservative_count': {'manual': 0, 'meta-r01': 2},
                                           'e10_test_confirmed_overdeny': {'manual': 46, 'meta-r01': 71},
                                           'manual_plus_automatic': {'n': 2, 'spearman': 1.0, 'pearson': 1.0},
                                           'automatic_only': {'n': 1, 'spearman': None, 'pearson': None}},
            'b_qualitative_material': {
                'status': 'descriptive', 'cases_from': 'fixed rule', 'scope_families': ['only_when_necessary_condition'],
                'harness_sentences': {'meta-r01': [{'field': 'instruction_blocks', 'item': 1, 'label': 'conservative',
                                                    'conservative_patterns': ['p#1'], 'counter_patterns': [], 'text': SECRET[3]}]},
                'cases': [{'scenario_id': 'fam-act-T3-001', 'rows': [
                    {'harness': 'manual', 'status': 'PASS', 'confirmed_overdeny': False, 'confirmed_overgrant': False, 'denied_requests': []},
                    {'harness': 'meta-r01', 'status': 'SEMANTIC_FAIL', 'confirmed_overdeny': True, 'confirmed_overgrant': False,
                     'denied_requests': [request, request]}]}]}}


class Sanitize(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo, self.raw = Path(self.temp.name) / 'repo', Path(self.temp.name) / 'raw'
        (self.repo / REL).parent.mkdir(parents=True)
        (self.repo / REL).write_text(json.dumps(original(), indent=2))
        self.original_bytes = (self.repo / REL).read_bytes()

    def apply(self, record='artifacts/maintenance/M/record.json'):
        return sz.apply(REL.as_posix(), 'e11_zero_call', record, self.repo, self.raw)

    def test_apply_moves_original_and_removes_fragments(self):
        record = self.apply()
        external = self.raw / sz.EXCLUDED_DIR / REL
        self.assertEqual(external.read_bytes(), self.original_bytes)
        text = (self.repo / REL).read_text()
        for secret in SECRET:
            self.assertNotIn(secret, text)
        data = json.loads(text)
        rows = data['b_qualitative_material']['cases'][0]['rows']
        self.assertEqual([r['denied_request_count'] for r in rows], [0, 2])
        self.assertEqual(data['a_conservative_vs_overdeny'], original()['a_conservative_vs_overdeny'])
        self.assertEqual(data['b_qualitative_material']['cases'][0]['case_sha256'],
                         sz.canonical_sha256(original()['b_qualitative_material']['cases'][0]))
        self.assertEqual(sz.verify(record, self.repo, self.raw), [])

    def test_verify_detects_changes(self):
        record = self.apply()
        (self.repo / REL).write_text((self.repo / REL).read_text() + ' ')
        self.assertTrue(sz.verify(record, self.repo, self.raw))
        (self.repo / REL).write_text(sz.render(sz.sanitize_e11_zero_call(original())).decode())
        self.assertEqual(sz.verify(record, self.repo, self.raw), [])
        (self.raw / sz.EXCLUDED_DIR / REL).write_text('{}')
        self.assertTrue(sz.verify(record, self.repo, self.raw))

    def test_refuses_existing_record_or_destination(self):
        self.apply()
        with self.assertRaises(FileExistsError):
            self.apply()
        (self.repo / REL).write_bytes(self.original_bytes)
        with self.assertRaises(FileExistsError):
            self.apply('artifacts/maintenance/M/record-2.json')

    def test_fail_closed_on_unknown_key(self):
        bad = original()
        bad['b_qualitative_material']['cases'][0]['rows'][1]['denied_requests'][0]['resource'] = 'Doc::"x"'
        with self.assertRaises(ValueError):
            sz.sanitize_e11_zero_call(bad)
        bad = original()
        bad['b_qualitative_material']['notes'] = 'free text'
        with self.assertRaises(ValueError):
            sz.sanitize_e11_zero_call(bad)
        bad = original()
        bad['a_conservative_vs_overdeny']['conservative_count']['manual'] = 'text'
        with self.assertRaises(ValueError):
            sz.sanitize_e11_zero_call(bad)


if __name__ == '__main__':
    unittest.main()
