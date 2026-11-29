"""Scan the files a commit would add or change (working tree) for held-out test content (zero model calls).

  scan_worktree_heldout_v2.py --output <repo-relative JSON> --evidence <absolute JSON path in the raw store>
                              [--extra-heldout-experiment ID ...] [--extra-excluded-construction ID ...]
                              [--extra-heldout-manifest MANIFEST --extra-heldout-inputs INPUTS]

`scan_heldout_v2.py` scans blobs reachable in git history. Files that are not committed yet are not in that history,
so this script applies the same fingerprints and the same matching (`load_fingerprints`, `Fingerprints.final`,
`blob_texts`, `match`) to the working-tree files that `git add -A` would stage: tracked files that are modified and
untracked files that git does not ignore. Ignored files are not scanned; they never enter git.

**Extra sources.** Experiments run after the history scan was written can be added:

- `--extra-heldout-experiment ID`: that experiment's saved model outputs (`codex_v2/<ID>/**/final.txt`) and verifier
  outputs (`verifier_v2/<ID>/**/check-*.json`) on test scenarios become held-out sources (kinds `generated_policy`
  and `counterexample`, plus `identifier`), exactly as E10 and E11 are in the history scan;
- `--extra-excluded-construction ID`: that experiment's construction outputs (tasks whose name matches no test
  scenario, e.g. `e12-d01-draft`) become non-held-out sources, so harness texts built from the design packet are not
  reported as held-out.
- `--extra-heldout-manifest M --extra-heldout-inputs I` (E13): the scenarios of another extracted held-out manifest
  (for E13, `data/manifest_e13_v2.json` and `data/e13_unused225.jsonl`) become held-out sources with the same kinds as
  the test scenarios: requirements and schema from the public inputs; intent, schema, reference policies (and their
  file names as check names), and verification plans from the raw scenario directories. Their IDs also count as
  scenario IDs for `--extra-heldout-experiment`.

**Outputs.** The repository report holds paths, kinds, and counts only, never matched text. The evidence file, in
the raw store, holds the matched features. Neither file may already exist.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import sys

from scan_heldout_v2 import blob_texts, load_fingerprints, match, scenario_of
from harness_lab.env_v2 import REPO, RUNTIME


def candidate_paths(repo):
    out = subprocess.run(['git', '-C', str(repo), 'ls-files', '-z', '--modified', '--others', '--exclude-standard'],
                         capture_output=True, check=True).stdout.decode()
    return sorted({p for p in out.split('\0') if p and (repo / p).is_file()})


def add_manifest(prints, raw_root, repo, manifest_rel, inputs_rel):
    """Held-out sources from another extracted manifest (same kinds as load_fingerprints). Returns (ids, counts)."""
    manifest = json.loads((Path(repo) / manifest_rel).read_text())
    records = {r['id']: r for r in manifest['records']}
    counts = defaultdict(int)
    for line in (Path(repo) / inputs_rel).read_text().splitlines():
        if line.strip():
            r = json.loads(line)
            prints.add('heldout', 'requirements', r['requirements'], r['id'])
            prints.add('heldout', 'schema', r['schema'], r['id'])
            prints.add('heldout', 'identifier', r['schema'], r['id'])
            counts['public_inputs'] += 1
    for sid, rec in sorted(records.items()):
        folder = Path(raw_root) / rec['scenario_directory_rel']
        for p in sorted(folder.rglob('*')):
            if not p.is_file() or '__pycache__' in p.parts:
                continue
            text = p.read_text(errors='replace')
            rel = p.relative_to(folder).as_posix()
            if rel == 'intent.md':
                prints.add('heldout', 'requirements', text, sid)
            elif rel.endswith('.cedarschema'):
                prints.add('heldout', 'schema', text, sid)
            elif rel.endswith('.cedar'):
                prints.add('heldout', 'reference_policy', text, sid)
                if rel.startswith('references/'):
                    prints.add_features('heldout', 'check_name', {Path(rel).stem}, sid)
            elif rel.endswith('.py'):
                prints.add('heldout', 'verification_plan', text, sid)
            else:
                continue
            prints.add('heldout', 'identifier', text, sid)
            counts['material_files'] += 1
    return set(records), dict(counts)


def add_experiment(prints, raw_root, experiment, test_set, construction_only=False):
    """Add one experiment's saved outputs. Returns counts by side."""
    counts = defaultdict(int)
    model = raw_root / 'codex_v2' / experiment
    for p in sorted(model.rglob('final.txt')) if model.is_dir() else []:
        sid = scenario_of(p.relative_to(model).parts[0], test_set)
        if construction_only:
            if sid is None:
                text = p.read_text(errors='replace')
                prints.add('excluded', 'generated_policy', text)
                counts['excluded_model_outputs'] += 1
            continue
        if sid is not None:
            text = p.read_text(errors='replace')
            prints.add('heldout', 'generated_policy', text, sid)
            prints.add('heldout', 'identifier', text, sid)
            counts['heldout_model_outputs'] += 1
    if construction_only:
        return dict(counts)
    verifier = raw_root / 'verifier_v2' / experiment
    for p in sorted(verifier.rglob('check-*.json')) if verifier.is_dir() else []:
        sid = scenario_of(p.relative_to(verifier).parts[0], test_set)
        if sid is not None:
            text = json.loads(p.read_text()).get('stdout') or ''
            prints.add('heldout', 'counterexample', text, sid)
            prints.add('heldout', 'identifier', text, sid)
            counts['heldout_verifier_outputs'] += 1
    return dict(counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', required=True)
    parser.add_argument('--evidence', required=True)
    parser.add_argument('--extra-heldout-experiment', action='append', default=[])
    parser.add_argument('--extra-excluded-construction', action='append', default=[])
    parser.add_argument('--extra-heldout-manifest')
    parser.add_argument('--extra-heldout-inputs')
    args = parser.parse_args()
    if bool(args.extra_heldout_manifest) != bool(args.extra_heldout_inputs):
        parser.error('--extra-heldout-manifest and --extra-heldout-inputs go together')
    out, ev = REPO / args.output, Path(args.evidence)
    if out.exists() or ev.exists():
        parser.error('Output or evidence exists; choose new paths')
    if REPO in ev.resolve().parents:
        parser.error('The evidence file must be outside the repository')
    raw_root = Path(json.loads((REPO / RUNTIME).read_text())['raw_root'])
    prints, allowed, test_ids = load_fingerprints(REPO, raw_root)
    extra, scenario_set = {}, set(test_ids)
    if args.extra_heldout_manifest:
        more, extra[args.extra_heldout_manifest] = add_manifest(prints, raw_root, REPO, args.extra_heldout_manifest,
                                                                args.extra_heldout_inputs)
        scenario_set |= more
    for experiment in args.extra_heldout_experiment:
        extra[experiment] = add_experiment(prints, raw_root, experiment, scenario_set)
    for experiment in args.extra_excluded_construction:
        extra.setdefault(experiment, {}).update(add_experiment(prints, raw_root, experiment, scenario_set, construction_only=True))
    final, stats = prints.final(allowed)
    paths = candidate_paths(REPO)
    report, evidence, unscanned = {}, {}, {}
    for path in paths:
        texts, reason = blob_texts((REPO / path).read_bytes(), path)
        if reason:
            unscanned[path] = reason
        found = match(texts, final)
        if found:
            report[path] = {k: len(v) for k, v in sorted(found.items())}
            evidence[path] = {k: sorted(v) for k, v in sorted(found.items())}
    common = {'scan': 'held-out test content in working-tree files that a commit would add or change (zero calls)',
              'scope': {'test_scenarios_fingerprinted': len(test_ids),
                        'not_fingerprinted': 'the 225 unused held-out scenarios (closed; not read)'},
              'candidate_rule': 'git ls-files --modified --others --exclude-standard (ignored files never enter git)',
              'candidate_files': len(paths), 'extra_sources': extra, 'fingerprints': stats,
              'unscanned_or_partial': unscanned}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({**common, 'paths': paths, 'findings': report, 'paths_with_findings': len(report)},
                              indent=2) + '\n')
    ev.parent.mkdir(parents=True, exist_ok=True)
    ev.write_text(json.dumps({**common, 'findings': evidence}, indent=2) + '\n')
    print(json.dumps({'candidate_files': len(paths), 'paths_with_findings': len(report), 'findings': report,
                      'extra_sources': extra, 'unscanned_or_partial': unscanned}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
