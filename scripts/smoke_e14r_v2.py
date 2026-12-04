"""One smoke call before E14R, to confirm the 429 rate limit has passed (counted in the v2 ledger).

  smoke_e14r_v2.py --experiment E14RS-20261203-smoke --run-freeze artifacts/experiments/E14R-20261203-direct8/freeze.json

Refuses unless the E14R run freeze checks and the CLI binary still has the E0 hash. Sends the E0 diagnostic prompt
smoke-01 once, with no retry of any kind, so a 429 shows directly. Passes only when the attempt is COMPLETED with no
tool event. Writes <experiment>/smoke-01/ (the attempt) and <experiment>/result.json; never overwrites.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from harness_lab.backend import write_json
from harness_lab.backend_v2 import CodexBackendV2, rate_limited_429, stderr_of
from harness_lab.env_v2 import LEDGER, REPO, RUNTIME, load, require_v2_environment
from harness_lab.protocol import check_freeze

E0_ENVIRONMENT = 'artifacts/experiments/E0-20261110-preflight/environment.json'
TASK, PROMPT = 'smoke-01', 'Reply in English with exactly CONNECTED. Do not use tools.'  # E0 smoke-01


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    parser.add_argument('--run-freeze', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    if (base / 'result.json').exists() or (base / TASK).exists():
        raise SystemExit('Smoke output exists; never overwrite')
    frozen = check_freeze(REPO / args.run_freeze)
    runtime = load(RUNTIME)
    binary_sha = hashlib.sha256(Path(runtime['binary']).read_bytes()).hexdigest()
    if binary_sha != load(E0_ENVIRONMENT)['cli_sha256']:
        raise SystemExit('The CLI binary differs from E0; no call made')
    backend = CodexBackendV2(runtime, REPO / LEDGER)
    before = backend.attempts_used()
    result = backend.run(args.experiment, TASK, 'r01', 'a1', PROMPT, base / TASK)
    summary = {'experiment_id': args.experiment, 'run_freeze': args.run_freeze, 'run_freeze_sha256': frozen['freeze_sha256'],
               'binary_sha256': binary_sha, 'ledger_before': before, 'ledger_after': backend.attempts_used(),
               **{k: result.get(k) for k in ['task_id', 'attempt_id', 'status', 'tool_events', 'final_response',
                                             'elapsed_seconds', 'input_tokens', 'output_tokens', 'errors']},
               'rate_limited_429': rate_limited_429(result, stderr_of(result)),
               'passed': result['status'] == 'COMPLETED' and not result.get('tool_events')}
    base.mkdir(parents=True, exist_ok=True)
    write_json(base / 'result.json', summary)
    print(json.dumps({k: summary[k] for k in ['status', 'final_response', 'rate_limited_429', 'passed', 'ledger_after']}))
    return 0 if summary['passed'] else 3


if __name__ == '__main__':
    sys.exit(main())
