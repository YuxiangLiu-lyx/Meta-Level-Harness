"""E14 analysis (exploratory supplement; post hoc; frozen before any E14 call). No model call, no solver run.

  analyze_e14_v2.py --experiment E14-20261203-direct8 --output NEW_DIR

Specification: artifacts/experiments/E14-20261203-direct8/preregistration.md.
Direct is the mean of the eight e14-draft harnesses; Manual is the same-batch Manual unit. Outcomes cover all 150
planned scenarios; a missing or unresolved outcome stops the analysis. Every bootstrap call starts its own
random.Random(SEED), so each result reproduces on its own.
- P1 (verdict): Direct - Manual success with the E10 two-level bootstrap (`analysis_v2.two_level_bootstrap`; Manual
  is the single harness of the second group) and the E11 verdict rule, predicted < 0.
- P2 (description only, cross-batch): Direct - Manual (E14) next to Meta - Manual and Refine - Manual (E10), and the
  differences between them, on common replicates (`anchored_bootstrap`). E12's Direct r01-r03 - Manual is a further
  reference row. No verdict.
- Subset S / rest R from the frozen E11 subset rule output on test150; per-harness results; Manual across batches.
Refuses an existing output directory.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import statistics
import sys

import analyze_e11_subset_v2 as e11_subset
import analyze_e11_v2 as e11
import analyze_e13_v2 as e13
import analyze_v2
from e13_subset_v2 import check_rule_unchanged
from harness_lab.analysis_v2 import _masks, quantile, rate, two_level_bootstrap
from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import harness_path
from harness_lab.env_v2 import REPO, require_v2_environment

SEED = 2026120315
REPLICATES = 100000
OUTCOMES = e11.OUTCOMES
DIRECT = [f'e14-draft-r{i:02}' for i in range(1, 9)]
MANUAL = 'manual'
META = [f'meta-r{i:02}' for i in range(1, 9)]
REFINE = [f'refine-r{i:02}' for i in range(1, 9)]
E12_DIRECT = ['direct-r01', 'direct-r02', 'direct-r03']
E10, E11, E12 = 'E10-20261126-test', 'E11-20261127-mechanism', 'E12-20261128-hnote1'
OPTION_A_IDS_SHA256 = '7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe'
SUBSET = f'artifacts/experiments/{E11}/subset/subset_rule_outputs.json'
PRINCIPLE_COUNTS = f'artifacts/experiments/{E12}/zero_call/principle_counts.json'
STATUS = 'EXPLORATORY supplement; post hoc; predictions and analysis frozen before any E14 call'


def anchored_bootstrap(groups, repetitions=REPLICATES, seed=SEED):
    """groups: [(name, [0/1 rows], anchor 0/1 row)] over the same scenarios. Description only.

    Each replicate draws, in group order, harness indices with replacement within each group, then one common
    scenario resample applied to every row and anchor. Returns mean(group) - anchor for each group and, for every
    later group, the first group's contrast minus that group's contrast (pp)."""
    n = len(groups[0][2])
    if any(len(r) != n for _, rows, anchor in groups for r in [*rows, anchor]) or any(not rows for _, rows, _ in groups):
        raise ValueError('Every group needs rows, and all rows must cover the same scenarios')
    names = [g[0] for g in groups]
    masks = [([_masks(r) for r in rows], _masks(anchor)) for _, rows, anchor in groups]
    first = names[0]
    keys = names + [f'{first}_minus_{k}' for k in names[1:]]
    draws = {k: [] for k in keys}
    rng = random.Random(seed)
    for _ in range(repetitions):
        picks = [[rng.randrange(len(rows)) for _ in rows] for rows, _ in masks]
        counts = Counter(rng.randrange(n) for _ in range(n))
        by_count = {}
        for s, c in counts.items():
            by_count[c] = by_count.get(c, 0) | (1 << s)

        def dot(mask):
            return sum(c * (mask & m).bit_count() for c, m in by_count.items())

        value = {}
        for name, (rows, anchor), pick in zip(names, masks, picks):
            dots = {i: dot(rows[i]) for i in set(pick)}
            value[name] = 100 * (sum(dots[i] for i in pick) / (len(pick) * n) - dot(anchor) / n)
        for k in names[1:]:
            value[f'{first}_minus_{k}'] = value[first] - value[k]
        for k in keys:
            draws[k].append(value[k])
    estimate = {name: 100 * (statistics.fmean(rate(r) for r in rows) - rate(anchor)) for name, rows, anchor in groups}
    for k in names[1:]:
        estimate[f'{first}_minus_{k}'] = estimate[first] - estimate[k]
    return {k: {'estimate_pp': estimate[k], 'interval_pp': [quantile(sorted(draws[k]), 0.025), quantile(sorted(draws[k]), 0.975)]}
            for k in keys}


def load_rows(experiment, scenarios, key):
    _, records = analyze_v2.load_records(experiment)
    if sorted({r['scenario_id'] for r in records}) != scenarios:
        raise ValueError(f'{experiment} scenario set differs from E14')
    return records, e11.indicator_rows(records, scenarios, key)


def check_inputs(base):
    """E14 plan, harness files, scenario set, and subset record; returns (plan, scenarios, subset IDs)."""
    plan = json.loads((base / 'plan.json').read_text())
    units = [u['harness'] for s in plan['unit_sets'] for u in s['units']]
    if units != [*DIRECT, MANUAL]:
        raise ValueError('The E14 plan does not hold exactly the preregistered units')
    for h, info in plan['harness_files'].items():
        if digest((REPO / harness_path(h)).read_bytes()) != info['sha256']:
            raise ValueError(f'{h} changed after planning')
    scenarios = sorted(plan['scenario_permutation'])
    if digest(scenarios) != OPTION_A_IDS_SHA256:
        raise ValueError('The E14 scenarios are not the test150 IDs')
    check_rule_unchanged()
    subset = json.loads((REPO / SUBSET).read_text())
    if subset['option_A_ids_sha256'] != OPTION_A_IDS_SHA256 or subset['scenarios'] != len(scenarios):
        raise ValueError('The E11 subset record is not for test150')
    return plan, scenarios, subset['subset_ids']


def analyze(experiment):
    base = REPO / 'artifacts/experiments' / experiment
    plan, scenarios, subset_ids = check_inputs(base)
    records, rows = load_rows(experiment, scenarios, 'E14')
    _, rows10 = load_rows(E10, scenarios, 'E10')
    _, rows11 = load_rows(E11, scenarios, 'E11')
    _, rows12 = load_rows(E12, scenarios, 'E12')
    rows_all = {**rows, **rows10, **rows11, **rows12}
    parts = e11_subset.partition(scenarios, subset_ids)
    direct = [('E14', h) for h in DIRECT]
    manual = ('E14', MANUAL)

    def group(units, outcome, table=rows_all):
        return [table[u][outcome] for u in units]

    # P1 and its descriptive companions: the E10 two-level bootstrap, Manual as the single harness of group two.
    p1 = {}
    for outcome in OUTCOMES:
        b = two_level_bootstrap(group(direct, outcome), [rows[manual][outcome]], repetitions=REPLICATES, seed=SEED)
        b['statistic'] = f'mean(Direct) minus same-batch Manual {outcome} rate, pp'
        b['harnesses'] = {'Direct': len(direct), 'Manual': 1}
        p1[outcome] = b
    predictions = {'P1': {'claim': 'mean(Direct) - same-batch Manual success < 0', **p1['success'],
                          'verdict': e11.verdict(p1['success']['interval_pp'], -1)}}

    # P2: cross-batch anchored contrasts, description only.
    p2 = {}
    for outcome in OUTCOMES:
        p2[outcome] = anchored_bootstrap([
            ('direct_minus_manual_E14', group(direct, outcome), rows[manual][outcome]),
            ('meta_minus_manual_E10', group([('E10', h) for h in META], outcome), rows10[('E10', MANUAL)][outcome]),
            ('refine_minus_manual_E10', group([('E10', h) for h in REFINE], outcome), rows10[('E10', MANUAL)][outcome]),
            ('e12_direct_r01_r03_minus_manual_E12', group([('E12', h) for h in E12_DIRECT], outcome),
             rows12[('E12', MANUAL)][outcome])])

    # Manual across batches on the same 150 scenarios (paired scenario bootstrap, harness fixed).
    manual_drift = e11.bootstrap(rows_all, {f'manual_E14_minus_E10_{o}': (o, {manual: 1, ('E10', MANUAL): -1}) for o in OUTCOMES},
                                 repetitions=REPLICATES, seed=SEED)
    manual_rates = {key: {o: 100 * statistics.fmean(rows_all[(key, MANUAL)][o]) for o in OUTCOMES}
                    for key in ('E10', 'E11', 'E12', 'E14')}

    # Subset S and rest R: Direct - Manual (stratified two-level), and group means.
    by_part = {o: e13.two_level_stratified(group(direct, o), [rows[manual][o]], parts, repetitions=REPLICATES, seed=SEED)
               for o in OUTCOMES}
    scopes = {**parts, 'all': list(range(len(scenarios)))}
    direct_mean = {scope: {f'{o}_rate_pct': statistics.fmean(e11_subset.rate(rows[u][o], idx) for u in direct) for o in OUTCOMES}
                   for scope, idx in scopes.items()}

    # Per harness: rates on S, R, all; status counts; each harness minus the same-batch Manual (paired scenario).
    per_harness_contrasts = e11.bootstrap(rows, {f'{h}_minus_manual_{o}': (o, {('E14', h): 1, manual: -1})
                                                 for h in DIRECT for o in OUTCOMES}, repetitions=REPLICATES, seed=SEED)
    identity = json.loads((base / 'zero_call/draft_identity.json').read_text())['drafts']
    principle = json.loads((REPO / PRINCIPLE_COUNTS).read_text())['per_text']
    per_harness = {h: {'words': identity[h]['words'], 'construction_batch': identity[h]['construction_batch'],
                       'paired_refine_harness': identity[h]['paired_refine_harness']['id'],
                       'principle_present_e12_rule': principle[f"refine-{identity[h]['repeat']}-draft"]['present'],
                       'minus_manual': {o: per_harness_contrasts[f'{h}_minus_manual_{o}'] for o in OUTCOMES}}
                   for h in DIRECT}

    return {'analysis': 'E14 analysis', 'status': STATUS, 'experiment': experiment, 'scenarios': len(scenarios),
            'subset_size': len(parts['subset']), 'rest_size': len(parts['rest']),
            'bootstrap': {'replicates': REPLICATES, 'seed': SEED, 'quantiles': 'type 7'},
            'predictions': predictions,
            'descriptive': {
                'direct_minus_manual_all_outcomes': p1,
                'P2_cross_batch_anchored': {'note': 'Description only; no verdict. E10 and E12 are different batches. '
                                                    'Each contrast is anchored on the Manual unit of its own batch.',
                                            **p2},
                'manual_across_batches': {'rates_pct': manual_rates, 'E14_minus_E10': manual_drift},
                'direct_minus_manual_by_partition': by_part,
                'direct_mean_rates': direct_mean,
                'per_harness': per_harness},
            'unit_rates': e13.unit_rates(rows, [*direct, manual], parts),
            'unit_status_counts': e11.unit_table(records)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    results = analyze(args.experiment)
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    p1 = results['predictions']['P1']
    print(json.dumps({'P1': {'estimate_pp': p1['estimate_pp'], 'interval_pp': p1['interval_pp'], 'verdict': p1['verdict']}}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
