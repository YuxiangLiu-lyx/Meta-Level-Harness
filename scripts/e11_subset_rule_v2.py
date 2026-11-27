"""E11 G4 amendment: deterministic requirement-text subset rule (EXPLORATORY; post hoc). No model call.

  e11_subset_rule_v2.py --experiment E11-20261127-mechanism

Reads only the `id` and `requirements` fields of the 150 option_A test scenarios
(`data/test_option_A.jsonl`). It never reads the schema, any model output, any evaluation result,
any reference policy, or any verification plan. The rule was written from the user's G4 definition
and developed on the opened design20 and validation100 texts. It was frozen in
`<E11>/freeze-subset-rule.json` before its first run on any test scenario. `main` refuses to run
unless that freeze still checks, and it never overwrites its outputs.

Rule (all matching is case-insensitive):

1. **Sentences.** The requirements are split into lines, and each line into sentences after ".", "!"
   or "?" followed by whitespace and an upper-case letter, a quote, or "(".
2. **Role vocabulary.** The roles are those named in the scenario's own "The people involved are ..."
   (or "... include ...") sentence. The list ends at a following ", and one/a single/any/the same
   person ..." clause or at ";". It is split at commas and at "and" or "or", and leading articles are
   removed.
   - A role is mentioned by its listed form or by a singular form: one word of the role made singular
     (ies -> y; sses/shes/ches/xes/zes -> drop "es"; otherwise a final "s" is dropped, except after
     s, u, or i). Words of 3 letters or fewer are left as they are.
   - Mentions are whole-word matches. Longer matches win over overlapping shorter ones, so "officer"
     inside "supervisory officer" is a mention of "supervisory officer", not of "officer".
3. **Or-lists.** Within a sentence, consecutive role mentions separated only by ", ", " or ",
   or ", or " (optionally followed by "a", "an", or "the") form a group. A group is an or-list when it
   names at least 2 distinct roles and at least one separator contains "or". So "A, B, and C" is not an
   or-list, and "neither A nor B" is not one either.
4. **Success sentences.** These contain "must" followed by "succeed" or "be able to", with at most two
   words in between, none of which is "not" or "never".
5. **Subset.** A scenario is in the subset when some sentence contains "only when" or "only if" (whole
   words) and an or-list, and at least one role of that sentence's or-lists is mentioned in no success
   sentence of the scenario.

If a scenario has no vocabulary sentence, it has no roles and is not in the subset. The count of such
scenarios is reported.

Descriptive counts only; these are not used by any analysis:
- the subset under an extended "only" set (when, if, while, after, once, during);
- "only when/if" sentences that contain the word "or" but no or-list of roles.

Outputs:
- `<E11>/subset/subset_rule_outputs.json`: IDs, flags, counts, and hashes, with no requirement text.
  This file is committed.
- `<E11>/subset/subset_evidence_heldout.json`: the matched sentences and roles. It contains held-out
  requirement text, so it is listed in `.gitignore`.
"""
import argparse
import json
from pathlib import Path
import re
import sys

from harness_lab.backend import digest, write_json
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.protocol import check_freeze

TEST_INPUTS = 'data/test_option_A.jsonl'
SAMPLES = 'data/test_samples_v2.json'
EXPECTED_IDS_SHA256 = '7546291504af21af9a1360413dc2078c4410875a1a8f1d98d8761f223e43dcfe'

SENTENCE_BREAK = re.compile(r'(?<=[.!?])\s+(?=[A-Z"\'(])')
VOCABULARY = re.compile(r'\bpeople involved (?:are|include)\s+(.*)$', re.I)
VOCABULARY_END = re.compile(r',?\s+(?:and\s+)?(?:one|a single|any|the same)\s+person\b|;', re.I)
VOCABULARY_SPLIT = re.compile(r'\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+', re.I)
ARTICLE = re.compile(r'^(?:the|an?|both|either)\s+', re.I)
SEPARATOR = re.compile(r'\s*(?:,|,?\s+or)\s+(?:(?:an?|the)\s+)?', re.I)
ONLY = re.compile(r'\bonly\s+(?:when|if)\b', re.I)
ONLY_EXTENDED = re.compile(r'\bonly\s+(?:when|if|while|after|once|during)\b', re.I)
OR_WORD = re.compile(r'\bor\b', re.I)
SUCCESS = re.compile(r'\bmust\s+(?:(?!(?:not|never)\b)[\w-]+\s+){0,2}?(?:succeed\w*|be\s+able\s+to)\b', re.I)

