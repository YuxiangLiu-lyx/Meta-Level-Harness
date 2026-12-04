"""Verify the external raw store by SHA-256 after a location move (read-only).

Collects every recorded hash claim that points into the raw store from saved repository records and checks it
against the bytes at the current location. Results go only to a new output directory, never into the raw store or
an existing record. Files under the held-out split directory are counted by name only; their bytes are never read.
No model, solver, or network is used. See artifacts/maintenance/M0-20261126-raw-store-migration/report.md.
"""
import argparse
from collections import Counter, defaultdict
import datetime
import hashlib
import json
from pathlib import Path
import platform
import re
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'src'))
from harness_lab.raw_store import from_configs  # noqa: E402

P1 = 'artifacts/posthoc/P1-20261111-midreport'
BUNDLE = P1 + '/review_bundle'
HELDOUT_DIR = 'raise/data/splits/v2/heldout'
TEXT_SUFFIXES = {'.json', '.jsonl', '.md', '.csv', '.txt', '.py', '.tex', '.cedar'}


def sha_file(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def object_digest(value):
    # Same canonical JSON digest as harness_lab.backend.digest.
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def load(rel):
    return json.loads((REPO / rel).read_text())


def collect_claims(store):
    """Return raw-store hash claims as dicts with source, record, rel, sha256."""
    claims = []

    def add(source, record, rel, digest, recorded_path=None):
        claims.append({'source': source, 'record': record, 'rel': rel, 'sha256': digest,
                       'recorded_path': recorded_path})

    ledger = {row['task_id']: row for row in map(json.loads, (REPO / 'artifacts/task_ledger.jsonl').read_text().splitlines())}
    ledger_disagreements = []
    model_dirs = {}
    for path in sorted((REPO / 'artifacts/experiments').rglob('result.json')):
        result = json.loads(path.read_text())
        if 'task_id' not in result or 'raw_sha256' not in result:
            continue
        tid = result['task_id']
        if ledger.get(tid, {}).get('raw_directory') != result['raw_directory']:
            ledger_disagreements.append(tid)
        base = store.relative(result['raw_directory']).as_posix()
        model_dirs[tid] = base
        for name, digest in sorted(result['raw_sha256'].items()):
            add('experiment_result_raw_sha256', path.relative_to(REPO).as_posix(), f'{base}/{name}', digest,
                result['raw_directory'] + '/' + name)

    verifier_dirs = {}
    for path in sorted((REPO / 'artifacts/experiments').rglob('score.json')):
        score = json.loads(path.read_text())
        base = store.relative(score['raw_directory']).as_posix()
        verifier_dirs[score['cache_key']] = base
        for i, check in enumerate(score['checks']):
            if check.get('raw_sha256'):
                add('experiment_score_check_sha256', path.relative_to(REPO).as_posix(), f'{base}/check-{i:02}.json',
                    check['raw_sha256'], score['raw_directory'] + f'/check-{i:02}.json')

    manifest = load('data/manifest.json')
    scenario_dirs = {}
    for row in manifest['records']:
        base = store.relative(row['scenario_directory']).as_posix()
        scenario_dirs[row['id']] = base
        for name, digest in sorted(row['files'].items()):
            add('data_manifest_scenario_files', 'data/manifest.json', f'{base}/{name}', digest,
                row['scenario_directory'] + '/' + name)
    # Paths fixed by scripts/prepare_data.py relative to raw_root.
    add('data_manifest_upstream', 'data/manifest.json', 'raise/data/cedarforge-scenarios.tar.gz', manifest['archive_sha256'])
    add('data_manifest_upstream', 'data/manifest.json', 'raise/data/splits/v2/splits.jsonl',
        manifest['upstream_split_manifest_sha256'])

    verifier = load('configs/verifier.json')
    for item in verifier['downloads']:
        # scripts/install_verifier.py stores each archive under raw_root/dependencies by URL basename.
        add('verifier_config_download_sha256', 'configs/verifier.json',
            'dependencies/' + item['url'].rsplit('/', 1)[-1], item['sha256'])

    # Generic <name>_path / <name>_sha256 pairs in saved JSON records (e.g. E0 prompt audit).
    for path in sorted(p for root in ('artifacts', 'data', 'configs') for p in (REPO / root).rglob('*.json')):
        rel_record = path.relative_to(REPO).as_posix()
        if rel_record.startswith(BUNDLE + '/'):
            continue
        stack = [json.loads(path.read_text())]
        while stack:
            value = stack.pop()
            if isinstance(value, list):
                stack.extend(value)
            elif isinstance(value, dict):
                stack.extend(value.values())
                for key, target in value.items():
                    pair = key[:-5] + '_sha256' if key.endswith('_path') else None
                    if pair and isinstance(target, str) and isinstance(value.get(pair), str):
                        try:
                            rel = store.relative(target).as_posix()
                        except ValueError:
                            continue
                        add('record_path_sha256_pair', rel_record, rel, value[pair], target)

    # The P1 review bundle recorded the available bytes of every external/upstream file.
    bundle = load(BUNDLE + '/manifest.json')
    unmapped = []
    for entry in bundle['files']:
        label = entry['source']
        rel = None
        if label.startswith('external:model/'):
            tid, name = label[len('external:model/'):].split('/', 1)
            rel = model_dirs.get(tid) and f'{model_dirs[tid]}/{name}'
        elif label.startswith('external:verifier/'):
            key, name = label[len('external:verifier/'):].split('/', 1)
            rel = verifier_dirs.get(key) and f'{verifier_dirs[key]}/{name}'
        elif label.startswith('upstream:'):
            _, sid, name = label.split('/', 2) if label.count('/') >= 2 else (None, None, None)
            rel = scenario_dirs.get(sid) and f'{scenario_dirs[sid]}/{name}'
        else:
            continue
        if rel is None:
            unmapped.append(label)
        else:
            add('p1_review_bundle_manifest', BUNDLE + '/manifest.json', rel, entry['sha256'])
    return claims, {'ledger_result_raw_directory_disagreements': ledger_disagreements,
                    'unmapped_bundle_sources': unmapped}


def inventory(root):
    files, heldout_names = {}, []
    for path in sorted(root.rglob('*')):
        rel = path.relative_to(root).as_posix()
        if rel == HELDOUT_DIR or rel.startswith(HELDOUT_DIR + '/'):
            if path.is_file() or path.is_symlink():
                heldout_names.append(rel)
            continue
        if path.is_symlink():
            files[rel] = {'path': rel, 'symlink': True, 'sha256': None, 'bytes': None}
        elif path.is_file():
            files[rel] = {'path': rel, 'symlink': False, 'sha256': sha_file(path), 'bytes': path.stat().st_size}
    return files, heldout_names


def verifier_binaries(store, files):
    """Recompute the recorded verifier version from verifier.py, config, and moved binaries."""
    config = load('configs/verifier.json')
    code = (REPO / 'src/harness_lab/verifier.py').read_text()
    binaries = {}
    for name in ('cedar', 'cvc5'):
        rel = store.relative(config[name]).as_posix()
        binaries[name] = files.get(rel, {}).get('sha256')
    recorded = Counter()
    for path in (REPO / 'artifacts/experiments').rglob('score.json'):
        recorded[json.loads(path.read_text())['verifier_version']] += 1
    recomputed = object_digest({'code': code, 'config': config, 'binaries': binaries}) if all(binaries.values()) else None
    return {'binary_sha256_at_current_location': binaries, 'recomputed_verifier_version': recomputed,
            'recorded_verifier_versions': dict(recorded),
            'all_recorded_scores_match_recomputed': recomputed is not None and set(recorded) == {recomputed},
            'note': 'Recomputed with the current src/harness_lab/verifier.py and configs/verifier.json; '
                    'binary hashes were not stored separately during the experiment.'}


def path_sweep(store):
    """Every absolute former-root path mentioned in repository text records must exist at the new root."""
    pattern = re.compile('(?:' + '|'.join(re.escape(str(r)) for r in store.recorded_roots) + r')(?:/[A-Za-z0-9._@+=,-]+)*')
    found = defaultdict(set)
    for path in sorted(REPO.rglob('*')):
        rel = path.relative_to(REPO).as_posix()
        if (not path.is_file() or path.suffix not in TEXT_SUFFIXES or rel.startswith('.git/')
                or rel.startswith(BUNDLE + '/raw/') or rel.startswith(BUNDLE + '/materials/')):
            continue
        for match in pattern.finditer(path.read_text(errors='replace')):
            found[match.group(0).rstrip('.,')].add(rel)
    results = {}
    for path in (REPO / 'artifacts/experiments').rglob('result.json'):
        result = json.loads(path.read_text())
        if 'task_id' in result and 'raw_sha256' in result:
            results[result['task_id']] = result
    missing = []
    for recorded in sorted(found):
        target = store.resolve(recorded)
        if not (target.exists() or target.is_symlink()):
            parts = store.relative(recorded).parts
            result = results.get(parts[1]) if len(parts) == 3 and parts[0] == 'codex' else None
            # A requested output path that the saved result says was never produced.
            never_written = bool(result and result['status'] == 'TIMEOUT' and not result.get('final_response')
                                 and parts[2] not in result['raw_sha256'])
            missing.append({'recorded_path': recorded, 'records': sorted(found[recorded])[:5],
                            'record_count': len(found[recorded]),
                            'explanation': 'NEVER_WRITTEN_TIMEOUT_WITHOUT_FINAL_RESPONSE' if never_written else None})
    return {'distinct_recorded_paths': len(found), 'present_at_new_root': len(found) - len(missing),
            'missing_at_new_root': len(missing),
            'missing_explained_by_saved_results': sum(m['explanation'] is not None for m in missing),
            'missing_unexplained': sum(m['explanation'] is None for m in missing), 'missing': missing}


def repo_manifest(entries, base):
    ok, bad, missing = 0, [], []
    for entry in entries:
        path = REPO / base / entry['path']
        if not path.is_file():
            missing.append(entry['path'])
        elif sha_file(path) != entry['sha256']:
            bad.append(entry['path'])
        else:
            ok += 1
    return {'entries': len(entries), 'match': ok, 'mismatch': len(bad), 'missing': len(missing),
            'mismatched_paths': bad, 'missing_paths': missing}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-root', type=Path, help='Current raw store; default: raw_root in configs/runtime_v2.json')
    parser.add_argument('--output', type=Path, required=True, help='New directory; existing paths are rejected')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists; never overwrite verification records')
    store = from_configs(REPO, current_root=args.raw_root)
    root = store.current_root
    if not root.is_dir():
        parser.error(f'Raw root not found: {root}')
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()

    files, heldout_names = inventory(root)
    claims, notes = collect_claims(store)
    known = {}
    for gap in load(BUNDLE + '/index.json')['historical_evidence_gaps']:
        _, _, key, name = gap['path'].split('/', 3)
        known[(key, name, gap['original_recorded_sha256'])] = gap['available_sha256']
    # Which bytes later records attribute to each path (for explaining non-P1 mismatches).
    claimed_by_path = defaultdict(set)
    for c in claims:
        claimed_by_path[c['rel']].add(c['sha256'])

    for c in claims:
        actual = files.get(c['rel'], {}).get('sha256')
        c['available_sha256'] = actual
        parts = c['rel'].split('/')
        gap_key = (parts[1], parts[2], c['sha256']) if len(parts) == 3 and parts[0] == 'verifier' else None
        if c['rel'] not in files:
            c['status'] = 'MISSING'
        elif actual == c['sha256']:
            c['status'] = 'MATCH'
        elif gap_key in known and known[gap_key] == actual:
            c['status'] = 'KNOWN_P1_HISTORICAL_GAP'
        elif actual in claimed_by_path[c['rel']]:
            # Same directory-reuse pattern documented in P1: another record attests the available bytes.
            c['status'] = 'HISTORICAL_OVERWRITE_OUTSIDE_P1_LIST'
        else:
            c['status'] = 'MISMATCH'

    by_source = defaultdict(Counter)
    for c in claims:
        by_source[c['source']][c['status']] += 1
    unique = defaultdict(set)
    for c in claims:
        unique[(c['rel'], c['sha256'])].add(c['status'])
    unique_status = Counter(next(iter(s)) if len(s) == 1 else 'INCONSISTENT' for s in unique.values())
    referenced = {c['rel'] for c in claims}
    unreferenced = sorted(set(files) - referenced)
    known_found = {(c['rel'], c['sha256']) for c in claims if c['status'] == 'KNOWN_P1_HISTORICAL_GAP'}

    cli = load('configs/runtime.json')['binary']
    cli_recorded = load('artifacts/experiments/E0-20261110-preflight/environment.json')['cli_sha256']
    cli_actual = sha_file(Path(cli)) if Path(cli).is_file() else None

    summary = {
        'check': 'M0 raw-store migration verification', 'analysis_type': 'MAINTENANCE_READ_ONLY',
        'started_utc': started, 'python': platform.python_version(),
        'recorded_root': [str(r) for r in store.recorded_roots], 'current_root': str(root),
        'model_calls': 0, 'solver_runs': 0, 'network': False, 'records_modified': 0, 'raw_store_writes': 0,
        'heldout_split_directory': {'path': HELDOUT_DIR, 'files_counted_by_name_only': len(heldout_names),
                                    'bytes_read': False},
        'inventory': {'files_hashed': len(files), 'symlinks': sum(f['symlink'] for f in files.values()),
                      'bytes': sum(f['bytes'] or 0 for f in files.values()),
                      'by_top_level': dict(Counter(p.split('/', 1)[0] for p in files)),
                      'referenced_by_some_claim': len(set(files) & referenced),
                      'unreferenced': len(unreferenced),
                      'unreferenced_by_top_level': dict(Counter(p.split('/', 1)[0] for p in unreferenced))},
        'claims': {'total': len(claims), 'by_status': dict(Counter(c['status'] for c in claims)),
                   'by_source': {k: dict(v) for k, v in sorted(by_source.items())},
                   'unique_path_hash_pairs': len(unique), 'unique_by_status': dict(unique_status),
                   'distinct_paths': len(referenced),
                   'distinct_paths_missing': len({c['rel'] for c in claims if c['status'] == 'MISSING'})},
        'known_p1_gaps': {'listed_in_p1': len(known), 'found_with_identical_available_bytes': len(known_found)},
        'non_matching_claims': [c for c in claims if c['status'] not in ('MATCH', 'KNOWN_P1_HISTORICAL_GAP')],
        'verifier_binaries': verifier_binaries(store, files),
        'pinned_cli_binary': {'path': cli, 'recorded_sha256_E0': cli_recorded, 'available_sha256': cli_actual,
                              'match': cli_actual == cli_recorded},
        'recorded_path_sweep': path_sweep(store),
        'repository_side': {
            'p1_original_evidence_preservation': repo_manifest(load(P1 + '/provenance/original_evidence_preservation.json')['files'], ''),
            'p1_analysis_manifest': repo_manifest(load(P1 + '/analysis_manifest.json')['files'], P1),
            'p1_review_bundle_manifest': repo_manifest(load(BUNDLE + '/manifest.json')['files'], BUNDLE)},
        'notes': notes,
    }
    args.output.mkdir(parents=True)
    (args.output / 'verification.json').write_text(json.dumps(summary, indent=2, ensure_ascii=True) + '\n')
    with (args.output / 'claims.jsonl').open('w') as stream:
        for c in claims:
            stream.write(json.dumps(c, sort_keys=True, ensure_ascii=True) + '\n')
    with (args.output / 'inventory.jsonl').open('w') as stream:
        for rel in sorted(files):
            stream.write(json.dumps(files[rel], sort_keys=True, ensure_ascii=True) + '\n')
    printable = {k: v for k, v in summary.items() if k not in ('non_matching_claims', 'recorded_path_sweep')}
    printable['non_matching_claims'] = len(summary['non_matching_claims'])
    printable['recorded_path_sweep'] = {k: v for k, v in summary['recorded_path_sweep'].items() if k != 'missing'}
    print(json.dumps(printable, indent=2))
    clean = (not summary['non_matching_claims'] and summary['known_p1_gaps']['found_with_identical_available_bytes'] == len(known)
             and summary['verifier_binaries']['all_recorded_scores_match_recomputed'] and summary['pinned_cli_binary']['match']
             and not summary['recorded_path_sweep']['missing_unexplained'])
    return 0 if clean else 2


if __name__ == '__main__':
    sys.exit(main())
