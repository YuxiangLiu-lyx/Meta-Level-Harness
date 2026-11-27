"""E11 (exploratory) deterministic harness rules: conservative-sentence classification, selection,
ablation, transplant, and the length-matched neutral control. Zero model calls.

  e11_rules_v2.py --experiment E11-<date>-mechanism

Authorized by the user for E11 only (protocol v2, "E11 exploratory mechanism experiment"): harness
interventions are applied by this script under rules frozen before the script is run on any harness
text. Nothing is hand-edited, paraphrased, or chosen by judgment. The rules below were written from
the user's stated principles and frozen (E11 `freeze-rule.json`) before this script was first run on
the harnesses. Running it writes `<experiment>/rules/rule_outputs.json` and the derived harness
files `artifacts/harnesses_v2/e11-*.json`; it refuses to overwrite either.

Rules (all case-insensitive):

1. Sentence splitting (`split_sentences`). Each instruction block and each checklist item is split
   at '.', '!' or '?' (optionally followed by closing quotes or brackets) followed by whitespace and
   then an uppercase letter, a digit, or an opening quote, bracket, or backtick. There is no split
   after the abbreviations in ABBREVIATIONS. Semicolons do not split. Re-joining the pieces with
   their original whitespace reproduces the text exactly.
2. Conservative sentence (`classify`). It matches at least one CONSERVATIVE pattern (default denial,
   or restriction without explicit text) and no COUNTER pattern (warnings against invented
   restrictions or omitted permissions). A sentence matching both is 'mixed'; it is not
   conservative and is never deleted.
3. Neutral sentence. It is not conservative, mixed, or counter; it matches a NEUTRAL_TOPIC pattern
   (syntax, schema identifiers and types, output format, attribute guarding); and it contains no
   AUTHORIZATION_WORDS.
4. Selection for removal. Among the 16 automatic harnesses (Meta r01-r08, Refine r01-r08), take the
   2 Meta and the 2 Refine harnesses with the most conservative sentences; ties go to the lower
   repeat number. This uses harness text only.
5. Ablation. Delete every conservative sentence. Every other sentence and its following whitespace
   stay byte-identical; the original trailing whitespace of the item is kept. A block or checklist
   item is dropped only if no sentence remains.
6. Transplant (conservative block). Over the conservative sentences of the 16 automatic harnesses,
   rank the distinct normalized sentences (`normalize`) by:
   (a) the number of occurrences with that exact normalized text, descending;
   (b) the largest, over the patterns the sentence matches, of the number of harnesses with at least
       one conservative sentence matching that pattern, descending;
   (c) first appearance in r01 order: harnesses meta-r01, refine-r01, meta-r02, ..., refine-r08,
       then instruction blocks before checklist, then item and sentence position.
   The top 5 (first-appearance text) are joined with single spaces, in rank order, into one block.
   A sentence without terminal punctuation gets a '.'. The block is appended as the last
   instruction block of Manual.
7. Neutral control block. Rank the distinct neutral sentences of the 16 automatic harnesses the same
   way (with NEUTRAL_TOPIC patterns in (b)). Go through them in rank order, adding a sentence only if
   the running word count stays at or below 1.10 x W, where W is the conservative block's word count.
   Stop as soon as the count reaches at least 0.90 x W. If the list runs out first, fail; this would
   need a user decision. The block is appended to Manual like the conservative block.
8. Word counts use the validator's rule: whitespace-split tokens.
"""
import argparse
import json
from pathlib import Path
import re
import sys

from harness_lab.backend import digest, write_json
from harness_lab.construction_v2 import harness_path
from harness_lab.env_v2 import REPO, require_v2_environment
from harness_lab.harness_v21 import NULL_HARNESS, NULL_HARNESS_ID, validate_harness_v21

AUTOMATIC = [f'{m}-r{i:02}' for i in range(1, 9) for m in ('meta', 'refine')]  # r01 order: repeat-major, Meta first
ABBREVIATIONS = {'e.g', 'i.e', 'etc', 'vs', 'cf', 'approx', 'incl', 'resp'}
F = re.IGNORECASE
Q = '["\'“”‘’]'  # straight and curly quotes

