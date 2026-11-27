"""E11 preregistered analysis (EXPLORATORY; post hoc hypotheses). No model call, no solver run.

  analyze_e11_v2.py --e11 E11-<date>-mechanism --e10 E10-20261126-test --output NEW_DIR

Frozen with the E11 run, before the first E11 model call (see E11/preregistration.md).

- **Outcomes.** Per scenario and unit: PASS (success); confirmed overdeny (at least one confirmed overdeny
  counterexample); confirmed overgrant. Denominators are all 150 planned scenarios. A missing or
  unresolved outcome stops the analysis.
- **Contrasts.** Each contrast is a linear combination of unit means on the same 150 scenarios. The
  units are E11 units and the E10 units used as comparators.
- **Bootstrap.** A paired scenario bootstrap with harnesses fixed: 100,000 replicates, seed 20261127,
  Python random.Random, one common scenario resample per replicate applied to every unit, and type-7
  95% percentile intervals.
- **Verdicts.** A directional component is 'supported' if its interval lies entirely on the predicted
  side of 0, 'not supported' if it lies entirely on the other side, and 'inconclusive' otherwise.
  A prediction with several components is supported only if every component is supported. It is not
  supported if any component is not supported. Otherwise it is inconclusive.
- **Also reported.** The generation-noise reference (E11 re-run controls minus their E10 results),
  failure gates, and success by tier (descriptive).
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import random
import statistics
import sys

import analyze_v2
from harness_lab.analysis_v2 import quantile, tier_of
from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, require_v2_environment

SEED = 20261127
REPLICATES = 100000
OUTCOMES = ('success', 'overdeny', 'overgrant')
AUTOMATIC = [f'{m}-r{i:02}' for m in ('meta', 'refine') for i in range(1, 9)]
RESOLVED = {'PASS', 'SYNTAX_FAIL', 'SCHEMA_FAIL', 'SEMANTIC_FAIL', 'OUTPUT_INVALID'}


def indicator_rows(records, scenarios, experiment):
    """{(experiment, harness): {outcome: [0/1 per scenario]}}; raises on missing/duplicate/unresolved."""
    cells = {}
    for r in records:
        key = (experiment, r['harness'], r['scenario_id'])
        if r['generation_run'] != 'g1':
            raise ValueError('Unexpected generation run ' + r['generation_run'])
        if key in cells:
            raise ValueError('Duplicate outcome ' + repr(key))
        if r['score_status'] not in RESOLVED:
            raise ValueError(f'Unresolved outcome {key}: {r["score_status"]}')
        cells[key] = r
    units = sorted({(e, h) for e, h, _ in cells})
    rows = {}
    for unit in units:
        row = {o: [] for o in OUTCOMES}
        for sid in scenarios:
            r = cells.get((*unit, sid))
            if r is None:
                raise ValueError(f'Missing outcome {unit} {sid}')
            row['success'].append(int(r['score_status'] == 'PASS'))
            row['overdeny'].append(int(bool(r['confirmed_overdeny'])))
            row['overgrant'].append(int(bool(r['confirmed_overgrant'])))
        rows[unit] = row
    return rows


def masks(row):
    return sum(1 << i for i, x in enumerate(row) if x)


def bootstrap(rows, contrasts, repetitions=REPLICATES, seed=SEED):
    """rows: {unit: {outcome: [0/1]}}; contrasts: {name: (outcome, {unit: weight})}. Returns estimates and intervals in pp."""
    units = sorted({u for _, weights in contrasts.values() for u in weights})
    n = len(rows[units[0]]['success'])
    bits = {(u, o): masks(rows[u][o]) for u in units for o in OUTCOMES}
    rng = random.Random(seed)
    draws = {name: [] for name in contrasts}
    for _ in range(repetitions):
        counts = Counter(rng.randrange(n) for _ in range(n))
        by_count = {}
        for s, c in counts.items():
            by_count[c] = by_count.get(c, 0) | (1 << s)
        mean = {}
        for key, m in bits.items():
            mean[key] = sum(c * (m & b).bit_count() for c, b in by_count.items()) / n
        for name, (outcome, weights) in contrasts.items():
            draws[name].append(100 * sum(w * mean[(u, outcome)] for u, w in weights.items()))
    out = {}
    for name, (outcome, weights) in contrasts.items():
        estimate = 100 * sum(w * statistics.fmean(rows[u][outcome]) for u, w in weights.items())
        ordered = sorted(draws[name])
        out[name] = {'outcome': outcome, 'weights': {f'{u[0]}:{u[1]}': w for u, w in weights.items()}, 'estimate_pp': estimate,
                     'interval_pp': [quantile(ordered, 0.025), quantile(ordered, 0.975)]}
    return out


def verdict(interval, direction):
    """direction +1: predicted > 0; -1: predicted < 0."""
    lo, hi = interval
    if (direction > 0 and lo > 0) or (direction < 0 and hi < 0):
        return 'supported'
    if (direction > 0 and hi < 0) or (direction < 0 and lo > 0):
        return 'not supported'
    return 'inconclusive'


def combine(verdicts):
    if all(v == 'supported' for v in verdicts):
        return 'supported'
    if any(v == 'not supported' for v in verdicts):
        return 'not supported'
    return 'inconclusive'


def design(selected):
    """Contrasts and predictions. selected: the 4 harness IDs chosen by the frozen rule."""
    E10, E11 = 'E10', 'E11'
    auto = {(E10, h): 1 / len(AUTOMATIC) for h in AUTOMATIC}
    c = {}
    for o in OUTCOMES:
        c[f'P1_nh_minus_auto_mean_{o}'] = (o, {(E11, 'e11-null'): 1, **{u: -w for u, w in auto.items()}})
        c[f'nh_minus_manual_rerun_{o}'] = (o, {(E11, 'e11-null'): 1, (E11, 'manual'): -1})
        c[f'manual_rerun_minus_auto_mean_{o}'] = (o, {(E11, 'manual'): 1, **{u: -w for u, w in auto.items()}})
        for h in selected:
            c[f'P2_{h}_rm_minus_control_{o}'] = (o, {(E11, f'e11-{h}-rm'): 1, (E11, h): -1})
        c[f'P2_pooled_rm_minus_control_{o}'] = (o, {**{(E11, f'e11-{h}-rm'): 1 / len(selected) for h in selected},
                                                    **{(E11, h): -1 / len(selected) for h in selected}})
        c[f'P3_conservative_minus_manual_rerun_{o}'] = (o, {(E11, 'e11-manual-tp-conservative'): 1, (E11, 'manual'): -1})
        c[f'P3_neutral_minus_manual_rerun_{o}'] = (o, {(E11, 'e11-manual-tp-neutral'): 1, (E11, 'manual'): -1})
        c[f'P3_conservative_minus_neutral_{o}'] = (o, {(E11, 'e11-manual-tp-conservative'): 1, (E11, 'e11-manual-tp-neutral'): -1})
        for h in ['manual', *selected]:
            c[f'noise_{h}_e11_minus_e10_{o}'] = (o, {(E11, h): 1, (E10, h): -1})
    predictions = {
        'P1': [('P1_nh_minus_auto_mean_success', +1), ('P1_nh_minus_auto_mean_overdeny', -1)],
        'P2_pooled': [('P2_pooled_rm_minus_control_overdeny', -1), ('P2_pooled_rm_minus_control_success', +1)],
        **{f'P2_{h}': [(f'P2_{h}_rm_minus_control_overdeny', -1), (f'P2_{h}_rm_minus_control_success', +1)] for h in selected},
        'P3a': [('P3_conservative_minus_manual_rerun_overdeny', +1), ('P3_conservative_minus_manual_rerun_success', -1)],
        'P3b': [('P3_conservative_minus_neutral_overdeny', +1), ('P3_conservative_minus_neutral_success', -1)],
    }
    return c, predictions


def evaluate(contrast_results, predictions):
    out = {}
    for name, parts in predictions.items():
        comps = [{'contrast': c, 'predicted_sign': '+' if d > 0 else '-', 'estimate_pp': contrast_results[c]['estimate_pp'],
                  'interval_pp': contrast_results[c]['interval_pp'], 'verdict': verdict(contrast_results[c]['interval_pp'], d)}
                 for c, d in parts]
        out[name] = {'components': comps, 'verdict': combine([x['verdict'] for x in comps])}
    return out


def unit_table(records):
    rows = {}
    for r in records:
        t = rows.setdefault(r['harness'], Counter())
        t['scenarios'] += 1
        t[r['score_status']] += 1
        t['overdeny'] += bool(r['confirmed_overdeny'])
        t['overgrant'] += bool(r['confirmed_overgrant'])
        t[f"tier{tier_of(r['scenario_id'])}_pass"] += r['score_status'] == 'PASS'
        t[f"tier{tier_of(r['scenario_id'])}_n"] += 1
    return {h: dict(t) for h, t in sorted(rows.items())}


def noise_summary(contrast_results, units):
    return {o: {'per_unit_pp': {h: contrast_results[f'noise_{h}_e11_minus_e10_{o}']['estimate_pp'] for h in units},
                'mean_absolute_pp': statistics.fmean(abs(contrast_results[f'noise_{h}_e11_minus_e10_{o}']['estimate_pp']) for h in units)}
            for o in OUTCOMES}


def agreement(rows, units):
    out = {}
    for h in units:
        a, b = rows[('E10', h)]['success'], rows[('E11', h)]['success']
        out[h] = {'both_pass': sum(x and y for x, y in zip(a, b)), 'e10_only': sum(x and not y for x, y in zip(a, b)),
                  'e11_only': sum(y and not x for x, y in zip(a, b)), 'both_fail': sum(not x and not y for x, y in zip(a, b))}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e11', required=True)
    parser.add_argument('--e10', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    rules = json.loads((REPO / 'artifacts/experiments' / args.e11 / 'rules/rule_outputs.json').read_text())
    selected = rules['selected_for_removal']
    _, e11 = analyze_v2.load_records(args.e11)
    _, e10 = analyze_v2.load_records(args.e10)
    scenarios = sorted({r['scenario_id'] for r in e11})
    if scenarios != sorted({r['scenario_id'] for r in e10}):
        raise ValueError('E10 and E11 scenario sets differ')
    rows = {**indicator_rows(e10, scenarios, 'E10'), **indicator_rows(e11, scenarios, 'E11')}
    contrasts, predictions = design(selected)
    results = bootstrap(rows, contrasts)
    ordering = {'e11-null (E11)': statistics.fmean(rows[('E11', 'e11-null')]['success']),
                'manual re-run (E11)': statistics.fmean(rows[('E11', 'manual')]['success']),
                'automatic mean (E10)': statistics.fmean(statistics.fmean(rows[('E10', h)]['success']) for h in AUTOMATIC)}
    output = {'analysis': 'E11 preregistered analysis', 'status': 'EXPLORATORY; post hoc hypotheses; preregistered before any E11 call',
              'experiment': args.e11, 'comparator': args.e10, 'scenarios': len(scenarios), 'selected_for_removal': selected,
              'bootstrap': {'replicates': REPLICATES, 'seed': SEED, 'resampling': 'paired scenario bootstrap; one common resample per '
                            'replicate for all units of both experiments; harnesses fixed', 'quantiles': 'type 7'},
              'predictions': evaluate(results, predictions), 'contrasts': results,
              'success_ordering': dict(sorted(ordering.items(), key=lambda kv: -kv[1])),
              'noise_reference': noise_summary(results, ['manual', *selected]),
              'rerun_agreement': agreement(rows, ['manual', *selected]),
              'units_e11': unit_table(e11), 'units_e10_comparators': unit_table([r for r in e10 if r['harness'] in ['manual', *AUTOMATIC]])}
    out.mkdir(parents=True)
    write_json(out / 'results.json', output)
    print(json.dumps({k: v['verdict'] for k, v in output['predictions'].items()}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
