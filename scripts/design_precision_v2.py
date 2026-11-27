"""Protocol v2 post-hoc note (zero calls): approximate precision of test Options A and B.

  design_precision_v2.py --e8 E8-ID --output NEW_DIR

NOT preregistered and NOT used by any decision. Requested at G2 to document whether the
Option A/B choice is sensitive to where sigma_h lies within its descriptive interval.

Approximation for the Meta - Refine difference of mean per-harness success, with H
harnesses per method evaluated on the same S scenarios:

  Var(D) ~= 2 sigma_h^2 / H + (tau^2 + 2 omega^2 / H) / S

- omega^2: within-scenario, within-method variance of single harness outcomes (mean
  over scenarios and methods of the sample variance across the r01-r04 outcomes);
- tau^2: scenario-by-method interaction variance, estimated as Var_s(d_s) - 2 omega^2 / 4,
  where d_s is the Meta minus Refine mean outcome on scenario s with four harnesses each,
  truncated at zero;
- sigma_h: harness-level SD (point estimate and the ends of its descriptive interval
  from analyze_v2.py).

Option A: H = 8, S = 150. Option B: H = 3, S = 375. All inputs come from E8 validation100
(generation run g1). This is a plug-in approximation, not a power analysis.
"""
import argparse
import json
import math
from pathlib import Path
import statistics
import sys

import analyze_v2
from harness_lab.analysis_v2 import outcome_matrix, sigma_h, sigma_h_bootstrap
from harness_lab.backend import write_json
from harness_lab.env_v2 import require_v2_environment

DESIGNS = {'option_A': {'harnesses_per_method': 8, 'scenarios': 150}, 'option_B': {'harnesses_per_method': 3, 'scenarios': 375}}


def variance(h, s, sigma_pp, tau2, omega2):
    return 2 * (sigma_pp / 100) ** 2 / h + (tau2 + 2 * omega2 / h) / s


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e8', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    _, records = analyze_v2.load_records(args.e8)
    v100 = sorted({r['scenario_id'] for r in records if r['harness'] == 'manual'})
    units = analyze_v2.META_G1 + analyze_v2.REFINE_G1 + [analyze_v2.META_PAIR[1], analyze_v2.REFINE_PAIR[1]]
    matrix = outcome_matrix([r for r in records if r['scenario_id'] in set(v100)], units, v100)
    meta, refine = [matrix[u] for u in analyze_v2.META_G1], [matrix[u] for u in analyze_v2.REFINE_G1]
    n = len(v100)
    omega2 = statistics.fmean(statistics.variance([row[s] for row in group]) for s in range(n) for group in (meta, refine))
    d = [statistics.fmean(row[s] for row in meta) - statistics.fmean(row[s] for row in refine) for s in range(n)]
    tau2_raw = statistics.variance(d) - 2 * omega2 / len(meta)
    tau2 = max(0.0, tau2_raw)
    args_ = (matrix, analyze_v2.META_G1, analyze_v2.REFINE_G1, analyze_v2.META_PAIR, analyze_v2.REFINE_PAIR)
    point = sigma_h(*args_)['sigma_h_pp']
    low, high = sigma_h_bootstrap(*args_)['interval_pp']
    rows = []
    for label, value in [('zero', 0.0), ('interval_low', low), ('point', point), ('interval_high', high)]:
        se = {k: 100 * math.sqrt(variance(v['harnesses_per_method'], v['scenarios'], value, tau2, omega2)) for k, v in DESIGNS.items()}
        rows.append({'sigma_h': label, 'sigma_h_pp': value, 'se_pp': se, 'se_ratio_A_over_B': se['option_A'] / se['option_B']})
    # Sensitivity: the tau^2 at which Option B would match Option A when sigma_h = 0.
    a, b = DESIGNS['option_A'], DESIGNS['option_B']
    tau2_equal = (2 * omega2 / b['harnesses_per_method'] / b['scenarios'] - 2 * omega2 / a['harnesses_per_method'] / a['scenarios']) / \
        (1 / a['scenarios'] - 1 / b['scenarios'])
    results = {'analysis': 'post-hoc approximate design precision (not preregistered; not used by any decision)',
               'experiment': args.e8, 'validation100_scenarios': n, 'designs': DESIGNS,
               'formula': 'Var(D) ~= 2 sigma_h^2 / H + (tau^2 + 2 omega^2 / H) / S',
               'omega2': omega2, 'tau2_raw': tau2_raw, 'tau2_used': tau2, 'tau2_truncated_at_zero': tau2_raw < 0,
               'tau2_at_which_B_equals_A_when_sigma_h_is_zero': tau2_equal, 'rows': rows,
               'caveats': ['plug-in approximation from four harnesses per method on validation100',
                           'tau^2 estimate is imprecise; a positive tau^2 favours Option B when sigma_h is near zero',
                           'Bernoulli and harness-by-scenario noise are pooled in omega^2']}
    out.mkdir(parents=True)
    write_json(out / 'design_precision.json', results)
    print(json.dumps({k: results[k] for k in ['omega2', 'tau2_raw', 'tau2_at_which_B_equals_A_when_sigma_h_is_zero']}, indent=2))
    for r in rows:
        print(f"sigma_h {r['sigma_h']:>13} {r['sigma_h_pp']:.2f} pp: SE A {r['se_pp']['option_A']:.2f} pp, "
              f"SE B {r['se_pp']['option_B']:.2f} pp, ratio {r['se_ratio_A_over_B']:.3f}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