RULE = {'sentence_break': SENTENCE_BREAK.pattern, 'vocabulary': VOCABULARY.pattern, 'vocabulary_end': VOCABULARY_END.pattern,
        'vocabulary_split': VOCABULARY_SPLIT.pattern, 'article': ARTICLE.pattern, 'separator': SEPARATOR.pattern,
        'only': ONLY.pattern, 'success': SUCCESS.pattern, 'or_list_minimum_distinct_roles': 2,
        'singular': 'ies->y; sses/shes/ches/xes/zes->drop es; final s dropped unless after s/u/i; words <= 3 letters unchanged'}
RULE_SHA256 = digest(json.dumps(RULE, sort_keys=True).encode())


def split_sentences(text):
    out = []
    for line in text.split('\n'):
        line = line.strip()
        if line:
            out += [s.strip() for s in SENTENCE_BREAK.split(line) if s.strip()]
    return out


def singular(word):
    if len(word) <= 3:
        return word
    if word.endswith('ies'):
        return word[:-3] + 'y'
    if word.endswith(('sses', 'shes', 'ches', 'xes', 'zes')):
        return word[:-2]
    if word.endswith('s') and not word.endswith(('ss', 'us', 'is')):
        return word[:-1]
    return word


def vocabulary(sentences):
    """Roles from the first 'The people involved are ...' sentence; [] when there is none."""
    for s in sentences:
        m = VOCABULARY.search(s)
        if m:
            body = VOCABULARY_END.split(m.group(1), maxsplit=1)[0].strip().rstrip('.').strip()
            roles = []
            for item in VOCABULARY_SPLIT.split(body):
                item = ARTICLE.sub('', item.strip()).strip().lower()
                if item and item not in roles:
                    roles.append(item)
            return roles
    return []


def forms(role):
    words = role.split()
    out = {role}
    for i, w in enumerate(words):
        s = singular(w)
        if s != w:
            out.add(' '.join(words[:i] + [s] + words[i + 1:]))
    return out


def mentions(sentence, roles):
    """Non-overlapping (start, end, role) role mentions, longest first, returned in text order."""
    candidates = []
    for role in roles:
        for form in forms(role):
            for m in re.finditer(r'(?<![\w-])' + re.escape(form) + r'(?![\w-])', sentence, re.I):
                candidates.append((m.start(), m.end(), role))
    candidates.sort(key=lambda c: (-(c[1] - c[0]), c[0], roles.index(c[2])))
    taken = []
    for c in candidates:
        if all(c[1] <= t[0] or c[0] >= t[1] for t in taken):
            taken.append(c)
    return sorted(taken)


def or_lists(sentence, roles):
    """Groups of roles (lists, text order) that the sentence joins by 'or'."""
    ms = mentions(sentence, roles)
    groups, current, has_or = [], ms[:1], False

    def close():
        names = list(dict.fromkeys(m[2] for m in current))
        if has_or and len(names) >= 2:
            groups.append(names)

    for prev, cur in zip(ms, ms[1:]):
        gap = sentence[prev[1]:cur[0]]
        if SEPARATOR.fullmatch(gap):
            current.append(cur)
            has_or = has_or or bool(OR_WORD.search(gap))
        else:
            close()
            current, has_or = [cur], False
    if current:
        close()
    return groups


def scenario_flags(requirements, only=ONLY):
    sentences = split_sentences(requirements)
    roles = vocabulary(sentences)
    success = [s for s in sentences if SUCCESS.search(s)]
    guaranteed = {m[2] for s in success for m in mentions(s, roles)}
    flagging, only_sentences, or_without_list = [], 0, 0
    for s in sentences:
        if not only.search(s):
            continue
        only_sentences += 1
        listed = list(dict.fromkeys(r for g in or_lists(s, roles) for r in g))
        if not listed and OR_WORD.search(s):
            or_without_list += 1
        missing = [r for r in listed if r not in guaranteed]
        if missing:
            flagging.append({'sentence': s, 'or_listed_roles': listed, 'roles_missing_from_success_sentences': missing})
    return {'in_subset': bool(flagging), 'roles': roles, 'success_sentences': success,
            'roles_in_success_sentences': sorted(guaranteed), 'only_sentences': only_sentences,
            'only_sentences_with_or_but_no_role_list': or_without_list, 'flagging_sentences': flagging}


