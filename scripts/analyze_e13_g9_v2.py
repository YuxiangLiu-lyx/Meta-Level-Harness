"""E13 analysis under deviation E13-D1 (the user's G9 decision, 2026-11-29; `<experiment>/g9_deviation.json`).

  analyze_e13_g9_v2.py --experiment E13-20261128-confirm --principle-results FILE --reconciliation FILE --output NEW_DIR

No model call, no solver run. The preregistered analysis (`analyze_e13_v2.confirm`) stops on an unresolved outcome.
All 14 units of one scenario, policy_underwriting-chain2-T3-011, are unresolved because check 0 of its published
verification plan has an empty action and resource type, which the pinned Cedar CLI rejects for every candidate
(`stop_unresolved_diagnosis.json`). Before any C1-C4 result was computed, the user decided:

- **Primary (the deviation).** The preregistered C1-C4 and every descriptive contrast of `analyze_e13_v2.confirm`, on
  the 224 resolved scenarios (S = 52, R = 172). `core` is a line-by-line copy of the frozen `confirm` body that takes
  the indicator rows as input, so that the only change is the scenario set; with nothing excluded it equals the frozen
  function (tests/test_v2_e13_g9.py). Same estimators, seed (2026112821), replicates (100,000), and verdict rules.
- **Sensitivity S225 (descriptive; no verdict).** All 225 scenarios, with the 14 units of the excluded scenario
  counted as not successful. Success only: the unresolved check is an overdeny-type check, so overdeny on that
  scenario cannot be determined. The scenario adds 0 to every sum of paired success differences, so each mean success
  difference equals the primary estimate times 224/225 (on S, 52/53); the absolute rates change through the
  denominator. The script checks these identities.
- **G9 descriptive table.** The principle presence rate pooled over E12 and E13 (E12: e12-d01..d08 against the
  refine-draft comparison group of E12; E13: n against f), with the Newcombe interval as description; and confirmed
  overdeny on S of the E13 n harnesses with and without the principle (per harness, group means, and the difference
  with a paired scenario bootstrap on S, harnesses fixed).

The script refuses unless `g9_deviation.json` has the pinned SHA-256; the reconciliation report
(`reconcile_e13_g9_v2.py`) passed for the same deviation; the principle results are the pinned E13 C5 results; the
dropped records are exactly the unresolved records of the excluded scenario; and (from the command line) the freezes
freeze-g8, freeze-eval, and freeze-analysis-g9 check. Outputs go to a new directory.
"""
import argparse
import json
from pathlib import Path
import statistics
import sys

import analyze_e11_subset_v2 as e11_subset
import analyze_e11_v2 as e11
import analyze_e12_v2 as e12
import analyze_e13_v2 as frozen
import analyze_v2
from e13_subset_v2 import preregistered_ids
from harness_lab.analysis_v2 import two_level_bootstrap
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import check_freeze

EXPERIMENT = 'E13-20261128-confirm'
DEVIATION = 'g9_deviation.json'
DEVIATION_SHA256 = '9f5960023c660d52fb2387929dee37a082c81469283e8205a09ce16dba90425d'
EXCLUDED = ('policy_underwriting-chain2-T3-011',)
FREEZES = ('freeze-g8.json', 'freeze-eval.json', 'freeze-analysis-g9.json')
E12_PRINCIPLE = 'artifacts/experiments/E12A-20261128-hnote1-analysis/primary/results.json'
E12_PRINCIPLE_SHA256 = '97b2f601f910b7cdbac8739aec5af689f877f430ce53ba82d8638f92b843d969'
E13_PRINCIPLE_SHA256 = '18358455ff02d09a9a3ba41ef2d428b6653c80ad5cdcb1c23594187af67268d7'
OUTCOMES = frozen.OUTCOMES
TOLERANCE = 1e-9


