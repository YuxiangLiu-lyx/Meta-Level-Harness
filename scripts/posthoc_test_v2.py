"""Protocol v2 post-hoc test analyses requested by the user at G3 (zero calls). POST HOC.

  posthoc_test_v2.py --e10 E10-20261126-test --e10a E10A-20261127-test-analysis \
      --e8a E8A-20261126-validation-analysis --output NEW_DIR

Nothing here is preregistered, and nothing changes a preregistered result. The script reads saved
scores only; it makes no model call and runs no solver.

a. Manual minus the mean of the 16 automatic harnesses (Meta r01-r08 and Refine r01-r08), Manual
   minus the Meta mean, and Manual minus the Refine mean. These use the same two-level bootstrap
   settings as the preregistered primary analysis: 100,000 replicates, seed 20261126, Meta harness
   draws, then Refine harness draws, then one scenario resample common to every harness (Manual
   included), with type-7 quantiles. Manual is a single fixed harness, so it is not resampled at the
   harness level. The draw sequence is identical to `two_level_bootstrap`, so the Meta - Refine
   interval from these replicates must reproduce E10A exactly; the script asserts this.
b. The 64 single-harness differences (Meta r_i minus Refine r_j): min, max, median, and the share
   whose sign is opposite to the overall estimate. The r01-r01 pair (the midterm comparison) is
   listed separately, with discordant scenarios and a paired scenario bootstrap using the P1
   settings (100,000 replicates, seed 20261111, type-7 quantiles).
c. Spearman and Pearson correlations between validation100 and test success, over the harnesses
   with both (g1 runs), plus the scatter data.
d. An approximate test-set sigma_h. Generation noise on the test is not observed, so the validation
   V_gen is rescaled by scenario count, V_gen_test = V_gen_val * n_val / n_test, and subtracted
   from the test S2. The assumptions are listed in the output.
e. Test success by tier for every harness and method, and per-harness overgrant/overdeny counts
   (overgrant only, overdeny only, both).
f. A mechanical selection of qualitative cases: Manual PASS and at least 9 of the 16 automatic
   harnesses failing; ranked by the number of automatic harnesses with a confirmed overdeny, then by
   the number of automatic failures, then by scenario ID; at most one scenario per domain; top 4.
   The rule is fixed here before any policy or counterexample is read.
"""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import random
import statistics
import sys

import analyze_v2
from harness_content_v2 import pearson, ranks
from harness_lab.analysis_v2 import (ANALYSIS_SEED, TEST_BOOTSTRAP_REPLICATES, _masks, outcome_matrix, quantile, rate,
                                     tier_of, two_level_bootstrap)
from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, require_v2_environment

META = [f'meta-r{i:02}' for i in range(1, 9)]
REFINE = [f'refine-r{i:02}' for i in range(1, 9)]
AUTOMATIC = META + REFINE
P1_SEED = 20261111
STATUS = 'POST HOC; requested by the user at G3; not preregistered; does not change any preregistered result'


def fixed_vs_methods_bootstrap(fixed_row, meta_rows, refine_rows, repetitions=TEST_BOOTSTRAP_REPLICATES, seed=ANALYSIS_SEED):
    """A fixed single harness against the method means, on the same replicates as two_level_bootstrap.

    Each replicate draws Meta harness indices, then Refine harness indices, then one scenario resample
    (exactly the sequence of two_level_bootstrap). The fixed harness is evaluated on the same scenario
    resample. Returns pp estimates and type-7 percentile intervals for fixed - automatic mean,
    fixed - Meta mean, fixed - Refine mean, and Meta - Refine (the reproduction check)."""
    n = len(fixed_row)
    if any(len(r) != n for r in meta_rows + refine_rows):
        raise ValueError('All harness rows must cover the same scenarios')
    meta_masks, refine_masks, fixed_mask = [_masks(r) for r in meta_rows], [_masks(r) for r in refine_rows], _masks(fixed_row)
    hm, hr = len(meta_rows), len(refine_rows)
    rng = random.Random(seed)
    draws = {k: [] for k in ('fixed_minus_automatic', 'fixed_minus_meta', 'fixed_minus_refine', 'meta_minus_refine')}
    for _ in range(repetitions):
        pick_m = [rng.randrange(hm) for _ in range(hm)]
        pick_r = [rng.randrange(hr) for _ in range(hr)]
        counts = Counter(rng.randrange(n) for _ in range(n))
        by_count = {}
        for s, c in counts.items():
            by_count[c] = by_count.get(c, 0) | (1 << s)

        def dot(mask):
            return sum(c * (mask & m).bit_count() for c, m in by_count.items())

        dots_m = {i: dot(meta_masks[i]) for i in set(pick_m)}
        dots_r = {i: dot(refine_masks[i]) for i in set(pick_r)}
        sm, sr, sf = sum(dots_m[i] for i in pick_m), sum(dots_r[i] for i in pick_r), dot(fixed_mask)
        meta, refine, fixed = sm / (hm * n), sr / (hr * n), sf / n
        draws['fixed_minus_automatic'].append(100 * (fixed - (sm + sr) / ((hm + hr) * n)))
        draws['fixed_minus_meta'].append(100 * (fixed - meta))
        draws['fixed_minus_refine'].append(100 * (fixed - refine))
        draws['meta_minus_refine'].append(100 * (meta - refine))
    rates_m, rates_r = [rate(r) for r in meta_rows], [rate(r) for r in refine_rows]
    fixed = rate(fixed_row)
    estimates = {'fixed_minus_automatic': 100 * (fixed - statistics.fmean(rates_m + rates_r)),
                 'fixed_minus_meta': 100 * (fixed - statistics.fmean(rates_m)),
                 'fixed_minus_refine': 100 * (fixed - statistics.fmean(rates_r)),
                 'meta_minus_refine': 100 * (statistics.fmean(rates_m) - statistics.fmean(rates_r))}
    out = {}
    for k, values in draws.items():
        ordered = sorted(values)
        out[k] = {'estimate_pp': estimates[k], 'interval_pp': [quantile(ordered, 0.025), quantile(ordered, 0.975)]}
    return out


