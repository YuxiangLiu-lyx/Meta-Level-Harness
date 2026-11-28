"""Scan every file in all reachable git history for held-out test content (zero model calls).

  scan_heldout_v2.py --output <repo-relative JSON> --evidence <absolute JSON path in the raw store>

G5 decision (2026-11-28), item 2. The scan answers: does any blob reachable from any ref (local branches,
remote-tracking branches, tags), or any commit message, contain held-out requirement text, schema text,
policy text (reference or model-generated), verification-plan content, or counterexample fragments?

**Scope.** The 150 opened test scenarios (`data/manifest_test_v2.json`, split option_A). The 225 unused
held-out scenarios stay closed: their content is not read, so it cannot be fingerprinted. Reference
policies and verification plans are read here only as scan fingerprints (evaluation-side code); nothing
enters any model input.

**Fingerprints.** For each kind, features are taken from the held-out sources. Every feature that also
occurs in any non-held-out source is dropped as not held-out-specific. The non-held-out sources are:

- the design and validation scenarios and their materials;
- the saved non-test model and verifier outputs, both v1 and v2.

The exclusions are pooled across kinds (revision r2).

| kind | held-out source | feature |
| --- | --- | --- |
| requirements | test requirements and intent.md | word 8-gram (lower case, [a-z0-9]+ tokens) |
| schema | test schemas | identifier 6-gram |
| reference_policy | test references/*.cedar and candidate.cedar | identifier 6-gram |
| verification_plan | test verification_plan.py | identifier 6-gram |
| check_name | test reference file names (= check names) | exact identifier |
| counterexample | E10 and E11 verifier output on test scenarios | identifier 6-gram |
| generated_policy | E10 and E11 model outputs on test scenarios | identifier 6-gram |
| identifier | test schemas, references, plans, counterexamples, generated policies | distinctive identifier (length >= 6, with '_' inside or camelCase), minus every token of any scenario ID |

**Matching.** Each blob is decoded as UTF-8 (with replacement). Its text, and every string value inside it
when it parses as JSON or JSON Lines, are tokenized the same way. Zip blobs are scanned member by member;
PDF blobs are scanned through their zlib-decompressed streams (partial: font-encoded text may not be
recoverable); other binary blobs are listed as unscanned.

**Outputs.** The repository report holds paths, commit IDs, kinds, and counts only, never matched text.
The evidence file (raw store, outside git) lists the matched features for inspection. Both refuse to overwrite.
"""
import argparse
from collections import defaultdict
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile
import zlib

from harness_lab.env_v2 import REPO, RUNTIME

PROSE = re.compile(r'[a-z0-9]+')
IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
CAMEL = re.compile(r'[a-z][A-Z]')
N_PROSE, N_CODE = 8, 6
KINDS = ('requirements', 'schema', 'reference_policy', 'verification_plan', 'check_name', 'counterexample',
         'generated_policy', 'identifier')
CODE_KINDS = ('schema', 'reference_policy', 'verification_plan', 'counterexample', 'generated_policy')


def prose_shingles(text):
    toks = PROSE.findall(text.lower())
    return {' '.join(toks[i:i + N_PROSE]) for i in range(len(toks) - N_PROSE + 1)}


def code_shingles(text):
    toks = IDENT.findall(text)
    return {' '.join(toks[i:i + N_CODE]) for i in range(len(toks) - N_CODE + 1)}


def distinctive(text):
    return {t for t in IDENT.findall(text) if len(t) >= 6 and ('_' in t.strip('_') or CAMEL.search(t))}


def id_tokens(ids):
    out = set()
    for i in ids:
        out.update(IDENT.findall(i))
        out.update(i.split('-'))
    return out


