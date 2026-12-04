"""P2: post hoc analyses that respond to the midterm review (zero model calls; not preregistered).

  posthoc_reviewer_p2_v2.py --output artifacts/posthoc/P2-reviewer-responses/analysis
  posthoc_reviewer_p2_v2.py --render-example .../analysis/results.json --output .../example.md   # item 5 as Markdown

Requested by the user on 2026-11-30, after the experiment phase ended (G9). The script reads saved results only. It makes no
model call and runs no solver. Nothing here changes a preregistered result.

**Held-out rule.** For test150 (E10-E12) and the E13 scenarios, the outputs hold scenario IDs, counts, and categories
only. No requirement, schema, policy, check name, or counterexample text is written. Item 5 draws only from the opened
validation scenarios, which are not held-out.

Items (the numbering follows the user's request):

1. **Pass-set overlap.**
   - On validation20: Manual against Refine r01. The E4 run (protocol v1, the midterm data) is the primary source; the
     two E8 runs (v2, g1 and g2) are also shown.
   - On test150 (E10): Manual against each of the 16 automatic harnesses. Reports the 2x2 counts, the agreement rate,
     and Cohen's kappa.
   - The number of scenarios where Manual passes and a majority (>= 9 of 16) of the automatic harnesses fail. Also the
     reverse count.
2. **Common failures.** On validation100 (E8; the 11 units that cover all 100 scenarios) and on test150 (E10; all 18
   units): the scenarios that every unit fails, including Manual.
   - Given by tier, and by failure category of the failing cells.
   - Categories: syntax, schema, output_invalid, and semantic split into overgrant only, overdeny only, both, or no
     confirmed direction.
   - Sensitivity analyses add E9V meta-compressed (validation100), and all E11 and E12 units (test150).
3. **Flip rates under identical inputs.**
   - The pairs:
     - the E8 generation repeats (Meta r01 and Refine r01, g1 against g2, on validation100);
     - the E11 reruns of Manual, Meta r05, Meta r07, Refine r04, and Refine r08, each against its E10 run;
     - the E12 rerun of Manual against E10;
     - Manual in E11 against E12 (additional).
   - Input identity is checked per cell: prompt SHA-256, output schema, the runtime fields that reach the subprocess, and
     the command modulo the temporary directory and output paths.
   - Statistics: pass->fail among first-run passes, fail->pass among first-run failures, and the discordant share. Each
     has a Wilson 95% interval. A pooled scenario bootstrap is run per data set.
4. **Cost.**
   - Construction calls and tokens for Direct, Meta, Refine, meta-compressed, E12, and E13 (f and n).
   - Manual was not built by a recorded model call, so its construction usage is null.
   - Per harness: the mean design tokens, those tokens amortized over 150 uses, and the mean generation tokens per use.
5. **End-to-end example.**
   - **Pool.** The validation100 scenarios. design20 has no automatic-harness evaluation.
   - **Rule** (fixed in code before any text is read). Manual (E8 g1) passes; at least 5 of the 8 E8 g1 automatic
     harnesses fail; the scenario is in subset S under the frozen E11 requirement-text rule
     (`e11_subset_rule_v2.apply`). If several qualify, the smallest ID wins.
   - **The harness.** The first automatic harness in r01 order (meta-r01, refine-r01, ..., refine-r04) whose output has a
     confirmed overdeny; if there is none, the first failing one.
   - **Its relevant sentences.** Those labelled conservative or mixed by the frozen E11 rule
     (`e11_rules_v2.harness_sentences`), with the E12 principle-rule match shown.
   - **Also reported.** The generated policy, every check with its status, and the counterexample of each failing check
     (raw verifier output, hash-checked). The Manual policy and checks are shown for contrast.
6. **Runtime dependence.**
   - The Codex CLI settings in force: the command, the overrides, and the disabled features.
   - The measured fixed prompt overhead: the smoke calls, and a least-squares fit of input tokens on prompt characters over
     all v2 evaluation first attempts.
   - Prompt-cache shares.
   - The input-token cost of the harness text (E11 null harness against Manual).
"""
import argparse
import ast
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import random
import re
import statistics
import sys

import analyze_v2
import e11_rules_v2 as e11
import e11_subset_rule_v2 as subset_rule
import e12_principle_rule_v2 as principle
from harness_lab.analysis_v2 import quantile, tier_of
from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import harness_path
from harness_lab.env_v2 import REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import parse_json
from harness_lab.runner_v2 import parse_policy

STATUS = 'POST HOC; requested by the user on 2026-11-30 (P2, midterm review responses); not preregistered; 0 model calls'
SEED = 20261130
REPLICATES = 100000
Z95 = 1.959963984540054

E4, E8, E9V = 'E4-20261110-validation', 'E8-20261126-validation100', 'E9V-20261126-compression-validation100'
E10, E11, E12, E13 = 'E10-20261126-test', 'E11-20261127-mechanism', 'E12-20261128-hnote1', 'E13-20261128-confirm'
META16 = [f'meta-r{i:02}' for i in range(1, 9)]
REFINE16 = [f'refine-r{i:02}' for i in range(1, 9)]
AUTO16 = META16 + REFINE16
AUTO8 = [f'{m}-r{i:02}' for i in range(1, 5) for m in ('meta', 'refine')]  # r01 order: repeat-major, Meta first
E8_FULL_UNITS = [('manual', 'g1')] + [(h, 'g1') for h in AUTO8] + [('meta-r01', 'g2'), ('refine-r01', 'g2')]
E10_UNITS = [('manual', 'g1')] + [(h, 'g1') for h in AUTO16] + [('meta-compressed', 'g1')]
CATEGORIES = ['syntax', 'schema', 'output_invalid', 'semantic_overgrant_only', 'semantic_overdeny_only',
              'semantic_overgrant_and_overdeny', 'semantic_no_confirmed_direction']