def check_deviation(base):
    path = Path(base) / DEVIATION
    if digest(path.read_bytes()) != DEVIATION_SHA256:
        raise SystemExit('g9_deviation.json differs from the pinned version')
    deviation = json.loads(path.read_text())
    if deviation.get('approved') is not True or tuple(deviation['deviation']['excluded_scenarios']) != EXCLUDED:
        raise SystemExit('g9_deviation.json does not approve exactly the pinned exclusion')
    return deviation


def split_records(records, units_per_scenario, excluded=EXCLUDED):
    """(kept, dropped). Every record of an excluded scenario must be unresolved, and each excluded scenario must have
    one record per unit; nothing else is dropped (unresolved records elsewhere still stop indicator_rows)."""
    dropped = [r for r in records if r['scenario_id'] in excluded]
    if any(r['score_status'] != 'EVALUATION_UNRESOLVED' for r in dropped):
        raise ValueError('An excluded scenario has a resolved record; the deviation covers unresolved outcomes only')
    if len(dropped) != units_per_scenario * len(excluded) or {r['scenario_id'] for r in dropped} != set(excluded):
        raise ValueError('The excluded scenarios do not have exactly one record per unit')
    return [r for r in records if r['scenario_id'] not in excluded], dropped


def core(rows, scenarios, subset_ids, methods, present):
    """The body of the frozen analyze_e13_v2.confirm, on given indicator rows (same calls, order, seed, replicates)."""
    K = frozen.EXPERIMENT_KEY
    reps, seed = frozen.REPLICATES, frozen.SEED
    parts = e11_subset.partition(scenarios, subset_ids)
    f = [(K, h) for h in methods['f']]
    n = [(K, h) for h in methods['n']]
    tp, manual = (K, frozen.TP), (K, frozen.MANUAL)
    preds, desc = {}, {}

    def group(units, outcome):
        return [rows[u][outcome] for u in units]

    if f and n:
        for name, outcome, direction in (('C1', 'success', +1), ('C2', 'overdeny', -1)):
            b = two_level_bootstrap(group(n, outcome), group(f, outcome), repetitions=reps, seed=seed)
            b['statistic'] = f'mean(n) minus mean(f) per-harness {outcome} rate, pp'
            b['harnesses'] = {'n': len(n), 'f': len(f)}
            preds[name] = {'outcome': outcome, 'direction': 'n - f > 0' if direction > 0 else 'n - f < 0', **b,
                           'verdict': e11.verdict(b['interval_pp'], direction)}
        b = two_level_bootstrap(group(n, 'overgrant'), group(f, 'overgrant'), repetitions=reps, seed=seed)
        desc['overgrant_n_minus_f'] = {'estimate_pp': b['estimate_pp'], 'interval_pp': b['interval_pp']}
        if parts['subset'] and parts['rest']:
            strat = {o: frozen.two_level_stratified(group(n, o), group(f, o), parts, repetitions=reps, seed=seed)
                     for o in OUTCOMES}
            preds['C3'] = {'outcome': 'success', 'direction': '(n - f)_S - (n - f)_R > 0',
                           'subset': strat['success']['subset'], 'rest': strat['success']['rest'],
                           **strat['success']['difference'],
                           'verdict': e11.verdict(strat['success']['difference']['interval_pp'], +1)}
            desc['n_minus_f_by_partition'] = strat
        else:
            preds['C3'] = {'verdict': 'not estimable', 'reason': 'S or R is empty'}
    else:
        for name in ('C1', 'C2', 'C3'):
            preds[name] = {'verdict': 'not estimable', 'reason': 'a group has no built harness'}
    c4 = e11.bootstrap(rows, {'overdeny': ('overdeny', {tp: 1, manual: -1}), 'success': ('success', {tp: 1, manual: -1})},
                       repetitions=reps, seed=seed)
    components = {'overdeny': {**c4['overdeny'], 'direction': '> 0', 'verdict': e11.verdict(c4['overdeny']['interval_pp'], +1)},
                  'success': {**c4['success'], 'direction': '< 0', 'verdict': e11.verdict(c4['success']['interval_pp'], -1)}}
    preds['C4'] = {'claim': 'Manual+conservative - Manual: overdeny > 0 and success < 0', 'components': components,
                   'verdict': e11.combine([c['verdict'] for c in components.values()])}
    contrasts = {}
    for label, units in (('n', n), ('f', f)):
        for o in OUTCOMES:
            if units:
                contrasts[f'{label}_mean_minus_manual_{o}'] = (o, {**{u: 1 / len(units) for u in units}, manual: -1})
    with_p = [(K, h) for h in [*methods['f'], *methods['n']] if present.get(h, {}).get('present')]
    without = [(K, h) for h in [*methods['f'], *methods['n']] if h in present and not present[h]['present']]
    if with_p and without:
        for o in OUTCOMES:
            contrasts[f'with_principle_minus_without_{o}'] = (o, {**{u: 1 / len(with_p) for u in with_p},
                                                                  **{u: -1 / len(without) for u in without}})
    desc['paired_scenario_contrasts'] = e11.bootstrap(rows, contrasts, repetitions=reps, seed=seed) if contrasts else {}
    return {'scenarios': len(scenarios), 'subset_size': len(parts['subset']), 'rest_size': len(parts['rest']),
            'methods': methods, 'bootstrap': {'replicates': reps, 'seed': seed, 'quantiles': 'type 7'},
            'predictions': preds, 'descriptive': desc,
            'unit_rates': frozen.unit_rates(rows, [*f, *n, manual, tp], parts),
            'group_mean_rates': {label: {o: (100 * statistics.fmean(statistics.fmean(rows[u][o]) for u in units) if units else None)
                                         for o in OUTCOMES} for label, units in (('n', n), ('f', f))}}


