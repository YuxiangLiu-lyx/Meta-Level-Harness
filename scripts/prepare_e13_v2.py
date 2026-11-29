"""E13 (confirmatory): extract exactly the 225 unused held-out scenarios, after the freeze and the G8 approval.

  prepare_e13_v2.py --experiment E13-<date>-confirm

The user's G7 decision (2026-11-28), item 4a: "extract only after the freeze". This script refuses unless

- the E13 run freeze `<experiment>/freeze-g8.json` (`build_e13_harnesses_v2.RUN_FREEZE`) checks;
- the user's G8 approval is recorded (`<experiment>/g8_decision.json`, `"approved": true`);
- the ID record `data/unused225_ids_v2.json` recomputes from `data/manifest.json` minus test150 and its `ids_sha256`
  equals the preregistered value in `<experiment>/preregistration.json`;
- the upstream split metadata and the scenario archive match the hashes in `data/manifest.json`;
- every chosen ID is a published held-out ID, and no output exists yet.

Steps (the same construction as `prepare_test_v2.py` for E10):

1. Extract only the chosen IDs' archive members into a new raw-store directory, `selected_scenarios_e13_v2/`. No
   other held-out scenario is extracted; the 150 test scenarios are not re-extracted.
2. Write the answer-free public inputs `data/e13_unused225.jsonl` (`id`, `requirements`, `schema`; the same
   `data_v2.public_record` as every split) and the data manifest `data/manifest_e13_v2.json`, with split `unused225`
   and material hashes. Both are held-out content and are listed in `.gitignore`.
3. Write `<experiment>/data_preparation.json` (counts and hashes only).

No scenario content is printed. Reference policies and verification plans stay in the raw store and are read only by
the verifier.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tarfile

from build_e13_harnesses_v2 import RUN_FREEZE
import e13_ids_v2 as ids_record
from harness_lab.backend import digest, write_json
from harness_lab.data_v2 import domain_of, material_hashes, public_record, tier_of
from harness_lab.env_v2 import REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import check_freeze

SCENARIO_DIR = 'selected_scenarios_e13_v2'
PUBLIC = 'data/e13_unused225.jsonl'
MANIFEST = 'data/manifest_e13_v2.json'
SPLIT = 'unused225'


def line(record):
    return json.dumps(record, ensure_ascii=True) + '\n'


def require_approval_and_ids(base, repo=REPO):
    """Checks before anything is opened; returns the ID list."""
    decision = base / 'g8_decision.json'
    if not decision.exists() or json.loads(decision.read_text()).get('approved') is not True:
        raise SystemExit('Extraction requires the user G8 approval (g8_decision.json with "approved": true)')
    written = json.loads((Path(repo) / ids_record.RECORD).read_text())
    manifest = json.loads((Path(repo) / 'data/manifest.json').read_text())
    samples = json.loads((Path(repo) / ids_record.SAMPLES).read_text())
    ids = ids_record.derive(manifest, samples)
    prereg = json.loads((base / 'preregistration.json').read_text())
    if written['ids'] != ids or digest(ids) != written['ids_sha256'] or written['ids_sha256'] != prereg['data']['ids_sha256']:
        raise SystemExit('The E13 ID list differs from the preregistered one')
    return ids


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    check_freeze(base / RUN_FREEZE)
    ids = require_approval_and_ids(base)
    raw = Path(load(RUNTIME)['raw_root'])
    targets = [REPO / PUBLIC, REPO / MANIFEST, raw / SCENARIO_DIR, base / 'data_preparation.json']
    existing = [str(t) for t in targets if t.exists()]
    if existing:
        raise SystemExit('Refusing to overwrite existing outputs: ' + ', '.join(existing))
    problems = ids_record.never_opened(ids, REPO, raw)
    if problems:
        raise SystemExit('Already opened: ' + '; '.join(problems))

    v1 = load('data/manifest.json')
    splits_path = raw / 'raise/data/splits/v2/splits.jsonl'
    archive_path = raw / 'raise/data/cedarforge-scenarios.tar.gz'
    assert digest(splits_path.read_bytes()) == v1['upstream_split_manifest_sha256'], 'split metadata changed'
    assert digest(archive_path.read_bytes()) == v1['archive_sha256'], 'scenario archive changed'
    rows = {r['id']: r for r in (json.loads(s) for s in splits_path.read_text().splitlines())}
    heldout = set(v1['heldout_ids'])
    wanted = set(ids)
    assert len(wanted) == len(ids) and wanted <= heldout, 'chosen IDs must be published held-out IDs'
    assert all(rows[i]['split'] == 'heldout' for i in ids)
    others = heldout - wanted

    scenario_root = raw / SCENARIO_DIR
    with tarfile.open(archive_path) as archive:
        members = [m for m in archive.getmembers() if any(s in wanted for s in Path(m.name).parts)]
        assert not any(s in others for m in members for s in Path(m.name).parts), 'an unchosen held-out scenario was selected'
        found = {s for m in members for s in Path(m.name).parts if s in wanted}
        assert found == wanted, f'{len(wanted - found)} chosen scenarios missing from the archive'
        scenario_root.mkdir()
        archive.extractall(scenario_root, members=members, filter='data')

    records, public_lines = [], []
    for sid in ids:
        folders = [p for p in scenario_root.rglob(sid) if p.is_dir()]
        assert len(folders) == 1, 'expected one directory for ' + sid
        folder = folders[0]
        public = public_record(folder, sid)
        public_lines.append(line(public))
        records.append({**rows[sid], 'upstream_split': rows[sid]['split'], 'split': SPLIT, 'domain_from_id': domain_of(sid),
                        'tier_from_id': tier_of(sid), 'scenario_directory_rel': folder.relative_to(raw).as_posix(),
                        'input_sha256': digest(public), 'files': material_hashes(folder)})
    extracted = sorted({p.relative_to(scenario_root).parts[1] for p in scenario_root.glob('*/*') if p.is_dir()})
    assert extracted == sorted(ids), 'extracted directories differ from the chosen IDs'

    (REPO / PUBLIC).write_text(''.join(public_lines))
    manifest = {
        'version': 'v2-e13', 'experiment_id': args.experiment, 'upstream_commit': v1['upstream_commit'],
        'source_manifest': 'data/manifest.json', 'source_manifest_sha256': digest((REPO / 'data/manifest.json').read_bytes()),
        'ids_record': ids_record.RECORD, 'ids_record_sha256': digest((REPO / ids_record.RECORD).read_bytes()),
        'splits': {SPLIT: ids}, 'ids_sha256': digest(ids),
        'heldout_extraction': {'chosen': len(ids), 'other_heldout_ids_extracted_or_opened': 0, 'published_heldout_total': len(heldout)},
        'paths': 'scenario_directory_rel is relative to raw_root in configs/runtime_v2.json', 'records': records}
    write_json(REPO / MANIFEST, manifest)
    summary = {
        'step': 'E13 held-out extraction after the freeze and the G8 approval', 'experiment_id': args.experiment,
        'split': SPLIT, 'ids': len(ids), 'ids_sha256': digest(ids),
        'run_freeze': RUN_FREEZE, 'run_freeze_sha256': json.loads((base / RUN_FREEZE).read_text())['freeze_sha256'],
        'archive_members_extracted': len(members), 'scenario_directory': SCENARIO_DIR,
        'other_heldout_ids_extracted_or_opened': 0,
        'domains': len({domain_of(i) for i in ids}), 'tiers': dict(sorted(Counter(str(tier_of(i)) for i in ids).items())),
        'files_sha256': {rel: digest((REPO / rel).read_bytes()) for rel in [PUBLIC, MANIFEST]},
        'material_files_total': sum(len(r['files']) for r in records)}
    write_json(base / 'data_preparation.json', summary)
    print(json.dumps({k: summary[k] for k in ('ids', 'ids_sha256', 'archive_members_extracted', 'material_files_total')}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
