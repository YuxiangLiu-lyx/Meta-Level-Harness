"""Protocol v2 supplementary description (zero calls): bootstrap intervals for S2_Meta,
S2_Refine, V_gen, and sigma_h on validation100.

  variance_intervals_v2.py --e8 E8-ID --output NEW_DIR

Requested by the user at G1; NOT preregistered and NOT used by the decision rule, which
uses the sigma_h point estimate from analyze_v2.py. The resampling is exactly the
preregistered sigma_h bootstrap (analysis_v2.sigma_h_bootstrap): 10,000 replicates,
seed 20261126, one common scenario resample per replicate across all units, type-7
quantiles. The sigma_h interval must therefore reproduce analyze_v2.py's interval; the
script asserts this.
"""
import argparse
import json
from pathlib import Path
import random
import sys

import analyze_v2
from harness_lab.analysis_v2 import (ANALYSIS_SEED, SIGMA_BOOTSTRAP_REPLICATES, outcome_matrix, quantile, sigma_h,
                                     sigma_h_bootstrap)
from harness_lab.backend import write_json
from harness_lab.env_v2 import require_v2_environment

UNITS = analyze_v2.META_G1 + analyze_v2.REFINE_G1 + [analyze_v2.META_PAIR[1], analyze_v2.REFINE_PAIR[1]]


def summarize(values):
    ordered = sorted(values)
    return {'interval_95': [quantile(ordered, 0.025), quantile(ordered, 0.975)],
            'median': quantile(ordered, 0.5)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e8', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new analysis directory')
    _, records = analyze_v2.load_records(args.e8)
    v100 = sorted({r['scenario_id'] for r in records if r['harness'] == 'manual'})
    matrix = outcome_matrix([r for r in records if r['scenario_id'] in set(v100)], UNITS, v100)
    args_ = (matrix, analyze_v2.META_G1, analyze_v2.REFINE_G1, analyze_v2.META_PAIR, analyze_v2.REFINE_PAIR)
    point = sigma_h(*args_)
    n = len(v100)
    rng = random.Random(ANALYSIS_SEED)
    draws = {'S2_Meta_pp2': [], 'S2_Refine_pp2': [], 'V_gen_pp2': [], 'mean_S2_minus_V_gen_pp2': [], 'sigma_h_pp': []}
    truncated = 0
    for _ in range(SIGMA_BOOTSTRAP_REPLICATES):
        idx = [rng.randrange(n) for _ in range(n)]
        c = sigma_h(*args_, idx)
        draws['S2_Meta_pp2'].append(c['S2_pp2']['Meta'])
        draws['S2_Refine_pp2'].append(c['S2_pp2']['Refine'])
        draws['V_gen_pp2'].append(c['V_gen_pp2'])
        draws['mean_S2_minus_V_gen_pp2'].append(c['mean_S2_minus_V_gen_pp2'])
        draws['sigma_h_pp'].append(c['sigma_h_pp'])
        truncated += c['truncated_at_zero']
    intervals = {k: summarize(v) for k, v in draws.items()}
    reference = sigma_h_bootstrap(*args_)
    assert intervals['sigma_h_pp']['interval_95'] == reference['interval_pp'], 'sigma_h interval does not reproduce'
    results = {'analysis': 'protocol v2 supplementary variance-component intervals', 'experiment': args.e8,
               'status': 'post hoc description requested at G1; not preregistered; not used by the decision rule',
               'validation100_scenarios': n, 'point': {'S2_Meta_pp2': point['S2_pp2']['Meta'],
                                                       'S2_Refine_pp2': point['S2_pp2']['Refine'],
                                                       'V_gen_pp2': point['V_gen_pp2'],
                                                       'mean_S2_minus_V_gen_pp2': point['mean_S2_minus_V_gen_pp2'],
                                                       'sigma_h_pp': point['sigma_h_pp']},
               'bootstrap': {'replicates': SIGMA_BOOTSTRAP_REPLICATES, 'seed': ANALYSIS_SEED,
                             'resampling': 'scenarios with replacement, common to all harness/run units (same draws as '
                                           'the preregistered sigma_h interval)', 'quantiles': 'type 7'},
               'intervals': intervals, 'replicates_truncated_at_zero': truncated,
               'sigma_h_interval_reproduces_analyze_v2': True}
    out.mkdir(parents=True)
    write_json(out / 'variance_intervals.json', results)
    print(json.dumps({'point': results['point'], 'intervals': {k: v['interval_95'] for k, v in intervals.items()}}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
