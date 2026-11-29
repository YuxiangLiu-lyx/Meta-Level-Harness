"""E12 (H-note1) preregistered analysis (EXPLORATORY; post hoc hypothesis). No model call, no solver run.

  analyze_e12_v2.py primary   --experiment E12-<date>-hnote1 --output NEW_DIR                 # after construction
  analyze_e12_v2.py secondary --experiment E12-<date>-hnote1 --e10 E10-20261126-test \\
                              --e11 E11-20261127-mechanism --primary-results <primary results.json> \\
                              --output NEW_DIR                                                # after evaluation

**Primary outcome (preregistered; decision table amended at G6, 2026-11-28, before any E12 call).**

- **Measure.** The proportion of E12 harnesses that state the "only when is not a grant" principle, under the
  frozen E12 rule (`scripts/e12_principle_rule_v2.py`).
- **Comparator.** The proportion among the Refine drafts r01-r08 (full packet, same stage instruction), from the
  frozen 4a count (`<experiment>/zero_call/principle_counts.json`): 8 / 8.
- **Denominators.** The built E12 harnesses (construction failures are reported, never replaced) and the 8 drafts.
- **Prediction (H-note1).** E12 proportion − draft proportion < 0.
- **Verdict (G6 decision table, user).** With k of n built E12 harnesses stating the principle:
  - Supported: k ≤ 4 of 8, that is k / n ≤ 1/2.
  - Inconclusive: k = 5 or 6 of 8.
  - Not supported (no substantial drop; note 1 is not a necessary source): k ≥ 7 of 8, that is k / n ≥ 7/8.
  - Not estimable: no harness was built.
  - With fewer than 8 built, the same proportion limits apply (research engineer's extension, preregistered): with
    7 built, k ≤ 3 is supported and k = 7 is not supported; with 6 built, k ≤ 3 and k = 6.
- **Interval.** A 95% Newcombe hybrid-score interval (method 10, Wilson limits, z = 1.959964), descriptive only.
  The superseded G5 interval rule is also reported, labelled superseded.
- **Also reported (descriptive).**
  - the same comparison against all 11 full-packet first-stage outputs (Refine drafts and Direct r01-r03);
  - a one-sided Fisher exact p-value;
  - the principle sentences of each harness;
  - **the broader descriptive variant** (`scripts/e12_principle_variant_v2.py`, G6 item 2): E12 and Refine-draft
    presence under the variant (drafts from `<experiment>/zero_call/principle_counts_variant.json`), the
    difference with its Newcombe interval, the decision table read on the variant counts, and the sentences only
    the variant matches. It never decides the verdict.

**Secondary outcome (descriptive; no verdicts).** Test150 success, confirmed overdeny, and confirmed overgrant
of the E12 harnesses, on the E11 subset S (37), the rest R (113), and all 150.

- **Same-batch controls (G6 item 3).** Direct r01-r03 and Manual run in the E12 batch, interleaved with the E12
  harnesses (`spec.json`, `same_batch_controls`).
- **Units.** Per-unit rates for the E12 harnesses, the same-batch controls, and the earlier comparators: E10 Manual,
  the 16 E10 automatic harnesses, E10 Refine r01-r08, E11 `e11-null`, and the E11 Manual re-run.
- **Contrasts.** The main ones, requested at G6, are same-batch:
  - the E12 mean minus the same-batch Direct mean (the same stage and instruction, with the full packet);
  - the E12 mean minus the same-batch Manual.

  Cross-run contrasts, the E12 mean minus each of:
  - the E10 automatic mean;
  - the E10 Refine mean;
  - E10 Manual;
  - E11 `e11-null`;
  - the E11 Manual re-run.

  Run-shift references: the same-batch Manual minus E10 Manual and minus the E11 Manual re-run.
  When both groups are non-empty, also the E12 harnesses with the principle minus those without.
- **Bootstrap.** For S, R, and S − R, the stratified paired bootstrap of `analyze_e11_subset_v2` with seed
  2026112813. For all 150, the paired bootstrap of `analyze_e11_v2` with the same seed. 100,000 replicates; type-7
  95% intervals.
- **Caveat.** The cross-run contrasts (E12 versus E10 or E11) do not cover a run-level shift. The E11 estimate of
  that shift is +2.00 [−0.40, +4.40] pp for overdeny. The same-batch contrasts do not cross runs.
"""
import argparse
import json
import math
from pathlib import Path
import statistics
import sys

