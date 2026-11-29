"""E13 (confirmatory): the frozen E11 subset rule, unchanged, applied to the 225 unused held-out scenarios (zero calls).

  e13_subset_v2.py --experiment E13-<date>-confirm

The user's G7 decision (2026-11-28), item 4d: "the frozen E11 rule exactly as it is, applied to the 225 scenarios;
list the number of hits; no modification".

- **The rule.** `e11_subset_rule_v2.apply`, imported unchanged. The script file must have the SHA-256 recorded in the
  E11 subset-rule freeze (`E11/freeze-subset-rule.json`, `d836476e…`), and its rule hash must equal the one in the E11
  subset output (`5efbf7f2…`). Otherwise the script refuses.
- **Input.** Only the `id` and `requirements` fields of `data/e13_unused225.jsonl`, which `prepare_e13_v2.py`
  writes after the freeze and the G8 approval. The ID set must equal the preregistered 225.
- **When.** After extraction and before the evaluation freeze. It reads no model output and no evaluation result.
  The E13 run freeze (`freeze-g8.json`) must check. The IDs come from `data/unused225_ids_v2.json`, checked against
  the preregistered `ids_sha256`.

Outputs (never overwritten):
- `<experiment>/subset/subset_rule_outputs.json`: IDs, flags, counts, and hashes, with no requirement text.
- `<experiment>/subset/subset_evidence_heldout.json`: the matched sentences and roles (held-out text; in .gitignore).
"""
import argparse
import json
from pathlib import Path
import sys

from build_e13_harnesses_v2 import RUN_FREEZE
import e11_subset_rule_v2 as rule
import e13_ids_v2 as ids_record
from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import check_freeze

RULE_SCRIPT = 'scripts/e11_subset_rule_v2.py'
FROZEN_SCRIPT_SHA256 = 'd836476e388550e7efa540a40c9266d6aac12bf7a7daceeaa4d690085a3a57b8'
FROZEN_RULE_SHA256 = '5efbf7f23b960880ebdc272e205b856174c6ad9278670bc36738ab55a2a4c67d'
E11_FREEZE = 'artifacts/experiments/E11-20261127-mechanism/freeze-subset-rule.json'
INPUTS = 'data/e13_unused225.jsonl'


def check_rule_unchanged(repo=REPO):
    recorded = json.loads((Path(repo) / E11_FREEZE).read_text())['files'][RULE_SCRIPT]
    current = digest((Path(repo) / RULE_SCRIPT).read_bytes())
    if not (recorded == current == FROZEN_SCRIPT_SHA256) or rule.RULE_SHA256 != FROZEN_RULE_SHA256:
        raise SystemExit('The E11 subset rule differs from its frozen version')
    return current


def preregistered_ids(base, repo=REPO):
    """The 225 IDs from the local record, checked against the preregistered hash (the committed files hold hashes only)."""
    record = json.loads((Path(repo) / ids_record.RECORD).read_text())
    prereg = json.loads((Path(base) / 'preregistration.json').read_text())
    if digest(record['ids']) != record['ids_sha256'] or record['ids_sha256'] != prereg['data']['ids_sha256']:
        raise SystemExit('The E13 ID record differs from the preregistered hash')
    return record['ids']


def run(rows, ids):
    if sorted(r['id'] for r in rows) != sorted(ids):
        raise SystemExit('The input scenario set differs from the preregistered 225 IDs')
    return rule.apply([{'id': r['id'], 'requirements': r['requirements']} for r in rows])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    frozen = check_freeze(base / RUN_FREEZE)
    script_sha = check_rule_unchanged()
    out = base / 'subset'
    if out.exists():
        raise SystemExit('subset/ exists; never overwrite')
    ids = preregistered_ids(base)
    rows = [json.loads(x) for x in (REPO / INPUTS).read_text().splitlines() if x.strip()]
    summary, evidence = run(rows, ids)
    meta = {'rule': 'E11 G4 amendment requirement-text subset rule, unchanged (G7 decision item 4d)',
            'status': 'CONFIRMATORY input; frozen in E11 and reused without modification',
            'e11_freeze': E11_FREEZE, 'script': RULE_SCRIPT, 'script_sha256': script_sha, 'rule_sha256': rule.RULE_SHA256,
            'e13_run_freeze_sha256': frozen['freeze_sha256'], 'input': INPUTS, 'input_sha256': digest((REPO / INPUTS).read_bytes()),
            'fields_read': ['id', 'requirements'], 'ids_sha256': digest(sorted(ids))}
    out.mkdir(parents=True)
    write_json(out / 'subset_rule_outputs.json', {**meta, **summary})
    write_json(out / 'subset_evidence_heldout.json', {**meta, 'note': 'Contains held-out requirement text; not committed.',
                                                      'per_scenario': evidence})
    print(json.dumps({'subset_size': summary['subset_size'], 'rest_size': summary['rest_size'],
                      'descriptive': summary['descriptive']}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
