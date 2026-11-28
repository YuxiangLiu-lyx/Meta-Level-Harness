"""E11 post hoc analyses requested at G5 (POST HOC; not preregistered; zero model calls, zero solver runs).

  analyze_e11_posthoc_v2.py --e11 E11-20261127-mechanism --e10 E10-20261126-test --output NEW_DIR

The user's G5 decision (2026-11-28), item 3. The frozen E11 analysis functions are imported unchanged
(`analyze_e11_v2`, `analyze_e11_subset_v2`). The preregistered verdicts are not changed. Every result here is
labelled post hoc.

- **(a) Seen-cases sensitivity.** The 3 E10P cases in subset S, whose test text the user and the research
  engineer had seen, are removed from the analysis (S: 37 -> 34; R unchanged, 113; n = 147). M1-M4 are
  re-evaluated with the frozen subset bootstrap (seed 2026112713, 100,000 replicates) and verdict rules.
- **(b) Extended-variant partition (descriptive).** S_ext is the 55 scenarios the frozen subset rule flags
  under its extended "only when/if/while/after/once/during" variant (`in_subset_extended_only_variant`); S is
  contained in it. Reported:
  - unit rates on S_ext and R_ext (95);
  - the frozen effects within S_ext, within R_ext, and as S_ext − R_ext;
  - the same for the 18 extended-only scenarios (S_ext − S) against R_ext.

  There are no verdicts.
- **(c) Generation-noise-inclusive intervals (robustness check).**
  - **Per-cell variance.** For each outcome, the per-cell generation variance tau^2 is estimated from the 5
    re-run pairs (E11 − E10 of the same harness on the same scenario): tau^2 = sum of squared differences /
    (2 x 5 x n). Within S and R it is estimated separately.
  - **Variance of a contrast.** For a contrast with unit weights w, the generation variance of its estimate
    is tau^2 x sum(w^2) / n, assuming independent generations per unit and a common tau^2.
  - **Draws.** Each bootstrap replicate of the preregistered analysis (same seeds; reproduced exactly and
    checked against the E11A results) gets an independent normal draw with that variance, from a separate
    random.Random(2026112801) stream. For subset scopes, the draws for S and R are independent, and the
    difference takes e_S − e_R.
  - **Intervals and verdicts.** Type-7 95% percentile intervals; the preregistered verdict rules are applied
    as a robustness label.
  - **Caveat.** With one generation per cell, the scenario bootstrap already contains per-cell generation
    noise, so adding tau^2 again counts it twice: these intervals are conservative.
  - **Run-level shift.** The scenario bootstrap does not cover a shift between the E10 and E11 runs. The mean
    of the 5 E11 − E10 contrasts estimates it, and it is reported with its scenario-bootstrap interval.
"""
import argparse
from array import array
from collections import Counter
import json
import math
from pathlib import Path
import random
import statistics
import sys

import analyze_e11_subset_v2 as sub
import analyze_e11_v2 as ana
import analyze_v2
from harness_lab.analysis_v2 import quantile
from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, require_v2_environment

SEEN_IN_SUBSET = ['classified_documents-readDocument-T3-011', 'expense_reimbursement-approveReport-T3-093',
                  'immigration_casework-clearSecurityCheck-T3-016']
NOISE_SEED = 2026112801
OUTCOMES = ana.OUTCOMES
STATUS = 'POST HOC (G5 decision, 2026-11-28); not preregistered; preregistered verdicts unchanged'


def tau2(rows, pairs, outcome, idx):
    """Per-cell generation variance (proportion scale) from re-run pairs over scenario indices idx."""
    total = sum((rows[('E11', h)][outcome][i] - rows[('E10', h)][outcome][i]) ** 2 for h in pairs for i in idx)
    return total / (2 * len(pairs) * len(idx))


def gen_sd_pp(weights, t2, n):
    return 100 * math.sqrt(t2 * sum(w * w for w in weights.values()) / n)


