"""Protocol v2 Phase 2: extract exactly the frozen test sample's held-out scenarios (after G2).

  prepare_test_v2.py --experiment E10-<date>-test

Run only after the user approved the test configuration at G2 and the configuration
freeze `<experiment>/freeze-config.json` exists and checks. Steps:

1. Check the configuration: `<experiment>/g2_decision.json` approves the option named in
   `<experiment>/spec.json`; the spec's units, the test-ID hash, and every harness file
   hash equal `E8A/test_configuration_proposed.json`.
2. Check the upstream split metadata and scenario archive hashes against data/manifest.json,
   and that every chosen ID is a published held-out ID.
3. Extract only the chosen IDs' scenario directories into a new raw-store directory
   (`selected_scenarios_test_v2/`). No other held-out scenario is extracted or opened.
4. Write the answer-free public inputs (`data/test_<option>.jsonl`, same construction as
   every other split) and a separate data manifest (`data/manifest_test_v2.json`) with
   material hashes. Existing files, manifests, and directories are never overwritten.

No scenario content is printed. Reference policies and verification plans stay in the
raw store and are read only by the verifier.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tarfile

from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import harness_path
from harness_lab.data_v2 import domain_of, material_hashes, public_record, tier_of
from harness_lab.env_v2 import REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import check_freeze

PROPOSAL = 'artifacts/experiments/E8A-20261126-validation-analysis/test_configuration_proposed.json'
SCENARIO_DIR = 'selected_scenarios_test_v2'
TEST_MANIFEST = 'data/manifest_test_v2.json'


def line(record):
    return json.dumps(record, ensure_ascii=True) + '\n'


def check_configuration(base, spec, decision, proposal, samples):
    option = spec['test_option']
    if not decision.get('approved') or decision.get('option') != option:
        raise SystemExit('G2 decision does not approve ' + option)
    ids = samples[option]['ids']
    if digest(ids) != samples[option]['ids_sha256'] or samples[option]['ids_sha256'] != proposal['test_ids']['ids_sha256']:
        raise SystemExit('Test ID list differs from the proposed configuration')
    if proposal['option'] != option:
        raise SystemExit('Proposal option differs from the spec')
    units = [{'harness': u['harness'], 'generation_run': u['generation_run']} for u in proposal['harness_units']]
    if spec['unit_sets'] != [{'split': option, 'units': units}]:
        raise SystemExit('Spec units differ from the proposed configuration')
    for u in proposal['harness_units']:
        if digest((REPO / harness_path(u['harness'])).read_bytes()) != u['sha256']:
            raise SystemExit('Harness file differs from the proposed configuration: ' + u['harness'])
    return option, ids


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    check_freeze(base / 'freeze-config.json')
    spec = json.loads((base / 'spec.json').read_text())
    decision = json.loads((base / 'g2_decision.json').read_text())
    proposal = json.loads((REPO / PROPOSAL).read_text())
    samples = json.loads((REPO / 'data/test_samples_v2.json').read_text())
    option, ids = check_configuration(base, spec, decision, proposal, samples)
    public_rel = f'data/test_{option}.jsonl'
    if spec.get('data_manifest') != TEST_MANIFEST or spec.get('public_inputs') != [public_rel]:
        raise SystemExit('Spec data paths differ from this script')

    raw = Path(load(RUNTIME)['raw_root'])
    targets = [REPO / public_rel, REPO / TEST_MANIFEST, raw / SCENARIO_DIR, base / 'data_preparation.json']
    existing = [str(t) for t in targets if t.exists()]
    if existing:
        raise SystemExit('Refusing to overwrite existing outputs: ' + ', '.join(existing))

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
        records.append({**rows[sid], 'upstream_split': rows[sid]['split'], 'split': option, 'domain_from_id': domain_of(sid),
                        'tier_from_id': tier_of(sid), 'scenario_directory_rel': folder.relative_to(raw).as_posix(),
                        'input_sha256': digest(public), 'files': material_hashes(folder)})
    extracted = sorted({p.relative_to(scenario_root).parts[1] for p in scenario_root.glob('*/*') if p.is_dir()})
    assert extracted == sorted(ids), 'extracted directories differ from the chosen IDs'

    (REPO / public_rel).write_text(''.join(public_lines))
    manifest = {
        'version': 'v2-test', 'experiment_id': args.experiment, 'upstream_commit': v1['upstream_commit'],
        'source_manifest': 'data/manifest.json', 'source_manifest_sha256': digest((REPO / 'data/manifest.json').read_bytes()),
        'test_samples': 'data/test_samples_v2.json', 'test_samples_sha256': digest((REPO / 'data/test_samples_v2.json').read_bytes()),
        'splits': {option: ids}, 'ids_sha256': digest(ids),
        'heldout_extraction': {'chosen': len(ids), 'other_heldout_ids_extracted_or_opened': 0, 'published_heldout_total': len(heldout)},
        'paths': 'scenario_directory_rel is relative to raw_root in configs/runtime_v2.json', 'records': records}
    write_json(REPO / TEST_MANIFEST, manifest)
    summary = {
        'step': 'held-out extraction after G2 approval', 'experiment_id': args.experiment, 'option': option,
        'ids': len(ids), 'ids_sha256': digest(ids), 'configuration_freeze': (base / 'freeze-config.json').relative_to(REPO).as_posix(),
        'configuration_freeze_sha256': json.loads((base / 'freeze-config.json').read_text())['freeze_sha256'],
        'archive_members_extracted': len(members), 'scenario_directory': SCENARIO_DIR,
        'other_heldout_ids_extracted_or_opened': 0,
        'domains': len({domain_of(i) for i in ids}), 'tiers': dict(sorted(Counter(str(tier_of(i)) for i in ids).items())),
        'files_sha256': {rel: digest((REPO / rel).read_bytes()) for rel in [public_rel, TEST_MANIFEST]},
        'material_files_total': sum(len(r['files']) for r in records)}
    write_json(base / 'data_preparation.json', summary)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