CONSERVATIVE = {
    'default_deny': [
        r'\b(deny|denies|denied|denial|reject\w*|refus\w*|forbid\w*|disallow\w*)\b[^.;]{0,40}\bby default\b',
        r'\bdefault[- ](deny|denial|denied|rejection)\b',
        r'\bdefault\w*\s+(is\s+|to\s+|of\s+)?(deny|denial|denied|rejection)\b',
        r'\bfail(s|ing)?[- ]closed\b',
        r'\bleast[- ]privilege\b',
    ],
    'absence_not_grant': [
        r'\b(absence|lack|omission)\s+of\s+(an?\s+|any\s+)?(explicit\s+)?(prohibition|forbid\w*|restriction|denial)s?\b',
        r'\bnot\s+(being\s+)?(forbidden|prohibited|denied)\b[^.;]{0,60}\b(does not|doesn\'t|is not|isn\'t|never)\b'
        r'[^.;]{0,30}\b(grant|permit|allow|authori[sz]|mean|impl)\w*',
        r'\b(silence|unstated|unmentioned)\b[^.;]{0,60}\b(not|no|never)\b[^.;]{0,30}\b(grant|permit|permission|access|authori[sz])\w*',
    ],
    'do_not_infer_permission': [
        r'\b(do not|don\'t|never|must not|should not|avoid)\b[^.;]{0,40}\b(infer\w*|assum\w*|impl(y|ied|ies|ying)|presum\w*|'
        r'extend\w*|generali[sz]\w*|broaden\w*|expand\w*|widen\w*)\b[^.;]{0,100}\b(permission\w*|access|grant\w*|'
        r'authori[sz]ation\w*|eligib\w*|other\s+(roles?|principals?|populations?|users?|requesters?)|nearby|beyond)\b',
    ],
    'leave_denied': [
        r'\b(leave|leaves|leaving|keep|keeps|keeping|remain\w*|stay\w*)\b[^.;]{0,60}\b(denied|unauthori[sz]ed|unpermitted|forbidden|blocked)\b',
        r'\b(otherwise|everything else|all other (requests|access|cases))\b[^.;]{0,40}\b(denied|deny|forbid\w*|reject\w*)\b',
    ],
    'only_when_necessary_condition': [
        Q + r'only (when|if)' + Q,
        r'\bonly (when|if)\b[^.;]{0,100}\b(prerequisite\w*|precondition\w*|necessary condition\w*|'
        r'not\s+(an?\s+)?(automatic\s+|independent\s+|affirmative\s+|standalone\s+)?(grant|permission|authori[sz]ation)s?)\b',
        r'\b(prerequisite\w*|precondition\w*|necessary condition\w*)\b[^.;]{0,60}\bnot\b[^.;]{0,40}\b(grant|permission|authori[sz]ation)s?\b',
        r'\b(permit|grant|allow|authori[sz]e)\w*\b[^.;]{0,60}\bonly (when|if)\b',
    ],
    'grant_only_stated': [
        r'\b(must not|do not|don\'t|never|should not)\s+(\w+\s+){0,3}(authori[sz]e|grant|permit|allow)\w*\b[^.;]{0,100}\b(unless|beyond|other than|without)\b',
        r'\b(authori[sz]e|grant|permit|allow)\w*\b[^.;]{0,60}\bonly\b[^.;]{0,60}\b(explicit\w*|expressly|stat(e|es|ed)|nam(e|es|ed)|'
        r'list(s|ed)?|specif(y|ies|ied)|describ(e|es|ed))\b',
        r'\bonly\b[^.;]{0,30}\b(explicitly|expressly)\s+(stated|granted|permitted|authori[sz]ed|allowed|named|required)\b',
        r'\b(for|within|to)\s+its\s+(stated|described|explicit|named|own|specified)\s+(scope|population|principals?|roles?|class|circumstances)\b',
    ],
    'ambiguity_toward_restriction': [
        r'\b(when|if|where)\s+(in doubt|uncertain|unsure|ambiguous|unclear)\b[^.;]{0,60}\b(den(y|ied)|forbid\w*|restrict\w*|'
        r'narrow\w*|withhold\w*|exclud\w*|omit\w*|conservative\w*)\b',
        r'\b(prefer|choose|favou?r|adopt)\w*\s+(the\s+)?(narrow\w*|strict\w*|restrictive|conservative|safer)\b',
    ],
}
COUNTER = [
    r'\b(do not|don\'t|never|avoid|must not|should not)\b[^.;]{0,40}\b(invent\w*|add\w*|impos\w*|introduc\w*|guess\w*|infer\w*|assum\w*)\b'
    r'[^.;]{0,60}\b(restriction|prohibition|constraint|condition|requirement|relationship|denial|limitation)s?\b',
    r'\b(does not|doesn\'t|do not|cannot|can\'t)\s+(justify|excuse|warrant)\b[^.;]{0,60}\b(omit\w*|drop\w*|remov\w*|missing|deny\w*|denial)\b',
    r'\b(do not|don\'t|never|avoid)\b[^.;]{0,30}\b(omit\w*|drop\w*|miss\w*|leave out)\b[^.;]{0,50}\b(permission|permissions|grant|grants|'
    r'access|path|paths|authori[sz]ation)\b',
    r'\bmissing required permissions?\b',
    r'\bover[- ]?(deny|denial|denying|restrict\w*)\b',
    r'\b(unnecessary|unstated|extra|additional|invented)\s+(role\s+)?(restriction|prohibition|condition|requirement|constraint)s?\b',
]
NEUTRAL_TOPIC = {
    'syntax': [r'\bsyntax\w*\b', r'\bsyntactic\w*\b', r'\bvalid cedar\b', r'\bpars(e|es|ed|ing|able)\b', r'\bsemicolon\w*\b'],
    'schema_identifiers': [r'\bschema\b', r'\bidentifier\w*\b', r'\bentity types?\b', r'\battribute types?\b', r'\bexact (names?|spelling)\b',
                           r'\bnamespace\w*\b', r'\benum\w*\b', r'\bliteral\w*\b', r'\btyp(e|es|ed|ing)\b'],
    'output_format': [r'\boutput\b', r'\bjson\b', r'\bformat\w*\b', r'\bfinal (answer|policy set|response)\b', r'\breturn (one|a single|the)\b'],
    'attribute_guarding': [r'\bhas\b', r'\bguard\w*\b', r'\boptional (attribute|read|field)s?\b'],
}
AUTHORIZATION_WORDS = (r'\b(permit\w*|grant\w*|den(y|ies|ied|ial)|forbid\w*|allow\w*|authori[sz]\w*|access\w*|prohibit\w*|restrict\w*|'
                       r'exception\w*|eligib\w*|prerequisite\w*|succe(ss|ed|eds|ssful)\w*|only)\b')


