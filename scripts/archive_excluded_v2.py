"""Copy repository paths that are kept out of git to the external raw store, verified by hash (zero calls).

  archive_excluded_v2.py copy --source data/test_option_A.jsonl \
      --source artifacts/experiments/E10-20261126-test/tasks --record <repo-relative JSON>
  archive_excluded_v2.py verify --record <repo-relative JSON>

The G3 decision (2026-11-27) keeps held-out test content out of git. Each source (a file or a
directory) is copied byte for byte to `<raw_root>/repo_excluded_v2/<same repo-relative path>`, where
raw_root comes from configs/runtime_v2.json. Nothing is moved, edited, or deleted: the repository
copy stays in place (ignored by git) because the runner, the integrity check, and the analysis read it
there. The copy refuses an existing destination. After copying, every destination file is re-hashed
and must equal its source; the destination must contain no extra files.

The record lists every file with its SHA-256 and size, plus a tree hash per source:
SHA-256 over the sorted lines "<relative path>\\t<sha256>\\t<bytes>\\n". `verify` re-hashes both the
repository copy and the external copy against the record.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

from harness_lab.backend import write_json
from harness_lab.env_v2 import REPO, RUNTIME

EXCLUDED_DIR = 'repo_excluded_v2'


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def manifest(path):
    """[{path, sha256, bytes}] for a file (path '.') or for every file under a directory, sorted."""
    path = Path(path)
    if path.is_symlink():
        raise ValueError(f'Refusing symbolic link {path}')
    if path.is_file():
        return [{'path': '.', 'sha256': sha256_file(path), 'bytes': path.stat().st_size}]
    if not path.is_dir():
        raise FileNotFoundError(path)
    files = []
    for p in sorted(path.rglob('*')):
        if p.is_symlink():
            raise ValueError(f'Refusing symbolic link {p}')
        if p.is_file():
            files.append({'path': p.relative_to(path).as_posix(), 'sha256': sha256_file(p), 'bytes': p.stat().st_size})
    return files


def tree_sha256(files):
    lines = ''.join(f"{f['path']}\t{f['sha256']}\t{f['bytes']}\n" for f in sorted(files, key=lambda f: f['path']))
    return hashlib.sha256(lines.encode()).hexdigest()


def copy_verified(source, destination):
    """Copy a file or directory byte for byte; refuse an existing destination; verify every file."""
    source, destination = Path(source), Path(destination)
    if destination.exists():
        raise FileExistsError(f'Refusing to overwrite {destination}')
    before = manifest(source)
    if source.is_file():
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, destination, symlinks=False, copy_function=shutil.copy2)
    after = manifest(destination)
    if after != before:
        raise RuntimeError(f'Copy verification failed for {source} -> {destination}')
    if manifest(source) != before:
        raise RuntimeError(f'Source changed during copy: {source}')
    return before


def verify(record, repo, raw_root):
    problems = []
    for entry in record['sources']:
        expected = [{'path': f['path'], 'sha256': f['sha256'], 'bytes': f['bytes']} for f in entry['files']]
        for label, base in (('repository', repo), ('external', raw_root / EXCLUDED_DIR)):
            path = base / entry['path']
            try:
                found = manifest(path)
            except (FileNotFoundError, ValueError) as e:
                problems.append(f'{label} {entry["path"]}: {e}')
                continue
            if found != expected:
                problems.append(f'{label} {entry["path"]}: contents differ from the record')
            elif tree_sha256(found) != entry['tree_sha256']:
                problems.append(f'{label} {entry["path"]}: tree hash differs')
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='mode', required=True)
    c = sub.add_parser('copy')
    c.add_argument('--source', action='append', required=True)
    c.add_argument('--record', required=True)
    v = sub.add_parser('verify')
    v.add_argument('--record', required=True)
    args = parser.parse_args()
    raw_root = Path(json.loads((REPO / RUNTIME).read_text())['raw_root'])
    if args.mode == 'verify':
        record = json.loads((REPO / args.record).read_text())
        problems = verify(record, REPO, raw_root)
        print(json.dumps({'record': args.record, 'sources': [s['path'] for s in record['sources']], 'passed': not problems,
                          'problems': problems}, indent=2))
        return 0 if not problems else 1
    record_path = REPO / args.record
    if record_path.exists():
        parser.error('Record exists; choose a new path')
    sources = []
    for rel in args.source:
        rel_path = Path(rel)
        if rel_path.is_absolute() or '..' in rel_path.parts:
            parser.error('Sources must be repository-relative')
        files = copy_verified(REPO / rel_path, raw_root / EXCLUDED_DIR / rel_path)
        sources.append({'path': rel_path.as_posix(), 'kind': 'file' if (REPO / rel_path).is_file() else 'directory',
                        'external_path': (raw_root / EXCLUDED_DIR / rel_path).as_posix(),
                        'external_path_rel': (Path(EXCLUDED_DIR) / rel_path).as_posix(), 'file_count': len(files),
                        'total_bytes': sum(f['bytes'] for f in files), 'tree_sha256': tree_sha256(files), 'files': files})
    record = {'record': 'repository paths kept out of git, with verified external copies',
              'raw_root_from': RUNTIME, 'raw_root': raw_root.as_posix(),
              'tree_hash_rule': 'sha256 over sorted lines "<relative path>\\t<sha256>\\t<bytes>\\n"',
              'copy': 'byte-for-byte copy (shutil.copy2); repository originals left in place; nothing moved, edited, or deleted',
              'sources': sources}
    record_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(record_path, record)
    problems = verify(record, REPO, raw_root)
    print(json.dumps({'record': args.record, 'sources': [{k: s[k] for k in ('path', 'external_path', 'file_count', 'total_bytes',
                      'tree_sha256')} for s in sources], 'verified': not problems, 'problems': problems}, indent=2))
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