TOKENS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')
# Fields of the runtime config that never reach the subprocess: the attempt cap (amended between experiments) and its
# description. Every other field is compared.
RUNTIME_BOOKKEEPING = {'max_attempts', 'attempt_cap_scope'}
USES = 150


# ---------------------------------------------------------------------------------------------- shared helpers
def category(record):
    status = record['score_status']
    if status == 'PASS':
        return 'pass'
    if status == 'SEMANTIC_FAIL':
        og, od = bool(record['confirmed_overgrant']), bool(record['confirmed_overdeny'])
        return ('semantic_overgrant_and_overdeny' if og and od else 'semantic_overgrant_only' if og
                else 'semantic_overdeny_only' if od else 'semantic_no_confirmed_direction')
    named = {'SYNTAX_FAIL': 'syntax', 'SCHEMA_FAIL': 'schema', 'OUTPUT_INVALID': 'output_invalid'}
    if status not in named:
        raise ValueError(f'Unresolved outcome {record["task_id"]}: {status}')
    return named[status]


def grid(records, units, label=None):
    """{scenario: {unit: record}} for the given units; every unit must cover the same scenarios exactly once."""
    out = defaultdict(dict)
    for r in records:
        unit = (r['harness'], r['generation_run']) if label is None else (label, r['harness'], r['generation_run'])
        if unit in units:
            if unit in out[r['scenario_id']]:
                raise ValueError(f'Duplicate record {unit} {r["scenario_id"]}')
            out[r['scenario_id']][unit] = r
    for sid, cells in out.items():
        if set(cells) != set(units):
            raise ValueError(f'Incomplete units for {sid}')
    return dict(out)


def passes(cells, unit):
    return {sid: c[unit]['score_status'] == 'PASS' for sid, c in cells.items()}


def wilson(k, n, z=Z95):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [max(0.0, (c - h) / d), min(1.0, (c + h) / d)]


def share(k, n):
    return {'count': k, 'of': n, 'rate': (k / n) if n else None, 'wilson95': wilson(k, n)}


# ---------------------------------------------------------------------------------------------- item 1
def overlap(a, b):
    """a, b: {scenario: passed}. 2x2 counts, agreement, Cohen's kappa, Jaccard of the pass sets, and the ID lists."""
    if set(a) != set(b):
        raise ValueError('Overlap needs identical scenario sets')
    ids = sorted(a)
    both = [s for s in ids if a[s] and b[s]]
    a_only = [s for s in ids if a[s] and not b[s]]
    b_only = [s for s in ids if b[s] and not a[s]]
    neither = [s for s in ids if not a[s] and not b[s]]
    n = len(ids)
    agree = (len(both) + len(neither)) / n
    pa, pb = (len(both) + len(a_only)) / n, (len(both) + len(b_only)) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    union = len(both) + len(a_only) + len(b_only)
    return {'scenarios': n, 'a_pass': len(both) + len(a_only), 'b_pass': len(both) + len(b_only), 'both_pass': len(both),
            'a_only': len(a_only), 'b_only': len(b_only), 'both_fail': len(neither), 'agreement': agree,
            'cohen_kappa': None if pe == 1 else (agree - pe) / (1 - pe), 'jaccard_of_pass_sets': len(both) / union if union else None,
            'ids': {'both_pass': both, 'a_only': a_only, 'b_only': b_only, 'both_fail': neither}}


def e4_statuses():
    rows = list(csv.DictReader((REPO / 'artifacts/experiments' / E4 / 'results.csv').open()))
    out = defaultdict(dict)
    for r in rows:
        if r['scenario_id'] in out[r['method']]:
            raise ValueError('Duplicate E4 row')
        out[r['method']][r['scenario_id']] = r['status']
    return out


