"""Protocol v2 supplementary S1 (zero calls): drift check against E4, and subset rates.

  drift_check_v2.py --e8 E8-20261126-validation100 --output NEW_DIR

Requested by the user at G2; NOT preregistered; descriptive only. Reads saved results.

1. Drift. Manual, Meta r01, and Refine r01 on the original validation20 scenarios: E8 (protocol v2,
   2026-11-26) against E4 (protocol v1.1, 2026-11-10), paired by scenario. Reported per harness:
   - paired counts (both pass, E4 only, E8 only, both fail), rates, and E8 - E4 difference (pp);
   - an exact two-sided McNemar p-value (binomial on discordant pairs), descriptive;
   - exact status agreement (including the failure type);
   - whether the model input (prompt bytes) is identical between E4 and E8;
   - mean input/output tokens per final attempt where known.
   For Meta r01 and Refine r01, the E8 second generation run (g2) is also compared with E4 and
   with E8 g1, as a same-time regeneration reference.
2. Subsets. For every E8 unit: success on the validation20 subset and on the validation80
   subset, and their difference.

The verifier differs (v1 in E4, v2 in E8). E6S showed 18/18 identical control outcomes, but E4
policies were not re-scored under v2, so verifier and model drift are not separated here.
"""
import argparse
import csv
import json
from math import comb
from pathlib import Path
import statistics
import sys

import analyze_v2
from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, require_v2_environment

E4 = 'E4-20261110-validation'
HARNESSES = {'manual': 'Manual', 'meta-r01': 'Meta', 'refine-r01': 'Refine'}


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def paired(first, second, ids):
    """first/second: {scenario_id: status}; returns counts and rates (second - first)."""
    a = [first[s] == 'PASS' for s in ids]
    b = [second[s] == 'PASS' for s in ids]
    counts = {'both_pass': sum(x and y for x, y in zip(a, b)), 'first_only': sum(x and not y for x, y in zip(a, b)),
              'second_only': sum(y and not x for x, y in zip(a, b)), 'both_fail': sum(not x and not y for x, y in zip(a, b))}
    return {**counts, 'n': len(ids), 'first_pass': sum(a), 'second_pass': sum(b),
            'difference_pp_second_minus_first': 100 * (sum(b) - sum(a)) / len(ids),
            'mcnemar_exact_p_two_sided': mcnemar_exact(counts['first_only'], counts['second_only']),
            'identical_status': sum(first[s] == second[s] for s in ids)}


