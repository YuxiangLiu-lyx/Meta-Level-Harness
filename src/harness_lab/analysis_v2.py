"""Protocol v2 preregistered analysis: harness variance, generation noise, decision rule,
and the two-level bootstrap for the test comparison. Standard library only.

Units: success rates are proportions in [0, 1]; reported sigma/differences are
percentage points (pp) = 100 * proportion.
"""
from collections import Counter
import math
import random
import re
import statistics

DECISION_THRESHOLD_PP = 4.0
ANALYSIS_SEED = 20261126
TEST_BOOTSTRAP_REPLICATES = 100000
SIGMA_BOOTSTRAP_REPLICATES = 10000
RESOLVED = {'PASS', 'SYNTAX_FAIL', 'SCHEMA_FAIL', 'SEMANTIC_FAIL', 'OUTPUT_INVALID'}


class IncompleteData(ValueError):
    """Missing or unresolved outcomes: never silently dropped from a denominator."""


def quantile(ordered, p):
    """Type-7 linear interpolation (same rule as P1)."""
    h = (len(ordered) - 1) * p
    lower = int(math.floor(h))
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (h - lower) * (ordered[upper] - ordered[lower])


def outcome_matrix(records, units, scenarios):
    """records: dicts with scenario_id, harness, generation_run, score_status.
    units: list of (harness, generation_run). Returns {unit: [0/1 per scenario]} in
    scenario order; raises IncompleteData on any missing, duplicate, or unresolved cell."""
    cells = {}
    for r in records:
        key = (r['harness'], r['generation_run'], r['scenario_id'])
        if key in cells:
            raise IncompleteData('Duplicate outcome: ' + repr(key))
        cells[key] = r['score_status']
    matrix = {}
    for unit in units:
        row = []
        for sid in scenarios:
            status = cells.get((*unit, sid))
            if status is None:
                raise IncompleteData(f'Missing outcome {unit} {sid}')
            if status not in RESOLVED:
                raise IncompleteData(f'Unresolved outcome {unit} {sid}: {status}')
            row.append(1 if status == 'PASS' else 0)
        matrix[unit] = row
    return matrix


def rate(row, idx=None):
    if idx is None:
        return sum(row) / len(row)
    return sum(row[i] for i in idx) / len(idx)


def variance_components(harness_rates, generation_pairs):
    """harness_rates: {'Meta': [rates r01..r04], 'Refine': [...]} from generation run g1.
    generation_pairs: {'Meta': (r01 rate run 1, r01 rate run 2), 'Refine': (...)}.
    S2_m = sample variance (n - 1); V_gen = mean_m (run1 - run2)^2 / 2;
    sigma_h = sqrt(max(0, mean(S2_Meta, S2_Refine) - V_gen)), reported in pp."""
    s2 = {m: statistics.variance(v) for m, v in harness_rates.items()}
    v_gen = statistics.fmean([(a - b) ** 2 / 2 for a, b in generation_pairs.values()])
    raw = statistics.fmean(s2.values()) - v_gen
    sigma = math.sqrt(max(0.0, raw))
    return {'S2': s2, 'S2_pp2': {m: 1e4 * v for m, v in s2.items()}, 'V_gen': v_gen, 'V_gen_pp2': 1e4 * v_gen,
            'mean_S2_minus_V_gen_pp2': 1e4 * raw, 'truncated_at_zero': raw < 0, 'sigma_h_pp': 100 * sigma}


def decide(sigma_h_pp):
    return 'A' if sigma_h_pp >= DECISION_THRESHOLD_PP else 'B'


def sigma_h(matrix, meta_units, refine_units, meta_pair, refine_pair, idx=None):
    rates = {'Meta': [rate(matrix[u], idx) for u in meta_units], 'Refine': [rate(matrix[u], idx) for u in refine_units]}
    pairs = {'Meta': tuple(rate(matrix[u], idx) for u in meta_pair), 'Refine': tuple(rate(matrix[u], idx) for u in refine_pair)}
    return variance_components(rates, pairs)


def sigma_h_bootstrap(matrix, meta_units, refine_units, meta_pair, refine_pair,
                      repetitions=SIGMA_BOOTSTRAP_REPLICATES, seed=ANALYSIS_SEED):
    """Scenario bootstrap (one common resample per replicate across all units); description only."""
    n = len(next(iter(matrix.values())))
    rng = random.Random(seed)
    values = []
    for _ in range(repetitions):
        idx = [rng.randrange(n) for _ in range(n)]
        values.append(sigma_h(matrix, meta_units, refine_units, meta_pair, refine_pair, idx)['sigma_h_pp'])
    ordered = sorted(values)
    return {'interval_pp': [quantile(ordered, 0.025), quantile(ordered, 0.975)], 'repetitions': repetitions, 'seed': seed,
            'resampling': 'scenarios with replacement, common to all harness/run units', 'use': 'description only; '
            'the decision rule uses the point estimate'}