class Fingerprints:
    """kind -> {feature: set(scenario ids)} for the held-out side. The exclusions are pooled across kinds
    (revision r2): every non-held-out text adds its word 8-grams, identifier 6-grams, and all identifiers,
    whatever its kind, so a test feature that also occurs in, say, a validation intent.md is dropped from
    every kind, not only from 'requirements'."""

    def __init__(self):
        self.heldout = {k: defaultdict(set) for k in KINDS}
        self.pools = {'prose': set(), 'code': set(), 'ident': set()}

    def add(self, side, kind, text, scenario=None):
        """Adds the text and, when it parses as JSON or JSON Lines, its string values (revision r3), so that
        escaped and unescaped copies of the same content give the same features."""
        variants = [t for _, t in blob_texts(text.encode(), '')[0]] or [text]
        for variant in variants:
            self._add(side, kind, variant, scenario)

    def _add(self, side, kind, text, scenario):
        if side == 'heldout':
            feats = {'requirements': prose_shingles}.get(kind, code_shingles)(text) if kind != 'identifier' else distinctive(text)
            self.add_features(side, kind, feats, scenario)
        else:
            self.pools['prose'] |= prose_shingles(text)
            self.pools['code'] |= code_shingles(text)
            self.pools['ident'] |= set(IDENT.findall(text))

    def add_features(self, side, kind, feats, scenario=None):
        if side == 'heldout':
            for f in feats:
                self.heldout[kind][f].add(scenario)
        else:
            self.pools['ident'] |= set(feats)

    def final(self, allowed_tokens=()):
        out, stats = {}, {}
        for k in KINDS:
            if k == 'requirements':
                drop = self.pools['prose']
            elif k in CODE_KINDS:
                drop = self.pools['code']
            else:
                drop = self.pools['ident'] | set(allowed_tokens)
            out[k] = {f: s for f, s in self.heldout[k].items() if f not in drop}
            stats[k] = {'heldout_features': len(self.heldout[k]), 'dropped_as_non_heldout': len(self.heldout[k]) - len(out[k]),
                        'used': len(out[k])}
        return out, stats


def blob_texts(data, path):
    """[(label, text)] to scan for one blob, plus an 'unscanned' reason or None."""
    if data[:4] == b'PK\x03\x04':
        texts = []
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for name in z.namelist():
                    inner, reason = blob_texts(z.read(name), name)
                    texts += [(f'{name}!{label}', t) for label, t in inner]
        except zipfile.BadZipFile:
            return [], 'bad zip'
        return texts, None
    if data[:5] == b'%PDF-':
        texts = []
        for m in re.finditer(rb'stream\r?\n(.*?)\r?\nendstream', data, re.S):
            try:
                texts.append(('pdf-stream', zlib.decompress(m.group(1)).decode('latin-1')))
            except zlib.error:
                continue
        return texts, 'pdf (partial: decompressed streams only)'
    if b'\x00' in data[:8192]:
        return [], 'binary'
    text = data.decode('utf-8', errors='replace')
    texts = [('text', text)]
    strings = []
    try:
        collect_strings(json.loads(text), strings)
    except ValueError:
        for line in text.splitlines():
            try:
                collect_strings(json.loads(line), strings)
            except ValueError:
                pass
    if strings:
        texts.append(('json-strings', '\n'.join(strings)))
    return texts, None


def collect_strings(value, out):
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            out.append(k)
            collect_strings(v, out)
    elif isinstance(value, list):
        for v in value:
            collect_strings(v, out)


def match(texts, prints):
    """kind -> set(matched features)."""
    found = defaultdict(set)
    for _, text in texts:
        prose, code, idents = prose_shingles(text), code_shingles(text), set(IDENT.findall(text))
        found['requirements'] |= prose & prints['requirements'].keys()
        for k in CODE_KINDS:
            found[k] |= code & prints[k].keys()
        found['check_name'] |= idents & prints['check_name'].keys()
        found['identifier'] |= idents & prints['identifier'].keys()
    return {k: v for k, v in found.items() if v}


def git(repo, *args, data=None):
    return subprocess.run(['git', '-C', str(repo), *args], input=data, capture_output=True, check=True).stdout


def history(repo):
    """commits, {blob: set(paths)}, {commit: {path: blob}}, refs, pushed commits."""
    refs = dict(line.split(' ', 1)[::-1] for line in git(repo, 'for-each-ref', '--format=%(objectname) %(refname)').decode().splitlines())
    commits = git(repo, 'rev-list', '--all').decode().split()
    trees, blobs = {}, defaultdict(set)
    for c in commits:
        entries = {}
        for line in git(repo, 'ls-tree', '-r', '-z', c).split(b'\0'):
            if not line:
                continue
            meta, path = line.split(b'\t', 1)
            mode, kind, sha = meta.decode().split()
            if kind == 'blob':
                entries[path.decode()] = sha
                blobs[sha].add(path.decode())
        trees[c] = entries
    remote = [r for r in refs if r.startswith('refs/remotes/')]
    pushed = set(git(repo, 'rev-list', *remote).decode().split()) if remote else set()
    return commits, blobs, trees, refs, pushed


def read_blobs(repo, shas):
    proc = subprocess.run(['git', '-C', str(repo), 'cat-file', '--batch'], input=''.join(s + '\n' for s in shas).encode(),
                          capture_output=True, check=True)
    out, pos, data = {}, 0, proc.stdout
    for sha in shas:
        header_end = data.index(b'\n', pos)
        name, kind, size = data[pos:header_end].decode().split()
        start = header_end + 1
        out[sha] = data[start:start + int(size)]
        pos = start + int(size) + 1
    return out


