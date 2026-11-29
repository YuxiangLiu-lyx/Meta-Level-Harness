"""E13 (confirmatory): the IDs of the 225 unused held-out scenarios (zero model calls; IDs only).

  e13_ids_v2.py            # write data/unused225_ids_v2.json (refuses to overwrite)
  e13_ids_v2.py --check    # recompute and compare with the written record

The user's G7 decision (2026-11-28), item 4a: the E13 scenarios are every published held-out ID in
`data/manifest.json` (`heldout_ids`, 375) minus the 150 test IDs already opened for E10-E12
(`data/test_samples_v2.json` option_A, ids_sha256 `7546291504af…`).

Only IDs are read. No scenario content, archive member, or scenario directory content is opened. The script also
checks, from directory names and public-input `id` fields only, that none of the 225 IDs has been extracted to the raw
store or appears in any public-input file of the repository.

The record holds the sorted IDs, their count, `ids_sha256` (= harness_lab.backend.digest of the list, the convention
of `data/test_samples_v2.json`), `ids_text_sha256` (one ID per line), the source hashes, and counts by domain and tier
(both read from the ID strings).
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from harness_lab.backend import digest, write_json
from harness_lab.data_v2 import domain_of, tier_of
from harness_lab.env_v2 import REPO, RUNTIME, load

RECORD = 'data/unused225_ids_v2.json'
SAMPLES = 'data/test_samples_v2.json'
TEST150_IDS_SHA256 = '7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe'
EXPECTED_COUNT = 225


def derive(manifest, samples):
    heldout = manifest['heldout_ids']
    test150 = samples['option_A']['ids']
    if digest(test150) != TEST150_IDS_SHA256 or samples['option_A']['ids_sha256'] != TEST150_IDS_SHA256:
        raise ValueError('test150 ID list differs from the opened option_A sample')
    if len(set(heldout)) != len(heldout) or not set(test150) <= set(heldout):
        raise ValueError('test150 is not a subset of the published held-out IDs')
    ids = sorted(set(heldout) - set(test150))
    if len(ids) != EXPECTED_COUNT:
        raise ValueError(f'expected {EXPECTED_COUNT} unused held-out IDs, got {len(ids)}')
    return ids


def never_opened(ids, repo, raw_root):
    """Problems if any ID appears as an extracted directory name or in a repository public-input file."""
    wanted, problems = set(ids), []
    for top in sorted(Path(raw_root).glob('selected_scenarios*')):
        names = {p.name for p in top.rglob('*') if p.is_dir()}
        if names & wanted:
            problems.append(f'{len(names & wanted)} IDs already extracted under {top.name}')
    for path in sorted(Path(repo, 'data').glob('*.jsonl')):
        seen = {json.loads(line)['id'] for line in path.read_text().splitlines() if line.strip()}
        if seen & wanted:
            problems.append(f'{len(seen & wanted)} IDs appear in {path.name}')
    return problems


def record(repo=REPO, raw_root=None):
    manifest = json.loads((Path(repo) / 'data/manifest.json').read_text())
    samples = json.loads((Path(repo) / SAMPLES).read_text())
    ids = derive(manifest, samples)
    raw_root = raw_root or load(RUNTIME)['raw_root']
    problems = never_opened(ids, repo, raw_root)
    if problems:
        raise SystemExit('Unused held-out IDs are not unopened: ' + '; '.join(problems))
    return {
        'record': 'E13 scenario IDs: published held-out IDs minus test150 (IDs only; G7 decision item 4a)',
        'source': 'data/manifest.json heldout_ids', 'source_sha256': digest((Path(repo) / 'data/manifest.json').read_bytes()),
        'heldout_ids_total': len(manifest['heldout_ids']), 'heldout_ids_sha256': digest(manifest['heldout_ids']),
        'minus': f'{SAMPLES} option_A (test150)', 'minus_ids_sha256': TEST150_IDS_SHA256,
        'heldout_content_opened': False,
        'checked_not_extracted': 'no ID is a directory name under <raw_root>/selected_scenarios*; no ID is in data/*.jsonl',
        'count': len(ids), 'ids_sha256': digest(ids), 'ids_text_sha256': digest(''.join(i + '\n' for i in ids).encode()),
        'domains': dict(sorted(Counter(domain_of(i) for i in ids).items())),
        'tiers': dict(sorted(Counter(str(tier_of(i)) for i in ids).items())),
        'ids': ids}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    out = REPO / RECORD
    if args.check:
        written = json.loads(out.read_text())
        fresh = record()
        same = {k: v for k, v in written.items() if k != 'source_sha256'} == {k: v for k, v in fresh.items() if k != 'source_sha256'}
        print(json.dumps({'matches': same, 'count': fresh['count'], 'ids_sha256': fresh['ids_sha256']}))
        return 0 if same else 1
    if out.exists():
        raise SystemExit(f'{RECORD} exists; never overwrite')
    value = record()
    write_json(out, value)
    print(json.dumps({k: value[k] for k in ('count', 'ids_sha256', 'ids_text_sha256', 'heldout_ids_sha256', 'domains', 'tiers')}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
