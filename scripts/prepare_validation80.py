"""Protocol v2: derive validation80 by extending the original grouped selection.

Reproduces the original grouping and shuffled group order (seed 20261110) and asserts
that it re-derives design20 and validation20 exactly, including their public input
bytes and material hashes. Shuffled groups 41-120 then contribute one scenario each,
drawn by continuing the same RNG stream. Only those 80 non-held-out scenario
directories are extracted, into a new raw-store directory. Existing splits, manifests,
and extracted scenarios are never overwritten. Held-out scenarios are used by ID only.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import tarfile

from harness_lab.backend import digest, write_json
from harness_lab.data_v2 import GROUPING_SEED, domain_of, material_hashes, public_record, select_extended, tier_of
from harness_lab.env_v2 import DATA_MANIFEST, REPO, RUNTIME, load, require_v2_environment
from harness_lab.raw_store import from_configs

EXPERIMENT = 'artifacts/experiments/E6-20261126-v2-infra'
NEW_SCENARIO_DIR = 'selected_scenarios_v2'


def line(record):
    return json.dumps(record, ensure_ascii=True) + '\n'


def family_of(scenario_id):
    return scenario_id.rsplit('-', 2)[0]


def main():
    env = require_v2_environment()
    raw = Path(load(RUNTIME)['raw_root'])
    store = from_configs(REPO)
    v1 = load('data/manifest.json')
    targets = [REPO / 'data/validation80.jsonl', REPO / 'data/validation100.jsonl', REPO / DATA_MANIFEST,
               raw / NEW_SCENARIO_DIR, REPO / EXPERIMENT / 'data_preparation.json']
    existing = [str(t) for t in targets if t.exists()]
    if existing:
        raise SystemExit('Refusing to overwrite existing outputs: ' + ', '.join(existing))

    splits_path = raw / 'raise/data/splits/v2/splits.jsonl'
    archive_path = raw / 'raise/data/cedarforge-scenarios.tar.gz'
    assert digest(splits_path.read_bytes()) == v1['upstream_split_manifest_sha256'], 'split metadata changed'
    assert digest(archive_path.read_bytes()) == v1['archive_sha256'], 'scenario archive changed'
    rows = [json.loads(s) for s in splits_path.read_text().splitlines()]
    selected, ordered, heldout, pool = select_extended(rows, 120, GROUPING_SEED)

    # 1. Exact re-derivation of the original selections and counts.
    assert dict(Counter(r['split'] for r in rows)) == v1['published_counts']
    assert len(pool) == v1['eligible_scenarios'] and len(ordered) == v1['eligible_groups']
    assert sorted(heldout) == v1['heldout_ids']
    assert [r['id'] for r in selected[:40]] == [r['id'] for r in v1['records']]
    assert [r['split'] for r in v1['records']] == ['design20'] * 20 + ['validation20'] * 20
    for split in ['design20', 'validation20']:
        lines = (REPO / 'data' / (split + '.jsonl')).read_text().splitlines(keepends=True)
        records = [r for r in v1['records'] if r['split'] == split]
        assert len(lines) == len(records) == 20
        for text, record in zip(lines, records):
            folder = store.resolve(record['scenario_directory'])
            public = public_record(folder, record['id'])
            assert line(public) == text, 'public input bytes differ for ' + record['id']
            assert digest(public) == record['input_sha256']
            assert material_hashes(folder) == record['files'], 'material hashes differ for ' + record['id']

    # 2. validation80: shuffled groups 41-120, one scenario each.
    v80 = selected[40:120]
    ids40 = {r['id'] for r in selected[:40]}
    ids80 = [r['id'] for r in v80]
    assert len(set(ids80)) == 80
    assert ids40.isdisjoint(ids80) and heldout.isdisjoint(ids80) and heldout.isdisjoint(ids40)
    heldout_signatures = {r['sig'] for r in rows if r['id'] in heldout}
    assert all(r['sig'] not in heldout_signatures for r in v80)
    assert {r['family'] for r in selected[:40]}.isdisjoint(r['family'] for r in v80)
    assert len({r['family'] for r in v80}) == 80 and len({r['sig'] for r in v80}) == 80
    group_of = {r['id']: k + 1 for k, group in enumerate(ordered) for r in group}
    assert [group_of[i] for i in ids80] == list(range(41, 121))

    # 3. Extract exactly these 80 non-held-out scenarios into a new directory.
    scenario_root = raw / NEW_SCENARIO_DIR
    wanted = set(ids80)
    with tarfile.open(archive_path) as archive:
        members = [m for m in archive.getmembers() if any(s in wanted for s in Path(m.name).parts)]
        assert not any(s in heldout for m in members for s in Path(m.name).parts)
        scenario_root.mkdir()
        archive.extractall(scenario_root, members=members, filter='data')

    records = []
    for k, row in enumerate(selected):
        split = 'design20' if k < 20 else 'validation20' if k < 40 else 'validation80'
        if k < 40:
            original = v1['records'][k]
            folder = store.resolve(original['scenario_directory'])
            files, input_sha = original['files'], original['input_sha256']
        else:
            folder = next(p for p in scenario_root.rglob(row['id']) if p.is_dir())
            files = material_hashes(folder)
            input_sha = digest(public_record(folder, row['id']))
        records.append({**row, 'upstream_split': row['split'], 'split': split, 'shuffled_group': k + 1,
                        'group_size': len(ordered[k]), 'domain_from_id': domain_of(row['id']), 'tier_from_id': tier_of(row['id']),
                        'scenario_directory_rel': folder.relative_to(raw).as_posix(), 'input_sha256': input_sha, 'files': files})
    v80_public = [public_record(raw / r['scenario_directory_rel'], r['id']) for r in records[40:]]
    assert [digest(p) for p in v80_public] == [r['input_sha256'] for r in records[40:]]

    v80_text = ''.join(line(p) for p in v80_public)
    v100_text = (REPO / 'data/validation20.jsonl').read_text() + v80_text
    (REPO / 'data/validation80.jsonl').write_text(v80_text)
    (REPO / 'data/validation100.jsonl').write_text(v100_text)

    heldout_families = {family_of(i) for i in heldout}
    diagnostics = {
        'heldout_family_overlap_by_id': {
            'note': 'Families derived from IDs only. The upstream held-out split excludes shared normalized signatures from '
                    'the pool but not shared families, so development scenarios can share a family with held-out IDs.',
            'design20_families_in_heldout': sum(family_of(r['id']) in heldout_families for r in records[:20]),
            'validation20_families_in_heldout': sum(family_of(r['id']) in heldout_families for r in records[20:40]),
            'validation80_families_in_heldout': sum(family_of(r['id']) in heldout_families for r in records[40:]),
            'heldout_ids_whose_family_is_in_design20': sum(family_of(i) in {family_of(r['id']) for r in records[:20]} for i in heldout),
            'heldout_ids_whose_family_is_in_validation100': sum(family_of(i) in {family_of(r['id']) for r in records[20:]} for i in heldout),
            'heldout_distinct_families': len(heldout_families)},
        'validation80_domains': dict(sorted(Counter(r['domain_from_id'] for r in records[40:]).items())),
        'validation80_tiers': dict(sorted(Counter(r['tier_from_id'] for r in records[40:]).items())),
    }
    manifest = {
        'version': 'v2', 'upstream_commit': v1['upstream_commit'], 'source_manifest': 'data/manifest.json',
        'source_manifest_sha256': digest((REPO / 'data/manifest.json').read_bytes()),
        'selection': {'seed': GROUPING_SEED, 'rng': 'Python random.Random (MT19937)',
                      'procedure': 'scripts/prepare_data.py grouping and shuffle of all eligible groups; one rng.choice per '
                                   'shuffled group in order for groups 1-120 (groups 1-40 reproduce design20/validation20; '
                                   'groups 41-120 continue the same stream to form validation80)',
                      'groups_available': len(ordered), 'groups_used': 120},
        'splits': {'design20': [r['id'] for r in records[:20]], 'validation20': [r['id'] for r in records[20:40]],
                   'validation80': ids80, 'validation100': [r['id'] for r in records[20:]]},
        'heldout_ids_source': 'data/manifest.json heldout_ids (375 IDs; content not extracted, opened, or evaluated)',
        'paths': 'scenario_directory_rel is relative to raw_root in configs/runtime_v2.json',
        'diagnostics': diagnostics, 'records': records}
    write_json(REPO / DATA_MANIFEST, manifest)
    summary = {
        'python': env, 'validation80_ids_sha256': digest(ids80), 'validation100_ids_sha256': digest(manifest['splits']['validation100']),
        'files_sha256': {rel: digest((REPO / rel).read_bytes()) for rel in ['data/validation80.jsonl', 'data/validation100.jsonl', DATA_MANIFEST]},
        'extracted_members': len(members), 'extracted_scenarios': 80, 'raw_directory': NEW_SCENARIO_DIR,
        'design20_validation20_rederived': True, 'diagnostics': diagnostics}
    (REPO / EXPERIMENT).mkdir(parents=True, exist_ok=True)
    write_json(REPO / EXPERIMENT / 'data_preparation.json', summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    sys.exit(main())