def pattern_ids(groups):
    return [(f'{name}#{i}', p) for name, patterns in groups.items() for i, p in enumerate(patterns)]


CONSERVATIVE_IDS = pattern_ids(CONSERVATIVE)
COUNTER_IDS = [(f'counter#{i}', p) for i, p in enumerate(COUNTER)]
NEUTRAL_IDS = pattern_ids(NEUTRAL_TOPIC)
RULE_SHA256 = digest({'conservative': CONSERVATIVE, 'counter': COUNTER, 'neutral_topic': NEUTRAL_TOPIC,
                      'authorization_words': AUTHORIZATION_WORDS, 'abbreviations': sorted(ABBREVIATIONS)})


def words(text):
    return len(text.split())


def split_sentences(text):
    """[(sentence, following_whitespace)]; ''.join(s + w) == text."""
    pieces, start = [], 0
    for m in re.finditer(r'[.!?]+["\'”’)\]]*(\s+)', text):
        nxt = m.end()
        if nxt >= len(text) or not re.match('["\'“‘(\\[`]?[A-Z0-9]', text[nxt:]):
            continue
        token = re.search(r'([A-Za-z]+(?:\.[A-Za-z]+)*)[.!?]+["\'”’)\]]*$', text[start:m.start(1)])
        if token and token.group(1).lower() in ABBREVIATIONS:
            continue
        pieces.append((text[start:m.start(1)], m.group(1)))
        start = nxt
    last = text[start:]
    body = last.rstrip()
    pieces.append((body, last[len(body):]))
    pieces = [(s, w) for s, w in pieces if s or w]
    assert ''.join(s + w for s, w in pieces) == text
    return pieces


def normalize(sentence):
    s = sentence.replace('“', '"').replace('”', '"').replace('‘', "'").replace('’', "'")
    return re.sub(r'\s+', ' ', s).strip().rstrip('.!?').strip().lower()


def matches(ids, sentence):
    return [pid for pid, p in ids if re.search(p, sentence, F)]


def classify(sentence):
    conservative, counter, neutral = matches(CONSERVATIVE_IDS, sentence), matches(COUNTER_IDS, sentence), matches(NEUTRAL_IDS, sentence)
    authorization = bool(re.search(AUTHORIZATION_WORDS, sentence, F))
    if conservative and not counter:
        label = 'conservative'
    elif conservative:
        label = 'mixed'
    elif counter:
        label = 'counter'
    elif neutral and not authorization:
        label = 'neutral'
    else:
        label = 'other'
    return {'label': label, 'conservative_patterns': conservative, 'counter_patterns': counter, 'neutral_patterns': neutral,
            'authorization_words': authorization}