def item1(e8, e10):
    v20 = [json.loads(line)['id'] for line in (REPO / 'data/validation20.jsonl').open()]
    e4 = e4_statuses()
    e4_manual = {s: e4['Manual'][s] == 'PASS' for s in v20}
    e4_refine = {s: e4['Refine'][s] == 'PASS' for s in v20}
    e8_cells = {s: c for s, c in e8.items() if s in set(v20)}
    val20 = {'scenario_ids_sha256': digest('\n'.join(sorted(v20)).encode()),
             'E4_manual_vs_refine_r01 (primary; midterm data, protocol v1)': overlap(e4_manual, e4_refine),
             'E8_manual_g1_vs_refine_r01_g1 (protocol v2)': overlap(passes(e8_cells, ('manual', 'g1')), passes(e8_cells, ('refine-r01', 'g1'))),
             'E8_manual_g1_vs_refine_r01_g2 (protocol v2)': overlap(passes(e8_cells, ('manual', 'g1')), passes(e8_cells, ('refine-r01', 'g2')))}
    manual = passes(e10, ('manual', 'g1'))
    pairs = {}
    for h in AUTO16:
        o = overlap(manual, passes(e10, (h, 'g1')))
        pairs[h] = {k: v for k, v in o.items() if k != 'ids'}
    agreements = [p['agreement'] for p in pairs.values()]
    kappas = [p['cohen_kappa'] for p in pairs.values()]
    auto_fail = {s: sum(1 for h in AUTO16 if c[(h, 'g1')]['score_status'] != 'PASS') for s, c in e10.items()}
    manual_pass_majority_fail = sorted(s for s in e10 if manual[s] and auto_fail[s] >= 9)
    manual_fail_majority_pass = sorted(s for s in e10 if not manual[s] and auto_fail[s] <= 7)
    return {
        'validation20': val20,
        'test150_manual_vs_each_automatic': {
            'note': 'a = Manual (E10 g1), b = the automatic harness (E10 g1); IDs and counts only (held-out).',
            'pairs': pairs,
            'agreement': {'min': min(agreements), 'max': max(agreements), 'mean': statistics.fmean(agreements),
                          'median': statistics.median(agreements)},
            'cohen_kappa': {'min': min(kappas), 'max': max(kappas), 'mean': statistics.fmean(kappas), 'median': statistics.median(kappas)},
            'mean_counts': {k: statistics.fmean(p[k] for p in pairs.values()) for k in ('both_pass', 'a_only', 'b_only', 'both_fail')}},
        'test150_manual_pass_majority_automatic_fail': {
            'rule': 'Manual PASS and >= 9 of the 16 automatic harnesses (Meta r01-r08, Refine r01-r08) not PASS',
            'count': len(manual_pass_majority_fail), 'scenario_ids': manual_pass_majority_fail,
            'automatic_failures_among_manual_passes': dict(sorted(Counter(auto_fail[s] for s in e10 if manual[s]).items())),
            'manual_passes': sum(manual.values()),
            'all_16_fail_while_manual_passes': sum(1 for s in e10 if manual[s] and auto_fail[s] == 16)},
        'test150_manual_fail_majority_automatic_pass': {
            'rule': 'Manual not PASS and >= 9 of the 16 automatic harnesses PASS', 'count': len(manual_fail_majority_pass),
            'scenario_ids': manual_fail_majority_pass},
    }


# ---------------------------------------------------------------------------------------------- item 2
def all_fail(cells, units):
    """Scenarios every unit fails, with tier and category counts of the failing cells."""
    ids = sorted(s for s, c in cells.items() if all(c[u]['score_status'] != 'PASS' for u in units))
    tiers = Counter(tier_of(s) for s in cells)
    per_scenario, by_tier = {}, defaultdict(Counter)
    dominant_by_tier = defaultdict(Counter)
    for s in ids:
        counts = Counter(category(cells[s][u]) for u in units)
        per_scenario[s] = {'tier': tier_of(s), 'categories': {k: counts[k] for k in CATEGORIES if counts[k]}}
        by_tier[tier_of(s)].update(counts)
        top = max(CATEGORIES, key=lambda k: (counts[k], -CATEGORIES.index(k)))
        per_scenario[s]['dominant_category'] = top
        dominant_by_tier[tier_of(s)][top] += 1
    all_tiers = sorted(tiers)
    return {
        'units': len(units), 'scenarios': len(cells), 'all_fail_count': len(ids), 'all_fail_ids': ids,
        'by_tier': {str(t): {'scenarios': tiers[t], 'all_fail': sum(1 for s in ids if tier_of(s) == t),
                             'failing_cell_categories': {k: by_tier[t][k] for k in CATEGORIES if by_tier[t][k]},
                             'scenarios_by_dominant_category': dict(dominant_by_tier[t])} for t in all_tiers},
        'failing_cell_categories_total': {k: sum(by_tier[t][k] for t in by_tier) for k in CATEGORIES
                                          if sum(by_tier[t][k] for t in by_tier)},
        'scenarios_by_dominant_category_total': dict(Counter(p['dominant_category'] for p in per_scenario.values())),
        'per_scenario': per_scenario,
    }


def item2(e8, e9v_records, test_records):
    e9v = grid(e9v_records, [('meta-compressed', 'g1')])
    e8_plus = {s: {**c, ('meta-compressed', 'g1'): e9v[s][('meta-compressed', 'g1')]} for s, c in e8.items()}
    e10, e11, e12 = test_records
    units_all, combined = [], defaultdict(dict)
    for label, records in ((E10, e10), (E11, e11), (E12, e12)):
        units = ([(E10, *u) for u in E10_UNITS] if label == E10
                 else sorted({(label, r['harness'], r['generation_run']) for r in records}))
        units_all += units
        for s, c in grid(records, units, label).items():
            combined[s].update(c)
    e10_cells = {s: {u[1:]: r for u, r in c.items() if u[0] == E10} for s, c in combined.items()}
    return {
        'category_rule': 'syntax / schema / output_invalid by verifier status; SEMANTIC_FAIL split by confirmed overgrant and overdeny',
        'dominant_category_rule': 'the most frequent category among the scenario\'s units; ties go to the earlier category in the listed order',
        'categories_order': CATEGORIES,
        'validation100_E8_11_units (primary)': all_fail(e8, E8_FULL_UNITS),
        'validation100_E8_plus_E9V_compressed (sensitivity, 12 units)': all_fail(e8_plus, E8_FULL_UNITS + [('meta-compressed', 'g1')]),
        'test150_E10_18_units (primary)': all_fail(e10_cells, E10_UNITS),
        'test150_E10_E11_E12_all_units (sensitivity)': all_fail(dict(combined), units_all),
        'note': 'test150 outputs hold scenario IDs, tiers, and category counts only (held-out).',
    }