def main_draws(rows, contrasts, repetitions=ana.REPLICATES, seed=ana.SEED):
    """Replicates of ana.bootstrap, draw for draw (same RNG use), returned as {name: array}."""
    units = sorted({u for _, weights in contrasts.values() for u in weights})
    n = len(rows[units[0]]['success'])
    bits = {(u, o): ana.masks(rows[u][o]) for u in units for o in OUTCOMES}
    rng = random.Random(seed)
    draws = {name: array('d') for name in contrasts}
    for _ in range(repetitions):
        counts = Counter(rng.randrange(n) for _ in range(n))
        by_count = {}
        for s, c in counts.items():
            by_count[c] = by_count.get(c, 0) | (1 << s)
        mean = {key: sum(c * (m & b).bit_count() for c, b in by_count.items()) / n for key, m in bits.items()}
        for name, (outcome, weights) in contrasts.items():
            draws[name].append(100 * sum(w * mean[(u, outcome)] for u, w in weights.items()))
    return draws


def subset_draws(rows, parts, effect_weights, repetitions=sub.REPLICATES, seed=sub.SEED):
    """Replicates of sub.bootstrap, draw for draw, as {(effect, outcome, part): array} for both parts."""
    units = sorted({u for w in effect_weights.values() for u in w})
    bits = {(u, o): ana.masks(rows[u][o]) for u in units for o in OUTCOMES}
    rng = random.Random(seed)
    draws = {(e, o, p): array('d') for e in effect_weights for o in OUTCOMES for p in sub.PARTS}
    for _ in range(repetitions):
        mean = {}
        for p in sub.PARTS:
            idx = parts[p]
            counts = Counter(idx[rng.randrange(len(idx))] for _ in range(len(idx)))
            by_count = {}
            for s, c in counts.items():
                by_count[c] = by_count.get(c, 0) | (1 << s)
            for key, m in bits.items():
                mean[(*key, p)] = 100 * sum(c * (m & b).bit_count() for c, b in by_count.items()) / len(idx)
        for e, weights in effect_weights.items():
            for o in OUTCOMES:
                for p in sub.PARTS:
                    draws[(e, o, p)].append(sum(w * mean[(u, o, p)] for u, w in weights.items()))
    return draws


def interval(values):
    ordered = sorted(values)
    return [quantile(ordered, 0.025), quantile(ordered, 0.975)]


def noisy(values, sd, rng):
    return array('d', (v + rng.gauss(0.0, sd) for v in values))


def noise_main(rows, contrasts, predictions, pairs, stored):
    """(c) for the 150-scenario contrasts. stored: E11A main results, for the reproduction check."""
    n = len(rows[('E11', 'manual')]['success'])
    every = list(range(n))
    t2 = {o: tau2(rows, pairs, o, every) for o in OUTCOMES}
    draws = main_draws(rows, contrasts)
    rng = random.Random(NOISE_SEED)
    out = {}
    for name in sorted(contrasts):
        outcome, weights = contrasts[name]
        base = interval(draws[name])
        if base != stored[name]['interval_pp']:
            raise RuntimeError(f'Bootstrap reproduction failed for {name}')
        sd = gen_sd_pp(weights, t2[outcome], n)
        out[name] = {'estimate_pp': stored[name]['estimate_pp'], 'interval_pp': base, 'generation_sd_pp': sd,
                     'noise_inclusive_interval_pp': interval(noisy(draws[name], sd, rng))}
    verdicts = {}
    for pred, parts in predictions.items():
        comps = [{'contrast': c, 'predicted_sign': '+' if d > 0 else '-', 'estimate_pp': out[c]['estimate_pp'],
                  'interval_pp': out[c]['interval_pp'], 'preregistered_verdict': ana.verdict(out[c]['interval_pp'], d),
                  'noise_inclusive_interval_pp': out[c]['noise_inclusive_interval_pp'],
                  'robustness_verdict': ana.verdict(out[c]['noise_inclusive_interval_pp'], d)} for c, d in parts]
        verdicts[pred] = {'components': comps, 'preregistered_verdict': ana.combine([x['preregistered_verdict'] for x in comps]),
                          'robustness_verdict': ana.combine([x['robustness_verdict'] for x in comps])}
    return {'tau2': t2, 'contrasts': out, 'predictions': verdicts}


