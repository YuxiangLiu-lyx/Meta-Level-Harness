"""E11 G4-amendment subset analysis (EXPLORATORY; post hoc hypotheses). No model call, no solver run.

  analyze_e11_subset_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output NEW_DIR

Frozen, with the mechanism predictions (`<E11>/preregistration_g4_amendment.md`), before the subset
rule was first run and before the first E11 model call.

- **Partition.** S is `subset_ids` in `<E11>/subset/subset_rule_outputs.json`, the output of the frozen
  requirement-text rule `scripts/e11_subset_rule_v2.py`. R is the other planned test scenarios.
- **Outcomes.** These are the same per-scenario indicators as `analyze_e11_v2.py` (success, confirmed
  overdeny, confirmed overgrant). The denominators are the scenarios of each partition.
- **Descriptive tables.** Counts and rates on S, on R, and on all scenarios, for every E11 unit, E10
  Manual, the 16 E10 automatic harnesses, and the E10 automatic mean.
- **Effects.** Each effect is a fixed linear combination of unit rates; these are the main E11 contrasts.
  Each is estimated within S, within R, and as the difference S - R, in percentage points.
- **Bootstrap.** Stratified paired scenario bootstrap with harnesses fixed: 100,000 replicates, seed
  2026112713, Python random.Random.
  - In each replicate, |S| scenarios are drawn with replacement from S, and then |R| from R.
  - The same draw is applied to every unit of both experiments.
  - Intervals are 95% percentile intervals with type-7 quantiles.
- **Mechanism predictions.** Each component is a directional claim about one of: the subset effect, the
  rest effect, or the difference. Verdicts use the `analyze_e11_v2.py` rules.
  - Supported: every component's interval is on the predicted side of 0.
  - Not supported: any component's interval is entirely on the opposite side.
  - Inconclusive: otherwise.
  - Not estimable: a needed partition is empty.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import statistics
import sys

import analyze_e11_v2 as ana
import analyze_v2
from harness_lab.analysis_v2 import quantile
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, require_v2_environment

SEED = 2026112713
REPLICATES = 100000
OUTCOMES = ana.OUTCOMES
AUTOMATIC = ana.AUTOMATIC
PARTS = ('subset', 'rest')
E11_FIXED_UNITS = ['e11-null', 'manual', 'e11-manual-tp-conservative', 'e11-manual-tp-neutral']

# name -> list of (effect, outcome, scope, predicted sign); scope is 'subset', 'rest', or 'difference' (subset - rest).
PREDICTIONS = {
    'M1_NH_effect_concentrated_in_subset': [('nh_minus_auto_mean', 'overdeny', 'difference', -1),
                                            ('nh_minus_auto_mean', 'success', 'difference', +1)],
    'M2_RM_pooled_effect_concentrated_in_subset': [('rm_pooled', 'overdeny', 'difference', -1),
                                                   ('rm_pooled', 'success', 'difference', +1)],
    'M3_TP_effect_concentrated_in_subset': [('tp_conservative_minus_manual_rerun', 'overdeny', 'difference', +1),
                                            ('tp_conservative_minus_manual_rerun', 'success', 'difference', -1)],
    'M4_TP_overdeny_rises_in_subset_more_than_in_rest': [('tp_conservative_minus_manual_rerun', 'overdeny', 'subset', +1),
                                                         ('tp_conservative_minus_manual_rerun', 'overdeny', 'difference', +1)],
}


def effects(selected):
    """Effect name -> {unit: weight}; units are (experiment, harness)."""
    E10, E11 = 'E10', 'E11'
    auto = {(E10, h): -1 / len(AUTOMATIC) for h in AUTOMATIC}
    k = len(selected)
    out = {
        'nh_minus_auto_mean': {(E11, 'e11-null'): 1, **auto},
        'nh_minus_manual_rerun': {(E11, 'e11-null'): 1, (E11, 'manual'): -1},
        'manual_rerun_minus_auto_mean': {(E11, 'manual'): 1, **auto},
        'rm_pooled': {**{(E11, f'e11-{h}-rm'): 1 / k for h in selected}, **{(E11, h): -1 / k for h in selected}},
        **{f'rm_{h}': {(E11, f'e11-{h}-rm'): 1, (E11, h): -1} for h in selected},
        'tp_conservative_minus_manual_rerun': {(E11, 'e11-manual-tp-conservative'): 1, (E11, 'manual'): -1},
        'tp_neutral_minus_manual_rerun': {(E11, 'e11-manual-tp-neutral'): 1, (E11, 'manual'): -1},
        'tp_conservative_minus_neutral': {(E11, 'e11-manual-tp-conservative'): 1, (E11, 'e11-manual-tp-neutral'): -1},
        **{f'noise_{h}_e11_minus_e10': {(E11, h): 1, (E10, h): -1} for h in ['manual', *selected]},
    }
    return out


def partition(scenarios, subset_ids):
    """Index lists (subset, rest) over the ordered scenario list; subset IDs must all be planned scenarios."""
    unknown = sorted(set(subset_ids) - set(scenarios))
    if unknown:
        raise ValueError('Subset IDs outside the planned scenarios: ' + ', '.join(unknown[:3]))
    members = set(subset_ids)
    return {'subset': [i for i, s in enumerate(scenarios) if s in members],
            'rest': [i for i, s in enumerate(scenarios) if s not in members]}


def rate(row, idx):
    return 100 * sum(row[i] for i in idx) / len(idx) if idx else None


def estimate(rows, weights, outcome, idx):
    if not idx:
        return None
    return sum(w * rate(rows[u][outcome], idx) for u, w in weights.items())


def bootstrap(rows, parts, effect_weights, repetitions=REPLICATES, seed=SEED):
    """Stratified paired bootstrap. Returns {effect: {outcome: {scope: {'estimate_pp', 'interval_pp'}}}}."""
    units = sorted({u for w in effect_weights.values() for u in w})
    bits = {(u, o): ana.masks(rows[u][o]) for u in units for o in OUTCOMES}
    live = [p for p in PARTS if parts[p]]
    rng = random.Random(seed)
    draws = {(e, o, p): [] for e in effect_weights for o in OUTCOMES for p in (*live, 'difference')}
    for _ in range(repetitions):
        mean = {}
        for p in live:
            idx = parts[p]
            counts = Counter(idx[rng.randrange(len(idx))] for _ in range(len(idx)))
            by_count = {}
            for s, c in counts.items():
                by_count[c] = by_count.get(c, 0) | (1 << s)
            for key, m in bits.items():
                mean[(*key, p)] = 100 * sum(c * (m & b).bit_count() for c, b in by_count.items()) / len(idx)
        for e, weights in effect_weights.items():
            for o in OUTCOMES:
                value = {p: sum(w * mean[(u, o, p)] for u, w in weights.items()) for p in live}
                for p in live:
                    draws[(e, o, p)].append(value[p])
                if len(live) == 2:
                    draws[(e, o, 'difference')].append(value['subset'] - value['rest'])
    out = {}
    for e, weights in effect_weights.items():
        out[e] = {'weights': {f'{u[0]}:{u[1]}': w for u, w in weights.items()}}
        for o in OUTCOMES:
            point = {p: estimate(rows, weights, o, parts[p]) for p in PARTS}
            point['difference'] = (point['subset'] - point['rest']) if len(live) == 2 else None
            cell = {}
            for scope in (*PARTS, 'difference'):
                values = draws.get((e, o, scope)) if (scope in live or (scope == 'difference' and len(live) == 2)) else None
                ordered = sorted(values) if values else None
                cell[scope] = {'estimate_pp': point[scope],
                               'interval_pp': [quantile(ordered, 0.025), quantile(ordered, 0.975)] if ordered else None}
            out[e][o] = cell
    return out


def evaluate(results, predictions=PREDICTIONS):
    out = {}
    for name, parts in predictions.items():
        comps = []
        for effect, outcome, scope, sign in parts:
            cell = results[effect][outcome][scope]
            v = ana.verdict(cell['interval_pp'], sign) if cell['interval_pp'] is not None else 'not estimable'
            comps.append({'effect': effect, 'outcome': outcome, 'scope': scope, 'predicted_sign': '+' if sign > 0 else '-',
                          'estimate_pp': cell['estimate_pp'], 'interval_pp': cell['interval_pp'], 'verdict': v})
        verdicts = [c['verdict'] for c in comps]
        out[name] = {'components': comps,
                     'verdict': 'not estimable' if 'not estimable' in verdicts else ana.combine(verdicts)}
    return out


def unit_rates(rows, units, parts):
    """Descriptive counts and rates per unit and partition (and over all scenarios)."""
    every = sorted(i for p in PARTS for i in parts[p])
    scopes = {**parts, 'all': every}
    table = {}
    for u in units:
        table[f'{u[0]}:{u[1]}'] = {scope: {'scenarios': len(idx), **{f'{o}_count': sum(rows[u][o][i] for i in idx) for o in OUTCOMES},
                                           **{f'{o}_rate_pct': rate(rows[u][o], idx) for o in OUTCOMES}}
                                   for scope, idx in scopes.items()}
    table['E10:automatic_mean'] = {scope: {'scenarios': len(idx), **{f'{o}_rate_pct': (statistics.fmean(rate(rows[('E10', h)][o], idx)
                                                                                                      for h in AUTOMATIC) if idx else None)
                                                                      for o in OUTCOMES}}
                                   for scope, idx in scopes.items()}
    return table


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
    base = REPO / 'artifacts/experiments' / args.e11
    subset_file = base / 'subset/subset_rule_outputs.json'
    subset = json.loads(subset_file.read_text())
    selected = json.loads((base / 'rules/rule_outputs.json').read_text())['selected_for_removal']
    _, e11 = analyze_v2.load_records(args.e11)
    _, e10 = analyze_v2.load_records(args.e10)
    scenarios = sorted({r['scenario_id'] for r in e11})
    if scenarios != sorted({r['scenario_id'] for r in e10}) or len(scenarios) != subset['scenarios']:
        raise ValueError('E10, E11, and subset scenario sets differ')
    parts = partition(scenarios, subset['subset_ids'])
    rows = {**ana.indicator_rows(e10, scenarios, 'E10'), **ana.indicator_rows(e11, scenarios, 'E11')}
    weights = effects(selected)
    results = bootstrap(rows, parts, weights)
    e11_units = [('E11', h) for h in [*E11_FIXED_UNITS, *selected, *[f'e11-{h}-rm' for h in selected]]]
    e10_units = [('E10', h) for h in ['manual', *AUTOMATIC]]
    output = {'analysis': 'E11 G4-amendment subset analysis',
              'status': 'EXPLORATORY; post hoc hypotheses; preregistered before the subset rule ran and before any E11 call',
              'experiment': args.e11, 'comparator': args.e10, 'subset_file': subset_file.relative_to(REPO).as_posix(),
              'subset_file_sha256': digest(subset_file.read_bytes()), 'subset_rule_sha256': subset['rule_sha256'],
              'subset_size': len(parts['subset']), 'rest_size': len(parts['rest']), 'selected_for_removal': selected,
              'bootstrap': {'replicates': REPLICATES, 'seed': SEED, 'resampling': 'stratified paired scenario bootstrap (subset and '
                            'rest resampled separately at their own sizes); one common draw per replicate for all units of both '
                            'experiments; harnesses fixed', 'quantiles': 'type 7'},
              'predictions': evaluate(results), 'effects': results,
              'unit_rates': unit_rates(rows, e11_units + e10_units, parts)}
    out.mkdir(parents=True)
    write_json(out / 'results.json', output)
    print(json.dumps({k: v['verdict'] for k, v in output['predictions'].items()}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
