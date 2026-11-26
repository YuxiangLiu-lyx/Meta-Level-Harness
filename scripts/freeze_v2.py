"""Protocol v2 freezes: freeze JSON plus snapshot zip; never overwrites.

  freeze_v2.py                                            # E6 Phase 0 freeze (freeze.json, snapshot.zip)
  freeze_v2.py --experiment E6-20261126-v2-infra --name freeze-g0 --kind g0-amendment
  freeze_v2.py --experiment E7-<date>-construction --kind construction    # Phase 1 experiments: freeze.json

Every freeze covers all v2 code, scripts, tests, configs, data, harnesses (v1 and v2),
the protocol, agent rules, and E6 preregistration records, plus the experiment's own
plan/spec files. Phase 1 scripts check `<experiment>/freeze.json` before every call.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import zipfile

from harness_lab.backend import digest
from harness_lab.construction_v2 import COMPRESSION_INSTRUCTION_SHA256
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import check_freeze, create_freeze

E6 = Path('artifacts/experiments/E6-20261126-v2-infra')


def common_files():
    names = [*Path('src/harness_lab').glob('*.py'), *Path('scripts').glob('*.py'), Path('scripts/launch_v2.sh'),
             *Path('tests').glob('*.py'), *Path('configs').glob('*.json'), Path('configs/public_instructions.txt'),
             *Path('data').glob('*.json'), *Path('data').glob('*.jsonl'), Path('artifacts/design_packet.json'),
             *Path('artifacts/harnesses').glob('*.json'), *Path('artifacts/harnesses_v2').glob('*.json'),
             Path('docs/RESEARCH_PROTOCOL.md'), Path('AGENTS.md'), E6 / 'environment.json', E6 / 'data_preparation.json',
             *(E6 / 'preregistered_specs').glob('*.json')]
    for optional in [Path('CLAUDE.md'), Path('docs/agent_tasks/PROMPT_v2_experiments.md'), E6 / 'g0_decisions.json']:
        if optional.exists():
            names.append(optional)
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', default=str(E6.name))
    parser.add_argument('--name', default='freeze')
    parser.add_argument('--kind', default='phase0')
    args = parser.parse_args()
    env = require_v2_environment()
    base = Path('artifacts/experiments') / args.experiment
    freeze = REPO / base / f'{args.name}.json'
    snapshot = REPO / base / ('snapshot.zip' if args.name == 'freeze' else f'snapshot-{args.name.removeprefix("freeze-")}.zip')
    if freeze.exists() or snapshot.exists():
        raise SystemExit('Freeze or snapshot exists; never overwrite')
    own = [p for p in [base / 'plan.json', base / 'spec.json'] if (REPO / p).exists()]
    files = sorted(set(common_files() + own))
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True, cwd=REPO).stdout.strip()
    dirty = bool(subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True, cwd=REPO).stdout.strip())
    samples = json.loads((REPO / 'data/test_samples_v2.json').read_text())
    prep = json.loads((REPO / E6 / 'data_preparation.json').read_text())
    metadata = {
        'protocol': 'v2', 'experiment_id': args.experiment, 'kind': args.kind, 'python': env,
        'git_head_at_freeze': head, 'working_tree_dirty': dirty, 'file_hashes_are_authoritative': True,
        'attempt_cap': 4500, 'ledger': 'artifacts/task_ledger_v2.jsonl',
        'validation80_ids_sha256': prep['validation80_ids_sha256'], 'validation100_ids_sha256': prep['validation100_ids_sha256'],
        'test_sample_ids_sha256': {k: samples[k]['ids_sha256'] for k in ['option_A', 'option_A_fallback_120', 'option_B']},
        'decision_rule': 'sigma_h point estimate >= 4 pp -> Option A, else Option B',
        'seeds': {'grouping': 20261110, 'test_sample': 20261126, 'analysis': 20261126,
                  'order': {'E8': 2026112608, 'E9V': 2026112609, 'E10': 2026112610}},
        'compression_instruction_sha256': COMPRESSION_INSTRUCTION_SHA256 if (REPO / E6 / 'g0_decisions.json').exists() else None,
        'g0_approved': (REPO / E6 / 'g0_decisions.json').exists(),
        'own_files': [str(p) for p in own],
        'v1_modules_unchanged': {p: digest((REPO / p).read_bytes()) for p in
                                 ['src/harness_lab/backend.py', 'src/harness_lab/protocol.py', 'src/harness_lab/verifier.py']},
    }
    create_freeze(freeze, files, metadata)
    with zipfile.ZipFile(snapshot, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for name in json.loads(freeze.read_text())['files']:
            z.write(name, name)
    frozen = check_freeze(freeze)
    print(json.dumps({'freeze': str(freeze.relative_to(REPO)), 'files': len(frozen['files']),
                      'freeze_sha256': frozen['freeze_sha256'], 'snapshot_sha256': digest(snapshot.read_bytes())}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
