"""Re-run the E1 verifier controls under the v2 verifier (E6S; no model calls).

Five unmodified references, ten semantic mutants, and three syntax/schema controls: the same 18 candidate policies
as E1, asserted byte-identical to the saved E1 policy files. Refuses to overwrite the experiment directory.
"""
import json
from pathlib import Path
import sys

from harness_lab.backend import write_json
from harness_lab.env_v2 import DATA_MANIFEST, REPO, RUNTIME, VERIFIER, load, require_v2_environment
from harness_lab.verifier_v2 import VerifierV2

EXPERIMENT_ID = 'E6S-20261126-v2-sanity'
E1 = REPO / 'artifacts/experiments/E1-20261110-sanity'
# Identical to scripts/archive/sanity.py.
CHANGES = [
    ("context.mfaUsed == false", "false", "Remove the MFA prohibition"),
    (" &&\n  resource.hasVersionLock == true", "", "Remove the document version-lock requirement"),
    ("(context.onCorporateVpn || principal.clearance >= resource.piiLevel)", "true", "Remove the VPN/clearance gate"),
    ("principal.authorityTier >= resource.amountTier", "true", "Remove the approval authority threshold"),
    ("principal != resource.inventor", "true", "Remove examiner-inventor recusal"),
]


def main():
    env = require_v2_environment()
    base = REPO / 'artifacts/experiments' / EXPERIMENT_ID
    if base.exists():
        raise SystemExit('Refusing to overwrite ' + str(base))
    manifest = load(DATA_MANIFEST)
    verifier = VerifierV2(load(VERIFIER), manifest, load(RUNTIME)['raw_root'])
    e1 = {r['variant'] + str(i): r for i, r in enumerate(json.loads((E1 / 'results.json').read_text()))}
    e1_by_task = {}
    for r in json.loads((E1 / 'results.json').read_text()):
        e1_by_task[Path(r['raw_directory']).name] = r
    base.mkdir(parents=True)
    write_json(base / 'config.json', {'verifier': load(VERIFIER), 'verifier_version': verifier.version, 'planned': 18,
                                      'python': env, 'model_calls': 0, 'source': 'scripts/sanity_v2.py (same controls as E1)'})
    results = []
    for index, record in enumerate(manifest['records'][:5]):
        policy = (verifier.folder(record['id']) / 'candidate.cedar').read_text()
        old, new, label = CHANGES[index]
        assert old in policy
        variants = [('reference', policy, 'PASS', 'Unmodified upstream candidate'),
                    ('overgrant', policy.replace(old, new, 1), 'SEMANTIC_FAIL', label),
                    ('overdeny', 'forbid(principal, action, resource);', 'SEMANTIC_FAIL', 'Deny every request, including required permissions')]
        if index < 2:
            variants.append(('syntax', 'permit (principal action resource) when { ;', 'SYNTAX_FAIL', 'Malformed policy grammar'))
        if index == 2:
            variants.append(('schema', 'permit(principal is User, action, resource) when { principal.nonexistentAttribute == true };',
                             'SCHEMA_FAIL', 'Read an undeclared attribute'))
        for name, candidate, expected, description in variants:
            task = f'{index:02}-{name}'
            saved_policy = (E1 / task / 'policy.cedar').read_text()
            assert saved_policy == candidate, 'candidate differs from E1 for ' + task
            result = verifier.score(record['id'], candidate, base / task, EXPERIMENT_ID, task, 'a1')
            (base / task / 'policy.cedar').write_text(candidate)
            old_result = json.loads((E1 / task / 'score.json').read_text())
            comparison = {'e1_status': old_result['status'], 'same_status_as_e1': result['status'] == old_result['status'],
                          'same_check_statuses_as_e1': [c['status'] for c in result['checks']] == [c['status'] for c in old_result['checks']]}
            results.append({**result, 'variant': name, 'expected': expected, 'modification': description,
                            'expectation_met': result['status'] == expected, **comparison})
            print(json.dumps({'task': task, 'status': result['status'], 'expected': expected}), flush=True)
    write_json(base / 'results.json', results)
    metrics = {'completed': len(results), 'planned': 18, 'expectations_met': sum(r['expectation_met'] for r in results),
               'reference_pass': sum(r['variant'] == 'reference' and r['status'] == 'PASS' for r in results),
               'semantic_mutations_detected': sum(r['variant'] in {'overgrant', 'overdeny'} and r['status'] == 'SEMANTIC_FAIL' for r in results),
               'grammar_schema_controls_classified': sum(r['variant'] in {'syntax', 'schema'} and r['expectation_met'] for r in results),
               'same_status_as_e1': sum(r['same_status_as_e1'] for r in results),
               'same_check_statuses_as_e1': sum(r['same_check_statuses_as_e1'] for r in results),
               'unresolved': sum(r['status'] == 'EVALUATION_UNRESOLVED' for r in results),
               'distinct_log_directories': len({r['raw_directory'] for r in results}), 'model_calls': 0}
    write_json(base / 'metrics.json', metrics)
    print(json.dumps(metrics, indent=2))
    return 0 if metrics['expectations_met'] == 18 and metrics['same_status_as_e1'] == 18 else 2


if __name__ == '__main__':
    sys.exit(main())
