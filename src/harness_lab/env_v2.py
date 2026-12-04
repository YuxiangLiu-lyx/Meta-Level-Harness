"""Protocol v2 environment: pinned interpreter, config paths, and no bytecode in evidence.

The v1/v1.1 modules (backend.py, protocol.py, verifier.py) stay byte-identical so earlier freezes
and exports remain reproducible; v2 code imports their pure helpers instead of editing them.
"""
import json
import os
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
ENVIRONMENT = 'configs/environment_v2.json'
RUNTIME = 'configs/runtime_v2.json'
VERIFIER = 'configs/verifier_v2.json'
DATA_MANIFEST = 'data/manifest_v2.json'
LEDGER = 'artifacts/task_ledger_v2.jsonl'


def load(rel):
    return json.loads((REPO / rel).read_text())


def interpreter_status():
    env = load(ENVIRONMENT)
    pinned = Path(env['python']['path'])
    actual = Path(sys.executable)
    return {
        'pinned_path': str(pinned), 'pinned_version': env['python']['version'],
        'executable': str(actual), 'version': '.'.join(map(str, sys.version_info[:3])),
        'same_interpreter': pinned.exists() and os.path.realpath(actual) == os.path.realpath(pinned),
        'dont_write_bytecode': bool(sys.dont_write_bytecode),
    }


def require_v2_environment():
    """Refuse to run v2 code under any interpreter other than the pinned one.

    Also disables bytecode writing for the whole process, so no `__pycache__` lands next to
    evaluation materials even if a caller forgot `-B`.
    """
    sys.dont_write_bytecode = True
    status = interpreter_status()
    if not status['same_interpreter'] or status['version'] != status['pinned_version']:
        raise RuntimeError('Protocol v2 requires the pinned interpreter: ' + json.dumps(status))
    return status
