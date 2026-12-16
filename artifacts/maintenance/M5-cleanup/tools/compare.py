"""Usage: compare.py BEFORE_ROOT AFTER_ROOT OUTPUT_JSON. Compare two run_all.sh output roots: exit codes, output files, stdout, test results."""
import json, re, sys
from pathlib import Path
B, A = Path(sys.argv[1]), Path(sys.argv[2])
report = {'runs': {}, 'files': {}, 'all_identical': True}
def norm(text, root):
    return text.replace(str(root), '<ROOT>')
runs = sorted(p.stem for p in B.glob('*.exit'))
for r in runs:
    eb, ea = (B / f'{r}.exit').read_text().strip(), (A / f'{r}.exit').read_text().strip() if (A / f'{r}.exit').exists() else None
    item = {'exit_before': eb, 'exit_after': ea, 'exit_same': eb == ea}
    if r == 'tests':
        def results(p):
            lines = (p / 'tests.stderr').read_text().splitlines()
            ids = sorted(l for l in lines if re.search(r' \.\.\. (ok|skipped.*|FAIL|ERROR)$', l))
            ran = [l for l in lines if l.startswith('Ran ')]
            return ids, re.sub(r' in [0-9.]+s', '', ran[-1]) if ran else None, lines[-1]
        ib, rb, lb = results(B); ia, ra, la = results(A)
        item.update(tests_same=(ib == ia and rb == ra and lb == la), ran_before=rb, ran_after=ra, last_before=lb, last_after=la,
                    only_before=[x for x in ib if x not in ia][:10], only_after=[x for x in ia if x not in ib][:10])
    else:
        sb, sa = norm((B / f'{r}.stdout').read_text(), B), norm((A / f'{r}.stdout').read_text(), A)
        item['stdout_same'] = sb == sa
        lastb = [l for l in (B / f'{r}.stderr').read_text().splitlines() if l.strip()][-1:]
        lasta = [l for l in (A / f'{r}.stderr').read_text().splitlines() if l.strip()][-1:]
        item['stderr_last_line_same'] = lastb == lasta
    ok = all(v for k, v in item.items() if k.endswith('_same'))
    item['identical'] = ok
    report['all_identical'] &= ok
    report['runs'][r] = item
for pb in sorted(p for p in B.rglob('*') if p.is_file()):
    rel = pb.relative_to(B)
    top = rel.parts[0]
    if len(rel.parts) == 1 or top in ('tree',):
        continue
    pa = A / rel
    if not pa.exists():
        report['files'][str(rel)] = 'MISSING_AFTER'; report['all_identical'] = False; continue
    if pb.read_bytes() == pa.read_bytes():
        report['files'][str(rel)] = 'BYTE_IDENTICAL'; continue
    tb, ta = norm(pb.read_text(errors='replace'), B), norm(pa.read_text(errors='replace'), A)
    if tb == ta:
        report['files'][str(rel)] = 'IDENTICAL_AFTER_PATH_NORMALIZATION'; continue
    try:
        jb, ja = json.loads(tb), json.loads(ta)
        if json.dumps(jb, sort_keys=True) == json.dumps(ja, sort_keys=True):
            report['files'][str(rel)] = 'JSON_IDENTICAL_AFTER_KEY_SORT'; continue
    except Exception:
        pass
    report['files'][str(rel)] = 'DIFFERENT'; report['all_identical'] = False
extra = sorted(str(p.relative_to(A)) for p in A.rglob('*') if p.is_file() and len(p.relative_to(A).parts) > 1
               and not (B / p.relative_to(A)).exists())
report['only_after'] = extra
if extra: report['all_identical'] = False
counts = {}
for v in report['files'].values(): counts[v] = counts.get(v, 0) + 1
report['file_status_counts'] = counts
json.dump(report, open(sys.argv[3], 'w'), indent=1)
print(json.dumps({'all_identical': report['all_identical'], 'file_status_counts': counts, 'only_after': extra,
                  'runs_not_identical': [r for r, v in report['runs'].items() if not v['identical']]}, indent=1))
