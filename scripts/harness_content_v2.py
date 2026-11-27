"""Protocol v2 supplementary S2 (zero calls): harness content versus error types. EXPLORATORY.

  harness_content_v2.py --outcomes E8-20261126-validation100 --output NEW_DIR    # validation100, g1
  harness_content_v2.py --outcomes E10-<date>-test --output NEW_DIR              # test set, g1

Requested by the user at G2. NOT preregistered; descriptive only; no inference.

For the 16 automatic harnesses (Meta r01-r08, Refine r01-r08), mechanical text features are
counted over the editable text (instruction blocks plus checklist), with the lexicon below fixed
in this file before any correlation was computed:

- length: editable words, instruction blocks, checklist items;
- default-deny / forbid terms; general restrictive terms; their total;
- type-operation mentions: datetime, decimal, duration, IP address, extension functions, and
  Cedar comparison/extension method names.

Outcomes per harness from the named experiment's g1 runs: confirmed overdeny, confirmed
overgrant, schema/type failures, syntax failures, and passes. Harnesses without outcomes in that
experiment (r05-r08 have no validation100 runs) are listed with null outcomes and left out of the
correlations. Spearman (average ranks for ties) and Pearson correlations over the harnesses with
outcomes are reported as descriptive numbers only, with n. Harness text is read only by this
script; nothing is edited.
"""
import argparse
import json
from pathlib import Path
import re
import statistics
import sys

import analyze_v2
from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import harness_path
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import validate_harness

HARNESSES = [f'{m}-r{i:02}' for m in ('meta', 'refine') for i in range(1, 9)]
LEXICON = {
    'default_deny_terms': [r'\bdefault[- ]deny\b', r'\bdeny[- ]by[- ]default\b', r'\bdefault to deny\w*\b', r'\bforbid\w*\b',
                           r'\bdeny\b', r'\bdenies\b', r'\bdenied\b', r'\bleast[- ]privilege\b', r'\bfail[- ]closed\b'],
    'restrictive_terms': [r'\bonly\b', r'\bmust not\b', r'\bnever\b', r'\bdo not\b', r"\bdon't\b", r'\bunless\b',
                          r'\brestrict\w*\b', r'\bexclud\w*\b', r'\bnarrow\w*\b', r'\bwithout\b', r'\bexcept\b'],
    'datetime_terms': [r'\bdatetime\b', r'\btimestamp\w*\b', r'\btodate\b', r'\btotime\b', r'\boffset\b', r'\bdurationsince\b'],
    'decimal_terms': [r'\bdecimal\w*\b'],
    'duration_terms': [r'\bduration\w*\b'],
    'ip_terms': [r'\bip\b', r'\bipaddr\b', r'\bip address\w*\b', r'\bisinrange\b', r'\bisipv[46]\b', r'\bisloopback\b', r'\bismulticast\b'],
    'extension_terms': [r'\bextension\w*\b', r'\blessthan\w*\b', r'\bgreaterthan\w*\b'],
}
TYPE_OPERATION_GROUPS = ['datetime_terms', 'decimal_terms', 'duration_terms', 'ip_terms', 'extension_terms']
OUTCOMES = ['confirmed_overdeny', 'confirmed_overgrant', 'schema_fail', 'syntax_fail', 'pass']


def count(patterns, text):
    return sum(len(re.findall(p, text, re.I)) for p in patterns)


def features(harness):
    text = ' '.join(harness['instruction_blocks'] + harness['checklist'])
    f = {'editable_words': validate_harness(harness), 'instruction_blocks': len(harness['instruction_blocks']),
         'checklist_items': len(harness['checklist'])}
    f.update({group: count(patterns, text) for group, patterns in LEXICON.items()})
    f['restrictive_total'] = f['default_deny_terms'] + f['restrictive_terms']
    f['type_operation_total'] = sum(f[g] for g in TYPE_OPERATION_GROUPS)
    f['mentions_datetime'] = f['datetime_terms'] > 0
    f['mentions_decimal'] = f['decimal_terms'] > 0
    return f


def ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def pearson(x, y):
    if len(x) < 3 or statistics.pstdev(x) == 0 or statistics.pstdev(y) == 0:
        return None
    return statistics.correlation(x, y)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--outcomes', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = Path(args.output)
    if out.exists():
        parser.error('Output exists; choose a new directory')
    _, records = analyze_v2.load_records(args.outcomes)
    table = {(r['harness'], r['generation_run']): r for r in analyze_v2.table(records)}
    rows = []
    for h in HARNESSES:
        path = harness_path(h)
        harness = json.loads((REPO / path).read_text())
        outcome = table.get((h, 'g1'))
        rows.append({'harness': h, 'method': h.split('-')[0], 'path': path.as_posix(), 'sha256': digest((REPO / path).read_bytes()),
                     'features': features(harness),
                     'outcomes': None if outcome is None else {**{k: outcome[k] for k in OUTCOMES}, 'scenarios': outcome['scenarios']}})
    with_outcomes = [r for r in rows if r['outcomes'] is not None]
    feature_names = [k for k, v in rows[0]['features'].items() if not isinstance(v, bool)]
    correlations = []
    for f in feature_names:
        x = [float(r['features'][f]) for r in with_outcomes]
        for o in OUTCOMES:
            y = [float(r['outcomes'][o]) for r in with_outcomes]
            correlations.append({'feature': f, 'outcome': o, 'n': len(x), 'spearman': pearson(ranks(x), ranks(y)), 'pearson': pearson(x, y)})
    results = {'analysis': 'supplementary S2: harness content versus error types',
               'status': 'EXPLORATORY; requested at G2; not preregistered; descriptive only (no p-values, no inference)',
               'outcome_experiment': args.outcomes, 'generation_run': 'g1', 'lexicon': LEXICON,
               'lexicon_note': 'Fixed in scripts/harness_content_v2.py before any correlation was computed; case-insensitive regex '
                               'counts over instruction blocks plus checklist (input_order excluded).',
               'harnesses_with_outcomes': len(with_outcomes), 'harnesses': rows, 'correlations': correlations}
    out.mkdir(parents=True)
    write_json(out / 'results.json', results)
    print(f'harnesses with outcomes: {len(with_outcomes)} of {len(rows)}')
    cols = ['editable_words', 'default_deny_terms', 'restrictive_terms', 'restrictive_total', 'type_operation_total',
            'datetime_terms', 'decimal_terms']
    print('harness      ' + ' '.join(f'{c[:12]:>12}' for c in cols) + '  overdeny overgrant schema')
    for r in rows:
        o = r['outcomes'] or {}
        print(f"{r['harness']:<12} " + ' '.join(f"{r['features'][c]:>12}" for c in cols) +
              f"  {o.get('confirmed_overdeny', '-'):>8} {o.get('confirmed_overgrant', '-'):>9} {o.get('schema_fail', '-'):>6}")
    for c in correlations:
        if c['outcome'] in ('confirmed_overdeny', 'confirmed_overgrant', 'schema_fail'):
            s = 'None' if c['spearman'] is None else f"{c['spearman']:+.2f}"
            print(f"  {c['feature']:<22} vs {c['outcome']:<20} n={c['n']} spearman={s}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