def pair_distribution(meta_rates, refine_rates):
    """All |Meta| x |Refine| single-harness differences in pp (rates are proportions)."""
    overall = 100 * (statistics.fmean(meta_rates.values()) - statistics.fmean(refine_rates.values()))
    pairs = [{'meta': m, 'refine': r, 'difference_pp': 100 * (meta_rates[m] - refine_rates[r])}
             for m in meta_rates for r in refine_rates]
    diffs = [p['difference_pp'] for p in pairs]
    sign = (overall > 0) - (overall < 0)
    opposite = sum(1 for d in diffs if (d > 0) - (d < 0) == -sign) if sign else None
    ties = sum(1 for d in diffs if abs(d) < 1e-9)
    return {'pairs': len(pairs), 'overall_estimate_pp': overall, 'min_pp': min(diffs), 'max_pp': max(diffs),
            'median_pp': statistics.median(diffs), 'mean_pp': statistics.fmean(diffs),
            'opposite_sign_to_overall': opposite, 'opposite_sign_share': None if opposite is None else opposite / len(pairs),
            'zero_difference': ties, 'zero_difference_share': ties / len(pairs),
            'same_sign_as_overall': len(pairs) - ties - (opposite or 0), 'pair_differences': pairs}


def paired_scenario_bootstrap(row_a, row_b, repetitions=TEST_BOOTSTRAP_REPLICATES, seed=P1_SEED):
    """P1-style paired percentile bootstrap of rate(a) - rate(b) in pp, resampling scenario pairs."""
    n = len(row_a)
    if len(row_b) != n:
        raise ValueError('Rows must cover the same scenarios')
    diff = [a - b for a, b in zip(row_a, row_b)]
    rng = random.Random(seed)
    values = sorted(100 * sum(diff[rng.randrange(n)] for _ in range(n)) / n for _ in range(repetitions))
    return {'estimate_pp': 100 * sum(diff) / n, 'interval_pp': [quantile(values, 0.025), quantile(values, 0.975)],
            'a_only_pass': sum(1 for d in diff if d == 1), 'b_only_pass': sum(1 for d in diff if d == -1),
            'both_pass': sum(1 for a, b in zip(row_a, row_b) if a and b), 'neither_pass': sum(1 for a, b in zip(row_a, row_b) if not a and not b),
            'repetitions': repetitions, 'seed': seed, 'quantile_rule': 'type 7', 'rng': 'Python random.Random (MT19937)'}


def correlation(points):
    x, y = [p['validation100'] for p in points], [p['test'] for p in points]
    return {'n': len(points), 'spearman': pearson(ranks(x), ranks(y)), 'pearson': pearson(x, y)}


def approx_sigma_h(s2_pp2, v_gen_val_pp2, n_val, n_test):
    """sqrt(max(0, S2 - V_gen_val * n_val / n_test)) in pp, for each key of s2_pp2 and their mean."""
    v = v_gen_val_pp2 * n_val / n_test
    values = {**s2_pp2, 'combined': statistics.fmean(s2_pp2.values())}
    return {'V_gen_test_pp2': v, **{k: {'S2_pp2': s, 'S2_minus_V_gen_test_pp2': s - v, 'truncated_at_zero': s - v < 0,
                                       'sigma_h_pp': math.sqrt(max(0.0, s - v))} for k, s in values.items()}}


