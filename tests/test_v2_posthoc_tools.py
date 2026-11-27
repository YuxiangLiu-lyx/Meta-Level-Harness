"""Zero-call protocol v2 analysis and archive tools added at G2/G3: synthetic-data unit tests.

Covers scripts/archive_excluded_v2.py, scripts/test_supplement_v2.py, scripts/posthoc_test_v2.py,
scripts/drift_check_v2.py, scripts/design_precision_v2.py, and scripts/harness_content_v2.py.
No model call, solver run, or real raw-store access.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import archive_excluded_v2
import design_precision_v2
import drift_check_v2
import harness_content_v2
import posthoc_test_v2
import test_supplement_v2
from harness_lab.analysis_v2 import two_level_bootstrap


def sha(data):
    return hashlib.sha256(data).hexdigest()


class ArchiveExcluded(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo, self.raw = self.base / 'repo', self.base / 'raw'
        (self.repo / 'data').mkdir(parents=True)
        (self.repo / 'data/inputs.jsonl').write_bytes(b'{"id": "x"}\n')
        tasks = self.repo / 'exp/tasks'
        for name in ['t1', 't2']:
            (tasks / name).mkdir(parents=True)
            (tasks / name / 'result.json').write_bytes(name.encode() * 3)
            (tasks / name / 'input.json').write_bytes(b'{}')

    def record(self):
        sources = []
        for rel in ['data/inputs.jsonl', 'exp/tasks']:
            files = archive_excluded_v2.copy_verified(self.repo / rel, self.raw / archive_excluded_v2.EXCLUDED_DIR / rel)
            sources.append({'path': rel, 'files': files, 'tree_sha256': archive_excluded_v2.tree_sha256(files)})
        return {'sources': sources}

    def test_manifest_and_tree_hash(self):
        files = archive_excluded_v2.manifest(self.repo / 'exp/tasks')
        self.assertEqual([f['path'] for f in files], ['t1/input.json', 't1/result.json', 't2/input.json', 't2/result.json'])
        self.assertEqual(files[1]['sha256'], sha(b't1t1t1'))
        self.assertEqual(files[1]['bytes'], 6)
        single = archive_excluded_v2.manifest(self.repo / 'data/inputs.jsonl')
        self.assertEqual(single, [{'path': '.', 'sha256': sha(b'{"id": "x"}\n'), 'bytes': 12}])
        lines = ''.join(f"{f['path']}\t{f['sha256']}\t{f['bytes']}\n" for f in files)
        self.assertEqual(archive_excluded_v2.tree_sha256(list(reversed(files))), sha(lines.encode()))

    def test_copy_is_byte_identical_and_leaves_source(self):
        record = self.record()
        self.assertEqual((self.raw / 'repo_excluded_v2/exp/tasks/t2/result.json').read_bytes(), b't2t2t2')
        self.assertEqual((self.raw / 'repo_excluded_v2/data/inputs.jsonl').read_bytes(), b'{"id": "x"}\n')
        self.assertTrue((self.repo / 'exp/tasks/t1/result.json').exists())
        self.assertEqual(archive_excluded_v2.verify(record, self.repo, self.raw), [])

    def test_refuses_existing_destination(self):
        self.record()
        with self.assertRaises(FileExistsError):
            archive_excluded_v2.copy_verified(self.repo / 'exp/tasks', self.raw / 'repo_excluded_v2/exp/tasks')

    def test_verify_detects_changes_and_extra_files(self):
        record = self.record()
        (self.raw / 'repo_excluded_v2/exp/tasks/t1/result.json').write_bytes(b'changed')
        problems = archive_excluded_v2.verify(record, self.repo, self.raw)
        self.assertEqual(len(problems), 1)
        self.assertIn('external exp/tasks', problems[0])
        (self.repo / 'exp/tasks/t3').mkdir()
        (self.repo / 'exp/tasks/t3/extra.json').write_bytes(b'x')
        self.assertTrue(any(p.startswith('repository exp/tasks') for p in archive_excluded_v2.verify(record, self.repo, self.raw)))

    def test_refuses_symbolic_links(self):
        os.symlink(self.repo / 'data/inputs.jsonl', self.repo / 'exp/tasks/t1/link.json')
        with self.assertRaises(ValueError):
            archive_excluded_v2.manifest(self.repo / 'exp/tasks')


class TestSupplement(unittest.TestCase):
    def test_design_tokens_count_unknown_as_missing(self):
        with tempfile.TemporaryDirectory() as d:
            repo = Path(d)
            e3r = [{'stage': 'meta-guidance', 'generation': {'input_tokens': 10, 'cached_input_tokens': 0, 'output_tokens': 2, 'reasoning_output_tokens': 1}},
                   {'stage': 'meta-harness', 'generation': {'input_tokens': None, 'cached_input_tokens': None, 'output_tokens': None, 'reasoning_output_tokens': None}},
                   {'stage': 'meta-harness', 'generation': {'input_tokens': 20, 'cached_input_tokens': 5, 'output_tokens': 3, 'reasoning_output_tokens': 1}},
                   {'stage': 'refine-draft', 'generation': {'input_tokens': 7, 'cached_input_tokens': 0, 'output_tokens': 1, 'reasoning_output_tokens': 0}},
                   {'stage': 'direct', 'generation': {'input_tokens': 999, 'cached_input_tokens': 0, 'output_tokens': 9, 'reasoning_output_tokens': 9}}]
            stage = lambda m, r, t: json.dumps({'method': m, 'repeat_id': r, 'attempts': [
                {'input_tokens': t, 'cached_input_tokens': 1, 'output_tokens': 1, 'reasoning_output_tokens': 1}]})
            for rel, text in [(test_supplement_v2.E3R, json.dumps(e3r)),
                              (test_supplement_v2.E7, '\n'.join([stage('meta', 'r02', 100), stage('refine', 'r02', 50), stage('direct', 'r02', 999)])),
                              (test_supplement_v2.E9, stage('meta', 'c01', 30))]:
                (repo / rel).parent.mkdir(parents=True, exist_ok=True)
                (repo / rel).write_text(text)
            per_harness, per_method, compression = test_supplement_v2.design_tokens(repo)
        self.assertEqual(per_harness['meta-r01']['attempts'], 3)
        self.assertEqual(per_harness['meta-r01']['input_tokens'], 30)
        self.assertEqual(per_harness['meta-r01']['input_tokens_missing'], 1)
        self.assertEqual(per_method['meta']['input_tokens'], 130)
        self.assertEqual(per_method['refine']['input_tokens'], 57)
        self.assertEqual(per_method['refine']['attempts'], 2)
        self.assertEqual(per_method['meta']['harnesses'], 8)
        self.assertEqual(compression['input_tokens'], 30)
        self.assertEqual(per_harness['meta-r08']['attempts'], 0)

    def rows(self):
        rows = []
        for i, h in enumerate(test_supplement_v2.REPEATS):
            for m, base in (('meta', 0.30), ('refine', 0.20)):
                row = {'harness': f'{m}-{h}', 'scenarios': '150', 'model_attempts': '151' if i == 0 else '150',
                       'success_rate': str(base + 0.01 * i)}
                for k in test_supplement_v2.TOKENS:
                    row[k + '_known'], row[k + '_missing'] = '10', '1' if i == 0 else '0'
                rows.append(row)
        rows.append({'harness': 'manual', 'scenarios': '150', 'model_attempts': '150', 'success_rate': '0.4',
                     **{k + s: '5' if s == '_known' else '0' for k in test_supplement_v2.TOKENS for s in ('_known', '_missing')}})
        return rows

    def test_execution_tokens_and_spread(self):
        per_method, other = test_supplement_v2.execution_tokens(self.rows())
        self.assertEqual(per_method['meta']['generations'], 1200)
        self.assertEqual(per_method['meta']['model_attempts'], 1201)
        self.assertEqual(per_method['refine']['input_tokens_known'], 80)
        self.assertEqual(per_method['refine']['input_tokens_missing'], 1)
        self.assertEqual(list(other), ['manual'])
        spread = test_supplement_v2.spread(self.rows())
        expected = 1e4 * statistics.variance([0.30 + 0.01 * i for i in range(8)])
        self.assertAlmostEqual(spread['r01-r08']['S2_pp2']['meta'], expected)
        self.assertAlmostEqual(spread['r01-r08']['sqrt_mean_S2_pp'], math.sqrt(expected))
        self.assertAlmostEqual(spread['r01-r04']['S2_pp2']['refine'], 1e4 * statistics.variance([0.20 + 0.01 * i for i in range(4)]))


def rows(seed, harnesses, n, p):
    rng = random.Random(seed)
    return [[1 if rng.random() < p else 0 for _ in range(n)] for _ in range(harnesses)]


class PosthocTest(unittest.TestCase):
    def test_fixed_vs_methods_reproduces_primary_draws(self):
        meta, refine, fixed = rows(1, 4, 30, 0.4), rows(2, 4, 30, 0.3), rows(3, 1, 30, 0.6)[0]
        out = posthoc_test_v2.fixed_vs_methods_bootstrap(fixed, meta, refine, repetitions=500, seed=7)
        primary = two_level_bootstrap(meta, refine, repetitions=500, seed=7)
        self.assertEqual(out['meta_minus_refine']['interval_pp'], primary['interval_pp'])
        self.assertAlmostEqual(out['meta_minus_refine']['estimate_pp'], primary['estimate_pp'])
        rate = lambda r: sum(r) / len(r)
        auto = statistics.fmean([rate(r) for r in meta + refine])
        self.assertAlmostEqual(out['fixed_minus_automatic']['estimate_pp'], 100 * (rate(fixed) - auto))
        self.assertAlmostEqual(out['fixed_minus_meta']['estimate_pp'], 100 * (rate(fixed) - statistics.fmean(map(rate, meta))))
        lo, hi = out['fixed_minus_automatic']['interval_pp']
        self.assertLessEqual(lo, hi)

    def test_fixed_vs_methods_degenerate_rows(self):
        n = 20
        out = posthoc_test_v2.fixed_vs_methods_bootstrap([1] * n, [[0] * n] * 3, [[0] * n] * 3, repetitions=50, seed=1)
        self.assertEqual(out['fixed_minus_automatic']['interval_pp'], [100.0, 100.0])
        with self.assertRaises(ValueError):
            posthoc_test_v2.fixed_vs_methods_bootstrap([1] * n, [[0] * (n - 1)], [[0] * n], repetitions=5)

    def test_pair_distribution(self):
        out = posthoc_test_v2.pair_distribution({'m1': 0.30, 'm2': 0.20}, {'r1': 0.25, 'r2': 0.20})
        self.assertEqual(out['pairs'], 4)
        self.assertAlmostEqual(out['overall_estimate_pp'], 2.5)
        self.assertAlmostEqual(out['min_pp'], -5.0)
        self.assertAlmostEqual(out['max_pp'], 10.0)
        self.assertEqual(out['opposite_sign_to_overall'], 1)
        self.assertEqual(out['zero_difference'], 1)
        self.assertEqual(out['same_sign_as_overall'], 2)

    def test_paired_scenario_bootstrap(self):
        a, b = [1, 1, 0, 0, 1], [1, 0, 1, 0, 0]
        out = posthoc_test_v2.paired_scenario_bootstrap(a, b, repetitions=200, seed=3)
        self.assertAlmostEqual(out['estimate_pp'], 20.0)
        self.assertEqual((out['a_only_pass'], out['b_only_pass'], out['both_pass'], out['neither_pass']), (2, 1, 1, 1))
        same = posthoc_test_v2.paired_scenario_bootstrap(a, a, repetitions=50, seed=3)
        self.assertEqual(same['interval_pp'], [0.0, 0.0])

    def test_approx_sigma_h(self):
        out = posthoc_test_v2.approx_sigma_h({'Meta': 11.0, 'Refine': 1.0}, 3.0, 100, 150)
        self.assertAlmostEqual(out['V_gen_test_pp2'], 2.0)
        self.assertAlmostEqual(out['Meta']['sigma_h_pp'], 3.0)
        self.assertTrue(out['Refine']['truncated_at_zero'])
        self.assertEqual(out['Refine']['sigma_h_pp'], 0.0)
        self.assertAlmostEqual(out['combined']['sigma_h_pp'], 2.0)

    def records(self):
        out = []
        statuses = {'d1-a-T1-001': ('PASS', 'SEMANTIC_FAIL', True), 'd1-b-T2-002': ('PASS', 'SEMANTIC_FAIL', True),
                    'd2-a-T2-003': ('PASS', 'SEMANTIC_FAIL', False), 'd3-a-T3-004': ('SEMANTIC_FAIL', 'SEMANTIC_FAIL', True)}
        for sid, (manual, auto, overdeny) in statuses.items():
            out.append({'scenario_id': sid, 'harness': 'manual', 'score_status': manual, 'confirmed_overgrant': False, 'confirmed_overdeny': False})
            out.append({'scenario_id': sid, 'harness': 'meta-compressed', 'score_status': auto, 'confirmed_overgrant': False, 'confirmed_overdeny': overdeny})
            for i, h in enumerate(posthoc_test_v2.AUTOMATIC):
                status = 'PASS' if sid == 'd2-a-T2-003' and i < 8 else auto
                out.append({'scenario_id': sid, 'harness': h, 'score_status': status, 'confirmed_overgrant': i % 2 == 0 and status != 'PASS',
                            'confirmed_overdeny': overdeny and status != 'PASS'})
        return out

    def test_select_cases_rule(self):
        out = posthoc_test_v2.select_cases(self.records(), k=4)
        self.assertEqual(out['candidates'], 2)
        self.assertEqual([c['scenario_id'] for c in out['selected']], ['d1-a-T1-001'])
        self.assertEqual(out['selected'][0]['automatic_overdeny'], 16)
        out = posthoc_test_v2.select_cases(self.records(), k=4, min_automatic_failures=8)
        self.assertEqual([c['scenario_id'] for c in out['selected']], ['d1-a-T1-001', 'd2-a-T2-003'])

    def test_tier_table_and_error_direction(self):
        records = self.records()
        tiers = posthoc_test_v2.tier_table(records)
        self.assertEqual(tiers['manual']['2'], {'pass': 2, 'scenarios': 2, 'rate': 1.0})
        self.assertEqual(tiers['meta-r01']['2']['pass'], 1)
        self.assertAlmostEqual(tiers['meta_mean']['2']['rate'], 0.5)
        self.assertAlmostEqual(tiers['refine_mean']['2']['rate'], 0.0)
        errors = posthoc_test_v2.error_direction(records)
        self.assertEqual(errors['meta-r01']['overdeny'], 3)
        self.assertEqual(errors['meta-r01']['both'], 3)
        self.assertEqual(errors['meta-r02']['overdeny_only'], 3)
        self.assertEqual(errors['refine-r02']['semantic_fail_without_confirmed_direction'], 1)
        self.assertEqual(errors['refine-r01']['semantic_fail_without_confirmed_direction'], 0)
        self.assertEqual(errors['manual']['scenarios'], 4)


class EarlierSupplementaryHelpers(unittest.TestCase):
    def test_mcnemar_exact(self):
        self.assertEqual(drift_check_v2.mcnemar_exact(0, 0), 1.0)
        self.assertAlmostEqual(drift_check_v2.mcnemar_exact(0, 5), 2 / 32)
        self.assertAlmostEqual(drift_check_v2.mcnemar_exact(1, 2), 1.0)

    def test_paired_counts(self):
        first = {'a': 'PASS', 'b': 'PASS', 'c': 'SEMANTIC_FAIL', 'd': 'SCHEMA_FAIL'}
        second = {'a': 'PASS', 'b': 'SEMANTIC_FAIL', 'c': 'PASS', 'd': 'SEMANTIC_FAIL'}
        out = drift_check_v2.paired(first, second, ['a', 'b', 'c', 'd'])
        self.assertEqual((out['both_pass'], out['first_only'], out['second_only'], out['both_fail']), (1, 1, 1, 1))
        self.assertEqual(out['identical_status'], 1)
        self.assertEqual(out['difference_pp_second_minus_first'], 0.0)
        self.assertEqual(drift_check_v2.mean_known([1, None, 3]), {'mean': 2.0, 'known': 2, 'missing': 1})

    def test_design_variance(self):
        self.assertAlmostEqual(design_precision_v2.variance(8, 150, 0.0, 0.0, 0.0), 0.0)
        self.assertAlmostEqual(design_precision_v2.variance(2, 100, 10.0, 0.0, 0.0), 0.01)
        self.assertAlmostEqual(design_precision_v2.variance(2, 100, 0.0, 0.01, 0.02), 0.0003)

    def test_ranks_correlation_and_counts(self):
        self.assertEqual(harness_content_v2.ranks([10, 20, 20, 5]), [2.0, 3.5, 3.5, 1.0])
        self.assertIsNone(harness_content_v2.pearson([1, 1, 1], [1, 2, 3]))
        self.assertIsNone(harness_content_v2.pearson([1, 2], [1, 2]))
        self.assertAlmostEqual(harness_content_v2.pearson([1, 2, 3], [2, 4, 6]), 1.0)
        text = 'Deny by default. Do not forbid unless needed; only datetime values.'
        # 'Deny by default' matches both the phrase and the bare 'deny' pattern (fixed lexicon), plus 'forbid'.
        self.assertEqual(harness_content_v2.count(harness_content_v2.LEXICON['default_deny_terms'], text), 3)
        self.assertEqual(harness_content_v2.count(harness_content_v2.LEXICON['datetime_terms'], text), 1)


if __name__ == '__main__':
    unittest.main()
