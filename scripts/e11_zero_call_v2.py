"""E11 pre-G4 zero-call analyses (EXPLORATORY; post hoc hypotheses). No model call, no solver run.

  e11_zero_call_v2.py --experiment E11-<date>-mechanism --e10 E10-20261126-test --e10p E10P-20261127-test-posthoc

(a) Spearman and Pearson correlations between the frozen-rule conservative-sentence count
    (`<E11>/rules/rule_outputs.json`) and E10 test confirmed-overdeny counts. They are computed over
    Manual plus the 16 automatic harnesses (n = 17) and over the 16 automatic harnesses alone.
(b) Mechanical material for the qualitative error analysis. The cases are the 4 scenarios already
    selected by the fixed E10P rule (Manual passes, most automatic harnesses fail, ranked by
    automatic overdeny), so no new selection is made. For each case the script records:
    - the denied request, taken from the counterexample of every failed floor check (principal
      entity block and context), for every automatic harness;
    - each harness's status;
    - each harness's frozen-rule sentences in the scope-narrowing families (only_when_necessary_condition,
      grant_only_stated, do_not_infer_permission), plus its counter sentences.
    Whether a sentence plausibly causes the failure is judged in the report: it is descriptive and
    makes no causal claim.
"""
import argparse
import json
from pathlib import Path
import re
import sys

import analyze_v2
from harness_content_v2 import pearson, ranks
from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, RUNTIME, require_v2_environment

AUTOMATIC = [f'{m}-r{i:02}' for m in ('meta', 'refine') for i in range(1, 9)]
SCOPE_FAMILIES = ('only_when_necessary_condition', 'grant_only_stated', 'do_not_infer_permission')


def principal_block(stdout):
    """(principal uid, its entity block text, context line) from a Cedar symcc counterexample."""
    m = re.search(r'^principal: (\S+?::"[^"]*")', stdout, re.M)
    if not m:
        return None, None, None
    uid = m.group(1)
    context = re.search(r'^context: (.*)$', stdout, re.M)
    block = re.search(r'^  ' + re.escape(uid) + r' \{\n(.*?)\n  \},?$', stdout, re.M | re.S)
    return uid, block.group(1).strip() if block else None, context.group(1) if context else None


def correlation(x, y):
    return {'n': len(x), 'spearman': pearson(ranks(x), ranks(y)), 'pearson': pearson(x, y)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--e10', required=True)
    parser.add_argument('--e10p', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    out = base / 'zero_call'
    if out.exists():
        raise SystemExit('zero_call/ exists; never overwrite')
    rules = json.loads((base / 'rules/rule_outputs.json').read_text())
    _, records = analyze_v2.load_records(args.e10)
    table = {r['harness']: r for r in analyze_v2.table(records)}
    harnesses = ['manual', *AUTOMATIC]
    counts = {h: rules['per_harness_summary'][h]['conservative'] for h in harnesses}
    overdeny = {h: table[h]['confirmed_overdeny'] for h in harnesses}
    a = {'status': 'EXPLORATORY; post hoc; descriptive only', 'conservative_count': counts, 'e10_test_confirmed_overdeny': overdeny,
         'manual_plus_automatic': correlation([float(counts[h]) for h in harnesses], [float(overdeny[h]) for h in harnesses]),
         'automatic_only': correlation([float(counts[h]) for h in AUTOMATIC], [float(overdeny[h]) for h in AUTOMATIC])}

    raw_root = Path(json.loads((REPO / RUNTIME).read_text())['raw_root'])
    exp10 = REPO / 'artifacts/experiments' / args.e10
    cases = json.loads((REPO / 'artifacts/experiments' / args.e10p / 'analysis/results.json').read_text())['f_case_selection']['selected']
    sentences = {h: [s for s in rules['per_harness_sentences'][h]
                     if (s['label'] == 'conservative' and any(p.split('#')[0] in SCOPE_FAMILIES for p in s['conservative_patterns']))
                     or s['label'] in ('counter', 'mixed')] for h in harnesses}
    b_cases = []
    for case in cases:
        sid = case['scenario_id']
        rows = []
        for h in [*harnesses, 'meta-compressed']:
            score = json.loads((exp10 / 'scores' / f'{h}-g1-{sid}' / 'score.json').read_text())
            denied = []
            for i, c in enumerate(score['checks']):
                if c['status'] != 'PASS' and c['type'] == 'floor':
                    raw = json.loads((raw_root / score['raw_directory_rel'] / f'check-{i:02}.json').read_text())
                    uid, block, context = principal_block(raw['stdout'])
                    denied.append({'check': c['name'], 'principal': uid, 'principal_entity': block, 'context': context})
            rows.append({'harness': h, 'status': score['status'], 'confirmed_overdeny': score.get('confirmed_overdeny'),
                         'confirmed_overgrant': score.get('confirmed_overgrant'), 'denied_requests': denied})
        b_cases.append({'scenario_id': sid, 'rows': rows})
    b = {'status': 'EXPLORATORY; descriptive; no causal claim', 'cases_from': f'{args.e10p} f_case_selection (fixed E10P rule)',
         'scope_families': SCOPE_FAMILIES, 'harness_sentences': {h: [{k: s[k] for k in ('field', 'item', 'label', 'conservative_patterns',
                                                                                         'counter_patterns', 'text')} for s in v]
                                                                  for h, v in sentences.items()},
         'cases': b_cases}
    out.mkdir(parents=True)
    write_json(out / 'results.json', {'analysis': 'E11 pre-G4 zero-call analyses', 'a_conservative_vs_overdeny': a,
                                      'b_qualitative_material': b})
    print(json.dumps({'a': {k: a[k] for k in ('manual_plus_automatic', 'automatic_only')}}, indent=1))
    for case in b_cases:
        principals = {(d['principal_entity'] or '').replace('\n', ' ') for r in case['rows'] if r['harness'] != 'manual'
                      for d in r['denied_requests']}
        print(case['scenario_id'], [r['status'][:4] for r in case['rows']], len(principals), 'distinct denied principal blocks')
    return 0


if __name__ == '__main__':
    sys.exit(main())