def mean_known(values):
    known = [v for v in values if v is not None]
    return {'mean': statistics.fmean(known) if known else None, 'known': len(known), 'missing': len(values) - len(known)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e8', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    manifest = json.loads((REPO / 'data/manifest_v2.json').read_text())
    v20, v80 = manifest['splits']['validation20'], manifest['splits']['validation80']
    e4_base = REPO / 'artifacts/experiments' / E4
    e4_rows = list(csv.DictReader((e4_base / 'results.csv').open()))
    _, records = analyze_v2.load_records(args.e8)
    e8_base = REPO / 'artifacts/experiments' / args.e8

    def e8_status(harness, run):
        return {r['scenario_id']: r['score_status'] for r in records if r['harness'] == harness and r['generation_run'] == run}

    drift = []
    for harness, method in HARNESSES.items():
        rows = {r['scenario_id']: r for r in e4_rows if r['method'] == method}
        assert sorted(rows) == sorted(v20), 'E4 must cover validation20 for ' + method
        e4 = {s: rows[s]['status'] for s in v20}
        same_prompt = 0
        for s in v20:
            e4_input = json.loads((e4_base / 'tasks' / rows[s]['task_id'] / 'input.json').read_text())['prompt']
            e8_input = json.loads((e8_base / 'tasks' / f'{harness}-g1-{s}' / 'input.json').read_text())['prompt']
            same_prompt += e4_input == e8_input
        e8_rows = {r['scenario_id']: r for r in records if r['harness'] == harness and r['generation_run'] == 'g1' and r['scenario_id'] in v20}
        entry = {'harness': harness, 'e4_method': method, 'validation20_scenarios': len(v20),
                 'identical_model_input_e4_e8': same_prompt,
                 'e4_vs_e8_g1': paired(e4, e8_status(harness, 'g1'), v20),
                 'confirmed_overgrant': {'e4': sum(rows[s]['confirmed_overgrant'] == 'True' for s in v20),
                                         'e8_g1': sum(e8_rows[s]['confirmed_overgrant'] for s in v20)},
                 'confirmed_overdeny': {'e4': sum(rows[s]['confirmed_overdeny'] == 'True' for s in v20),
                                        'e8_g1': sum(e8_rows[s]['confirmed_overdeny'] for s in v20)},
                 'tokens_per_final_attempt': {
                     'e4_input': mean_known([int(rows[s]['input_tokens']) if rows[s]['input_tokens'] not in ('', 'None') else None for s in v20]),
                     'e8_input': mean_known([e8_rows[s]['input_tokens'] for s in v20]),
                     'e4_output': mean_known([int(rows[s]['output_tokens']) if rows[s]['output_tokens'] not in ('', 'None') else None for s in v20]),
                     'e8_output': mean_known([e8_rows[s]['output_tokens'] for s in v20])}}
        if harness != 'manual':
            g2 = e8_status(harness, 'g2')
            entry['e4_vs_e8_g2'] = paired(e4, g2, v20)
            entry['e8_g1_vs_e8_g2_validation20'] = paired(e8_status(harness, 'g1'), g2, v20)
            entry['e8_g1_vs_e8_g2_validation100'] = paired(e8_status(harness, 'g1'), g2, sorted(v20 + v80))
        drift.append(entry)

    subsets = []
    for (harness, run) in sorted({(r['harness'], r['generation_run']) for r in records}):
        status = e8_status(harness, run)
        row = {'harness': harness, 'generation_run': run}
        for name, ids in [('validation20', v20), ('validation80', v80)]:
            covered = [s for s in ids if s in status]
            row[name] = {'n': len(covered), 'pass': sum(status[s] == 'PASS' for s in covered),
                         'success_rate': sum(status[s] == 'PASS' for s in covered) / len(covered) if covered else None}
        a, b = row['validation20']['success_rate'], row['validation80']['success_rate']
        row['difference_pp_v20_minus_v80'] = 100 * (a - b) if None not in (a, b) else None
        subsets.append(row)

    results = {'analysis': 'supplementary S1: drift check and subset rates', 'status': 'requested at G2; not preregistered; descriptive',
               'e8': args.e8, 'e4': E4, 'protocols': {'e4': 'v1.1 (v1 verifier)', 'e8': 'v2 (v2 verifier 20dd4039)'},
               'verifier_caveat': 'E4 used the v1 verifier and E8 the v2 verifier; E6S reproduced all 18 E1 control outcomes '
                                  'under v2, but E4 policies were not re-scored, so verifier and model drift are not separated.',
               'drift': drift, 'subsets': subsets}
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    for d in drift:
        p = d['e4_vs_e8_g1']
        print(f"{d['harness']}: E4 {p['first_pass']}/20 -> E8 g1 {p['second_pass']}/20 ({p['difference_pp_second_minus_first']:+.0f} pp); "
              f"discordant {p['first_only']}/{p['second_only']}; McNemar p={p['mcnemar_exact_p_two_sided']:.3f}; "
              f"identical status {p['identical_status']}/20; identical input {d['identical_model_input_e4_e8']}/20")
        for key in ['e4_vs_e8_g2', 'e8_g1_vs_e8_g2_validation20', 'e8_g1_vs_e8_g2_validation100']:
            if key in d:
                q = d[key]
                print(f"    {key}: {q['first_pass']} -> {q['second_pass']} of {q['n']}; discordant {q['first_only']}/{q['second_only']}; "
                      f"p={q['mcnemar_exact_p_two_sided']:.3f}; identical status {q['identical_status']}")
        print('    tokens', {k: round(v['mean'], 1) if v['mean'] is not None else None for k, v in d['tokens_per_final_attempt'].items()},
              'overgrant', d['confirmed_overgrant'], 'overdeny', d['confirmed_overdeny'])
    for s in subsets:
        print(f"{s['harness']}@{s['generation_run']}: v20 {s['validation20']['pass']}/{s['validation20']['n']}, "
              f"v80 {s['validation80']['pass']}/{s['validation80']['n']}, diff {s['difference_pp_v20_minus_v80']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