def scan(repo, prints, chunk=500):
    commits, blobs, trees, refs, pushed = history(repo)
    head = git(repo, 'rev-parse', 'HEAD').decode().strip()
    findings, unscanned = defaultdict(lambda: {'kinds': defaultdict(set), 'blobs': set()}), defaultdict(set)
    shas = sorted(blobs)
    for i in range(0, len(shas), chunk):
        for sha, data in read_blobs(repo, shas[i:i + chunk]).items():
            texts, reason = blob_texts(data, next(iter(blobs[sha])))
            if reason:
                for p in blobs[sha]:
                    unscanned[p].add(reason)
            for kind, feats in match(texts, prints).items():
                for p in blobs[sha]:
                    findings[p]['kinds'][kind] |= feats
                    findings[p]['blobs'].add(sha)
    messages = {}
    for c in commits:
        found = match([('message', git(repo, 'log', '-1', '--format=%B', c).decode())], prints)
        if found:
            messages[c] = found
    return {'commits': commits, 'blobs': blobs, 'trees': trees, 'refs': refs, 'pushed': pushed, 'head': head,
            'findings': findings, 'unscanned': unscanned, 'messages': messages}


EXTRACTION_MARKER = 'data/manifest_test_v2.json'


def summarize(result, prints):
    """A matching blob is 'pre-extraction' when some commit predating the test extraction (a tree without
    data/manifest_test_v2.json) already holds it at that path. Test content was first opened at that
    extraction (after G2), so a pre-extraction blob cannot hold opened test content; its matches are
    overlaps with text shared across scenario families. A finding is 'pre_extraction_only' when every
    matching blob of the path is pre-extraction (revision r3)."""
    trees, pushed, head = result['trees'], result['pushed'], result['head']
    report, evidence = [], []
    for path, f in sorted(result['findings'].items()):
        in_commits = [c for c in result['commits'] if trees[c].get(path) in f['blobs']]
        pre = {b for b in f['blobs'] if any(trees[c].get(path) == b and EXTRACTION_MARKER not in trees[c] for c in result['commits'])}
        scenarios = set()
        for kind, feats in f['kinds'].items():
            for feat in feats:
                scenarios |= prints[kind][feat]
        row = {'path': path, 'kinds': {k: len(v) for k, v in sorted(f['kinds'].items())},
               'test_scenarios_implicated': len(scenarios), 'matching_blobs': len(f['blobs']),
               'commits': [c[:12] for c in in_commits], 'in_head': trees[head].get(path) in f['blobs'],
               'in_pushed_history': any(c in pushed for c in in_commits),
               'pre_extraction_only': pre == f['blobs']}
        report.append(row)
        evidence.append({**row, 'features': {k: sorted(v) for k, v in sorted(f['kinds'].items())}, 'scenarios': sorted(scenarios)})
    return report, evidence