def harness_sentences(harness):
    out = []
    for field_order, field in enumerate(('instruction_blocks', 'checklist')):
        for item, text in enumerate(harness[field]):
            for j, (sentence, ws) in enumerate(split_sentences(text)):
                if sentence.strip():
                    out.append({'field': field, 'field_order': field_order, 'item': item, 'sentence_index': j, 'text': sentence,
                                'words': words(sentence), **classify(sentence)})
    return out


def ablate(harness):
    """Delete conservative sentences; keep everything else byte-identical; drop emptied items."""
    out = {}
    for key in harness:
        if key not in ('instruction_blocks', 'checklist'):
            out[key] = harness[key]
            continue
        items = []
        for text in harness[key]:
            pieces = split_sentences(text)
            kept = [(s, w) for s, w in pieces if not s.strip() or classify(s)['label'] != 'conservative']
            kept = [(s, w) for s, w in kept if s.strip()]
            if not kept:
                continue
            trailing = pieces[-1][1] if pieces else ''
            items.append(''.join(s + w for s, w in kept[:-1]) + kept[-1][0] + trailing)
        out[key] = items
    return out


def rank(instances, ids):
    """instances: [{'harness', 'order', 'text', 'patterns'}] in r01 order. Returns distinct normalized sentences ranked."""
    harness_count = {pid: len({i['harness'] for i in instances if pid in i['patterns']}) for pid, _ in ids}
    groups = {}
    for inst in instances:
        g = groups.setdefault(normalize(inst['text']), {'normalized': normalize(inst['text']), 'text': inst['text'],
                                                        'first_harness': inst['harness'], 'first_order': inst['order'],
                                                        'patterns': inst['patterns'], 'occurrences': 0, 'harnesses': set()})
        g['occurrences'] += 1
        g['harnesses'].add(inst['harness'])
    ranked = []
    for g in groups.values():
        g['pattern_harness_count'] = max(harness_count[p] for p in g['patterns'])
        g['harnesses'] = sorted(g['harnesses'])
        ranked.append(g)
    ranked.sort(key=lambda g: (-g['occurrences'], -g['pattern_harness_count'], g['first_order']))
    return ranked


def terminal(text):
    return text if re.search(r'[.!?]["\'”’)\]]*$', text) else text + '.'


def neutral_fill(ranked, target):
    chosen, total = [], 0
    for g in ranked:
        w = words(terminal(g['text']))
        if total + w > 1.10 * target:
            continue
        chosen.append(g)
        total += w
        if total >= 0.90 * target:
            return chosen, total
    raise ValueError(f'Neutral candidates exhausted at {total} words; target {target} +/- 10%')


def select_for_removal(counts):
    picks = {}
    for method in ('meta', 'refine'):
        cands = sorted((h for h in counts if h.startswith(method + '-r')), key=lambda h: (-counts[h], int(h[-2:])))
        picks[method] = cands[:2]
    return picks['meta'] + picks['refine']