# ---------------------------------------------------------------------------------------------- item 3
def flips(a, b):
    if set(a) != set(b):
        raise ValueError('Flip pairs need identical scenario sets')
    pp = sum(1 for s in a if a[s] and b[s])
    pf = sum(1 for s in a if a[s] and not b[s])
    fp = sum(1 for s in a if not a[s] and b[s])
    ff = sum(1 for s in a if not a[s] and not b[s])
    n = len(a)
    return {'scenarios': n, 'first_pass': pp + pf, 'second_pass': pp + fp, 'pass_pass': pp, 'pass_to_fail': pf,
            'fail_to_pass': fp, 'fail_fail': ff,
            'pass_to_fail_among_first_passes': share(pf, pp + pf),
            'fail_to_pass_among_first_failures': share(fp, fp + ff),
            'discordant_share': share(pf + fp, n), 'net_change_pp': 100 * (fp - pf) / n}


def pooled_flip_bootstrap(pairs, replicates=REPLICATES, seed=SEED):
    """Pooled pass->fail, fail->pass, and discordant shares over pairs on one scenario set; scenario resampling."""
    ids = sorted(pairs[0][0])
    if any(sorted(a) != ids or sorted(b) != ids for a, b in pairs):
        raise ValueError('Pooled pairs need one common scenario set')
    n, k = len(ids), len(pairs)
    ap = [sum(a[s] for a, _ in pairs) for s in ids]
    pf = [sum(a[s] and not b[s] for a, b in pairs) for s in ids]
    af = [k - x for x in ap]
    fp = [sum((not a[s]) and b[s] for a, b in pairs) for s in ids]

    def stats(weights):
        AP, PF = sum(w * x for w, x in zip(weights, ap)), sum(w * x for w, x in zip(weights, pf))
        AF, FP = sum(w * x for w, x in zip(weights, af)), sum(w * x for w, x in zip(weights, fp))
        return (PF / AP if AP else None, FP / AF if AF else None, (PF + FP) / (k * sum(weights)))

    point = stats([1] * n)
    rng = random.Random(seed)
    draws = ([], [], [])
    for _ in range(replicates):
        weights = [0] * n
        for _ in range(n):
            weights[rng.randrange(n)] += 1
        for store, value in zip(draws, stats(weights)):
            if value is not None:
                store.append(value)
    names = ('pass_to_fail_among_first_passes', 'fail_to_pass_among_first_failures', 'discordant_share')
    out = {'pairs': k, 'scenarios': n, 'replicates': replicates, 'seed': seed,
           'totals': {'first_pass': sum(ap), 'pass_to_fail': sum(pf), 'first_fail': sum(af), 'fail_to_pass': sum(fp)}}
    for name, p, store in zip(names, point, draws):
        store.sort()
        out[name] = {'estimate': p, 'bootstrap95': [quantile(store, 0.025), quantile(store, 0.975)],
                     'replicates_used': len(store)}
    return out


def command_shape(command):
    """The command with the temporary working directory and the per-attempt output paths blanked."""
    out, skip = [], None
    for i, arg in enumerate(command):
        if skip == i:
            out.append('<path>')
            continue
        out.append(arg)
        if arg in ('--cd', '--output-last-message', '--output-schema'):
            skip = i + 1
    return out


def task_identity(experiment, task_id):
    base = REPO / 'artifacts/experiments' / experiment / 'tasks' / task_id
    identity = json.loads((base / 'input.json').read_text())
    command = json.loads((base / 'command.json').read_text())
    runtime = {k: v for k, v in identity['runtime'].items() if k not in RUNTIME_BOOKKEEPING}
    return {'prompt_sha256': digest(identity['prompt'].encode()), 'output_schema': identity['output_schema'],
            'runtime': runtime, 'command': command_shape(command)}


def identity_check(exp_a, cells_a, unit_a, exp_b, cells_b, unit_b):
    same = Counter()
    for s in sorted(cells_a):
        ia = task_identity(exp_a, cells_a[s][unit_a]['task_id'])
        ib = task_identity(exp_b, cells_b[s][unit_b]['task_id'])
        for key in ia:
            same[key] += ia[key] == ib[key]
    n = len(cells_a)
    return {'cells': n, **{f'{k}_identical': same[k] for k in ('prompt_sha256', 'output_schema', 'runtime', 'command')},
            'all_identical': all(same[k] == n for k in ('prompt_sha256', 'output_schema', 'runtime', 'command'))}


def item3(e8, test):
    out, groups = {'pairs': {}}, defaultdict(list)
    for h in ('meta-r01', 'refine-r01'):
        a, b = passes(e8, (h, 'g1')), passes(e8, (h, 'g2'))
        out['pairs'][f'validation100 {h}: E8 g1 -> E8 g2'] = {
            **flips(a, b), 'input_identity': identity_check(E8, e8, (h, 'g1'), E8, e8, (h, 'g2'))}
        groups['validation100_generation_repeats'].append((a, b))
    for exp, harnesses in ((E11, ['manual', 'meta-r05', 'meta-r07', 'refine-r04', 'refine-r08']), (E12, ['manual'])):
        for h in harnesses:
            a, b = passes(test[E10], (h, 'g1')), passes(test[exp], (h, 'g1'))
            out['pairs'][f'test150 {h}: E10 -> {exp}'] = {
                **flips(a, b), 'input_identity': identity_check(E10, test[E10], (h, 'g1'), exp, test[exp], (h, 'g1'))}
            groups['test150_reruns_against_E10'].append((a, b))
    a, b = passes(test[E11], ('manual', 'g1')), passes(test[E12], ('manual', 'g1'))
    out['pairs'][f'test150 manual: {E11} -> {E12} (additional)'] = {
        **flips(a, b), 'input_identity': identity_check(E11, test[E11], ('manual', 'g1'), E12, test[E12], ('manual', 'g1'))}
    out['pooled'] = {name: pooled_flip_bootstrap(pairs) for name, pairs in groups.items()}
    out['definitions'] = {
        'pass_to_fail_among_first_passes': 'scenarios passing in the first run and failing in the second / scenarios passing in the first run',
        'fail_to_pass_among_first_failures': 'scenarios failing in the first run and passing in the second / scenarios failing in the first run',
        'discordant_share': '(pass->fail + fail->pass) / scenarios', 'net_change_pp': '100 * (fail->pass - pass->fail) / scenarios',
        'intervals': 'Wilson 95% per pair; pooled: percentile scenario bootstrap (type-7), all pairs of a data set share each resample',
        'identity': ('prompt SHA-256, output schema, runtime config without the attempt cap fields '
                     f'{sorted(RUNTIME_BOOKKEEPING)}, and the command with the temporary directory and output paths blanked')}
    return out


