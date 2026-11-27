"""Protocol v2 test supplement (zero calls): design and execution tokens, plus a post-hoc spread note.

  test_supplement_v2.py --e10 E10-20261126-test --e10a E10A-<date>-test-analysis --output NEW_DIR

Reads saved records only; makes no model call and runs no solver.

1. Design and execution tokens per method (preregistered secondary analysis, protocol v2
   "Design and execution tokens"; `analyze_v2.py test` does not compute design tokens, so they
   are aggregated here):
   - r01 construction attempts from `E3R-20261110-recovery/all_attempts.json` (E3 attempts plus
     the E3R recovery), including the timed-out E3 Meta harness attempt, whose tokens are unknown;
   - r02-r08 construction attempts from `E7-20261126-construction/construction_attempts.jsonl`;
   - the compression attempt from `E9-20261126-compression/construction_attempts.jsonl`;
   - execution tokens per harness from the E10A `per_harness.csv` (`analyze_v2.py test` output).
   Unknown token counts are reported as missing counts, never as zero.

2. POST HOC, descriptive only (not preregistered, no inference): the sample variance (n - 1) of
   test-set success rates between harnesses within each method, for r01-r08 and r01-r04. The test
   has one generation run per harness, so generation noise cannot be separated; the square root of
   the mean variance is therefore an upper-side description of the harness-level SD, not an
   estimate of sigma_h.
"""
import argparse
import csv
import json
from pathlib import Path
import statistics

from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, require_v2_environment

TOKENS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')
METHODS = ('meta', 'refine')
REPEATS = [f'r{i:02}' for i in range(1, 9)]
E3R = 'artifacts/experiments/E3R-20261110-recovery/all_attempts.json'
E7 = 'artifacts/experiments/E7-20261126-construction/construction_attempts.jsonl'
E9 = 'artifacts/experiments/E9-20261126-compression/construction_attempts.jsonl'
R01_STAGES = {'meta': ('meta-guidance', 'meta-harness'), 'refine': ('refine-draft', 'refine-revision')}


def empty():
    return {'attempts': 0, **{k: 0 for k in TOKENS}, **{k + '_missing': 0 for k in TOKENS}}


def add(total, attempt):
    total['attempts'] += 1
    for k in TOKENS:
        if attempt.get(k) is None:
            total[k + '_missing'] += 1
        else:
            total[k] += attempt[k]


def design_tokens(repo):
    per_harness = {f'{m}-{r}': empty() for m in METHODS for r in REPEATS}
    for attempt in json.loads((repo / E3R).read_text()):
        for method, stages in R01_STAGES.items():
            if attempt['stage'] in stages:
                add(per_harness[f'{method}-r01'], attempt['generation'])
    for line in (repo / E7).read_text().splitlines():
        stage = json.loads(line)
        key = f"{stage['method']}-{stage['repeat_id']}"
        if key in per_harness:
            for attempt in stage['attempts']:
                add(per_harness[key], attempt)
    compression = empty()
    for line in (repo / E9).read_text().splitlines():
        for attempt in json.loads(line)['attempts']:
            add(compression, attempt)
    per_method = {}
    for m in METHODS:
        total = empty()
        for r in REPEATS:
            h = per_harness[f'{m}-{r}']
            total['attempts'] += h['attempts']
            for k in TOKENS:
                total[k] += h[k]
                total[k + '_missing'] += h[k + '_missing']
        per_method[m] = {**total, 'harnesses': len(REPEATS)}
    return per_harness, per_method, compression


def execution_tokens(rows):
    per_method = {}
    for m in METHODS:
        rs = [r for r in rows if r['harness'].startswith(m + '-r')]
        assert len(rs) == len(REPEATS), m
        total = {'harnesses': len(rs), 'generations': sum(int(r['scenarios']) for r in rs),
                 'model_attempts': sum(int(r['model_attempts']) for r in rs)}
        for k in TOKENS:
            total[k + '_known'] = sum(int(r[k + '_known']) for r in rs)
            total[k + '_missing'] = sum(int(r[k + '_missing']) for r in rs)
        per_method[m] = total
    other = {r['harness']: {k: r[k] for k in ('scenarios', 'model_attempts', *(t + s for t in TOKENS for s in ('_known', '_missing')))}
             for r in rows if not r['harness'].startswith(('meta-r', 'refine-r'))}
    return per_method, other


def spread(rows):
    rate = {r['harness']: float(r['success_rate']) for r in rows}
    out = {}
    for label, repeats in (('r01-r08', REPEATS), ('r01-r04', REPEATS[:4])):
        s2 = {m: 1e4 * statistics.variance([rate[f'{m}-{r}'] for r in repeats]) for m in METHODS}
        mean_s2 = statistics.mean(s2.values())
        out[label] = {'S2_pp2': s2, 'mean_S2_pp2': mean_s2, 'sqrt_mean_S2_pp': mean_s2 ** 0.5,
                      'rates_pp': {m: [100 * rate[f'{m}-{r}'] for r in repeats] for m in METHODS}}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--e10', required=True)
    parser.add_argument('--e10a', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        raise SystemExit(f'refusing to overwrite {out}')
    repo = REPO
    csv_path = repo / 'artifacts/experiments' / args.e10a / 'per_harness.csv'
    with csv_path.open() as f:
        rows = list(csv.DictReader(f))
    assert all(r['generation_run'] == 'g1' and int(r['unresolved']) == 0 for r in rows)
    assert json.loads((repo / 'artifacts/experiments' / args.e10a / 'results.json').read_text())['experiment'] == args.e10
    design_h, design_m, compression = design_tokens(repo)
    exec_m, exec_other = execution_tokens(rows)
    results = {
        'analysis': 'protocol v2 test supplement (zero calls)',
        'experiment': args.e10, 'analysis_directory': args.e10a,
        'sources': {'r01_construction': E3R, 'r02_r08_construction': E7, 'compression': E9,
                    'execution': str(csv_path.relative_to(repo))},
        'design_and_execution_tokens': {
            'status': 'preregistered secondary analysis (descriptive); unknown counts are reported as missing, not zero',
            'design_per_harness': design_h, 'design_per_method': design_m, 'design_compression': compression,
            'execution_per_method': exec_m, 'execution_other_units': exec_other},
        'posthoc_between_harness_spread': {
            'status': 'POST HOC; not preregistered; descriptive only; no inference',
            'note': ('One generation run per harness on the test set, so generation noise is not separable; '
                     'sqrt(mean S2) is an upper-side description of the harness-level SD, not an estimate of sigma_h.'),
            **spread(rows)},
    }
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    print(json.dumps(results['design_and_execution_tokens']['design_per_method'], indent=1))
    print(json.dumps(results['design_and_execution_tokens']['execution_per_method'], indent=1))
    print(json.dumps({k: v for k, v in results['posthoc_between_harness_spread'].items() if k != 'note'}, indent=1))


if __name__ == '__main__':
    main()