def apply(rows):
    """rows: [{'id', 'requirements', ...}] -> (committed summary, held-out evidence). Reads no other field."""
    per, evidence = {}, {}
    for row in rows:
        sid, text = row['id'], row['requirements']
        main = scenario_flags(text)
        extended = scenario_flags(text, ONLY_EXTENDED)
        per[sid] = {'in_subset': main['in_subset'], 'vocabulary_found': bool(main['roles']), 'roles': len(main['roles']),
                    'success_sentences': len(main['success_sentences']), 'only_when_or_if_sentences': main['only_sentences'],
                    'flagging_sentences': len(main['flagging_sentences']),
                    'only_sentences_with_or_but_no_role_list': main['only_sentences_with_or_but_no_role_list'],
                    'in_subset_extended_only_variant': extended['in_subset']}
        evidence[sid] = main
    ids = sorted(per)
    subset = [s for s in ids if per[s]['in_subset']]
    summary = {
        'scenarios': len(ids), 'subset_ids': subset, 'subset_size': len(subset), 'rest_size': len(ids) - len(subset),
        'subset_ids_sha256': digest('\n'.join(subset).encode()),
        'descriptive': {
            'scenarios_without_vocabulary_sentence': sum(not p['vocabulary_found'] for p in per.values()),
            'scenarios_without_success_sentence': sum(p['success_sentences'] == 0 for p in per.values()),
            'scenarios_with_only_when_or_if': sum(p['only_when_or_if_sentences'] > 0 for p in per.values()),
            'only_sentences_with_or_but_no_role_list': sum(p['only_sentences_with_or_but_no_role_list'] for p in per.values()),
            'subset_size_extended_only_variant': sum(p['in_subset_extended_only_variant'] for p in per.values()),
        },
        'per_scenario': per,
    }
    return summary, evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    freeze = base / 'freeze-subset-rule.json'
    if not freeze.exists():
        raise SystemExit('The subset-rule freeze must exist before the rule is run on any test scenario')
    frozen = check_freeze(freeze)
    script = Path(__file__).resolve().relative_to(REPO).as_posix()
    if frozen['files'].get(script) != digest(Path(__file__).read_bytes()):
        raise SystemExit('This script is not the frozen one')
    out = base / 'subset'
    if out.exists():
        raise SystemExit('subset/ exists; never overwrite')
    samples = json.loads((REPO / SAMPLES).read_text())['option_A']
    if samples['ids_sha256'] != EXPECTED_IDS_SHA256:
        raise SystemExit('Unexpected option_A ID hash')
    plan_ids = sorted({e['scenario_id'] for e in json.loads((base / 'plan.json').read_text())['entries']})
    rows = [json.loads(line) for line in (REPO / TEST_INPUTS).read_text().splitlines() if line.strip()]
    if sorted(r['id'] for r in rows) != sorted(samples['ids']) or sorted(samples['ids']) != plan_ids:
        raise SystemExit('Scenario set differs from option_A or from the plan')
    summary, evidence = apply([{'id': r['id'], 'requirements': r['requirements']} for r in rows])
    meta = {'rule': 'E11 G4 amendment requirement-text subset rule', 'status': 'EXPLORATORY; post hoc; frozen before its first run',
            'freeze': freeze.relative_to(REPO).as_posix(), 'freeze_sha256': frozen['freeze_sha256'], 'script': script,
            'script_sha256': digest(Path(__file__).read_bytes()), 'rule_sha256': RULE_SHA256, 'rule': RULE,
            'input': TEST_INPUTS, 'input_sha256': digest((REPO / TEST_INPUTS).read_bytes()), 'fields_read': ['id', 'requirements'],
            'option_A_ids_sha256': samples['ids_sha256']}
    out.mkdir(parents=True)
    write_json(out / 'subset_rule_outputs.json', {**meta, **summary})
    write_json(out / 'subset_evidence_heldout.json', {**meta, 'note': 'Contains held-out requirement text; not committed.',
                                                      'per_scenario': evidence})
    print(json.dumps({'subset_size': summary['subset_size'], 'rest_size': summary['rest_size'],
                      'subset_ids': summary['subset_ids'], 'descriptive': summary['descriptive']}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