# ---------------------------------------------------------------------------------------------- item 4
def construction_attempts():
    """[{'group', 'harness', 'stage', 'experiment', 'status', tokens...}] for every recorded construction attempt."""
    rows = []
    for x in json.loads((REPO / 'artifacts/experiments/E3R-20261110-recovery/all_attempts.json').read_text()):
        method = x['stage'].split('-')[0]
        g = x['generation']
        rows.append({'group': method, 'harness': f'{method}-r01', 'stage': x['stage'], 'experiment': g['task_id'].split('-2026')[0],
                     'status': g['status'], **{k: g.get(k) for k in TOKENS}})
    for exp in ('E7-20261126-construction', 'E9-20261126-compression', E12, E13):
        for line in (REPO / 'artifacts/experiments' / exp / 'construction_attempts.jsonl').open():
            r = json.loads(line)
            if r['method'] == 'meta' and r['stage'] == 'compression':
                harness, group = 'meta-compressed', 'meta-compressed'
            else:
                harness = f'{r["method"]}-{r["repeat_id"]}'
                group = r['method'] if r['method'] in ('meta', 'refine', 'direct', 'e12') else f'e13-{r["repeat_id"][0]}'
            for a in r['attempts']:
                rows.append({'group': group, 'harness': harness, 'stage': r['stage'], 'experiment': exp.split('-')[0],
                             'status': a['status'], **{k: a.get(k) for k in TOKENS}})
    return rows


def token_sums(rows):
    known = [r for r in rows if all(r[k] is not None for k in TOKENS)]
    return {**{k: sum(r[k] for r in known) for k in TOKENS}, 'attempts_with_known_usage': len(known),
            'attempts_with_unknown_usage': len(rows) - len(known)}


def generation_usage(records):
    known = [r for r in records if all(r[k] is not None for k in TOKENS)]
    out = {f'mean_{k}': statistics.fmean(r[k] for r in known) for k in TOKENS} if known else {f'mean_{k}': None for k in TOKENS}
    out['mean_uncached_input_tokens'] = (out['mean_input_tokens'] - out['mean_cached_input_tokens']) if known else None
    return {**out, 'uses': len(records), 'uses_with_known_usage': len(known), 'model_attempts': sum(r['attempts'] for r in records)}


def item4(records_by_exp):
    rows = construction_attempts()
    by_group = defaultdict(list)
    for r in rows:
        by_group[r['group']].append(r)
    generation_sources = {
        'direct': (E12, lambda h: h.startswith('direct-')), 'meta': (E10, lambda h: h in META16),
        'refine': (E10, lambda h: h in REFINE16), 'meta-compressed': (E10, lambda h: h == 'meta-compressed'),
        'manual': (E10, lambda h: h == 'manual'), 'e12': (E12, lambda h: h.startswith('e12-')),
        'e13-f': (E13, lambda h: h.startswith('e13-f')), 'e13-n': (E13, lambda h: h.startswith('e13-n'))}
    table = {}
    for group in ('direct', 'meta', 'refine', 'meta-compressed', 'e12', 'e13-f', 'e13-n', 'manual'):
        rs = by_group.get(group, [])
        harnesses = sorted({r['harness'] for r in rs})
        stages = sorted({(r['harness'], r['stage']) for r in rs})
        sums = token_sums(rs) if rs else None
        exp, pick = generation_sources[group]
        gen = generation_usage([r for r in records_by_exp[exp] if pick(r['harness'])])
        entry = {'harnesses': len(harnesses) if rs else None, 'harness_ids': harnesses,
                 'logical_stages': len(stages) if rs else None, 'stages_per_harness': (len(stages) / len(harnesses)) if rs else None,
                 'construction_attempts': len(rs) if rs else None,
                 'non_completed_attempts': sum(1 for r in rs if r['status'] != 'COMPLETED') if rs else None,
                 'design_tokens_total': sums, 'generation_source': exp, 'generation_per_use': gen}
        if rs:
            per = {k: sums[k] / len(harnesses) for k in TOKENS}
            entry['design_tokens_per_harness_mean'] = per
            entry[f'design_tokens_per_use_amortized_over_{USES}'] = {k: v / USES for k, v in per.items()}
            entry['design_share_of_input_per_use_at_150_uses'] = (per['input_tokens'] / USES) / (
                per['input_tokens'] / USES + gen['mean_input_tokens'])
        else:
            entry['design_tokens_per_harness_mean'] = None
            entry[f'design_tokens_per_use_amortized_over_{USES}'] = None
            entry['design_share_of_input_per_use_at_150_uses'] = None
            entry['note'] = ('Manual (configs/manual.json) was prepared before the experiments in an AI-assisted setup that '
                             'is not in any ledger; its construction calls and tokens are unknown (null), not zero.')
        table[group] = entry
    r03 = [r for r in by_group['meta'] if r['harness'] == 'meta-r03']
    table['meta-compressed']['cumulative_with_source_meta_r03'] = token_sums(r03 + by_group['meta-compressed'])
    return {'groups': table, 'uses_for_amortization': USES,
            'notes': ['r01 harnesses come from E3/E3R (protocol v1); the E3 Meta final-stage timeout has unknown usage (null) '
                      'and is counted under attempts_with_unknown_usage, so the Meta totals are lower bounds.',
                      'Construction prompts carry the design packet; input tokens include the Codex CLI fixed prompt (item 6).',
                      'Generation per use: the mean over evaluations of that group (retries summed into the use); Direct and E12 '
                      'from E12 on test150, E13 groups from E13 on its 225 scenarios.']}