def sensitivity(rows, scenarios, subset_ids, methods, primary, excluded=EXCLUDED):
    """S225: every scenario, the excluded ones with success 0 in every unit. Success only (description)."""
    K = frozen.EXPERIMENT_KEY
    reps, seed = frozen.REPLICATES, frozen.SEED
    full = sorted([*scenarios, *excluded])
    where = {s: i for i, s in enumerate(scenarios)}
    success = {u: [rows[u]['success'][where[s]] if s in where else 0 for s in full] for u in rows}
    filler = [0] * len(full)  # e11.bootstrap builds masks for every outcome; only success contrasts are computed here
    srows = {u: {'success': v, 'overdeny': filler, 'overgrant': filler} for u, v in success.items()}
    parts = e11_subset.partition(full, subset_ids)
    f = [(K, h) for h in methods['f']]
    n = [(K, h) for h in methods['n']]
    tp, manual = (K, frozen.TP), (K, frozen.MANUAL)
    c1 = two_level_bootstrap([success[u] for u in n], [success[u] for u in f], repetitions=reps, seed=seed)
    c3 = frozen.two_level_stratified([success[u] for u in n], [success[u] for u in f], parts, repetitions=reps, seed=seed)
    c4 = e11.bootstrap(srows, {'success': ('success', {tp: 1, manual: -1})}, repetitions=reps, seed=seed)['success']
    scopes = {**parts, 'all': list(range(len(full)))}
    rates = {u[1]: {scope: 100 * sum(success[u][i] for i in idx) / len(idx) for scope, idx in scopes.items()}
             for u in [*f, *n, manual, tp]}
    k, total = len(scenarios), len(full)
    kept_in = {p: len([i for i in idx if full[i] in where]) for p, idx in parts.items()}
    p = primary['predictions']
    identities = {
        'excluded_success_all_zero': all(success[u][full.index(s)] == 0 for u in rows for s in excluded),
        'c1_equals_primary_times_kept_over_all': abs(c1['estimate_pp'] - p['C1']['estimate_pp'] * k / total) < TOLERANCE,
        **{f'c3_{part}_equals_primary_times_kept_over_all':
           abs(c3[part]['estimate_pp'] - p['C3'][part]['estimate_pp'] * kept_in[part] / len(parts[part])) < TOLERANCE
           for part in ('subset', 'rest')},
        'c4_success_equals_primary_times_kept_over_all':
            abs(c4['estimate_pp'] - p['C4']['components']['success']['estimate_pp'] * k / total) < TOLERANCE}
    if not all(identities.values()):
        raise ValueError(f'Sensitivity identities fail: {identities}')
    return {'label': 'S225 sensitivity (descriptive; does not change any verdict)',
            'rule': 'all 225 scenarios; the 14 units of the excluded scenario count as not successful',
            'outcome_scope': 'success only (overdeny on the excluded scenario cannot be determined)',
            'scenarios': total, 'subset_size': len(parts['subset']), 'rest_size': len(parts['rest']),
            'C1_statistic': {'estimate_pp': c1['estimate_pp'], 'interval_pp': c1['interval_pp']},
            'C3_statistic': c3,
            'C4_success_component': {'estimate_pp': c4['estimate_pp'], 'interval_pp': c4['interval_pp']},
            'unit_success_rates_pct': rates,
            'group_mean_success_pct': {label: 100 * statistics.fmean(statistics.fmean(success[u]) for u in units)
                                       for label, units in (('n', n), ('f', f))},
            'identities_checked': identities}


