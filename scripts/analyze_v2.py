"""Protocol v2 preregistered analysis (no model calls, no solver runs).

  analyze_v2.py validation --e8 E8-ID [--e9 E9-ID --e9v E9V-ID] --output NEW_DIR
      Per-harness validation100 table, S2_Meta, S2_Refine, V_gen, sigma_h (+ descriptive
      scenario-bootstrap interval), the Option A/B decision, the compression source (Meta
      r01-r03 only, G0 amendment), and (with --e9/--e9v) compression retention on validation100.
  analyze_v2.py test --e10 E10-ID --e9 E9-ID --output NEW_DIR
      Primary Meta - Refine two-level bootstrap; secondary tables including family exposure
      (design20 / validation100 / unseen family) and compression retention on the test set.
  analyze_v2.py interim --e10 E10-ID --e9 E9-ID --output NEW_DIR
      PRELIMINARY export while E10 runs (read-only; never stops the run): the same test
      analysis restricted to scenarios where every planned unit already has a resolved score.

Outputs go to a new directory; existing paths are rejected. Missing or unresolved
outcomes raise IncompleteData instead of being dropped.
"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import sys

from harness_lab.analysis_v2 import (RESOLVED, IncompleteData, decide, family_exposure, family_of, outcome_matrix, rate,
                                     select_compression_source, sigma_h, sigma_h_bootstrap, tier_of, two_level_bootstrap)
from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, require_v2_environment

TOKENS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens')
META_G1 = [(f'meta-r{i:02}', 'g1') for i in range(1, 5)]
REFINE_G1 = [(f'refine-r{i:02}', 'g1') for i in range(1, 5)]
META_PAIR = [('meta-r01', 'g1'), ('meta-r01', 'g2')]
REFINE_PAIR = [('refine-r01', 'g1'), ('refine-r01', 'g2')]


def record_for(base, entry):
    score_path = base / 'scores' / entry['task_id'] / 'score.json'
    if not score_path.exists():
        return None
    score = json.loads(score_path.read_text())
    attempts = []
    for name in [entry['task_id'], entry['task_id'] + '-retry-1']:
        path = base / 'tasks' / name / 'result.json'
        if path.exists():
            attempts.append(json.loads(path.read_text()))
    return {**entry, 'score_status': score['status'], 'syntax_valid': score['syntax_valid'],
            'schema_valid': score['schema_valid'], 'confirmed_overgrant': score.get('confirmed_overgrant', False),
            'confirmed_overdeny': score.get('confirmed_overdeny', False), 'attempts': len(attempts),
            **{k: (None if any(a.get(k) is None for a in attempts) else sum(a[k] for a in attempts)) for k in TOKENS}}


def load_records(experiment):
    base = REPO / 'artifacts/experiments' / experiment
    plan = json.loads((base / 'plan.json').read_text())
    records = []
    for entry in plan['entries']:
        record = record_for(base, entry)
        if record is None:
            raise IncompleteData('No score for ' + entry['task_id'])
        records.append(record)
    return plan, records


def load_complete_scenarios(experiment):
    """Interim: records of scenarios where every planned unit has a resolved score.
    A score file that cannot be parsed yet (being written) counts as not complete."""
    base = REPO / 'artifacts/experiments' / experiment
    plan = json.loads((base / 'plan.json').read_text())
    units = {(e['harness'], e['generation_run']) for e in plan['entries']}
    by_scenario = defaultdict(list)
    for entry in plan['entries']:
        try:
            record = record_for(base, entry)
        except ValueError:
            record = None
        if record is not None:
            by_scenario[entry['scenario_id']].append(record)
    planned = sorted({e['scenario_id'] for e in plan['entries']})
    complete = [s for s in planned if {(r['harness'], r['generation_run']) for r in by_scenario[s]} == units
                and all(r['score_status'] in RESOLVED for r in by_scenario[s])]
    scored = sum(len(v) for v in by_scenario.values())
    return plan, [r for s in complete for r in by_scenario[s]], {
        'planned_scenarios': len(planned), 'complete_scenarios': len(complete), 'planned_evaluations': len(plan['entries']),
        'scored_evaluations': scored, 'scenarios_with_unresolved_scores': sum(
            any(r['score_status'] not in RESOLVED for r in by_scenario[s]) for s in planned)}


def table(records):
    rows = []
    groups = defaultdict(list)
    for r in records:
        groups[(r['harness'], r['generation_run'])].append(r)
    for (harness, run), rs in sorted(groups.items()):
        c = Counter(r['score_status'] for r in rs)
        rows.append({'harness': harness, 'generation_run': run, 'scenarios': len(rs), 'pass': c['PASS'],
                     'success_rate': c['PASS'] / len(rs), 'syntax_fail': c['SYNTAX_FAIL'], 'schema_fail': c['SCHEMA_FAIL'],
                     'semantic_fail': c['SEMANTIC_FAIL'], 'output_invalid': c['OUTPUT_INVALID'],
                     'unresolved': sum(v for k, v in c.items() if k not in {'PASS', 'SYNTAX_FAIL', 'SCHEMA_FAIL', 'SEMANTIC_FAIL', 'OUTPUT_INVALID'}),
                     'confirmed_overgrant': sum(r['confirmed_overgrant'] for r in rs),
                     'confirmed_overdeny': sum(r['confirmed_overdeny'] for r in rs),
                     'model_attempts': sum(r['attempts'] for r in rs),
                     **{k + '_known': sum(r[k] for r in rs if r[k] is not None) for k in TOKENS},
                     **{k + '_missing': sum(r[k] is None for r in rs) for k in TOKENS}})
    return rows


def by_tier(records):
    out = defaultdict(lambda: [0, 0])
    for r in records:
        key = (r['harness'], r['generation_run'], tier_of(r['scenario_id']))
        out[key][0] += r['score_status'] == 'PASS'
        out[key][1] += 1
    return [{'harness': h, 'generation_run': g, 'tier': t, 'pass': p, 'scenarios': n} for (h, g, t), (p, n) in sorted(out.items())]


def save(out, results, rows):
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    if rows:
        with (out / 'per_harness.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def compression_record(experiment):
    return json.loads((REPO / 'artifacts/experiments' / experiment / 'compression_record.json').read_text())


def by_family_exposure(matrix, units, scenarios):
    manifest = json.loads((REPO / 'data/manifest_v2.json').read_text())
    design = {family_of(i) for i in manifest['splits']['design20']}
    validation = {family_of(i) for i in manifest['splits']['validation100']}
    exposure = [family_exposure(sid, design, validation) for sid in scenarios]
    out = []
    for category in ['design20_family', 'validation100_family', 'unseen_family']:
        idx = [k for k, e in enumerate(exposure) if e == category]
        row = {'category': category, 'scenarios': len(idx)}
        if idx:
            rates = {f'{h}@{g}': rate(matrix[(h, g)], idx) for h, g in units}
            meta = [v for k, v in rates.items() if k.startswith('meta-r')]
            refine = [v for k, v in rates.items() if k.startswith('refine-r')]
            row.update(success_rate=rates, meta_minus_refine_pp=100 * (sum(meta) / len(meta) - sum(refine) / len(refine))
                       if meta and refine else None)
        out.append(row)
    return {'groups': out, 'type': 'preregistered secondary, descriptive (no interval)',
            'note': 'The upstream published split isolates held-out scenarios from the rest only by normalized structural '
                    'signature, not by family; design20 and validation100 families are disjoint by construction.'}


def validation(args):
    plan, records = load_records(args.e8)
    v100 = sorted({r['scenario_id'] for r in records if r['harness'] == 'manual'})
    matrix = outcome_matrix([r for r in records if r['scenario_id'] in set(v100)],
                            META_G1 + REFINE_G1 + [META_PAIR[1], REFINE_PAIR[1]] + [('manual', 'g1')], v100)
    components = sigma_h(matrix, META_G1, REFINE_G1, META_PAIR, REFINE_PAIR)
    rows = table(records)
    meta_rows = [{'harness': r['harness'], 'pass': r['pass'], 'schema_fail': r['schema_fail']} for r in rows
                 if (r['harness'], r['generation_run']) in META_G1]
    results = {'analysis': 'protocol v2 validation', 'experiment': args.e8, 'validation100_scenarios': len(v100),
               'variance_components': components,
               'sigma_h_bootstrap': sigma_h_bootstrap(matrix, META_G1, REFINE_G1, META_PAIR, REFINE_PAIR),
               'decision': decide(components['sigma_h_pp']), 'decision_threshold_pp': 4.0,
               'compression_source': select_compression_source(meta_rows), 'per_harness': rows, 'by_tier': by_tier(records)}
    if args.e9:
        record = compression_record(args.e9)
        if record['source_harness'] != results['compression_source']:
            raise IncompleteData('E9 compression source differs from the preregistered selection')
        _, comp = load_records(args.e9v)
        crow = table(comp)
        source = next(r for r in rows if r['harness'] == results['compression_source'] and r['generation_run'] == 'g1')
        results['compression'] = {'record': record, 'per_harness': crow, 'source_success_rate': source['success_rate'],
                                  'compressed_success_rate': crow[0]['success_rate'],
                                  'retention_difference_pp': 100 * (crow[0]['success_rate'] - source['success_rate'])}
    save(Path(args.output), results, rows)
    print(json.dumps({k: results[k] for k in ['variance_components', 'decision', 'compression_source']}, indent=2))


def test_results(experiment, records, e9):
    scenarios = sorted({r['scenario_id'] for r in records})
    units = sorted({(r['harness'], r['generation_run']) for r in records})
    matrix = outcome_matrix(records, units, scenarios)
    meta = [matrix[u] for u in units if u[0].startswith('meta-r')]
    refine = [matrix[u] for u in units if u[0].startswith('refine-r')]
    record = compression_record(e9)
    source, compressed = (record['source_harness'], 'g1'), ('meta-compressed', 'g1')
    results = {'analysis': 'protocol v2 test', 'experiment': experiment, 'scenarios': len(scenarios),
               'primary': two_level_bootstrap(meta, refine), 'per_harness': table(records), 'by_tier': by_tier(records),
               'by_family_exposure': by_family_exposure(matrix, units, scenarios),
               'compression': {'record': record, 'source_success_rate': rate(matrix[source]) if source in matrix else None,
                               'compressed_success_rate': rate(matrix[compressed]) if compressed in matrix else None}}
    c = results['compression']
    c['retention_difference_pp'] = (100 * (c['compressed_success_rate'] - c['source_success_rate'])
                                    if None not in (c['compressed_success_rate'], c['source_success_rate']) else None)
    return results


def test(args):
    _, records = load_records(args.e10)
    results = test_results(args.e10, records, args.e9)
    save(Path(args.output), results, results['per_harness'])
    print(json.dumps(results['primary'], indent=2))


def interim(args):
    _, records, coverage = load_complete_scenarios(args.e10)
    if not records:
        raise IncompleteData('No scenario has every planned unit complete yet')
    results = test_results(args.e10, records, args.e9)
    results.update(analysis='protocol v2 test - PRELIMINARY interim export', coverage=coverage,
                   label=f"PRELIMINARY: {coverage['complete_scenarios']} of {coverage['planned_scenarios']} test scenarios with "
                         'every harness complete; exported while the run was in progress; superseded by the final analysis')
    save(Path(args.output), results, results['per_harness'])
    print(json.dumps({'label': results['label'], 'primary': results['primary']}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='mode', required=True)
    v = sub.add_parser('validation')
    v.add_argument('--e8', required=True)
    v.add_argument('--e9')
    v.add_argument('--e9v')
    v.add_argument('--output', required=True)
    t = sub.add_parser('test')
    t.add_argument('--e10', required=True)
    t.add_argument('--e9', required=True)
    t.add_argument('--output', required=True)
    i = sub.add_parser('interim')
    i.add_argument('--e10', required=True)
    i.add_argument('--e9', required=True)
    i.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    if Path(args.output).exists():
        parser.error('Output exists; choose a new analysis directory')
    {'validation': validation, 'test': test, 'interim': interim}[args.mode](args)
    return 0


if __name__ == '__main__':
    sys.exit(main())