# ---------------------------------------------------------------------------------------------- item 5
def select_example(e8, subset_ids):
    candidates = []
    for s in sorted(e8):
        cells = e8[s]
        failures = sum(1 for h in AUTO8 if cells[(h, 'g1')]['score_status'] != 'PASS')
        if cells[('manual', 'g1')]['score_status'] == 'PASS' and failures >= 5:
            candidates.append({'scenario_id': s, 'automatic_failures_of_8': failures, 'in_subset_S': s in subset_ids})
    chosen = sorted(c['scenario_id'] for c in candidates if c['in_subset_S'])
    return candidates, (chosen[0] if chosen else None)


def choose_harness(cells):
    for h in AUTO8:
        if cells[(h, 'g1')]['confirmed_overdeny']:
            return h, 'first automatic harness in r01 order with a confirmed overdeny'
    for h in AUTO8:
        if cells[(h, 'g1')]['score_status'] != 'PASS':
            return h, 'no confirmed overdeny; first failing automatic harness in r01 order'
    return None, None


def declarations(schema):
    """Top-level Cedar schema declarations (split at ';' outside braces and brackets)."""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(schema):
        if ch in '{[<':
            depth += 1
        elif ch in '}]>':
            depth -= 1
        elif ch == ';' and depth == 0:
            out.append(schema[start:i + 1].strip())
            start = i + 1
    return [d for d in out if d]


def schema_excerpt(schema, actions, types):
    """The declarations of the given actions and entity types, each once, in schema order."""
    keep = []
    for d in declarations(schema):
        head = d.split('{')[0]
        m = re.match(r'entity\s+(.+?)(\s+in\s+|\s*=|\s*$|\s*;)', head.strip(), re.S)
        names = [x.strip() for x in m.group(1).split(',')] if m and d.startswith('entity') else []
        if d.startswith('action') and any(re.match(rf'action\s+"?{re.escape(a)}"?(\s|,|$)', d) for a in actions):
            keep.append(d)
        elif set(names) & set(types):
            keep.append(d)
    return '\n\n'.join(keep)


def checks_with_evidence(score, raw_root):
    folder = Path(raw_root) / score['raw_directory_rel']
    out = []
    for i, c in enumerate(score['checks']):
        path = folder / f'check-{i:02}.json'
        raw = json.loads(path.read_text())
        if digest(path.read_bytes()) != c['raw_sha256']:
            raise ValueError(f'Check log hash differs: {path}')
        command = ast.literal_eval(raw['command']) if isinstance(raw['command'], str) else raw['command']
        args = {}
        if isinstance(command, list):
            for flag in ('--principal-type', '--action', '--resource-type'):
                if flag in command:
                    args[flag.strip('-')] = command[command.index(flag) + 1]
        out.append({'index': i, 'name': c['name'], 'type': c['type'], 'status': c['status'], **args,
                    'counterexample': raw['stdout'] if c['status'] == 'FAIL' else None})
    return out


def policy_of(experiment, task_id):
    base = REPO / 'artifacts/experiments' / experiment / 'tasks'
    retry = base / (task_id + '-retry-1') / 'result.json'
    result = json.loads((retry if retry.exists() else base / task_id / 'result.json').read_text())
    return parse_policy(result, parse_json)