import analyze_e11_subset_v2 as sub
import analyze_e11_v2 as ana
import analyze_v2
import e12_principle_rule_v2 as rule
import e12_principle_variant_v2 as variant
from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import harness_path
from harness_lab.env_v2 import REPO, require_v2_environment

SEED = 2026112813
Z = 1.959964
REFINE = [f'refine-r{i:02}' for i in range(1, 9)]
DIRECT = ['direct-r01', 'direct-r02', 'direct-r03']
CONTROLS = [*DIRECT, 'manual']
NOT_SUPPORTED = 'not supported (no substantial drop; note 1 is not a necessary source)'


def wilson(k, n, z=Z):
    if n == 0:
        return None
    p = k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def newcombe(k1, n1, k2, n2, z=Z):
    """95% hybrid-score interval for p1 - p2 (Newcombe 1998, method 10)."""
    p1, p2 = k1 / n1, k2 / n2
    (l1, u1), (l2, u2) = wilson(k1, n1, z), wilson(k2, n2, z)
    d = p1 - p2
    return d, (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2))


def fisher_one_sided_less(k1, n1, k2, n2):
    """P(X <= k1) for X ~ Hypergeometric(total successes k1 + k2, draws n1, population n1 + n2)."""
    total, successes = n1 + n2, k1 + k2
    denom = math.comb(total, n1)
    return sum(math.comb(successes, x) * math.comb(total - successes, n1 - x)
               for x in range(max(0, n1 - (total - successes)), k1 + 1)) / denom


def verdict(interval):
    """The G5 interval rule, superseded at G6 (reported, labelled superseded)."""
    lo, hi = interval
    return 'supported' if hi < 0 else 'not supported' if lo > 0 else 'inconclusive'


def table_verdict(k, n):
    """The G6 decision table: k / n <= 1/2 supported; k / n >= 7/8 not supported; otherwise inconclusive."""
    if n == 0:
        return 'not estimable'
    if 2 * k <= n:
        return 'supported'
    if 8 * k >= 7 * n:
        return NOT_SUPPORTED
    return 'inconclusive'


