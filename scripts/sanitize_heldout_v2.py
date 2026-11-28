"""Replace a tracked file that holds held-out fragments by a sanitized version (zero model calls).

  sanitize_heldout_v2.py apply --path <repo-relative file> --kind e11_zero_call --record <repo-relative JSON>
  sanitize_heldout_v2.py verify --record <repo-relative JSON>

The G5 decision (2026-11-28) removes held-out entity fragments from
`artifacts/experiments/E11-20261127-mechanism/zero_call/results.json`. `apply`:

1. copies the original byte for byte to `<raw_root>/repo_excluded_v2/<same repo-relative path>` (raw_root
   from configs/runtime_v2.json), refusing an existing destination, and re-hashes the copy;
2. builds the sanitized version from the original and writes it over the repository path. The sanitized
   version holds only scenario IDs, harness names, labels, counts, statuses, and SHA-256 hashes. A key the
   sanitizer does not know stops it (fail closed);
3. writes the record (refusing an existing record): the original's SHA-256 and size, the external path,
   the sanitized SHA-256 and size, what was removed, and the hash rule.

Hashes are taken only over whole objects (a whole denied-request case, a whole harness sentence), never over
short fragments, so they cannot be reversed by guessing a role or attribute name.

`verify` re-hashes the external original and the repository file against the record, and rebuilds the
sanitized file from the external original to check that it is byte-identical.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from archive_excluded_v2 import EXCLUDED_DIR, copy_verified, sha256_file
from harness_lab.env_v2 import REPO, RUNTIME

HASH_RULE = ('sha256 over UTF-8 canonical JSON (json.dumps with sort_keys=True, ensure_ascii=False, '
             "separators=(',', ':')) of the original object; for a sentence, sha256 over its UTF-8 text")


def canonical_sha256(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def require_keys(obj, keys, where):
    if set(obj) != set(keys):
        raise ValueError(f'{where}: unexpected keys {sorted(set(obj) ^ set(keys))}; refusing to sanitize')


def sanitize_e11_zero_call(original):
    """The E11 pre-G4 zero-call results: keep part (a) (counts and correlations); in part (b) replace the
    harness sentence texts and the denied-request contents (check name, principal, principal entity,
    context) by hashes and counts."""
    require_keys(original, ['analysis', 'a_conservative_vs_overdeny', 'b_qualitative_material'], 'top level')
    a = original['a_conservative_vs_overdeny']
    require_keys(a, ['status', 'conservative_count', 'e10_test_confirmed_overdeny', 'manual_plus_automatic', 'automatic_only'], 'part a')
    for name in ('conservative_count', 'e10_test_confirmed_overdeny'):
        if not all(isinstance(v, int) for v in a[name].values()):
            raise ValueError(f'part a {name}: non-count value')
    for name in ('manual_plus_automatic', 'automatic_only'):
        require_keys(a[name], ['n', 'spearman', 'pearson'], f'part a {name}')
    b = original['b_qualitative_material']
    require_keys(b, ['status', 'cases_from', 'scope_families', 'harness_sentences', 'cases'], 'part b')
    sentences = {}
    for harness, items in b['harness_sentences'].items():
        out = []
        for s in items:
            require_keys(s, ['field', 'item', 'label', 'conservative_patterns', 'counter_patterns', 'text'], f'sentence {harness}')
            out.append({'field': s['field'], 'item': s['item'], 'label': s['label'],
                        'conservative_patterns': s['conservative_patterns'], 'counter_patterns': s['counter_patterns'],
                        'text_sha256': hashlib.sha256(s['text'].encode()).hexdigest()})
        sentences[harness] = out
    cases = []
    for case in b['cases']:
        require_keys(case, ['scenario_id', 'rows'], 'case')
        rows = []
        for row in case['rows']:
            require_keys(row, ['harness', 'status', 'confirmed_overdeny', 'confirmed_overgrant', 'denied_requests'], 'row')
            for request in row['denied_requests']:
                require_keys(request, ['check', 'principal', 'principal_entity', 'context'], 'denied request')
            rows.append({'harness': row['harness'], 'status': row['status'], 'confirmed_overdeny': row['confirmed_overdeny'],
                         'confirmed_overgrant': row['confirmed_overgrant'], 'denied_request_count': len(row['denied_requests'])})
        cases.append({'scenario_id': case['scenario_id'], 'case_sha256': canonical_sha256(case), 'rows': rows})
    return {'analysis': original['analysis'],
            'sanitized': ('Held-out fragments removed at the G5 decision (2026-11-28). The original is in the raw store; '
                          'see artifacts/maintenance/M2-20261128-heldout-sanitization/.'),
            'hash_rule': HASH_RULE,
            'a_conservative_vs_overdeny': a,
            'b_qualitative_material': {'status': b['status'], 'cases_from': b['cases_from'], 'scope_families': b['scope_families'],
                                       'harness_sentences': sentences, 'cases': cases}}


SANITIZERS = {'e11_zero_call': (sanitize_e11_zero_call, [
    'part b harness sentence texts (replaced by text_sha256; the texts are harness text, not held-out content)',
    'part b denied requests: check name, principal, principal entity, context (replaced by a per-row count and a per-case case_sha256)'])}


def render(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + '\n').encode()


def apply(rel, kind, record_rel, repo, raw_root):
    rel = Path(rel)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('The path must be repository-relative')
    record_path = repo / record_rel
    if record_path.exists():
        raise FileExistsError(f'Refusing to overwrite {record_path}')
    sanitizer, removed = SANITIZERS[kind]
    source = repo / rel
    original_bytes = source.read_bytes()
    sanitized = render(sanitizer(json.loads(original_bytes)))
    external = raw_root / EXCLUDED_DIR / rel
    files = copy_verified(source, external)
    if files[0]['sha256'] != hashlib.sha256(original_bytes).hexdigest():
        raise RuntimeError('The original changed while it was copied')
    source.write_bytes(sanitized)
    record = {'record': 'tracked file replaced by a sanitized version; original moved to the raw store',
              'decision': 'G5 decision (user, 2026-11-28), item 2',
              'path': rel.as_posix(), 'kind': kind,
              'raw_root_from': RUNTIME, 'raw_root': raw_root.as_posix(),
              'external_path_rel': (Path(EXCLUDED_DIR) / rel).as_posix(),
              'original_sha256': files[0]['sha256'], 'original_bytes': files[0]['bytes'],
              'sanitized_sha256': hashlib.sha256(sanitized).hexdigest(), 'sanitized_bytes': len(sanitized),
              'removed': removed, 'hash_rule': HASH_RULE}
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(record, indent=2) + '\n')
    return record


def verify(record, repo, raw_root):
    problems = []
    external = raw_root / record['external_path_rel']
    if not external.is_file() or sha256_file(external) != record['original_sha256']:
        problems.append('external original missing or changed')
    tracked = repo / record['path']
    if not tracked.is_file() or sha256_file(tracked) != record['sanitized_sha256']:
        problems.append('repository file missing or not the recorded sanitized version')
    if not problems:
        rebuilt = render(SANITIZERS[record['kind']][0](json.loads(external.read_bytes())))
        if rebuilt != tracked.read_bytes():
            problems.append('the sanitized file does not rebuild from the external original')
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='mode', required=True)
    a = sub.add_parser('apply')
    a.add_argument('--path', required=True)
    a.add_argument('--kind', required=True, choices=sorted(SANITIZERS))
    a.add_argument('--record', required=True)
    v = sub.add_parser('verify')
    v.add_argument('--record', required=True)
    args = parser.parse_args()
    raw_root = Path(json.loads((REPO / RUNTIME).read_text())['raw_root'])
    if args.mode == 'apply':
        record = apply(args.path, args.kind, args.record, REPO, raw_root)
    else:
        record = json.loads((REPO / args.record).read_text())
    problems = verify(record, REPO, raw_root)
    print(json.dumps({'record': args.record, 'path': record['path'], 'original_sha256': record['original_sha256'],
                      'sanitized_sha256': record['sanitized_sha256'], 'passed': not problems, 'problems': problems}, indent=2))
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