def item5(e8, raw_root):
    rows = [json.loads(line) for line in (REPO / 'data/validation100.jsonl').open()]
    summary, _ = subset_rule.apply([{'id': r['id'], 'requirements': r['requirements']} for r in rows])
    subset_ids = set(summary['subset_ids'])
    candidates, sid = select_example(e8, subset_ids)
    out = {'rule': ('pool: validation100 (E8; design20 has no automatic-harness evaluation); Manual E8 g1 PASS; >= 5 of the 8 '
                    'E8 g1 automatic harnesses (Meta r01-r04, Refine r01-r04) not PASS; in subset S under the frozen E11 '
                    'requirement-text rule; the smallest ID if several'),
           'validation100_subset_S_size': len(subset_ids), 'manual_pass_majority_fail_candidates': len(candidates),
           'candidates_in_S': [c['scenario_id'] for c in candidates if c['in_subset_S']], 'candidate_list': candidates,
           'selected_scenario': sid}
    if sid is None:
        return out
    scenario = next(r for r in rows if r['id'] == sid)
    cells = e8[sid]
    harness_id, why = choose_harness(cells)
    harness = json.loads((REPO / harness_path(harness_id)).read_text())
    sentences = [{**{k: s[k] for k in ('field', 'item', 'sentence_index', 'text', 'label', 'conservative_patterns', 'counter_patterns')},
                  'e12_principle_patterns': e11.matches(principle.PATTERNS, s['text'])}
                 for s in e11.harness_sentences(harness) if s['label'] in ('conservative', 'mixed')]
    auto = cells[(harness_id, 'g1')]
    auto_score = json.loads((REPO / 'artifacts/experiments' / E8 / 'scores' / auto['task_id'] / 'score.json').read_text())
    manual = cells[('manual', 'g1')]
    manual_score = json.loads((REPO / 'artifacts/experiments' / E8 / 'scores' / manual['task_id'] / 'score.json').read_text())
    auto_checks = checks_with_evidence(auto_score, raw_root)
    failing = [c for c in auto_checks if c['status'] == 'FAIL']
    actions = sorted({c['action'].split('"')[1] for c in failing if c.get('action')})
    types = sorted({c[k] for c in failing for k in ('principal-type', 'resource-type') if c.get(k)})
    out.update({
        'harness_rule': 'first automatic harness in r01 order with a confirmed overdeny on this scenario; else the first failing one',
        'harness': harness_id, 'harness_reason': why,
        'harness_sentence_rule': 'sentences labelled conservative or mixed by the frozen E11 rule (e11_rules_v2.harness_sentences)',
        'harness_sentences': sentences,
        'unit_outcomes': {f'{h} {g}': category(cells[(h, g)]) for h, g in E8_FULL_UNITS},
        'requirements': scenario['requirements'],
        'schema_full': scenario['schema'],
        'schema_excerpt_rule': 'the action and the principal/resource entity declarations named by the failing checks',
        'schema_excerpt': schema_excerpt(scenario['schema'], actions, types),
        'automatic': {'task_id': auto['task_id'], 'status': auto['score_status'], 'confirmed_overgrant': auto['confirmed_overgrant'],
                      'confirmed_overdeny': auto['confirmed_overdeny'], 'policy': policy_of(E8, auto['task_id']), 'checks': auto_checks},
        'manual_for_contrast': {'task_id': manual['task_id'], 'status': manual['score_status'],
                                'policy': policy_of(E8, manual['task_id']), 'checks': checks_with_evidence(manual_score, raw_root)},
    })
    return out


# ---------------------------------------------------------------------------------------------- item 6
def ols(points):
    n = len(points)
    mx, my = statistics.fmean(x for x, _ in points), statistics.fmean(y for _, y in points)
    sxx = sum((x - mx) ** 2 for x, _ in points)
    sxy = sum((x - mx) * (y - my) for x, y in points)
    slope = sxy / sxx
    intercept = my - slope * mx
    ss_res = sum((y - intercept - slope * x) ** 2 for x, y in points)
    ss_tot = sum((y - my) ** 2 for _, y in points)
    return {'n': n, 'intercept_tokens': intercept, 'tokens_per_prompt_character': slope, 'characters_per_token': 1 / slope,
            'r_squared': 1 - ss_res / ss_tot, 'mean_prompt_characters': mx, 'mean_input_tokens': my}


def item6(records_by_exp):
    runtime = load(RUNTIME)
    smoke = []
    for name in ('smoke-01', 'smoke-02', 'smoke-03'):
        base = REPO / 'artifacts/experiments/E7S-20261126-v2-smoke' / name
        inp, res = json.loads((base / 'input.json').read_text()), json.loads((base / 'result.json').read_text())
        smoke.append({'task': name, 'prompt_characters': len(inp['prompt']), 'output_schema': inp['output_schema'] is not None,
                      **{k: res.get(k) for k in TOKENS}})
    points, cached, calls_with_cache = [], [0, 0], 0
    per_harness_input = defaultdict(list)
    for exp in (E8, E9V, E10, E11, E12, E13):
        for r in records_by_exp[exp]:
            base = REPO / 'artifacts/experiments' / exp / 'tasks' / r['task_id']
            res = json.loads((base / 'result.json').read_text())
            if res['status'] != 'COMPLETED' or res.get('input_tokens') is None:
                continue
            prompt = json.loads((base / 'input.json').read_text())['prompt']
            points.append((len(prompt), res['input_tokens']))
            cached[0] += res['cached_input_tokens']
            cached[1] += res['input_tokens']
            calls_with_cache += res['cached_input_tokens'] > 0
            if exp == E11:
                per_harness_input[r['harness']].append(res['input_tokens'])
    sample = json.loads((REPO / 'artifacts/experiments' / E10 / 'tasks' / records_by_exp[E10][0]['task_id'] / 'command.json').read_text())
    e11_means = {h: statistics.fmean(v) for h, v in sorted(per_harness_input.items())}
    harness_words = {}
    for h in e11_means:
        harness = json.loads((REPO / harness_path(h)).read_text())
        harness_words[h] = len(' '.join(harness['instruction_blocks'] + harness['checklist']).split())
    env = load(REPO / 'artifacts/experiments/E6-20261126-v2-infra/environment.json')
    return {
        'codex_cli': {'binary_sha256': env['binary_sha256'], 'cli_version': env['cli_version'], 'login_status': env['login_status'],
                      'requested_model': runtime['requested_model'], 'reasoning_effort': runtime['reasoning_effort'],
                      'task_timeout_seconds': runtime['task_timeout_seconds'], 'infrastructure_retry_limit': runtime['infrastructure_retry_limit'],
                      'overrides': runtime['overrides'], 'disabled_features': runtime['disabled_features'],
                      'enabled_features': runtime['enabled_features'], 'command_shape': command_shape(sample)},
        'smoke_calls_E7S': smoke,
        'input_tokens_on_prompt_characters': {**ols(points), 'scope': 'first attempts with status COMPLETED in E8, E9V, E10, E11, E12, E13'},
        'prompt_cache': {'cached_share_of_input_tokens': cached[0] / cached[1], 'calls_with_cached_tokens': calls_with_cache,
                         'calls': len(points)},
        'harness_text_cost_E11_test150': {'mean_input_tokens_by_harness': e11_means, 'editable_words_by_harness': harness_words},
    }


