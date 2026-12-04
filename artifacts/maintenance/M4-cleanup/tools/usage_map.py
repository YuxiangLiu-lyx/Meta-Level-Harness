"""Static usage map: module imports, function references, and textual mentions across the repository."""
import ast, json, re, subprocess, sys
from pathlib import Path
REPO = Path('/Users/liuyuxiang/developer/harness_experiment')
py = sorted([*REPO.glob('scripts/*.py'), *REPO.glob('src/harness_lab/*.py'), *REPO.glob('tests/*.py')])
modname = {}
for p in py:
    if p.parent.name == 'harness_lab':
        modname[p] = 'harness_lab.' + p.stem if p.stem != '__init__' else 'harness_lab'
    else:
        modname[p] = p.stem
by_name = {v: k for k, v in modname.items()}
imports = {}   # module -> set of imported modules
attr_uses = {} # (module, name) -> set of user modules
defs = {}
for p in py:
    tree = ast.parse(p.read_text())
    me = modname[p]
    imps = set()
    alias = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name in by_name:
                    imps.add(a.name); alias[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ''
            if node.level == 1:
                mod = 'harness_lab.' + mod if mod else 'harness_lab'
            if mod in by_name:
                imps.add(mod)
                for a in node.names:
                    attr_uses.setdefault((mod, a.name), set()).add(me)
            elif mod == 'harness_lab':
                for a in node.names:
                    full = 'harness_lab.' + a.name
                    if full in by_name:
                        imps.add(full); alias[a.asname or a.name] = full
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in alias:
            attr_uses.setdefault((alias[node.value.id], node.attr), set()).add(me)
    imports[me] = imps
    d = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            d.append(node.name)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name): d.append(t.id)
    defs[me] = d
# Within-module name references
local_refs = {}
for p in py:
    tree = ast.parse(p.read_text())
    names = [n.id for n in ast.walk(tree) if isinstance(n, ast.Name)] + [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)]
    local_refs[modname[p]] = names
imported_by = {}
for m, imps in imports.items():
    for i in imps: imported_by.setdefault(i, set()).add(m)
# Text mentions of script paths in non-python files (docs, reports, configs, freeze manifests, shell)
text_files = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard'], cwd=REPO, capture_output=True, text=True).stdout.split()
mentions = {}
for f in text_files:
    fp = REPO / f
    if fp.suffix in ('.py',) or not fp.is_file() or fp.stat().st_size > 5_000_000: continue
    try: txt = fp.read_text()
    except Exception: continue
    for m in re.findall(r'scripts/([A-Za-z0-9_]+)\.(?:py|sh)', txt):
        mentions.setdefault(m, set()).add(f)
out = {}
for p in py:
    me = modname[p]
    unused_defs = []
    for name in defs[me]:
        if name.startswith('__') or name in ('main',): continue
        internal = local_refs[me].count(name)
        external = sorted(attr_uses.get((me, name), ()))
        if internal == 0 and not external:
            unused_defs.append(name)
    out[str(p.relative_to(REPO))] = {
        'imported_by': sorted(imported_by.get(me, ())),
        'imports_repo_modules': sorted(imports[me]),
        'text_mentions': sorted(mentions.get(p.stem, ())) if p.parent.name == 'scripts' else None,
        'possibly_unused_top_level': unused_defs}
json.dump(out, open(sys.argv[1], 'w'), indent=1, sort_keys=True)