def tier_table(records):
    rows = {}
    for r in records:
        t = tier_of(r['scenario_id'])
        cell = rows.setdefault(r['harness'], {}).setdefault(t, [0, 0])
        cell[0] += r['score_status'] == 'PASS'
        cell[1] += 1
    tiers = sorted({t for h in rows.values() for t in h})
    out = {h: {str(t): {'pass': v[t][0], 'scenarios': v[t][1], 'rate': v[t][0] / v[t][1]} for t in tiers} for h, v in sorted(rows.items())}
    for name, members in (('meta_mean', META), ('refine_mean', REFINE)):
        out[name] = {str(t): {'pass_mean': statistics.fmean(out[h][str(t)]['pass'] for h in members),
                              'scenarios': out[members[0]][str(t)]['scenarios'],
                              'rate': statistics.fmean(out[h][str(t)]['rate'] for h in members)} for t in tiers}
    return out


def error_direction(records):
    out = {}
    for r in records:
        c = out.setdefault(r['harness'], Counter())
        og, od = bool(r['confirmed_overgrant']), bool(r['confirmed_overdeny'])
        c['scenarios'] += 1
        c['overgrant'] += og
        c['overdeny'] += od
        c['overgrant_only'] += og and not od
        c['overdeny_only'] += od and not og
        c['both'] += og and od
        c['semantic_fail_without_confirmed_direction'] += r['score_status'] == 'SEMANTIC_FAIL' and not (og or od)
    out = {h: dict(c) for h, c in sorted(out.items())}
    for name, members in (('meta_mean', META), ('refine_mean', REFINE)):
        keys = out[members[0]].keys()
        out[name] = {k: statistics.fmean(out[h][k] for h in members) for k in keys}
    return out


