"""E13 confirmatory analysis (preregistered before any E13 call). No model call, no solver run.

  analyze_e13_v2.py principle --experiment E13-<date>-confirm --output NEW_DIR      # C5, after construction
  analyze_e13_v2.py confirm   --experiment E13-<date>-confirm --principle-results FILE --output NEW_DIR   # C1-C4

Specification: artifacts/experiments/E13-20261128-confirm/preregistration.md and preregistration_g8_amendment.md.
f and n are the built e13-f (full packet) and e13-n (packet without note 1) harnesses; construction failures are
reported, never replaced. Outcomes cover every planned scenario; a missing or unresolved outcome stops the analysis.
Every bootstrap call starts its own random.Random(SEED), so each result reproduces on its own.
C1-C4 use the E11 verdict rules; C5 uses the E12 table thresholds relative to the f proportion.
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
import analyze_e12_v2 as e12
import analyze_v2
import e12_principle_rule_v2 as rule
import e12_principle_variant_v2 as variant
from e13_subset_v2 import preregistered_ids
from harness_lab.analysis_v2 import quantile, two_level_bootstrap
from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import harness_path
from harness_lab.env_v2 import REPO, require_v2_environment

SEED = 2026112821
REPLICATES = 100000
OUTCOMES = e11.OUTCOMES
TP, MANUAL = 'e11-manual-tp-conservative', 'manual'
NOT_SUPPORTED_C5 = 'not supported (no substantial drop; note 1 is not a necessary source)'
EXPERIMENT_KEY = 'E13'


def c5_verdict(k_n, n_n, k_f, n_f):
    """E12 table thresholds relative to the f proportion, in exact integer arithmetic, after the p_f <= 2/6 floor."""
    if n_n == 0 or n_f == 0:
        return 'not estimable'
    if 3 * k_f <= n_f:  # p_f <= 2/6 leaves no room for a drop (preregistration_g8_amendment.md)
        return 'inconclusive'
    if 2 * k_n * n_f <= k_f * n_n:
        return 'supported'
    if 8 * k_n * n_f >= 7 * k_f * n_n:
        return NOT_SUPPORTED_C5
    return 'inconclusive'


def _masks(row):
    return sum(1 << i for i, x in enumerate(row) if x)


def two_level_stratified(n_rows, f_rows, parts, repetitions=REPLICATES, seed=SEED):
    """mean(n) - mean(f) on S, on R, and S - R (pp). Replicate draws, in order: n harnesses, f harnesses, S resample
    within S, R resample within R. Every row is a 0/1 list over the same scenario order; parts = {'subset', 'rest'}."""
    S, R = parts['subset'], parts['rest']
    if not n_rows or not f_rows or not S or not R:
        raise ValueError('two_level_stratified needs both groups and both partitions')
    hn, hf = len(n_rows), len(f_rows)
    masks_n, masks_f = [_masks(r) for r in n_rows], [_masks(r) for r in f_rows]

    def point(rows, idx):
        return statistics.fmean(sum(r[i] for i in idx) / len(idx) for r in rows)

    estimate = {p: 100 * (point(n_rows, idx) - point(f_rows, idx)) for p, idx in (('subset', S), ('rest', R))}
    estimate['difference'] = estimate['subset'] - estimate['rest']
    rng = random.Random(seed)
    draws = {'subset': [], 'rest': [], 'difference': []}
    for _ in range(repetitions):
        pick_n = [rng.randrange(hn) for _ in range(hn)]
        pick_f = [rng.randrange(hf) for _ in range(hf)]
        value = {}
        for name, idx in (('subset', S), ('rest', R)):
            counts = Counter(idx[rng.randrange(len(idx))] for _ in range(len(idx)))
            by_count = {}
            for s, c in counts.items():
                by_count[c] = by_count.get(c, 0) | (1 << s)

            def dot(mask):
                return sum(c * (mask & m).bit_count() for c, m in by_count.items())

            dn = {i: dot(masks_n[i]) for i in set(pick_n)}
            df = {i: dot(masks_f[i]) for i in set(pick_f)}
            value[name] = 100 * (sum(dn[i] for i in pick_n) / (hn * len(idx)) - sum(df[i] for i in pick_f) / (hf * len(idx)))
        value['difference'] = value['subset'] - value['rest']
        for k, v in value.items():
            draws[k].append(v)
    return {p: {'estimate_pp': estimate[p], 'interval_pp': [quantile(sorted(d), 0.025), quantile(sorted(d), 0.975)]}
            for p, d in draws.items()}


def principle(base):
    metrics = json.loads((base / 'construction_metrics.json').read_text())
    spec = json.loads((base / 'spec.json').read_text())
    per, variants = {}, {}
    for h in metrics['built']:
        path = REPO / harness_path(h)
        if digest(path.read_bytes()) != metrics['harness_sha256'][h]:
            raise ValueError(f'{h} changed after construction')
        data = json.loads(path.read_text())
        per[h], variants[h] = rule.assess(data), variant.assess_variant(data)
    f, n = spec['methods']['f'], spec['methods']['n']
    k_f, k_n = sum(per[h]['present'] for h in f), sum(per[h]['present'] for h in n)
    out = {'analysis': 'E13 C5 (principle presence)', 'built': metrics['built'], 'not_built': metrics['not_built'],
           'rule': {'script': 'scripts/e12_principle_rule_v2.py', 'rule_sha256': rule.RULE_SHA256},
           'f': {'present': k_f, 'n': len(f)}, 'n': {'present': k_n, 'n': len(n)}, 'per_harness': per,
           'c5': {'claim': 'proportion n - proportion f < 0',
                  'decision_rule': 'not estimable if a group is empty; inconclusive if p_f <= 2/6 (G8); otherwise E12 table '
                                   'relative to p_f: p_n <= p_f/2 supported; p_n >= 7/8 p_f not supported; otherwise inconclusive',
                  'verdict': c5_verdict(k_n, len(n), k_f, len(f))}}
    if n and f:
        d, ci = e12.newcombe(k_n, len(n), k_f, len(f))
        out['c5'].update(difference=d, interval_95_descriptive=list(ci),
                         fisher_one_sided_p_descriptive=e12.fisher_one_sided_less(k_n, len(n), k_f, len(f)))
    out['variant_descriptive'] = {'variant_sha256': variant.VARIANT_SHA256, 'per_harness': variants,
                                  'f_present': sum(variants[h]['present_variant'] for h in f),
                                  'n_present': sum(variants[h]['present_variant'] for h in n)}
    return out


def unit_rates(rows, units, parts):
    scopes = {**parts, 'all': sorted(i for p in parts.values() for i in p)}
    return {u[1]: {scope: {'scenarios': len(idx),
                           **{f'{o}_rate_pct': (100 * sum(rows[u][o][i] for i in idx) / len(idx) if idx else None) for o in OUTCOMES}}
                   for scope, idx in scopes.items()} for u in units}


def confirm(base, principle_path):
    spec = json.loads((base / 'spec.json').read_text())
    subset = json.loads((base / 'subset/subset_rule_outputs.json').read_text())
    principle_results = json.loads(Path(principle_path).read_text())
    if principle_results.get('analysis') != 'E13 C5 (principle presence)':
        raise ValueError('Not the E13 principle results')
    _, records = analyze_v2.load_records(base.name)
    scenarios = sorted({r['scenario_id'] for r in records})
    if scenarios != sorted(preregistered_ids(base)):
        raise ValueError('Scored scenarios differ from the preregistered 225')
    rows = e11.indicator_rows(records, scenarios, EXPERIMENT_KEY)
    parts = e11_subset.partition(scenarios, subset['subset_ids'])
    f = [(EXPERIMENT_KEY, h) for h in spec['methods']['f']]
    n = [(EXPERIMENT_KEY, h) for h in spec['methods']['n']]
    tp, manual = (EXPERIMENT_KEY, TP), (EXPERIMENT_KEY, MANUAL)
    preds, desc = {}, {}

    def group(units, outcome):
        return [rows[u][outcome] for u in units]

    if f and n:
        for name, outcome, direction in (('C1', 'success', +1), ('C2', 'overdeny', -1)):
            b = two_level_bootstrap(group(n, outcome), group(f, outcome), repetitions=REPLICATES, seed=SEED)
            b['statistic'] = f'mean(n) minus mean(f) per-harness {outcome} rate, pp'
            b['harnesses'] = {'n': len(n), 'f': len(f)}
            preds[name] = {'outcome': outcome, 'direction': 'n - f > 0' if direction > 0 else 'n - f < 0', **b,
                           'verdict': e11.verdict(b['interval_pp'], direction)}
        b = two_level_bootstrap(group(n, 'overgrant'), group(f, 'overgrant'), repetitions=REPLICATES, seed=SEED)
        desc['overgrant_n_minus_f'] = {'estimate_pp': b['estimate_pp'], 'interval_pp': b['interval_pp']}
        if parts['subset'] and parts['rest']:
            strat = {o: two_level_stratified(group(n, o), group(f, o), parts, repetitions=REPLICATES, seed=SEED) for o in OUTCOMES}
            preds['C3'] = {'outcome': 'success', 'direction': '(n - f)_S - (n - f)_R > 0',
                           'subset': strat['success']['subset'], 'rest': strat['success']['rest'],
                           **strat['success']['difference'],
                           'verdict': e11.verdict(strat['success']['difference']['interval_pp'], +1)}
            desc['n_minus_f_by_partition'] = strat
        else:
            preds['C3'] = {'verdict': 'not estimable', 'reason': 'S or R is empty'}
    else:
        for name in ('C1', 'C2', 'C3'):
            preds[name] = {'verdict': 'not estimable', 'reason': 'a group has no built harness'}
    c4 = e11.bootstrap(rows, {'overdeny': ('overdeny', {tp: 1, manual: -1}), 'success': ('success', {tp: 1, manual: -1})},
                       repetitions=REPLICATES, seed=SEED)
    components = {'overdeny': {**c4['overdeny'], 'direction': '> 0', 'verdict': e11.verdict(c4['overdeny']['interval_pp'], +1)},
                  'success': {**c4['success'], 'direction': '< 0', 'verdict': e11.verdict(c4['success']['interval_pp'], -1)}}
    preds['C4'] = {'claim': 'Manual+conservative - Manual: overdeny > 0 and success < 0', 'components': components,
                   'verdict': e11.combine([c['verdict'] for c in components.values()])}
    contrasts = {}
    for label, units in (('n', n), ('f', f)):
        for o in OUTCOMES:
            if units:
                contrasts[f'{label}_mean_minus_manual_{o}'] = (o, {**{u: 1 / len(units) for u in units}, manual: -1})
    present = principle_results['per_harness']
    with_p = [(EXPERIMENT_KEY, h) for h in [*spec['methods']['f'], *spec['methods']['n']] if present.get(h, {}).get('present')]
    without = [(EXPERIMENT_KEY, h) for h in [*spec['methods']['f'], *spec['methods']['n']] if h in present and not present[h]['present']]
    if with_p and without:
        for o in OUTCOMES:
            contrasts[f'with_principle_minus_without_{o}'] = (o, {**{u: 1 / len(with_p) for u in with_p},
                                                                  **{u: -1 / len(without) for u in without}})
    desc['paired_scenario_contrasts'] = e11.bootstrap(rows, contrasts, repetitions=REPLICATES, seed=SEED) if contrasts else {}
    return {'analysis': 'E13 confirmatory analysis', 'status': 'CONFIRMATORY; preregistered before any E13 call',
            'experiment': base.name, 'scenarios': len(scenarios), 'subset_size': len(parts['subset']),
            'rest_size': len(parts['rest']), 'methods': spec['methods'],
            'bootstrap': {'replicates': REPLICATES, 'seed': SEED, 'quantiles': 'type 7'},
            'predictions': preds, 'descriptive': desc,
            'unit_rates': unit_rates(rows, [*f, *n, manual, tp], parts),
            'group_mean_rates': {label: {o: (100 * statistics.fmean(statistics.fmean(rows[u][o]) for u in units) if units else None)
                                         for o in OUTCOMES} for label, units in (('n', n), ('f', f))}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('step', choices=['principle', 'confirm'])
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--principle-results')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    if args.step == 'confirm' and not args.principle_results:
        parser.error('confirm needs --principle-results')
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    base = REPO / 'artifacts/experiments' / args.experiment
    results = principle(base) if args.step == 'principle' else confirm(base, args.principle_results)
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    if args.step == 'principle':
        print(json.dumps({'f': results['f'], 'n': results['n'], 'c5': results['c5']['verdict']}))
    else:
        print(json.dumps({k: v['verdict'] for k, v in results['predictions'].items()}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
