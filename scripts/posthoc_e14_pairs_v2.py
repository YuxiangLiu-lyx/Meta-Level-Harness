"""E14RA supplement: each Direct draft (E14R) against the Refine revision built from it (E10). Zero model calls.

  posthoc_e14_pairs_v2.py --output artifacts/experiments/E14RA-20261204-direct8-analysis/supplementary_draft_vs_revision

POST HOC and CROSS-BATCH. The user requested this at G11 (2026-12-04), after the E14R results were known. It was not
preregistered, and it has no verdict.

- **Pairs.** Pair k joins `e14-draft-rk`, evaluated in E14R (2026-12-04), and `refine-rk`, evaluated in E10
  (2026-11-26). `refine-rk` is the revision the Refine procedure made from exactly that draft.
  - The pairing comes from `E14R/zero_call/draft_identity.json`.
  - Each revision's hash must equal the harness E10 evaluated.
- **Scenarios.** Both batches cover the same 150 test150 scenarios. S and R come from the frozen E11 subset output
  (37 and 113 scenarios).
- **Statistic.** draft rate − revision rate, in pp:
  - for each pair;
  - pooled over the 8 pairs (the mean of the pair differences);
  - for success, overdeny, and overgrant;
  - on all scenarios, on S, on R, and S − R.
- **Anchored variant.** Each side is measured against the Manual unit of its own batch:
  (draft − Manual E14R) − (revision − Manual E10). Pooled only.
- **Interval.** A paired two-level percentile bootstrap. Each replicate draws, in order:
  1. 8 pair indices with replacement (a draft and its revision always move together);
  2. one resample of all 150 scenarios, used for 'all';
  3. one resample within S and one within R, used for 'subset', 'rest', and 'difference'.

  Every pair statistic and every pooled statistic in one outcome uses the same replicates. A single pair's interval is
  therefore a paired scenario bootstrap. The settings are 100,000 replicates, seed 2026120401, and type-7 95%
  intervals.
- **Limits.** The two sides ran in batches 8 days apart, so a batch effect is not separable from the draft-revision
  difference. The anchored variant absorbs only what Manual shows: Manual E14R − E10 success is +0.67 pp.

The script reads saved results only: no model call and no solver run. It refuses an existing output directory.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import statistics
import sys

import analyze_e11_subset_v2 as e11_subset
import analyze_e14_v2 as e14
from harness_lab.analysis_v2 import _masks, quantile
from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, require_v2_environment

E14R = 'E14R-20261203-direct8'
SEED = 2026120401
REPLICATES = 100000
SCOPES = ('all', 'subset', 'rest', 'difference')
STATUS = 'POST HOC (requested at G11, 2026-12-04, after the E14R results); CROSS-BATCH (E14R 2026-12-04 vs E10 2026-11-26); descriptive only, no verdict'


def pairs_checked(base):
    """[(draft, revision)] in r01..r08 order, each revision checked against the harness E10 evaluated."""
    drafts = json.loads((base / 'zero_call/draft_identity.json').read_text())['drafts']
    e10_files = json.loads((REPO / 'artifacts/experiments' / e14.E10 / 'plan.json').read_text())['harness_files']
    pairs = []
    for draft, revision in zip(e14.DIRECT, e14.REFINE):
        paired = drafts[draft]['paired_refine_harness']
        if paired['id'] != revision:
            raise ValueError(f'{draft} is paired with {paired["id"]}, not {revision}')
        if paired['sha256'] != e10_files[revision]['sha256']:
            raise ValueError(f'{revision} differs from the harness E10 evaluated')
        pairs.append((draft, revision))
    return pairs


def paired_bootstrap(drafts, revisions, parts, anchors=None, repetitions=REPLICATES, seed=SEED):
    """drafts[k] and revisions[k]: 0/1 rows over the same scenarios; anchors: (draft-side row, revision-side row).

    Returns {'pair_k': {scope: result}, 'pooled': {...}, 'pooled_anchored': {...} (only with anchors)}, where scope is
    all, subset, rest, or difference (subset − rest), and result is {'estimate_pp', 'interval_pp'}."""
    k = len(drafts)
    n = len(drafts[0])
    S, R = parts['subset'], parts['rest']
    if not k or len(revisions) != k or not S or not R:
        raise ValueError('paired_bootstrap needs pairs and both partitions')
    if any(len(r) != n for r in [*drafts, *revisions, *(anchors or [])]):
        raise ValueError('Every row must cover the same scenarios')
    rows = [*drafts, *revisions, *(anchors or [])]
    masks = [_masks(r) for r in rows]
    sizes = {'all': n, 'subset': len(S), 'rest': len(R)}
    index = {'all': list(range(n)), 'subset': S, 'rest': R}
    names = [f'pair_{i + 1}' for i in range(k)] + ['pooled'] + (['pooled_anchored'] if anchors else [])

    def values(sums, picks):
        """sums[scope][row index] -> statistic values for every name and scope."""
        out = {}
        for name in names:
            v = {}
            for scope in ('all', 'subset', 'rest'):
                d = [(sums[scope][i] - sums[scope][k + i]) / sizes[scope] for i in range(k)]
                if name == 'pooled' or name == 'pooled_anchored':
                    v[scope] = 100 * statistics.fmean(d[i] for i in picks)
                    if name == 'pooled_anchored':
                        v[scope] -= 100 * (sums[scope][2 * k] - sums[scope][2 * k + 1]) / sizes[scope]
                else:
                    v[scope] = 100 * d[int(name.split('_')[1]) - 1]
            v['difference'] = v['subset'] - v['rest']
            out[name] = v
        return out

    estimate = values({scope: [sum(r[i] for i in idx) for r in rows] for scope, idx in index.items()}, range(k))
    rng = random.Random(seed)
    draws = {name: {scope: [] for scope in SCOPES} for name in names}
    for _ in range(repetitions):
        picks = [rng.randrange(k) for _ in range(k)]
        sums = {}
        for scope, idx in index.items():
            counts = Counter(idx[rng.randrange(len(idx))] for _ in range(len(idx)))
            by_count = {}
            for s, c in counts.items():
                by_count[c] = by_count.get(c, 0) | (1 << s)
            sums[scope] = [sum(c * (m & b).bit_count() for c, b in by_count.items()) for m in masks]
        for name, v in values(sums, picks).items():
            for scope in SCOPES:
                draws[name][scope].append(v[scope])
    return {name: {scope: {'estimate_pp': estimate[name][scope],
                           'interval_pp': [quantile(sorted(d), 0.025), quantile(sorted(d), 0.975)]}
                   for scope, d in draws[name].items()}
            for name in names}


def analyze():
    base = REPO / 'artifacts/experiments' / E14R
    _, scenarios, subset_ids = e14.check_inputs(base)
    pairs = pairs_checked(base)
    _, rows14 = e14.load_rows(E14R, scenarios, 'E14R')
    _, rows10 = e14.load_rows(e14.E10, scenarios, 'E10')
    parts = e11_subset.partition(scenarios, subset_ids)
    scopes = {**parts, 'all': list(range(len(scenarios)))}
    manual14, manual10 = rows14[('E14R', e14.MANUAL)], rows10[('E10', e14.MANUAL)]

    contrasts, rates = {}, {}
    for outcome in e14.OUTCOMES:
        drafts = [rows14[('E14R', d)][outcome] for d, _ in pairs]
        revisions = [rows10[('E10', r)][outcome] for _, r in pairs]
        result = paired_bootstrap(drafts, revisions, parts, anchors=(manual14[outcome], manual10[outcome]),
                                  repetitions=REPLICATES, seed=SEED)
        contrasts[outcome] = {
            **{f'{d}_minus_{r}': result[f'pair_{i + 1}'] for i, (d, r) in enumerate(pairs)},
            'pooled_draft_minus_revision': result['pooled'],
            'pooled_anchored_draft_minus_revision': result['pooled_anchored']}
    for unit, table, key in [*[(d, rows14, 'E14R') for d, _ in pairs], *[(r, rows10, 'E10') for _, r in pairs],
                             (e14.MANUAL + '_E14R', rows14, 'E14R'), (e14.MANUAL + '_E10', rows10, 'E10')]:
        harness = e14.MANUAL if unit.startswith(e14.MANUAL) else unit
        rates[unit] = {scope: {f'{o}_rate_pct': e11_subset.rate(table[(key, harness)][o], idx) for o in e14.OUTCOMES}
                       for scope, idx in scopes.items()}
    means = {side: {scope: {f'{o}_rate_pct': statistics.fmean(rates[u][scope][f'{o}_rate_pct'] for u in units)
                            for o in e14.OUTCOMES} for scope in scopes}
             for side, units in (('drafts_E14R', [d for d, _ in pairs]), ('revisions_E10', [r for _, r in pairs]))}
    return {'analysis': 'E14RA supplement: Direct draft (E14R) vs the Refine revision built from it (E10)',
            'status': STATUS, 'experiments': {'drafts': E14R, 'revisions': e14.E10},
            'pairs': [{'draft': d, 'revision': r} for d, r in pairs],
            'scenarios': len(scenarios), 'subset_size': len(parts['subset']), 'rest_size': len(parts['rest']),
            'statistic': 'draft rate minus revision rate, pp; pooled = mean over the 8 pairs; anchored = (draft - Manual E14R) - (revision - Manual E10)',
            'bootstrap': {'replicates': REPLICATES, 'seed': SEED, 'quantiles': 'type 7',
                          'procedure': 'paired two-level: pair indices with replacement, then one resample of all scenarios '
                                       "('all') and one within S and one within R ('subset', 'rest', 'difference'); "
                                       'common replicates for every statistic of one outcome'},
            'contrasts': contrasts, 'rates_pct': rates, 'mean_rates_pct': means}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    results = analyze()
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    pooled = {o: {s: results['contrasts'][o]['pooled_draft_minus_revision'][s] for s in SCOPES} for o in ('success', 'overdeny')}
    print(json.dumps(pooled, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
