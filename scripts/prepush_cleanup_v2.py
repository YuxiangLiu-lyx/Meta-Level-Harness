"""Pre-push cleanup (G6 decision, 2026-11-28, item 5; zero model calls).

  prepush_cleanup_v2.py replace-text --path <repo file> --replacement <file> [--path ... --replacement ...] \
      --record <repo-relative JSON>
  prepush_cleanup_v2.py verify-text --record <repo-relative JSON>
  prepush_cleanup_v2.py rewrite --base origin/main --drop <repo path> [--drop ...] --text-record <repo JSON> \
      --note <file> --record <repo-relative JSON> [--dry-run]

**replace-text.** For each pair, the original is copied byte for byte to
`<raw_root>/repo_excluded_v2/<same repo-relative path>` (raw_root from configs/runtime_v2.json; an existing
destination is refused; the copy is re-hashed). The replacement is then written over the repository path.
The record lists, per path, the original and sanitized SHA-256, sizes, and git blob IDs.

**rewrite.** Every commit in `<base>..HEAD` is replayed onto `<base>`. The history there must be linear.
- Every path at or under a `--drop` path is removed from the tree.
- Every path in the text record is set to its sanitized blob, but only where the commit holds the recorded
  original blob. Any other blob at that path stops the rewrite (fail closed).
- Each commit object is rebuilt from its raw bytes. Only the tree and parent lines change, plus the message
  note for commits whose tree changed. Author, committer, dates, and the rest of the message stay as they
  were. A commit with an unchanged tree and parent therefore keeps its ID.
- `refs/heads/<branch>` is updated with a compare-and-swap on the old ID. The index is then reset to the new
  HEAD with `git reset -q`; the working tree is not touched.
- The record lists old and new commit IDs, which commits changed, and the removed blob IDs. After the rewrite,
  every removed blob is checked against every ref. A removed blob that is still reachable is listed with its
  paths (for example, the same bytes kept legitimately elsewhere).

`--dry-run` builds the trees and reports the plan without writing commits or moving any ref (it writes only
the sanitized blobs and the trees as loose objects).
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from archive_excluded_v2 import EXCLUDED_DIR, copy_verified, sha256_file
from harness_lab.env_v2 import REPO, RUNTIME

COMMIT_HEADERS = ('tree', 'parent', 'author', 'committer')


def git(repo, *args, env=None, data=None):
    proc = subprocess.run(['git', *args], cwd=repo, env=env, input=data, capture_output=True, check=False)
    if proc.returncode:
        raise RuntimeError(f'git {" ".join(args)} failed: {proc.stderr.decode(errors="replace").strip()}')
    return proc.stdout


def git_text(repo, *args, env=None):
    return git(repo, *args, env=env).decode().strip()


def blob_id(path):
    data = Path(path).read_bytes()
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


def repo_relative(rel):
    rel = Path(rel)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError(f'Not repository-relative: {rel}')
    return rel


# ---------------------------------------------------------------------------------------------- texts

def replace_texts(pairs, record_rel, repo, raw_root, decision):
    record_path = repo / record_rel
    if record_path.exists():
        raise FileExistsError(f'Refusing to overwrite {record_path}')
    entries = []
    for rel, replacement in pairs:
        rel = repo_relative(rel)
        source = repo / rel
        new = Path(replacement).read_bytes()
        if new == source.read_bytes():
            raise ValueError(f'The replacement for {rel} equals the original')
        original_blob = blob_id(source)
        files = copy_verified(source, raw_root / EXCLUDED_DIR / rel)
        source.write_bytes(new)
        entries.append({'path': rel.as_posix(), 'external_path_rel': (Path(EXCLUDED_DIR) / rel).as_posix(),
                        'original_sha256': files[0]['sha256'], 'original_bytes': files[0]['bytes'], 'original_blob': original_blob,
                        'sanitized_sha256': hashlib.sha256(new).hexdigest(), 'sanitized_bytes': len(new),
                        'sanitized_blob': blob_id(source)})
    record = {'record': 'tracked texts replaced by sanitized versions; originals copied to the raw store',
              'decision': decision, 'raw_root_from': RUNTIME, 'raw_root': raw_root.as_posix(), 'texts': entries}
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(record, indent=2) + '\n')
    return record


def verify_texts(record, repo, raw_root):
    problems = []
    for e in record['texts']:
        external = raw_root / e['external_path_rel']
        if not external.is_file() or sha256_file(external) != e['original_sha256'] or blob_id(external) != e['original_blob']:
            problems.append(f'{e["path"]}: external original missing or changed')
        tracked = repo / e['path']
        if not tracked.is_file() or sha256_file(tracked) != e['sanitized_sha256'] or blob_id(tracked) != e['sanitized_blob']:
            problems.append(f'{e["path"]}: repository file is not the recorded sanitized version')
    return problems


# -------------------------------------------------------------------------------------------- history

def linear_chain(repo, base, head='HEAD'):
    base_id = git_text(repo, 'rev-parse', '--verify', f'{base}^{{commit}}')
    lines = git_text(repo, 'rev-list', '--reverse', '--topo-order', '--parents', f'{base_id}..{head}').splitlines()
    chain, parent = [], base_id
    for line in lines:
        ids = line.split()
        if len(ids) != 2 or ids[1] != parent:
            raise ValueError(f'History in {base}..{head} is not linear at {ids[0]}')
        chain.append(ids[0])
        parent = ids[0]
    return base_id, chain


def parse_commit(raw):
    head, _, message = raw.partition(b'\n\n')
    headers = []
    for line in head.split(b'\n'):
        key, _, value = line.partition(b' ')
        if key.decode() not in COMMIT_HEADERS:
            raise ValueError(f'Unsupported commit header {key!r}; refusing to rewrite')
        headers.append((key.decode(), value))
    if [k for k, _ in headers].count('parent') != 1 or [k for k, _ in headers][0] != 'tree':
        raise ValueError('Expected exactly one parent and a leading tree line')
    return headers, message


def build_commit(headers, tree, parent, message):
    out = []
    for key, value in headers:
        value = tree.encode() if key == 'tree' else parent.encode() if key == 'parent' else value
        out.append(key.encode() + b' ' + value)
    return b'\n'.join(out) + b'\n\n' + message


def append_note(message, note):
    return message.rstrip(b'\n') + b'\n\n' + note.encode().rstrip(b'\n') + b'\n'


def rewrite(repo, base, drops, texts, note_template, dry_run=False, branch='main'):
    """Replay base..HEAD with drops removed and texts replaced. Returns the record (see module docstring)."""
    head_ref = git_text(repo, 'symbolic-ref', 'HEAD')
    if head_ref != f'refs/heads/{branch}':
        raise ValueError(f'HEAD is {head_ref}, expected refs/heads/{branch}')
    old_head = git_text(repo, 'rev-parse', 'HEAD')
    base_id, chain = linear_chain(repo, base)
    drops = [repo_relative(d).as_posix() for d in drops]
    replace = {}
    for e in texts:
        sanitized = repo / e['path']
        if blob_id(sanitized) != e['sanitized_blob']:
            raise ValueError(f'{e["path"]}: working tree is not the recorded sanitized version')
        if git_text(repo, 'hash-object', '-w', '--', e['path']) != e['sanitized_blob']:
            raise RuntimeError(f'{e["path"]}: blob mismatch')
        replace[e['path']] = (e['original_blob'], e['sanitized_blob'])
    removed = {}
    entries, parent = [], base_id
    with tempfile.TemporaryDirectory() as tmp:
        env = {**os.environ, 'GIT_INDEX_FILE': str(Path(tmp) / 'index')}
        for old in chain:
            headers, message = parse_commit(git(repo, 'cat-file', 'commit', old))
            old_tree = dict(headers)['tree'].decode()
            git(repo, 'read-tree', old_tree, env=env)
            dropped = []
            for d in drops:
                for line in git(repo, 'ls-tree', '-r', old_tree, '--', d).decode().splitlines():
                    meta, path = line.split('\t', 1)
                    removed.setdefault(meta.split()[2], set()).add(path)
                    dropped.append(path)
                git(repo, 'rm', '--cached', '-r', '-q', '--ignore-unmatch', '--', d, env=env)
            replaced = []
            for path, (orig, new) in replace.items():
                line = git(repo, 'ls-files', '-s', '--', path, env=env).decode().strip()
                if not line:
                    continue
                mode, blob = line.split()[:2]
                if blob == new:
                    continue
                if blob != orig:
                    raise ValueError(f'{old[:12]} {path}: unrecorded blob {blob}; refusing to rewrite')
                removed.setdefault(orig, set()).add(path)
                replaced.append(path)
                git(repo, 'update-index', '--cacheinfo', f'{mode},{new},{path}', env=env)
            tree = git_text(repo, 'write-tree', env=env)
            changed = tree != old_tree
            new_message = append_note(message, note_template.format(old=old)) if changed else message
            new = None
            if not dry_run:
                data = build_commit(headers, tree, parent, new_message)
                new = git(repo, 'hash-object', '-t', 'commit', '-w', '--stdin', data=data).decode().strip()
                if not changed and parent == dict(headers)['parent'].decode() and new != old:
                    raise RuntimeError(f'{old[:12]}: unchanged commit did not keep its ID')
            entries.append({'old': old, 'new': new, 'tree_changed': changed, 'dropped_paths': len(dropped),
                            'replaced_paths': replaced, 'subject': message.split(b'\n', 1)[0].decode(errors='replace')})
            parent = new if new else old
    record = {'base': base, 'base_id': base_id, 'branch': branch, 'old_head': old_head, 'new_head': None if dry_run else parent,
              'dry_run': dry_run, 'drops': drops, 'texts': sorted(replace), 'commits': entries,
              'removed_blob_count': len(removed)}
    if dry_run:
        return record
    git(repo, 'update-ref', '-m', 'prepush_cleanup_v2 rewrite', f'refs/heads/{branch}', parent, old_head)
    git(repo, 'reset', '-q')
    reachable = {}
    for line in git(repo, 'rev-list', '--objects', '--all').decode().splitlines():
        oid, _, path = line.partition(' ')
        if oid in removed:
            reachable.setdefault(oid, set()).add(path)
    record['removed_blobs_still_reachable'] = {oid: {'removed_from': sorted(removed[oid]), 'reachable_at': sorted(paths)}
                                               for oid, paths in sorted(reachable.items())}
    record['removed_blobs_sha1'] = sorted(removed)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='mode', required=True)
    r = sub.add_parser('replace-text')
    r.add_argument('--path', action='append', required=True)
    r.add_argument('--replacement', action='append', required=True)
    r.add_argument('--record', required=True)
    r.add_argument('--decision', default='G6 decision (user, 2026-11-28), item 5')
    v = sub.add_parser('verify-text')
    v.add_argument('--record', required=True)
    w = sub.add_parser('rewrite')
    w.add_argument('--base', required=True)
    w.add_argument('--drop', action='append', default=[])
    w.add_argument('--text-record')
    w.add_argument('--note', required=True)
    w.add_argument('--record', required=True)
    w.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    raw_root = Path(json.loads((REPO / RUNTIME).read_text())['raw_root'])
    if args.mode == 'replace-text':
        if len(args.path) != len(args.replacement):
            parser.error('Give one --replacement per --path')
        record = replace_texts(list(zip(args.path, args.replacement)), args.record, REPO, raw_root, args.decision)
        problems = verify_texts(record, REPO, raw_root)
        print(json.dumps({'record': args.record, 'texts': [e['path'] for e in record['texts']], 'verified': not problems,
                          'problems': problems}, indent=2))
        return 0 if not problems else 1
    if args.mode == 'verify-text':
        problems = verify_texts(json.loads((REPO / args.record).read_text()), REPO, raw_root)
        print(json.dumps({'record': args.record, 'passed': not problems, 'problems': problems}, indent=2))
        return 0 if not problems else 1
    record_path = REPO / args.record
    if record_path.exists():
        parser.error('Record exists; choose a new path')
    texts = json.loads((REPO / args.text_record).read_text())['texts'] if args.text_record else []
    note = Path(args.note).read_text()
    record = rewrite(REPO, args.base, args.drop, texts, note, dry_run=args.dry_run)
    record['note_template'] = note
    record['text_record'] = args.text_record
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(json.dumps(record, indent=2) + '\n')
    summary = {k: record[k] for k in ('old_head', 'new_head', 'dry_run', 'removed_blob_count')}
    summary['changed_commits'] = sum(e['tree_changed'] for e in record['commits'])
    summary['commits'] = len(record['commits'])
    summary['still_reachable'] = len(record.get('removed_blobs_still_reachable', {}))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
