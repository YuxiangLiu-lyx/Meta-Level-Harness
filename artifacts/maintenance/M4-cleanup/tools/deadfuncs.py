import ast, re
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')
files = sorted([*REPO.glob('scripts/*.py'), *REPO.glob('src/harness_lab/*.py'), *REPO.glob('tests/*.py')])
alltext = {p: p.read_text() for p in files}
for p in files:
    if p.parent.name == 'tests': continue
    tree = ast.parse(alltext[p])
    for n in tree.body:
        names = []
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)): names = [n.name]
        elif isinstance(n, ast.Assign): names = [t.id for t in n.targets if isinstance(t, ast.Name)]
        for name in names:
            if name in ('main',) or name.startswith('__'): continue
            pat = re.compile(r'\b' + re.escape(name) + r'\b')
            own = len(pat.findall(alltext[p]))
            others = sum(len(pat.findall(t)) for q, t in alltext.items() if q != p)
            if own <= 1 and others == 0:
                print(f'{p.relative_to(REPO)}:{n.lineno}: {name} (defined, never referenced)')
