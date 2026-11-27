"""Protocol v2: record bytecode that arrived inside the upstream scenario archive (read-only).

  record_upstream_bytecode_v2.py --experiment E10-<date>-test --scenario-dir selected_scenarios_test_v2

The upstream archive (`raise/data/cedarforge-scenarios.tar.gz`) ships `__pycache__/*.pyc`
files for some scenarios. When such scenarios are extracted, those files are upstream
artefacts, not bytecode written by this project. Before any evaluation, this script
lists every `.pyc` below the extracted directory and proves each one is byte-identical
to its archive member. The record is the baseline that the batch integrity check uses,
together with the 40 files listed in M0. Never overwrites.
"""
import argparse
import json
from pathlib import Path
import sys
import tarfile

from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, RUNTIME, load, require_v2_environment


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--scenario-dir', required=True)
    args = parser.parse_args()
    require_v2_environment()
    out = REPO / 'artifacts/experiments' / args.experiment / 'pre_existing_upstream_bytecode.json'
    if out.exists():
        raise SystemExit('Record exists; never overwrite')
    raw = Path(load(RUNTIME)['raw_root'])
    root = raw / args.scenario_dir
    archive_path = raw / 'raise/data/cedarforge-scenarios.tar.gz'
    v1 = load('data/manifest.json')
    assert digest(archive_path.read_bytes()) == v1['archive_sha256'], 'scenario archive changed'
    found = sorted(root.rglob('*.pyc'))
    files = []
    with tarfile.open(archive_path) as archive:
        archive_pyc = {m.name: m for m in archive.getmembers() if m.name.endswith('.pyc')}
        for path in found:
            member_name = path.relative_to(root).as_posix()
            member = archive_pyc.get(member_name)
            data = path.read_bytes()
            upstream = archive.extractfile(member).read() if member is not None else None
            files.append({'path': path.relative_to(raw).as_posix(), 'sha256': digest(data), 'bytes': len(data),
                          'archive_member': member_name if member is not None else None,
                          'identical_to_archive_member': upstream == data, 'archive_mtime_unix': member.mtime if member else None})
    record = {'record': 'Pre-existing upstream bytecode in extracted scenario directories (protocol v2)',
              'experiment_id': args.experiment, 'scenario_directory': args.scenario_dir,
              'archive_sha256': v1['archive_sha256'], 'archive_pyc_members_total': len(archive_pyc),
              'count': len(files), 'all_identical_to_archive': all(f['identical_to_archive_member'] for f in files),
              'origin': 'Shipped inside the upstream scenario archive; extracted unchanged with the scenario directory. Not '
                        'evaluation materials (material hashes exclude __pycache__); the v2 verifier compiles plans from '
                        'source and never reads or writes bytecode. Recorded before any evaluation; kept unchanged.',
              'files': files}
    if not record['all_identical_to_archive']:
        raise SystemExit('A .pyc file differs from the archive or is not in it; investigate before any evaluation')
    write_json(out, record)
    print(json.dumps({k: v for k, v in record.items() if k != 'files'}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
