"""Protocol v2: preregister both held-out test samples using IDs only.

Option B is all 375 published held-out IDs. Option A is 150 IDs stratified by domain
(the ID prefix) with seed 20261126. The G1 fallback (shrink Option A to 120 IDs) is
preregistered now as a stratified subsample of Option A with the same seed, so no later
choice is needed. No held-out content is extracted, opened, or evaluated.
"""
import json
import sys

from harness_lab.backend import digest, write_json
from harness_lab.data_v2 import TEST_SAMPLE_SEED, domain_of, stratified_sample, tier_of
from harness_lab.env_v2 import REPO, require_v2_environment

OUTPUT = 'data/test_samples_v2.json'


def describe(ids):
    return {'count': len(ids), 'ids_sha256': digest(ids), 'ids_text_sha256': digest(''.join(i + '\n' for i in ids).encode())}


def main():
    require_v2_environment()
    if (REPO / OUTPUT).exists():
        raise SystemExit('Refusing to overwrite ' + OUTPUT)
    manifest = json.loads((REPO / 'data/manifest.json').read_text())
    heldout = sorted(manifest['heldout_ids'])
    assert len(heldout) == len(set(heldout)) == 375 and manifest['heldout_content_opened'] is False
    option_b = heldout
    option_a, quota_a = stratified_sample(heldout, 150, TEST_SAMPLE_SEED)
    option_a120, quota_a120 = stratified_sample(option_a, 120, TEST_SAMPLE_SEED)
    assert set(option_a120) <= set(option_a) <= set(option_b)
    v2 = json.loads((REPO / 'data/manifest_v2.json').read_text())
    development = {r['id'] for r in v2['records']}
    assert development.isdisjoint(option_b)
    record = {
        'version': 'v2', 'source': 'data/manifest.json heldout_ids', 'source_sha256': digest((REPO / 'data/manifest.json').read_bytes()),
        'heldout_content_opened': False, 'stratum': 'domain = scenario ID prefix before the first hyphen',
        'seed': TEST_SAMPLE_SEED,
        'algorithm': 'harness_lab.data_v2.stratified_sample: quota floor(total*n_d/N) with exact fractions; remaining units to '
                     'largest fractional remainders, ties by a seeded shuffle of domain names; then rng.sample of sorted IDs '
                     'per domain in sorted domain order; final list sorted.',
        'decision_rule': 'sigma_h >= 4 pp (point estimate) -> Option A; otherwise Option B',
        'option_A': {**describe(option_a), 'quota_by_domain': quota_a, 'ids': option_a},
        'option_A_fallback_120': {**describe(option_a120), 'quota_by_domain': quota_a120,
                                  'derivation': 'stratified_sample(option_A, 120, seed 20261126); used only if the user invokes '
                                                'the G1 fallback order', 'ids': option_a120},
        'option_B': {**describe(option_b), 'ids': option_b},
        'tiers': {name: dict(sorted({str(t): sum(tier_of(i) == t for i in ids) for t in {tier_of(i) for i in ids}}.items()))
                  for name, ids in [('option_A', option_a), ('option_A_fallback_120', option_a120), ('option_B', option_b)]},
        'domains_total': len({domain_of(i) for i in heldout}),
    }
    write_json(REPO / OUTPUT, record)
    print(json.dumps({k: ({kk: vv for kk, vv in v.items() if kk not in ('ids', 'quota_by_domain')} if isinstance(v, dict) else v)
                      for k, v in record.items() if k.startswith('option')} | {'file_sha256': digest((REPO / OUTPUT).read_bytes())}, indent=2))


if __name__ == '__main__':
    sys.exit(main())
