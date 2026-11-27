"""Verify freezes against their own snapshot zips, and report working-tree drift (read-only).

  check_freeze_snapshot.py --freeze artifacts/experiments/E8-.../freeze.json [--freeze ...] [--output FILE]
  check_freeze_snapshot.py --all-v2 [--output FILE]

A freeze JSON lists repository-relative files and their SHA-256. Its snapshot zip
(`freeze.json` -> `snapshot.zip`, `freeze-<name>.json` -> `snapshot-<name>.zip`) stores
the same files. Once a frozen file is legitimately changed for later work, the freeze
no longer checks against the working tree; it is then verified against its snapshot:
every listed file must be present in the snapshot with exactly the recorded SHA-256.
The working-tree comparison is reported separately and is informational.

Exit status 0 only when every requested freeze matches its snapshot.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

REPO = Path(__file__).resolve().parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot_for(freeze):
    name = freeze.name
    if name == 'freeze.json':
        return freeze.with_name('snapshot.zip')
    return freeze.with_name('snapshot-' + name.removeprefix('freeze-').removesuffix('.json') + '.zip')


def check(freeze, repo=REPO):
    freeze = Path(freeze)
    record = json.loads((repo / freeze).read_text())
    snapshot = repo / snapshot_for(freeze)
    out = {'freeze': freeze.as_posix(), 'freeze_sha256': record.get('freeze_sha256'), 'files': len(record['files']),
           'snapshot': snapshot.relative_to(repo).as_posix(), 'snapshot_exists': snapshot.is_file()}
    if snapshot.is_file():
        with zipfile.ZipFile(snapshot) as z:
            names = set(z.namelist())
            missing = [f for f in record['files'] if f not in names]
            mismatch = [f for f, h in record['files'].items() if f in names and sha(z.read(f)) != h]
        out.update(snapshot_sha256=sha(snapshot.read_bytes()), snapshot_missing=missing, snapshot_mismatch=mismatch,
                   snapshot_matches_all=not missing and not mismatch)
    else:
        out.update(snapshot_matches_all=False)
    changed, absent = [], []
    for f, h in record['files'].items():
        path = repo / f
        if not path.is_file():
            absent.append(f)
        elif sha(path.read_bytes()) != h:
            changed.append(f)
    out.update(working_tree_matches=not changed and not absent, working_tree_changed=changed, working_tree_missing=absent)
    return out


def v2_freezes(repo=REPO):
    found = []
    for path in sorted((repo / 'artifacts/experiments').glob('*/freeze*.json')):
        record = json.loads(path.read_text())
        if record.get('metadata', {}).get('protocol') == 'v2' or record.get('protocol') == 'v2':
            found.append(path.relative_to(repo))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--freeze', action='append', default=[])
    parser.add_argument('--all-v2', action='store_true')
    parser.add_argument('--output')
    args = parser.parse_args()
    freezes = [Path(f) for f in args.freeze] + (v2_freezes() if args.all_v2 else [])
    if not freezes:
        parser.error('Give --freeze or --all-v2')
    results = [check(f) for f in freezes]
    report = {'check': 'freeze vs own snapshot (read-only)', 'results': results,
              'all_snapshots_match': all(r['snapshot_matches_all'] for r in results)}
    if args.output:
        out = Path(args.output)
        if out.exists():
            parser.error('Output exists; never overwrite')
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    for r in results:
        print(f"{r['freeze']}: snapshot {'OK' if r['snapshot_matches_all'] else 'FAIL'}; working tree "
              f"{'matches' if r['working_tree_matches'] else 'differs: ' + ', '.join(r['working_tree_changed'] + r['working_tree_missing'])}")
    return 0 if report['all_snapshots_match'] else 1


if __name__ == '__main__':
    sys.exit(main())
