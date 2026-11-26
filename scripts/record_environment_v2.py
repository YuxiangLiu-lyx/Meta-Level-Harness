"""Protocol v2 item 1: record the unchanged experimental runtime and the pinned interpreter.

Runs only `codex --version` and `codex login status` from the configured binary (no model
call), with the same environment allowlist as the backend. Credentials are not read.
"""
import datetime
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys

from harness_lab.backend import write_json
from harness_lab.backend_v2 import CodexBackendV2
from harness_lab.env_v2 import LEDGER, REPO, RUNTIME, load, require_v2_environment

EXPERIMENT = REPO / 'artifacts/experiments/E6-20261126-v2-infra'


def run(command, env):
    done = subprocess.run(command, capture_output=True, text=True, timeout=60, env=env)
    return {'command': command[1:], 'returncode': done.returncode, 'stdout': done.stdout, 'stderr': done.stderr}


def main():
    interpreter = require_v2_environment()
    out = EXPERIMENT / 'environment.json'
    if out.exists():
        raise SystemExit('Refusing to overwrite ' + str(out))
    runtime = load(RUNTIME)
    v1 = load('configs/runtime.json')
    e0 = load('artifacts/experiments/E0-20261110-preflight/environment.json')
    env = CodexBackendV2(runtime, REPO / LEDGER).environment()
    binary = runtime['binary']
    version = run([binary, '--version'], env)
    login = run([binary, 'login', 'status'], env)
    unchanged = {k: v1[k] == runtime[k] for k in ['binary', 'requested_model', 'reasoning_effort', 'task_timeout_seconds',
                                                   'overrides', 'disabled_features', 'enabled_features', 'wrapper_retries',
                                                   'infrastructure_retry_limit']}
    record = {
        'recorded_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'client_date': '2026-11-26',
        'timezone': 'America/New_York', 'platform': platform.platform(),
        'python': interpreter, 'python_full_version': sys.version,
        'development_agent_change': 'The development agent (research engineer) changed from Codex to Claude Code on 2026-11-26. '
                                    'The experimental subject runtime (binary, model, effort, flags, timeout) is unchanged.',
        'binary': binary, 'binary_sha256': hashlib.sha256(Path(binary).read_bytes()).hexdigest(),
        'binary_sha256_E0': e0['cli_sha256'], 'cli_version': version['stdout'].strip(), 'cli_version_E0': e0['cli_version'],
        'login_status': (login['stdout'] + login['stderr']).strip(),
        'commands': [version, login],
        'runtime_fields_unchanged_from_v1_1': unchanged,
        'model_calls': 0,
    }
    record['binary_matches_E0'] = record['binary_sha256'] == record['binary_sha256_E0']
    record['version_matches_E0'] = record['cli_version'] == record['cli_version_E0']
    EXPERIMENT.mkdir(parents=True, exist_ok=True)
    write_json(out, record)
    print(json.dumps({k: record[k] for k in ['cli_version', 'login_status', 'binary_matches_E0', 'version_matches_E0',
                                             'runtime_fields_unchanged_from_v1_1']}, indent=2))
    ok = record['binary_matches_E0'] and record['version_matches_E0'] and all(unchanged.values()) and \
        version['returncode'] == 0 and login['returncode'] == 0
    return 0 if ok else 2


if __name__ == '__main__':
    sys.exit(main())