def select_cases(records, k=4, min_automatic_failures=9):
    by = {}
    for r in records:
        by.setdefault(r['scenario_id'], {})[r['harness']] = r
    candidates = []
    for sid, cells in by.items():
        if cells['manual']['score_status'] != 'PASS':
            continue
        auto = [cells[h] for h in AUTOMATIC]
        failures = sum(1 for c in auto if c['score_status'] != 'PASS')
        if failures < min_automatic_failures:
            continue
        candidates.append({'scenario_id': sid, 'domain': sid.split('-')[0], 'automatic_failures': failures,
                           'automatic_overdeny': sum(1 for c in auto if c['confirmed_overdeny']),
                           'automatic_overgrant': sum(1 for c in auto if c['confirmed_overgrant']),
                           'automatic_schema_or_syntax': sum(1 for c in auto if c['score_status'] in ('SCHEMA_FAIL', 'SYNTAX_FAIL')),
                           'meta_failures': sum(1 for h in META if cells[h]['score_status'] != 'PASS'),
                           'refine_failures': sum(1 for h in REFINE if cells[h]['score_status'] != 'PASS'),
                           'compressed_status': cells['meta-compressed']['score_status']})
    candidates.sort(key=lambda c: (-c['automatic_overdeny'], -c['automatic_failures'], c['scenario_id']))
    chosen, domains = [], set()
    for c in candidates:
        if c['domain'] not in domains:
            chosen.append(c)
            domains.add(c['domain'])
        if len(chosen) == k:
            break
    return {'rule': (f'Manual PASS and >= {min_automatic_failures} of 16 automatic harnesses failing; ranked by automatic confirmed '
                     'overdeny (desc), automatic failures (desc), scenario ID; at most one per domain; top ' + str(k)),
            'candidates': len(candidates), 'candidate_list': candidates, 'selected': chosen}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e10', required=True)
    parser.add_argument('--e10a', required=True)
    parser.add_argument('--e8a', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    experiments = REPO / 'artifacts/experiments'
    _, records = analyze_v2.load_records(args.e10)
    scenarios = sorted({r['scenario_id'] for r in records})
    units = [(h, 'g1') for h in ['manual', *AUTOMATIC, 'meta-compressed']]
    matrix = outcome_matrix(records, units, scenarios)
    rates = {h: rate(matrix[(h, 'g1')]) for h, _ in units}
    meta_rows, refine_rows = [matrix[(h, 'g1')] for h in META], [matrix[(h, 'g1')] for h in REFINE]

    primary = json.loads((experiments / args.e10a / 'results.json').read_text())['primary']
    a = fixed_vs_methods_bootstrap(matrix[('manual', 'g1')], meta_rows, refine_rows)
    reproduced = (a['meta_minus_refine']['interval_pp'] == primary['interval_pp']
                  and math.isclose(a['meta_minus_refine']['estimate_pp'], primary['estimate_pp']))
    if not reproduced:
        raise SystemExit('Meta - Refine interval does not reproduce the preregistered primary; refusing to write')
    check = two_level_bootstrap(meta_rows, refine_rows)
    assert check['interval_pp'] == primary['interval_pp']

    b = pair_distribution({h: rates[h] for h in META}, {h: rates[h] for h in REFINE})
    b['r01_r01'] = {'test': paired_scenario_bootstrap(matrix[('meta-r01', 'g1')], matrix[('refine-r01', 'g1')]),
                    'midterm_reference': 'E4/P1 validation20: Meta r01 9/20, Refine r01 11/20 (-10 pp); protocol v1.1, v1 verifier'}

    with (experiments / args.e8a / 'per_harness.csv').open() as f:
        val = {r['harness']: float(r['success_rate']) for r in csv.DictReader(f) if r['generation_run'] == 'g1' and r['scenarios'] == '100'}
    e8a = json.loads((experiments / args.e8a / 'results.json').read_text())
    for row in e8a['compression']['per_harness']:
        if row['generation_run'] == 'g1' and row['scenarios'] == 100:
            val[row['harness']] = row['success_rate']
    points = [{'harness': h, 'validation100': 100 * val[h], 'test': 100 * rates[h]} for h, _ in units if h in val]
    automatic_points = [p for p in points if p['harness'] in AUTOMATIC]
    c = {'scatter_pp': points, 'all_with_both': correlation(points), 'automatic_r01_r04': correlation(automatic_points),
         'note': 'Validation from E8 g1 (and E9V for meta-compressed), n = 100; test from E10 g1, n = 150. Ties get average ranks.'}

    s2_test = {'Meta': 1e4 * statistics.variance([rates[h] for h in META]), 'Refine': 1e4 * statistics.variance([rates[h] for h in REFINE])}
    s2_test_r04 = {'Meta': 1e4 * statistics.variance([rates[h] for h in META[:4]]),
                   'Refine': 1e4 * statistics.variance([rates[h] for h in REFINE[:4]])}
    intervals = json.loads((experiments / args.e8a / 'supplementary_variance_intervals/variance_intervals.json').read_text())
    v_val = e8a['variance_components']['V_gen_pp2']
    n_val, n_test = e8a['validation100_scenarios'], len(scenarios)
    d = {'r01_r08': approx_sigma_h(s2_test, v_val, n_val, n_test), 'r01_r04': approx_sigma_h(s2_test_r04, v_val, n_val, n_test),
         'sensitivity_r01_r08': {f'V_gen_val_{label}': approx_sigma_h(s2_test, value, n_val, n_test)
                                 for label, value in zip(('lower', 'upper'), intervals['intervals']['V_gen_pp2']['interval_95'])},
         'inputs': {'V_gen_val_pp2': v_val, 'V_gen_val_descriptive_interval_pp2': intervals['intervals']['V_gen_pp2']['interval_95'],
                    'n_val': n_val, 'n_test': n_test, 'validation_sigma_h_pp': e8a['variance_components']['sigma_h_pp']},
         'assumptions': [
             'The mean per-scenario regeneration variance is the same on the test set as on validation100, so V_gen scales as 1/n.',
             'Regeneration outcomes are independent across scenarios.',
             'V_gen from two validation pairs (Meta r01, Refine r01) applies to every harness of both methods.',
             'No test-set generation noise was observed; this is an approximation, not an estimate with an interval.']}

    results = {'analysis': 'protocol v2 post-hoc test analyses (G3 request)', 'status': STATUS, 'experiment': args.e10,
               'scenarios': n_test,
               'a_manual_vs_automatic': {**a, 'bootstrap': {'repetitions': TEST_BOOTSTRAP_REPLICATES, 'seed': ANALYSIS_SEED,
                                                            'quantile_rule': 'type 7', 'draw_order': 'Meta harnesses, Refine harnesses, '
                                                            'common scenarios (identical to the preregistered primary)',
                                                            'manual': 'single fixed harness, not resampled at the harness level'},
                                         'reproduces_preregistered_primary_interval': reproduced},
               'b_single_harness_pairs': b, 'c_validation_vs_test': c, 'd_approximate_test_sigma_h': d,
               'e_tiers_and_error_direction': {'by_tier': tier_table(records), 'error_direction': error_direction(records)},
               'f_case_selection': select_cases(records)}
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    summary = {'a': {k: v for k, v in a.items()}, 'b': {k: v for k, v in b.items() if k != 'pair_differences'},
               'c': {k: v for k, v in c.items() if k != 'scatter_pp'}, 'd': {k: d[k] for k in ('r01_r08', 'r01_r04', 'sensitivity_r01_r08')},
               'f': results['f_case_selection']['selected']}
    print(json.dumps(summary, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
