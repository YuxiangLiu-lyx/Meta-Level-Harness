"""Relative markdown links in the given files must resolve (anchors ignored, URLs skipped)."""
import re, sys
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')
bad = []
for f in sys.argv[1:]:
    p = REPO / f
    for m in re.finditer(r'\[[^\]]*\]\(([^)\s]+)\)', p.read_text()):
        target = m.group(1).split('#')[0]
        if not target or re.match(r'[a-z]+:', target): continue
        if not (p.parent / target).exists(): bad.append(f'{f}: {m.group(1)}')
print('\n'.join(bad) if bad else f'all relative links resolve in {len(sys.argv) - 1} files')