def _masks(row):
    return sum(1 << i for i, x in enumerate(row) if x)


def two_level_bootstrap(meta_rows, refine_rows, repetitions=TEST_BOOTSTRAP_REPLICATES, seed=ANALYSIS_SEED):
    """Meta minus Refine success difference (pp).

    Estimate: mean of per-harness rates (Meta) minus mean of per-harness rates (Refine).
    Each replicate draws, in this order: Meta harness indices with replacement, Refine
    harness indices with replacement, then one scenario resample with replacement that
    is applied to every selected harness of both methods."""
    n = len(meta_rows[0])
    if any(len(r) != n for r in meta_rows + refine_rows):
        raise ValueError('All harness rows must cover the same scenarios')
    meta_masks, refine_masks = [_masks(r) for r in meta_rows], [_masks(r) for r in refine_rows]
    hm, hr = len(meta_rows), len(refine_rows)
    rng = random.Random(seed)
    diffs = []
    for _ in range(repetitions):
        pick_m = [rng.randrange(hm) for _ in range(hm)]
        pick_r = [rng.randrange(hr) for _ in range(hr)]
        counts = Counter(rng.randrange(n) for _ in range(n))
        by_count = {}
        for s, c in counts.items():
            by_count[c] = by_count.get(c, 0) | (1 << s)

        def dot(mask):
            return sum(c * (mask & m).bit_count() for c, m in by_count.items())

        dots_m = {i: dot(meta_masks[i]) for i in set(pick_m)}
        dots_r = {i: dot(refine_masks[i]) for i in set(pick_r)}
        sm = sum(dots_m[i] for i in pick_m)
        sr = sum(dots_r[i] for i in pick_r)
        diffs.append(100 * (sm / (hm * n) - sr / (hr * n)))
    ordered = sorted(diffs)
    estimate = 100 * (statistics.fmean(rate(r) for r in meta_rows) - statistics.fmean(rate(r) for r in refine_rows))
    return {'statistic': 'Meta minus Refine mean per-harness success rate, pp', 'estimate_pp': estimate,
            'interval_pp': [quantile(ordered, 0.025), quantile(ordered, 0.975)], 'confidence_level': 0.95,
            'interval_type': 'two-level percentile bootstrap (harnesses within method, then common scenarios)',
            'quantile_rule': 'type 7', 'repetitions': repetitions, 'seed': seed, 'rng': 'Python random.Random (MT19937)',
            'harnesses': {'Meta': hm, 'Refine': hr}, 'scenarios': n,
            'caution': 'An interval containing zero is not evidence of equivalence.'}


COMPRESSION_CANDIDATES = ('meta-r01', 'meta-r02', 'meta-r03')


def select_compression_source(rows):
    """rows: [{'harness': 'meta-r0k', 'pass': int, 'schema_fail': int}] on validation100 (g1).

    G0 amendment (2026-11-26): only Meta r01-r03 are eligible, so the source is in both
    test options. Highest success; ties: fewer schema/type failures, then lower repeat
    number. Candidates without a harness (construction failure) are simply absent."""
    def repeat(h):
        return int(re.fullmatch(r'meta-r(\d{2})', h).group(1))
    eligible = [r for r in rows if r['harness'] in COMPRESSION_CANDIDATES]
    if not eligible:
        raise IncompleteData('No eligible compression source among Meta r01-r03')
    return min(eligible, key=lambda r: (-r['pass'], r['schema_fail'], repeat(r['harness'])))['harness']


def family_of(scenario_id):
    return scenario_id.rsplit('-', 2)[0]


def family_exposure(scenario_id, design_families, validation_families):
    """Preregistered at G0: whether a test scenario's family occurs in design20 (whose first
    three inputs and Manual errors were in the design packet), in validation100, or neither.
    design20 and validation100 families are disjoint by construction."""
    family = family_of(scenario_id)
    if family in design_families:
        return 'design20_family'
    if family in validation_families:
        return 'validation100_family'
    return 'unseen_family'


def tier_of(scenario_id):
    match = re.search(r'-T(\d+)-\d+$', scenario_id)
    return int(match.group(1)) if match else None