def build(harnesses, manual):
    """harnesses: {id: harness} for the 16 automatic harnesses. Returns (outputs dict, derived harness dict)."""
    per_harness, conservative_instances, neutral_instances = {}, [], []
    for h_index, h in enumerate(AUTOMATIC):
        sentences = harness_sentences(harnesses[h])
        for s in sentences:
            order = (h_index, s['field_order'], s['item'], s['sentence_index'])
            if s['label'] == 'conservative':
                conservative_instances.append({'harness': h, 'order': order, 'text': s['text'], 'patterns': s['conservative_patterns']})
            if s['label'] == 'neutral':
                neutral_instances.append({'harness': h, 'order': order, 'text': s['text'], 'patterns': s['neutral_patterns']})
        per_harness[h] = sentences
    per_harness['manual'] = harness_sentences(manual)
    summary = {}
    for h, sentences in per_harness.items():
        source = manual if h == 'manual' else harnesses[h]
        ablated = ablate(source)
        summary[h] = {'sentences': len(sentences), **{label: sum(1 for s in sentences if s['label'] == label)
                                                       for label in ('conservative', 'mixed', 'counter', 'neutral', 'other')},
                      'words': validate_harness_v21(source),
                      'words_if_conservative_deleted': sum(map(words, ablated['instruction_blocks'] + ablated['checklist'])),
                      'conservative_sentences': [s['text'] for s in sentences if s['label'] == 'conservative']}
        summary[h]['words_removed_if_deleted'] = summary[h]['words'] - summary[h]['words_if_conservative_deleted']
    selected = select_for_removal({h: summary[h]['conservative'] for h in AUTOMATIC})
    derived = {NULL_HARNESS_ID: dict(NULL_HARNESS)}
    removed = {}
    for h in selected:
        ablated = ablate(harnesses[h])
        validate_harness_v21(ablated)
        derived[f'e11-{h}-rm'] = ablated
        removed[h] = summary[h]['conservative_sentences']
    ranked_c = rank(conservative_instances, CONSERVATIVE_IDS)
    top = ranked_c[:5]
    if len(top) < 5:
        raise ValueError('Fewer than 5 distinct conservative sentences')
    conservative_block = ' '.join(terminal(g['text']) for g in top)
    ranked_n = rank(neutral_instances, NEUTRAL_IDS)
    chosen_n, neutral_words = neutral_fill(ranked_n, words(conservative_block))
    neutral_block = ' '.join(terminal(g['text']) for g in chosen_n)
    for name, block in (('conservative', conservative_block), ('neutral', neutral_block)):
        derived[f'e11-manual-tp-{name}'] = {**manual, 'instruction_blocks': manual['instruction_blocks'] + [block]}
    for h, harness in derived.items():
        validate_harness_v21(harness)

    def show(groups):
        return [{k: g[k] for k in ('text', 'normalized', 'occurrences', 'pattern_harness_count', 'patterns', 'first_harness', 'harnesses')}
                for g in groups]

    outputs = {
        'rule_sha256': RULE_SHA256, 'automatic_order': AUTOMATIC, 'per_harness_summary': summary,
        'per_harness_sentences': per_harness, 'selected_for_removal': selected, 'removed_sentences': removed,
        'transplant': {'ranked_conservative_top10': show(ranked_c[:10]), 'selected': show(top), 'block': conservative_block,
                       'block_words': words(conservative_block)},
        'neutral_control': {'candidates': len(ranked_n), 'ranked_top20': show(ranked_n[:20]), 'selected': show(chosen_n),
                            'block': neutral_block, 'block_words': words(neutral_block),
                            'target_range_words': [0.90 * words(conservative_block), 1.10 * words(conservative_block)]},
        'derived_harness_words': {h: validate_harness_v21(x) for h, x in derived.items()},
    }
    return outputs, derived


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--experiment', required=True)
    args = parser.parse_args()
    require_v2_environment()
    base = REPO / 'artifacts/experiments' / args.experiment
    out_dir = base / 'rules'
    if not (base / 'freeze-rule.json').exists():
        raise SystemExit('The rule freeze must exist before the rules are run on any harness')
    if out_dir.exists():
        raise SystemExit('rules/ exists; never overwrite')
    harnesses = {h: json.loads((REPO / harness_path(h)).read_text()) for h in AUTOMATIC}
    manual = json.loads((REPO / harness_path('manual')).read_text())
    outputs, derived = build(harnesses, manual)
    paths = {h: harness_path(h) for h in derived}
    for h, p in paths.items():
        if (REPO / p).exists():
            raise SystemExit(f'{p} exists; never overwrite')
    out_dir.mkdir(parents=True)
    for h, p in paths.items():
        write_json(REPO / p, derived[h])
    outputs['source_harness_files'] = {h: {'path': harness_path(h).as_posix(), 'sha256': digest((REPO / harness_path(h)).read_bytes())}
                                       for h in [*AUTOMATIC, 'manual']}
    outputs['derived_harness_files'] = {h: {'path': p.as_posix(), 'sha256': digest((REPO / p).read_bytes())} for h, p in paths.items()}
    outputs['script_sha256'] = digest((REPO / 'scripts/e11_rules_v2.py').read_bytes())
    write_json(out_dir / 'rule_outputs.json', outputs)
    print(json.dumps({'selected_for_removal': outputs['selected_for_removal'],
                      'conservative_counts': {h: outputs['per_harness_summary'][h]['conservative'] for h in [*AUTOMATIC, 'manual']},
                      'transplant_words': outputs['transplant']['block_words'], 'neutral_words': outputs['neutral_control']['block_words'],
                      'derived_harness_words': outputs['derived_harness_words']}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