def principle_table(e12_results, e13_principle):
    """G9 item 5: principle presence, E12 and E13 and pooled (description)."""
    rows = {'E12': {'n': [e12_results['e12']['present'], e12_results['e12']['n']],
                    'f': [e12_results['refine_drafts']['present'], e12_results['refine_drafts']['n']],
                    'n_group': 'e12-d01..d08 (packet without note 1)',
                    'f_group': 'refine-draft comparison group of E12 (built before E12)'},
            'E13': {'n': [e13_principle['n']['present'], e13_principle['n']['n']],
                    'f': [e13_principle['f']['present'], e13_principle['f']['n']],
                    'n_group': 'e13-n01..n06', 'f_group': 'e13-f01..f06 (same batch as n)'}}
    k_n, n_n = (sum(rows[e]['n'][i] for e in rows) for i in (0, 1))
    k_f, n_f = (sum(rows[e]['f'][i] for e in rows) for i in (0, 1))
    d, ci = e12.newcombe(k_n, n_n, k_f, n_f)
    rows['pooled'] = {'n': [k_n, n_n], 'f': [k_f, n_f], 'difference_n_minus_f': d,
                      'newcombe_interval_95_descriptive': list(ci)}
    for r in rows.values():
        r['n_rate_pct'], r['f_rate_pct'] = 100 * r['n'][0] / r['n'][1], 100 * r['f'][0] / r['f'][1]
    return {'label': 'descriptive (G9 item 5); not a confirmatory prediction', 'rule': 'frozen E12 principle rule', **rows}


def n_overdeny_on_subset(rows, scenarios, subset_ids, methods, present):
    """G9 item 5: confirmed overdeny on S of the E13 n harnesses with and without the principle (description)."""
    K = frozen.EXPERIMENT_KEY
    S = e11_subset.partition(scenarios, subset_ids)['subset']
    with_p = [h for h in methods['n'] if present[h]['present']]
    without = [h for h in methods['n'] if not present[h]['present']]
    per = {h: 100 * sum(rows[(K, h)]['overdeny'][i] for i in S) / len(S) for h in methods['n']}
    out = {'label': 'descriptive (G9 item 5)', 'scope': 'S', 'scenarios': len(S),
           'with_principle': with_p, 'without_principle': without, 'per_harness_overdeny_pct': per,
           'group_mean_overdeny_pct': {'with': statistics.fmean(per[h] for h in with_p) if with_p else None,
                                       'without': statistics.fmean(per[h] for h in without) if without else None}}
    if with_p and without:
        srows = {(K, h): {o: [rows[(K, h)][o][i] for i in S] for o in OUTCOMES} for h in methods['n']}
        weights = {**{(K, h): 1 / len(with_p) for h in with_p}, **{(K, h): -1 / len(without) for h in without}}
        b = e11.bootstrap(srows, {'d': ('overdeny', weights)}, repetitions=frozen.REPLICATES, seed=frozen.SEED)['d']
        out['with_minus_without'] = {'estimate_pp': b['estimate_pp'], 'interval_pp': b['interval_pp'],
                                     'interval': 'paired scenario bootstrap on S, harnesses fixed (description)'}
    return out