def load_fingerprints(repo, raw_root):
    prints = Fingerprints()
    test = json.loads((repo / 'data/manifest_test_v2.json').read_text())
    test_ids = test['splits']['option_A']
    recs = test['records']
    recs = recs if isinstance(recs, dict) else {r['id']: r for r in recs}
    nonheld = []
    for manifest in ('data/manifest.json', 'data/manifest_v2.json'):
        m = json.loads((repo / manifest).read_text())
        rs = m['records']
        nonheld += list(rs.values()) if isinstance(rs, dict) else rs
    # Public inputs.
    for line in (repo / 'data/test_option_A.jsonl').read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            prints.add('heldout', 'requirements', r['requirements'], r['id'])
            prints.add('heldout', 'schema', r['schema'], r['id'])
            prints.add('heldout', 'identifier', r['schema'], r['id'])
    for name in ('design20', 'validation20', 'validation80', 'validation100'):
        for line in (repo / f'data/{name}.jsonl').read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                for kind in ('requirements', 'schema'):
                    prints.add('excluded', kind, r.get(kind, ''))
                prints.add('excluded', 'identifier', r.get('schema', ''))
    # Scenario materials.
    def materials(directory, side, sid):
        directory = Path(directory)
        for p in sorted(directory.rglob('*')):
            if not p.is_file():
                continue
            text = p.read_text(errors='replace')
            rel = p.relative_to(directory).as_posix()
            if rel == 'intent.md':
                prints.add(side, 'requirements', text, sid)
            elif rel.endswith('.cedarschema'):
                prints.add(side, 'schema', text, sid)
            elif rel.endswith('.cedar'):
                prints.add(side, 'reference_policy', text, sid)
                if rel.startswith('references/'):
                    prints.add_features(side, 'check_name', {Path(rel).stem}, sid)
            elif rel.endswith('.py'):
                prints.add(side, 'verification_plan', text, sid)
            else:
                continue
            prints.add(side, 'identifier', text, sid)
    for sid in test_ids:
        materials(raw_root / recs[sid]['scenario_directory_rel'], 'heldout', sid)
    for r in nonheld:
        rel = r.get('scenario_directory_rel')
        directory = raw_root / rel if rel else Path(r['scenario_directory'].replace(
            '/Users/liuyuxiang/Documents/USA/599/harness_experiment_raw', str(raw_root)))
        if directory.is_dir():
            materials(directory, 'excluded', None)
    # Saved model and verifier outputs.
    test_set = set(test_ids)

    def outputs(experiment, side):
        for p in sorted((raw_root / 'verifier_v2' / experiment).rglob('check-*.json')) if (raw_root / 'verifier_v2' / experiment).is_dir() else []:
            sid = scenario_of(p.relative_to(raw_root / 'verifier_v2' / experiment).parts[0], test_set)
            text = json.loads(p.read_text()).get('stdout') or ''
            prints.add(side, 'counterexample', text, sid)
            prints.add(side, 'identifier', text, sid)
        for p in sorted((raw_root / 'codex_v2' / experiment).rglob('final.txt')) if (raw_root / 'codex_v2' / experiment).is_dir() else []:
            sid = scenario_of(p.relative_to(raw_root / 'codex_v2' / experiment).parts[0], test_set)
            text = p.read_text(errors='replace')
            prints.add(side, 'generated_policy', text, sid)
            prints.add(side, 'identifier', text, sid)
    for experiment in ('E10-20261126-test', 'E11-20261127-mechanism'):
        outputs(experiment, 'heldout')
    for experiment in ('E6S-20261126-v2-sanity', 'E7S-20261126-v2-smoke', 'E7-20261126-construction', 'E8-20261126-validation100',
                       'E9-20261126-compression', 'E9V-20261126-compression-validation100'):
        outputs(experiment, 'excluded')
    # v1 raw outputs (E0-E5; design and validation scenarios only).
    for p in sorted((raw_root / 'codex').rglob('final.txt')):
        prints.add('excluded', 'generated_policy', p.read_text(errors='replace'))
    for p in sorted((raw_root / 'verifier').rglob('check-*.json')):
        prints.add('excluded', 'counterexample', json.loads(p.read_text()).get('stdout') or '')
    all_ids = set(test_ids) | {r['id'] for r in nonheld} | set(json.loads((repo / 'data/manifest.json').read_text()).get('heldout_ids', []))
    return prints, id_tokens(all_ids), test_ids


def scenario_of(task, test_set):
    for sid in test_set:
        if task.endswith(sid):
            return sid
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', required=True)
    parser.add_argument('--evidence', required=True)
    args = parser.parse_args()
    out, ev = REPO / args.output, Path(args.evidence)
    if out.exists() or ev.exists():
        parser.error('Output or evidence exists; choose new paths')
    if REPO in ev.resolve().parents:
        parser.error('The evidence file must be outside the repository')
    raw_root = Path(json.loads((REPO / RUNTIME).read_text())['raw_root'])
    prints, allowed, test_ids = load_fingerprints(REPO, raw_root)
    final, stats = prints.final(allowed)
    result = scan(REPO, final)
    report, evidence = summarize(result, final)
    common = {'scan': 'held-out test content in all reachable git history (G5 decision item 2; zero calls)',
              'scope': {'test_scenarios_fingerprinted': len(test_ids),
                        'not_fingerprinted': 'the 225 unused held-out scenarios (closed; not read)'},
              'history': {'refs': result['refs'], 'commits': len(result['commits']), 'blobs': len(result['blobs']),
                          'pushed_commits': len(result['pushed']), 'head': result['head']},
              'fingerprints': stats,
              'unscanned_or_partial': {p: sorted(r) for p, r in sorted(result['unscanned'].items())},
              'commit_messages_with_matches': {c[:12]: {k: len(v) for k, v in f.items()} for c, f in result['messages'].items()}}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({**common, 'findings': report, 'paths_with_findings': len(report)}, indent=2) + '\n')
    ev.parent.mkdir(parents=True, exist_ok=True)
    ev.write_text(json.dumps({**common, 'findings': evidence,
                              'commit_messages': {c: {k: sorted(v) for k, v in f.items()} for c, f in result['messages'].items()}},
                             indent=2) + '\n')
    print(json.dumps({'paths_with_findings': len(report), 'fingerprints': {k: v['used'] for k, v in stats.items()},
                      'commit_messages_with_matches': len(result['messages'])}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