def primary(base):
    metrics = json.loads((base / 'construction_metrics.json').read_text())
    counts = json.loads((base / 'zero_call/principle_counts.json').read_text())
    variant_counts = json.loads((base / 'zero_call/principle_counts_variant.json').read_text())
    if variant_counts['variant']['variant_sha256'] != variant.VARIANT_SHA256:
        raise ValueError('The variant count was made with a different variant')
    built = metrics['built']
    harnesses, variants = {}, {}
    for h in built:
        data = json.loads((REPO / harness_path(h)).read_text())
        if digest((REPO / harness_path(h)).read_bytes()) != metrics['harness_sha256'][h]:
            raise ValueError(f'{h} changed after construction')
        harnesses[h] = rule.assess(data)
        variants[h] = variant.assess_variant(data)
    drafts = [counts['per_text'][f'{r}-draft'] for r in REFINE]
    directs = [counts['per_text'][f'direct-r{i:02}'] for i in (1, 2, 3)]
    k_e12, n_e12 = sum(a['present'] for a in harnesses.values()), len(harnesses)
    k_d, n_d = sum(a['present'] for a in drafts), len(drafts)
    k_f, n_f = k_d + sum(a['present'] for a in directs), n_d + len(directs)
    kv_e12 = sum(v['present_variant'] for v in variants.values())
    kv_d = sum(variant_counts['per_text'][f'{r}-draft']['present_variant'] for r in REFINE)
    out = {'built': built, 'not_built': metrics['not_built'],
           'rule': {'script': 'scripts/e12_principle_rule_v2.py', 'rule_sha256': rule.RULE_SHA256},
           'e12': {'present': k_e12, 'n': n_e12, 'per_harness': harnesses},
           'refine_drafts': {'present': k_d, 'n': n_d}, 'full_packet_first_stage': {'present': k_f, 'n': n_f}}
    descriptive_variant = {'status': 'descriptive only (G6 item 2); the verdict follows the frozen rule',
                           'script': 'scripts/e12_principle_variant_v2.py', 'variant_sha256': variant.VARIANT_SHA256,
                           'e12': {'present': kv_e12, 'n': n_e12, 'per_harness': variants},
                           'refine_drafts': {'present': kv_d, 'n': n_d}}
    if n_e12 == 0:
        out['prediction'] = {'verdict': 'not estimable'}
        out['variant'] = descriptive_variant
        return out
    d, ci = newcombe(k_e12, n_e12, k_d, n_d)
    df, cif = newcombe(k_e12, n_e12, k_f, n_f)
    out['prediction'] = {'claim': 'E12 proportion - Refine-draft proportion < 0',
                         'decision_rule': 'G6 table: k/n <= 1/2 supported; k/n >= 7/8 not supported; otherwise inconclusive',
                         'present': k_e12, 'n': n_e12, 'verdict': table_verdict(k_e12, n_e12),
                         'difference': d, 'interval_95_descriptive': list(ci),
                         'superseded_g5_interval_verdict': verdict(ci),
                         'fisher_one_sided_p_descriptive': fisher_one_sided_less(k_e12, n_e12, k_d, n_d)}
    out['descriptive_vs_full_packet_first_stage'] = {'difference': df, 'interval_95': list(cif),
                                                     'fisher_one_sided_p': fisher_one_sided_less(k_e12, n_e12, k_f, n_f)}
    dv, civ = newcombe(kv_e12, n_e12, kv_d, n_d)
    descriptive_variant.update(difference=dv, interval_95=list(civ), table_reading=table_verdict(kv_e12, n_e12) if kv_d == n_d else
                               'not applicable (the variant draft count is not 8 of 8)',
                               frozen_minus_variant_e12_present=k_e12 - kv_e12)
    out['variant'] = descriptive_variant
    return out


def secondary_effects(units, present, e10_automatic=None):
    """Contrast weights over (experiment, harness) units; E12 units are the e12-* harnesses only."""
    e10_automatic = e10_automatic or ana.AUTOMATIC
    mean = {('E12', h): 1 / len(units) for h in units}
    neg = lambda ws: {u: -w for u, w in ws.items()}
    direct_mean = {('E12', h): 1 / len(DIRECT) for h in DIRECT}
    effects = {
        'e12_mean_minus_same_batch_direct_mean': {**mean, **neg(direct_mean)},
        'e12_mean_minus_same_batch_manual': {**mean, ('E12', 'manual'): -1},
        'e12_mean_minus_e10_auto_mean': {**mean, **{('E10', h): -1 / len(e10_automatic) for h in e10_automatic}},
        'e12_mean_minus_e10_refine_mean': {**mean, **{('E10', h): -1 / len(REFINE) for h in REFINE}},
        'e12_mean_minus_e10_manual': {**mean, ('E10', 'manual'): -1},
        'e12_mean_minus_e11_nh': {**mean, ('E11', 'e11-null'): -1},
        'e12_mean_minus_e11_manual_rerun': {**mean, ('E11', 'manual'): -1},
        'same_batch_manual_minus_e10_manual': {('E12', 'manual'): 1, ('E10', 'manual'): -1},
        'same_batch_manual_minus_e11_manual_rerun': {('E12', 'manual'): 1, ('E11', 'manual'): -1},
    }
    with_p = [h for h in units if present.get(h) is True]
    without_p = [h for h in units if present.get(h) is False]
    if with_p and without_p:
        effects['e12_with_principle_minus_without'] = {**{('E12', h): 1 / len(with_p) for h in with_p},
                                                       **neg({('E12', h): 1 / len(without_p) for h in without_p})}
    return effects