def run(base, principle_path, reconciliation_path):
    base = Path(base)
    deviation = check_deviation(base)
    recon = json.loads(Path(reconciliation_path).read_text())
    if recon.get('experiment') != base.name or recon.get('passed') is not True or recon.get('deviation_sha256') != DEVIATION_SHA256:
        raise SystemExit('The G9 ledger reconciliation did not pass for this experiment and deviation')
    if digest(Path(principle_path).read_bytes()) != E13_PRINCIPLE_SHA256:
        raise SystemExit('Not the pinned E13 principle results')
    if digest((REPO / E12_PRINCIPLE).read_bytes()) != E12_PRINCIPLE_SHA256:
        raise SystemExit('Not the pinned E12 principle results')
    spec = json.loads((base / 'spec.json').read_text())
    subset = json.loads((base / 'subset/subset_rule_outputs.json').read_text())
    principle_results = json.loads(Path(principle_path).read_text())
    plan, records = analyze_v2.load_records(base.name)
    units = {(e['harness'], e['generation_run']) for e in plan['entries']}
    kept, dropped = split_records(records, len(units))
    planned = sorted(preregistered_ids(base))
    scenarios = sorted({r['scenario_id'] for r in kept})
    if scenarios != sorted(set(planned) - set(EXCLUDED)):
        raise ValueError('Scenarios differ from the preregistered 225 minus the excluded scenario')
    rows = e11.indicator_rows(kept, scenarios, frozen.EXPERIMENT_KEY)
    subset_ids = [s for s in subset['subset_ids'] if s not in EXCLUDED]
    present = principle_results['per_harness']
    primary = core(rows, scenarios, subset_ids, spec['methods'], present)
    return {'analysis': 'E13 confirmatory analysis under deviation E13-D1 (G9 decision)',
            'status': 'CONFIRMATORY predictions (preregistered before any E13 call) on 224 scenarios; deviation E13-D1 '
                      'decided before any C1-C4 result',
            'experiment': base.name,
            'deviation': {'id': deviation['deviation_id'], 'file': DEVIATION, 'sha256': DEVIATION_SHA256,
                          'excluded_scenarios': list(EXCLUDED), 'excluded_records': len(dropped),
                          'excluded_record_status': sorted({r['score_status'] for r in dropped})},
            'reconciliation_sha256': digest(Path(reconciliation_path).read_bytes()),
            'principle_results_sha256': E13_PRINCIPLE_SHA256,
            'c5_from_principle_results': principle_results['c5'],
            **primary,
            'sensitivity_s225': sensitivity(rows, scenarios, subset['subset_ids'], spec['methods'], primary),
            'g9_descriptive': {
                'principle_presence': principle_table(json.loads((REPO / E12_PRINCIPLE).read_text()), principle_results),
                'n_overdeny_on_subset_by_principle': n_overdeny_on_subset(rows, scenarios, subset_ids, spec['methods'], present)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', default=EXPERIMENT)
    parser.add_argument('--principle-results', required=True)
    parser.add_argument('--reconciliation', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    base = REPO / 'artifacts/experiments' / args.experiment
    freezes = {name: check_freeze(base / name)['freeze_sha256'] for name in FREEZES}
    results = {**run(base, args.principle_results, args.reconciliation), 'freezes_checked': freezes}
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    print(json.dumps({k: v['verdict'] for k, v in results['predictions'].items()}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
