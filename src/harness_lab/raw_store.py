"""Read-time resolution of recorded external raw-store paths after a store move.

Historical records keep the absolute raw-store paths that were true when they were
written. Those records are never rewritten. Readers that need the bytes map a
recorded path under a known former root to the same relative path under the
current root. Paths outside every known root are rejected instead of guessed.
Standard library only, so standalone scripts can import it.
"""
import json
from pathlib import Path, PurePosixPath


class RawStore:
    def __init__(self, current_root, recorded_roots=()):
        self.current_root = Path(current_root)
        if not self.current_root.is_absolute():
            raise ValueError('Current raw root must be absolute')
        self.recorded_roots = [PurePosixPath(r) for r in recorded_roots]
        if any(not r.is_absolute() for r in self.recorded_roots):
            raise ValueError('Recorded raw roots must be absolute')

    def relative(self, recorded_path):
        """Return the path relative to whichever known root contains it."""
        path = PurePosixPath(str(recorded_path))
        if not path.is_absolute() or '..' in path.parts:
            raise ValueError('Recorded raw path must be absolute and normalized: ' + str(recorded_path))
        for root in [PurePosixPath(self.current_root.as_posix()), *self.recorded_roots]:
            try:
                return path.relative_to(root)
            except ValueError:
                continue
        raise ValueError('Path is outside every known raw root: ' + str(recorded_path))

    def resolve(self, recorded_path):
        return self.current_root.joinpath(*self.relative(recorded_path).parts)


def from_configs(repo, current_config='configs/runtime_v2.json', recorded_configs=('configs/runtime.json',),
                 current_root=None):
    """Current root comes from an explicit argument or the current runtime config;
    former roots come from the historical runtime configs that wrote the records."""
    repo = Path(repo)
    recorded = [json.loads((repo / name).read_text())['raw_root'] for name in recorded_configs]
    current = current_root or json.loads((repo / current_config).read_text())['raw_root']
    return RawStore(current, recorded)