def secondary(experiment, e10_id, e11_id, primary_results):
    subset = json.loads((REPO / 'artifacts/experiments' / e11_id / 'subset/subset_rule_outputs.json').read_text())
    _, e12 = analyze_v2.load_records(experiment)
    _, e10 = analyze_v2.load_records(e10_id)
    _, e11 = analyze_v2.load_records(e11_id)
    scenarios = sorted({r['scenario_id'] for r in e12})
    if not (scenarios == sorted({r['scenario_id'] for r in e10}) == sorted({r['scenario_id'] for r in e11})):
        raise ValueError('Scenario sets differ')
    rows = {**ana.indicator_rows(e10, scenarios, 'E10'), **ana.indicator_rows(e11, scenarios, 'E11'),
            **ana.indicator_rows(e12, scenarios, 'E12')}
    evaluated = sorted(h for e, h in rows if e == 'E12')
    units = [h for h in evaluated if h.startswith('e12-')]
    if sorted(set(evaluated) - set(units)) != sorted(CONTROLS):
        raise ValueError('The E12 batch does not hold exactly the preregistered same-batch controls')
    per = json.loads(Path(primary_results).read_text())['e12']['per_harness']
    if sorted(per) != units:
        raise ValueError('The primary results do not cover exactly the evaluated E12 harnesses')
    present = {h: per[h]['present'] for h in units}
    effects = secondary_effects(units, present)
    parts = sub.partition(scenarios, subset['subset_ids'])
    by_part = sub.bootstrap(rows, parts, effects, seed=SEED)
    contrasts = {f'{e}_{o}': (o, w) for e, w in effects.items() for o in ana.OUTCOMES}
    overall = ana.bootstrap(rows, contrasts, seed=SEED)
    table_units = [('E12', h) for h in units] + [('E12', h) for h in CONTROLS] + [('E10', 'manual')] + \
                  [('E10', h) for h in ana.AUTOMATIC] + [('E11', 'e11-null'), ('E11', 'manual')]
    return {'units': units, 'same_batch_controls': CONTROLS, 'principle_present': present,
            'subset_size': len(parts['subset']), 'rest_size': len(parts['rest']),
            'effects_by_partition': by_part, 'effects_all_150': overall,
            'unit_rates': sub.unit_rates(rows, table_units, parts),
            'e12_mean_rates': mean_rates(rows, units, parts, len(scenarios)),
            'same_batch_direct_mean_rates': mean_rates(rows, DIRECT, parts, len(scenarios))}


def mean_rates(rows, harnesses, parts, n):
    return {scope: {o: statistics.fmean(sub.rate(rows[('E12', h)][o], idx) for h in harnesses) for o in ana.OUTCOMES}
            for scope, idx in {**parts, 'all': list(range(n))}.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('mode', choices=['primary', 'secondary'])
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--e10')
    parser.add_argument('--e11')
    parser.add_argument('--primary-results', help='secondary: the results.json of the primary analysis')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    base = REPO / 'artifacts/experiments' / args.experiment
    if args.mode == 'primary':
        result = primary(base)
    else:
        if not (args.e10 and args.e11 and args.primary_results):
            parser.error('secondary needs --e10, --e11, and --primary-results')
        result = secondary(args.experiment, args.e10, args.e11, args.primary_results)
    out.mkdir(parents=True)
    write_json(out / 'results.json', {'analysis': f'E12 {args.mode} analysis',
                                      'status': ('EXPLORATORY; post hoc hypothesis H-note1; preregistered before any E12 call '
                                                 '(G5 preregistration, G6 amendment)'),
                                      'experiment': args.experiment, **result})
    print(json.dumps(result.get('prediction', {'units': result.get('units')}), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