def noise_subset(rows, parts, effect_weights, pairs, stored):
    """(c) for the subset effects named in the M1-M4 predictions."""
    needed = sorted({e for comps in sub.PREDICTIONS.values() for e, _, _, _ in comps})
    weights = {e: effect_weights[e] for e in needed}
    t2 = {p: {o: tau2(rows, pairs, o, parts[p]) for o in OUTCOMES} for p in sub.PARTS}
    draws = subset_draws(rows, parts, weights)
    rng = random.Random(NOISE_SEED + 1)
    out = {}
    for e in needed:
        out[e] = {}
        for o in OUTCOMES:
            sd = {p: gen_sd_pp(weights[e], t2[p][o], len(parts[p])) for p in sub.PARTS}
            noise = {p: array('d', (rng.gauss(0.0, sd[p]) for _ in range(len(draws[(e, o, p)])))) for p in sub.PARTS}
            cell = {}
            for scope in (*sub.PARTS, 'difference'):
                if scope == 'difference':
                    base_values = [a - b for a, b in zip(draws[(e, o, 'subset')], draws[(e, o, 'rest')])]
                    noise_values = [a - b + x - y for a, b, x, y in zip(draws[(e, o, 'subset')], draws[(e, o, 'rest')],
                                                                        noise['subset'], noise['rest'])]
                    scope_sd = math.sqrt(sd['subset'] ** 2 + sd['rest'] ** 2)
                else:
                    base_values = draws[(e, o, scope)]
                    noise_values = [a + x for a, x in zip(base_values, noise[scope])]
                    scope_sd = sd[scope]
                base = interval(base_values)
                if base != stored[e][o][scope]['interval_pp']:
                    raise RuntimeError(f'Subset bootstrap reproduction failed for {e} {o} {scope}')
                cell[scope] = {'estimate_pp': stored[e][o][scope]['estimate_pp'], 'interval_pp': base, 'generation_sd_pp': scope_sd,
                               'noise_inclusive_interval_pp': interval(noise_values)}
            out[e][o] = cell
    verdicts = {}
    for name, comps in sub.PREDICTIONS.items():
        rows_out = []
        for e, o, scope, sign in comps:
            c = out[e][o][scope]
            rows_out.append({'effect': e, 'outcome': o, 'scope': scope, 'predicted_sign': '+' if sign > 0 else '-',
                             'estimate_pp': c['estimate_pp'], 'interval_pp': c['interval_pp'],
                             'preregistered_verdict': ana.verdict(c['interval_pp'], sign),
                             'noise_inclusive_interval_pp': c['noise_inclusive_interval_pp'],
                             'robustness_verdict': ana.verdict(c['noise_inclusive_interval_pp'], sign)})
        verdicts[name] = {'components': rows_out, 'preregistered_verdict': ana.combine([x['preregistered_verdict'] for x in rows_out]),
                          'robustness_verdict': ana.combine([x['robustness_verdict'] for x in rows_out])}
    return {'tau2': t2, 'effects': out, 'predictions': verdicts}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e11', required=True)
    parser.add_argument('--e10', required=True)
    parser.add_argument('--e11a', default='artifacts/experiments/E11A-20261127-mechanism-analysis')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    base = REPO / 'artifacts/experiments' / args.e11
    subset = json.loads((base / 'subset/subset_rule_outputs.json').read_text())
    selected = json.loads((base / 'rules/rule_outputs.json').read_text())['selected_for_removal']
    stored_main = json.loads((REPO / args.e11a / 'main/results.json').read_text())
    stored_sub = json.loads((REPO / args.e11a / 'subset/results.json').read_text())
    _, e11 = analyze_v2.load_records(args.e11)
    _, e10 = analyze_v2.load_records(args.e10)
    scenarios = sorted({r['scenario_id'] for r in e11})
    if scenarios != sorted({r['scenario_id'] for r in e10}) or len(scenarios) != subset['scenarios']:
        raise ValueError('E10, E11, and subset scenario sets differ')
    rows = {**ana.indicator_rows(e10, scenarios, 'E10'), **ana.indicator_rows(e11, scenarios, 'E11')}
    weights = sub.effects(selected)
    pairs = ['manual', *selected]
    parts = sub.partition(scenarios, subset['subset_ids'])
    e11_units = [('E11', h) for h in [*sub.E11_FIXED_UNITS, *selected, *[f'e11-{h}-rm' for h in selected]]]
    e10_units = [('E10', h) for h in ['manual', *sub.AUTOMATIC]]

    # (a) seen-cases sensitivity
    if not set(SEEN_IN_SUBSET) <= set(subset['subset_ids']):
        raise ValueError('A seen case is not in the subset')
    parts_a = {'subset': [i for i in parts['subset'] if scenarios[i] not in SEEN_IN_SUBSET], 'rest': parts['rest']}
    results_a = sub.bootstrap(rows, parts_a, weights)
    section_a = {'removed': SEEN_IN_SUBSET, 'subset_size': len(parts_a['subset']), 'rest_size': len(parts_a['rest']),
                 'predictions': sub.evaluate(results_a),
                 'preregistered_predictions_for_comparison': {k: v['verdict'] for k, v in stored_sub['predictions'].items()},
                 'effects': results_a, 'unit_rates': sub.unit_rates(rows, e11_units + e10_units, parts_a)}

    # (b) extended-variant partition (descriptive)
    ext = sorted(s for s, f in subset['per_scenario'].items() if f['in_subset_extended_only_variant'])
    if not set(subset['subset_ids']) <= set(ext) or len(ext) != subset['descriptive']['subset_size_extended_only_variant']:
        raise ValueError('The extended variant must contain the subset and match its recorded size')
    parts_b = sub.partition(scenarios, ext)
    ext_only = [i for i in parts_b['subset'] if i not in set(parts['subset'])]
    parts_b2 = {'subset': ext_only, 'rest': parts_b['rest']}
    section_b = {'status': 'descriptive; no verdicts', 'extended_size': len(parts_b['subset']), 'extended_only_size': len(ext_only),
                 'rest_size': len(parts_b['rest']), 'extended_only_ids': [scenarios[i] for i in ext_only],
                 'extended_vs_rest': {'effects': sub.bootstrap(rows, parts_b, weights),
                                      'unit_rates': sub.unit_rates(rows, e11_units + e10_units, parts_b)},
                 'extended_only_vs_rest': {'effects': sub.bootstrap(rows, parts_b2, weights),
                                           'unit_rates': sub.unit_rates(rows, e11_units + e10_units, parts_b2)}}

    # (c) generation-noise-inclusive intervals
    contrasts, predictions = ana.design(selected)
    shift_contrasts = {f'run_shift_{o}': (o, {**{('E11', h): 1 / len(pairs) for h in pairs}, **{('E10', h): -1 / len(pairs) for h in pairs}})
                       for o in OUTCOMES}
    section_c = {'method': 'see module docstring; conservative (double counts per-cell noise already in the scenario bootstrap)',
                 'pairs': pairs, 'noise_seed': NOISE_SEED,
                 'main': noise_main(rows, contrasts, predictions, pairs, stored_main['contrasts']),
                 'subset': noise_subset(rows, parts, weights, pairs, stored_sub['effects']),
                 'run_level_shift': ana.bootstrap(rows, shift_contrasts)}

    output = {'analysis': 'E11 post hoc analyses (G5 decision item 3)', 'status': STATUS, 'experiment': args.e11, 'comparator': args.e10,
              'selected_for_removal': selected, 'a_seen_cases_removed': section_a, 'b_extended_variant': section_b,
              'c_noise_inclusive': section_c}
    out.mkdir(parents=True)
    write_json(out / 'results.json', output)
    print(json.dumps({'a': {k: v['verdict'] for k, v in section_a['predictions'].items()},
                      'c_main': {k: (v['preregistered_verdict'], v['robustness_verdict']) for k, v in section_c['main']['predictions'].items()},
                      'c_subset': {k: (v['preregistered_verdict'], v['robustness_verdict']) for k, v in section_c['subset']['predictions'].items()}},
                     indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