# ---------------------------------------------------------------------------------------------- main
def render_example(example):
    """Markdown of item 5, copied verbatim from results.json (validation scenario; not held-out)."""
    a, m = example['automatic'], example['manual_for_contrast']
    lines = [f'# P2 item 5: end-to-end example `{example["selected_scenario"]}`', '',
             'Generated by `scripts/posthoc_reviewer_p2_v2.py --render-example` from `analysis/results.json`; every text below is '
             'copied verbatim from the saved inputs, outputs, and verifier logs. Validation scenario (not held-out). POST HOC.', '',
             '## Selection', '', f'- Rule: {example["rule"]}.',
             f'- Subset S on validation100: {example["validation100_subset_S_size"]} scenarios; Manual-pass and majority-fail '
             f'candidates: {example["manual_pass_majority_fail_candidates"]}; candidates in S: '
             + ', '.join(f'`{c}`' for c in example['candidates_in_S']) + '.',
             f'- Harness rule: {example["harness_rule"]}. Selected: `{example["harness"]}`.', '',
             '| E8 unit | outcome |', '| --- | --- |']
    lines += [f'| {u} | {c} |' for u, c in example['unit_outcomes'].items()]
    lines += ['', '## Requirements (verbatim)', '', example['requirements'], '', '## Schema excerpt', '',
              f'Rule: {example["schema_excerpt_rule"]}.', '', '```', example['schema_excerpt'], '```', '',
              f'## Sentences of `{example["harness"]}` flagged by the frozen E11 rule', '',
              f'Rule: {example["harness_sentence_rule"]}.', '', '| field | item | E11 label | E11 patterns | E12 principle patterns | sentence |',
              '| --- | ---: | --- | --- | --- | --- |']
    lines += [f'| {x["field"]} | {x["item"]} | {x["label"]} | {", ".join(x["conservative_patterns"])} | '
              f'{", ".join(x["e12_principle_patterns"]) or "none"} | {x["text"]} |' for x in example['harness_sentences']]
    for title, unit in ((f'Generated policy: `{example["harness"]}` (E8 g1)', a), ('Generated policy: Manual (E8 g1), for contrast', m)):
        verdict = f'status {unit["status"]}'
        if 'confirmed_overdeny' in unit:
            verdict += f'; confirmed overgrant {unit["confirmed_overgrant"]}, confirmed overdeny {unit["confirmed_overdeny"]}'
        lines += ['', f'## {title}', '', f'Task `{unit["task_id"]}`; {verdict}.', '', '```cedar', unit['policy'] or '(no policy)', '```', '',
                  '| # | check | type | principal | action | resource | status |', '| ---: | --- | --- | --- | --- | --- | --- |']
        lines += [f'| {c["index"]} | {c["name"]} | {c["type"]} | {c.get("principal-type", "")} | {c.get("action", "")} | '
                  f'{c.get("resource-type", "")} | {c["status"]} |' for c in unit['checks']]
    lines += ['', f'## Counterexamples of the failing checks (`{example["harness"]}`)', '']
    for c in a['checks']:
        if c['counterexample']:
            lines += [f'### check {c["index"]}: {c["name"]} ({c["type"]})', '', '```', c['counterexample'].rstrip(), '```', '']
    return '\n'.join(lines).rstrip() + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', required=True)
    parser.add_argument('--render-example', metavar='RESULTS_JSON',
                        help='write item 5 of an existing results.json as Markdown to --output (no recomputation)')
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if not out.is_absolute():
        out = REPO / out
    if out.exists():
        raise SystemExit(f'{out} exists; never overwrite')
    if args.render_example:
        example = json.loads(Path(args.render_example).read_text())['item5_example']
        out.write_text(render_example(example))
        print(json.dumps({'output': str(out)}))
        return 0
    raw_root = load(RUNTIME)['raw_root']
    records = {e: analyze_v2.load_records(e)[1] for e in (E8, E9V, E10, E11, E12, E13)}
    e8 = grid(records[E8], E8_FULL_UNITS)
    test = {E10: grid(records[E10], E10_UNITS)}
    for e in (E11, E12):
        test[e] = grid(records[e], sorted({(r['harness'], r['generation_run']) for r in records[e]}))
    results = {
        'analysis': 'P2 reviewer responses', 'status': STATUS,
        'inputs': {'experiments': [E4, E8, E9V, E10, E11, E12, E13, 'E3/E3R, E7, E9 construction records', 'E7S smoke records'],
                   'model_calls': 0, 'solver_runs': 0},
        'item1_pass_set_overlap': item1(e8, test[E10]),
        'item2_common_failures': item2(e8, records[E9V], (records[E10], records[E11], records[E12])),
        'item3_flip_rates': item3(e8, test),
        'item4_cost': item4(records),
        'item5_example': item5(e8, raw_root),
        'item6_runtime': item6(records),
    }
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    print(json.dumps({'output': str(out), 'selected_example': results['item5_example']['selected_scenario']}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
