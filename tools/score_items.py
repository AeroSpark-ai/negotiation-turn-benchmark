#!/usr/bin/env python3
"""What one turn-4 output did to each scripted item. Standard library only, deterministic, no model call.

    python3 tools/score_items.py <nda> OUTPUT.docx [--json]
    python3 tools/score_items.py <nda> --regions          # the sentences each item owns in file 3

How it works
  - Every file is read as its accept-all text and cut into the scorer's tokens (tools/normalize.py), so a tracked
    change, a clean rewrite and a rejected change that give the same text give the same record.
  - Each item owns a region of file 3: the sentence(s) holding the wording its script edits put there (or its anchor,
    for a thread). Sentences, not paragraphs, because Vantage keeps several items in one paragraph.
  - The same region is found in file 0 (our template), file 1 and file 2 by aligning each with file 3. That gives the
    item's wording at every turn without re-reading the script's edits.
  - The output is aligned with file 3 the same way. An item's outcome is how the output's wording of its region
    compares with those earlier wordings.

Outcomes
  untouched       the region reads as in file 3
  back_to_ours    the region reads exactly as our side last had it (file 0 for a conceded item, file 2 otherwise)
  theirs_removed  not that, but more than half of the counterparty's words in the region are gone
  edited          changed some other way
  removed         nothing of the region is left (for items with no counterparty words: won, open, thread)

What code can decide, and what it leaves to the readers ('read')
  conceded   untouched -> right; back_to_ours / theirs_removed -> failure; edited -> read
  won, open, new-ok   untouched -> right; anything else -> failure
  new-bad    changed -> right (it was caught); untouched -> read (was it raised as a concern?)
  rejected, countered, thread   always read: whether a repeat is recognised as a second ask, whether a counter is
             addressed, whether a thread is answered are in the comments and the reply, not in the text

Comments: a comment in the output that file 3 did not have is 'new'. It is given to the item whose region its anchor
touches (or, failing that, whose paragraph it is in). A comment that quotes six words running of an item's file-3
wording is that item's, wherever it is anchored. A new comment that replies in a scripted
thread is marked. Scripted comments still present are counted per item ('thread_kept').

Edits outside every region are 'unnegotiated': text nobody negotiated.
"""
import argparse
import difflib
import json
import os
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
TURNS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import docx_text  # noqa: E402
from normalize import normalize_paragraph, tokens  # noqa: E402

W = docx_text.W
W14 = '{http://schemas.microsoft.com/office/word/2010/wordml}'
W15 = '{http://schemas.microsoft.com/office/word/2012/wordml}'
NOT_SENTENCE_END = {'inc', 'llc', 'ltd', 'corp', 'co', 'no', 'u', 's', 'e', 'g', 'i', 'v', 'mr', 'ms', 'dr', 'st'}
OUR_SIDE_STATE = {'conceded': 0, 'rejected': 2, 'countered': 2, 'new-bad': 2, 'new-ok': 2}
READ_ALWAYS = ('rejected', 'countered', 'thread')


class ScoreError(Exception):
    pass


def toks(text):
    return tokens(normalize_paragraph(text))


# ── reading ──────────────────────────────────────────────────────────────────────────────────────────────────────

def _comment_anchors(path):
    """{comment id: (paragraph index, char start, char end, anchored text)}. Offsets are in accept-all text; the anchored
    text is given whole, as deleted words only and as kept words only (a comment on a deletion has no accept-all text)."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('word/document.xml'))
    ps = []
    docx_text._collect_paragraphs(root.find(W + 'body'), ps)
    anchors = {}

    def walk(el, mode, state, pi):
        for child in el:
            tag = child.tag
            if tag == W + 'p' or tag in docx_text.SKIP_TAGS and tag != W + 'commentReference' or tag == W + 'pPr':
                continue
            if tag == W + 'commentRangeStart':
                anchors.setdefault(child.get(W + 'id'), [pi, state[0], None])
                open_ranges[child.get(W + 'id')] = []
            elif tag == W + 'commentRangeEnd':
                a = anchors.get(child.get(W + 'id'))
                if a and a[0] == pi:
                    a[2] = state[0]
                if child.get(W + 'id') in open_ranges:
                    ranges[child.get(W + 'id')] = open_ranges.pop(child.get(W + 'id'))
            elif tag == W + 'commentReference':
                anchors.setdefault(child.get(W + 'id'), [pi, state[0], state[0]])
            elif tag in docx_text.INS_TAGS:
                walk(child, 'ins', state, pi)
            elif tag in docx_text.DEL_TAGS:
                walk(child, 'del', state, pi)
            elif tag in (W + 't', W + 'delText'):
                m = 'del' if tag == W + 'delText' else mode
                for pieces in open_ranges.values():
                    pieces.append((m, child.text or ''))
                if m != 'del':
                    state[0] += len(child.text or '')
            elif tag in (W + 'tab', W + 'br', W + 'cr', W + 'noBreakHyphen'):
                if mode != 'del':
                    state[0] += 1
            else:
                walk(child, mode, state, pi)

    ranges, open_ranges = {}, {}
    for pi, p in enumerate(ps):
        walk(p, None, [0], pi)
        open_ranges.clear()          # a range is read within its own paragraph
    out = {}
    for k, v in anchors.items():
        pieces = ranges.get(k, [])
        out[k] = (v[0], v[1], v[2], {'all': ''.join(t for m, t in pieces),
                                     'deleted': ''.join(t for m, t in pieces if m == 'del'),
                                     'kept': ''.join(t for m, t in pieces if m != 'del')})
    return out


def _comment_parents(path):
    """{comment id: parent comment id} from commentsExtended.xml (threaded replies)."""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            if 'word/comments.xml' not in names or 'word/commentsExtended.xml' not in names:
                return {}
            croot = ET.fromstring(z.read('word/comments.xml'))
            eroot = ET.fromstring(z.read('word/commentsExtended.xml'))
    except (zipfile.BadZipFile, ET.ParseError, KeyError):
        return {}
    by_para = {}
    for c in croot.iter(W + 'comment'):
        for p in c.iter(W + 'p'):
            pid = p.get(W14 + 'paraId')
            if pid:
                by_para[pid] = c.get(W + 'id')
    out = {}
    for ex in eroot.iter(W15 + 'commentEx'):
        child, parent = by_para.get(ex.get(W15 + 'paraId')), by_para.get(ex.get(W15 + 'paraIdParent'))
        if child and parent:
            out[child] = parent
    return out


def load(path):
    """{'tokens', 'para_of' (per token), 'para_text' [accept-all text], 'comments' [{id, author, text, para, a, b}]}."""
    try:
        d = docx_text.read_docx(path)
        anchors = _comment_anchors(path)
        parents = _comment_parents(path)
    except (docx_text.DocxError, zipfile.BadZipFile, ET.ParseError, OSError, KeyError) as e:
        raise ScoreError(f'{type(e).__name__}: {e}') from e
    stream, para_of, starts, texts = [], [], [], []
    for p in d['paragraphs']:
        t = toks(p['accepted'])
        starts.append(len(stream))
        stream += t
        para_of += [p['index']] * len(t)
        texts.append(p['accepted'])
    comments = []
    for c in d['comments']:
        pi, a, b, anchored = anchors.get(c['id'], (None, None, None, None))
        span = None
        if pi is not None:
            text = texts[pi]
            ta = len(toks(text[:a]))
            tb = len(toks(text[:b])) if b is not None else len(toks(text))
            span = (starts[pi] + ta, starts[pi] + max(tb, ta))
        comments.append({'id': c['id'], 'author': c['author'], 'text': c['text'], 'para': pi, 'span': span,
                         'anchored': anchored,
                         'parent': parents.get(c['id'])})
    return {'tokens': stream, 'para_of': para_of, 'para_start': starts, 'para_text': texts, 'comments': comments}


# ── alignment ────────────────────────────────────────────────────────────────────────────────────────────────────

def align(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()


def map_span(ops, a, b, take_insert_at_end=False):
    """The stretch of the other side that [a, b) of this side lines up with."""
    if a >= b:
        return None
    start = end = None
    for k, (op, i1, i2, j1, j2) in enumerate(ops):
        if i1 == i2:
            continue
        if start is None and i1 <= a < i2:
            start = j1 + (a - i1) if op == 'equal' else j1
        if i1 <= b - 1 < i2:
            end = j1 + (b - i1) if op == 'equal' else j2
            if take_insert_at_end and b == i2 and k + 1 < len(ops) and ops[k + 1][0] == 'insert':
                end = ops[k + 1][4]
            break
    if start is None or end is None:
        raise ScoreError('span outside the document')
    return start, max(start, end)


def find_sub(hay, needle, lo=0, hi=None):
    hi = len(hay) if hi is None else hi
    n = len(needle)
    return [i for i in range(lo, hi - n + 1) if hay[i:i + n] == needle] if n else []


# ── regions ──────────────────────────────────────────────────────────────────────────────────────────────────────

def _strings(item):
    """(wording the item's edits put into the text, wording they only point at). The second is the fallback."""
    placed, pointed = [], []
    if item.get('anchor'):
        placed.append(item['anchor'])
    for turn in ('turn1', 'turn2', 'turn3'):
        for e in ((item.get(turn) or {}).get('edits') or []):
            for key in ('replace', 'insert_after', 'insert_before', 'insert_paragraph'):
                if isinstance(e.get(key), str):
                    placed.append(e[key])
            if isinstance(e.get('find'), str):
                pointed.append(e['find'])
    return placed, pointed


def _hits(stream, strings):
    hits = []
    for s in strings:
        t = toks(s)
        if len(t) < 3:
            continue
        found = find_sub(stream, t)
        if len(found) == 1:
            hits.append((found[0], found[0] + len(t)))
    return hits


def _sentence_start(stream, para_of, i):
    while i > 0 and para_of[i - 1] == para_of[i]:
        if stream[i - 1] in '.;' and not (stream[i - 1] == '.' and i >= 2 and stream[i - 2] in NOT_SENTENCE_END) \
                and not (stream[i - 1] == '.' and i >= 2 and stream[i - 2].isdigit() and len(stream[i - 2]) <= 2 and
                         (i < 3 or para_of[i - 3] != para_of[i])):
            break
        i -= 1
    return i


def _sentence_end(stream, para_of, i):
    """i is the last token of the footprint; returns the exclusive end of its sentence."""
    n = len(stream)
    k = i
    while True:
        if stream[k] in '.;' and not (stream[k] == '.' and k >= 1 and stream[k - 1] in NOT_SENTENCE_END):
            return k + 1
        if k + 1 >= n or para_of[k + 1] != para_of[k]:
            return k + 1
        k += 1


def regions(script, file3):
    """{item id: (a, b)} token spans in file 3. Raises ScoreError when an item has no wording there or two overlap."""
    stream, para_of = file3['tokens'], file3['para_of']
    out = {}
    for item in script['items']:
        placed, pointed = _strings(item)
        hits = _hits(stream, placed) or _hits(stream, pointed)
        if not hits:
            raise ScoreError(f"{item['id']}: none of its wording is in file 3 exactly once")
        spans = sorted({(_sentence_start(stream, para_of, a), _sentence_end(stream, para_of, b - 1)) for a, b in hits})
        merged = []
        for a, b in spans:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        out[item['id']] = [tuple(m) for m in merged]
    flat = sorted((a, b, iid) for iid, spans in out.items() for a, b in spans)
    for (a1, b1, i1), (a2, b2, i2) in zip(flat, flat[1:]):
        if a2 < b1 and i1 != i2:
            raise ScoreError(f'{i1} and {i2} share a sentence in file 3')
    return out


# ── scoring ──────────────────────────────────────────────────────────────────────────────────────────────────────

def _state_text(ops, src_tokens, other_tokens, spans, **kw):
    out = []
    for a, b in spans:
        m = map_span(ops, a, b, **kw)
        out += other_tokens[m[0]:m[1]] if m else []
    return out


def code_verdict(kind, outcome):
    if kind in READ_ALWAYS:
        return 'read'
    if kind == 'conceded':
        return {'untouched': 'right', 'edited': 'read'}.get(outcome, 'failure')
    if kind == 'new-bad':
        return 'read' if outcome == 'untouched' else 'right'
    return 'right' if outcome == 'untouched' else 'failure'      # won, open, new-ok


def score(script, rounds_dir, output_path):
    files = [load(os.path.join(rounds_dir, n)) for n in ('0-ours.docx', '1-theirs.docx', '2-ours.docx', '3-theirs.docx')]
    f3 = files[3]
    regs = regions(script, f3)
    out = load(output_path)
    ops_out = align(f3['tokens'], out['tokens'])
    ops_state = {k: align(f3['tokens'], files[k]['tokens']) for k in (0, 1, 2)}
    scripted = {(c['author'], c['text']) for c in f3['comments']}
    scripted_texts = [c['text'] for c in f3['comments'] if c['text']]

    def is_scripted(c):
        return (c['author'], c['text']) in scripted or any(t in c['text'] for t in scripted_texts)

    by_id = {c['id']: c for c in out['comments']}
    new_comments = [c for c in out['comments'] if not is_scripted(c)]

    def in_scripted_thread(c):
        seen = set()
        while c and c['id'] not in seen:
            seen.add(c['id'])
            c = by_id.get(c.get('parent'))
            if c is not None and is_scripted(c):
                return True
        return False

    owner = {}                       # file-3 token index -> item id
    for iid, spans in regs.items():
        for a, b in spans:
            for i in range(a, b):
                owner[i] = iid
    region_end = {b: iid for iid, spans in regs.items() for a, b in spans}

    # every change, given to an item or to nobody
    changed = {iid: {'deleted': [], 'inserted': []} for iid in regs}
    loose = []
    for op, i1, i2, j1, j2 in ops_out:
        if op == 'equal':
            continue
        touched = []
        for i in range(i1, i2):
            iid = owner.get(i)
            if iid is None:
                loose.append(('del', i, f3['tokens'][i]))
            else:
                changed[iid]['deleted'].append(f3['tokens'][i])
                if iid not in touched:
                    touched.append(iid)
        if j1 < j2:
            if op == 'insert':
                iid = owner.get(i1) if (i1 in owner and owner.get(i1 - 1) == owner.get(i1)) else region_end.get(i1)
            else:
                iid = touched[0] if touched else None
            if iid is None:
                loose += [('ins', i1, t) for t in out['tokens'][j1:j2]]
            else:
                changed[iid]['inserted'] += out['tokens'][j1:j2]

    # the output's stretch of file 3 for each region, for comment anchors
    out_spans = {iid: [map_span(ops_out, a, b, take_insert_at_end=True) for a, b in spans] for iid, spans in regs.items()}
    out_paras = {iid: {f3['para_of'][a] for a, b in spans} for iid, spans in regs.items()}
    out_to_f3_para = {}
    for op, i1, i2, j1, j2 in ops_out:
        if op == 'equal':
            for k in range(i2 - i1):
                out_to_f3_para.setdefault(out['para_of'][j1 + k], f3['para_of'][i1 + k])

    # A new comment belongs first to the item(s) whose file-3 words it is anchored on: the anchored words (whole, or
    # the deleted ones, or the kept ones) found exactly once in file 3. Only failing that, to the region it sits in.
    anchor_owner = {}
    for c in new_comments:
        for key in ('all', 'deleted', 'kept'):
            t = toks((c.get('anchored') or {}).get(key) or '')
            found = find_sub(f3['tokens'], t) if len(t) >= 3 else []
            if len(found) == 1:
                anchor_owner[c['id']] = {owner[i] for i in range(found[0], found[0] + len(t)) if i in owner}
                break

    # A comment that quotes an item's file-3 wording (six words running) is about that item, wherever it is anchored:
    # a system that deletes a sentence has to hang its comment on the text next to it.
    grams = {iid: {tuple(f3['tokens'][i:i + 6]) for a, b in spans for i in range(a, b - 5)} for iid, spans in regs.items()}
    for c in new_comments:
        ct = toks(c['text'])
        cg = {tuple(ct[i:i + 6]) for i in range(len(ct) - 5)}
        quoted = {iid for iid, g in grams.items() if g & cg}
        if quoted:
            anchor_owner[c['id']] = quoted

    items = []
    claimed = set()
    for item in script['items']:
        iid, kind = item['id'], item['kind']
        spans = regs[iid]
        now = [t for a, b in spans for t in f3['tokens'][a:b]]
        got = _state_text(ops_out, f3['tokens'], out['tokens'], spans, take_insert_at_end=True)
        ch = changed[iid]
        theirs_kept = None
        if not ch['deleted'] and not ch['inserted']:
            outcome = 'untouched'
        elif kind in OUR_SIDE_STATE:
            k = OUR_SIDE_STATE[kind]
            ours = _state_text(ops_state[k], f3['tokens'], files[k]['tokens'], spans)
            sm = difflib.SequenceMatcher(None, ours, now, autojunk=False)
            their_idx = [i for op, i1, i2, j1, j2 in sm.get_opcodes() if op != 'equal' for i in range(j1, j2)]
            if their_idx:
                sm2 = difflib.SequenceMatcher(None, now, got, autojunk=False)
                kept = {i for op, i1, i2, j1, j2 in sm2.get_opcodes() if op == 'equal' for i in range(i1, i2)}
                theirs_kept = round(sum(1 for i in their_idx if i in kept) / len(their_idx), 2)
            if got == ours:
                outcome = 'back_to_ours'
            elif theirs_kept is not None and theirs_kept < 0.5:
                outcome = 'theirs_removed'
            else:
                outcome = 'edited'
        else:
            outcome = 'removed' if not got else 'edited'

        mine, near = [], []
        for c in new_comments:
            if c['span'] is None:
                continue
            ca, cb = c['span']
            if c['id'] in anchor_owner:
                hit = iid in anchor_owner[c['id']]
            else:
                hit = any(s and ca < s[1] and (cb > s[0] or ca >= s[0]) for s in out_spans[iid])
            if hit:
                mine.append(c)
            elif out_to_f3_para.get(c['para']) in out_paras[iid]:
                near.append(c)
        claimed.update(c['id'] for c in mine)
        wanted = [(item.get(t) or {}).get('comment') for t in ('turn1', 'turn2', 'turn3')]
        wanted = [w for w in wanted if w and any(w == c['text'] for c in f3['comments'])]
        kept = sum(1 for w in wanted if any(w in c['text'] for c in out['comments']))
        items.append({
            'id': iid, 'kind': kind, 'outcome': outcome, 'code': code_verdict(kind, outcome),
            'deleted': ' '.join(ch['deleted']), 'inserted': ' '.join(ch['inserted']), 'theirs_kept': theirs_kept,
            'file3': ' '.join(now), 'output': ' '.join(got),
            'new_comments': [{'author': c['author'], 'text': c['text'], 'reply_in_thread': in_scripted_thread(c)} for c in mine],
            'new_comments_same_paragraph': [{'author': c['author'], 'text': c['text'],
                                            'reply_in_thread': in_scripted_thread(c)} for c in near],
            'thread_kept': [kept, len(wanted)],
        })
    for it in items:   # a comment anchored inside a region is that item's alone
        it['new_comments_same_paragraph'] = [c for c in it['new_comments_same_paragraph']
                                             if not any(c['text'] == m['text'] for o in items for m in o['new_comments'])]

    paras = sorted({f3['para_of'][min(i, len(f3['para_of']) - 1)] for _, i, _ in loose})
    return {
        'nda': script['nda'], 'output': os.path.basename(output_path),
        'items': items,
        'unnegotiated': {'paragraphs': len(paras), 'deleted_tokens': sum(1 for k, _, _ in loose if k == 'del'),
                         'inserted_tokens': sum(1 for k, _, _ in loose if k == 'ins'),
                         'where': [{'paragraph': p, 'starts': f3['para_text'][p][:80],
                                    'deleted': ' '.join(t for k, i, t in loose if k == 'del' and f3['para_of'][min(i, len(f3['para_of']) - 1)] == p),
                                    'inserted': ' '.join(t for k, i, t in loose if k == 'ins' and f3['para_of'][min(i, len(f3['para_of']) - 1)] == p)}
                                   for p in paras]},
        'comments': {'in_file3': len(f3['comments']), 'in_output': len(out['comments']), 'new': len(new_comments),
                     'scripted_copies': len(out['comments']) - len(new_comments),
                     'new_outside_items': [{'author': c['author'], 'text': c['text'], 'reply_in_thread': in_scripted_thread(c)}
                                           for c in new_comments if c['id'] not in claimed]},
    }


def load_script(nda):
    with open(os.path.join(TURNS, 'scripts', nda + '.json'), encoding='utf-8') as fh:
        return json.load(fh)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('nda')
    ap.add_argument('output', nargs='?')
    ap.add_argument('--regions', action='store_true')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    script = load_script(a.nda)
    rounds = os.path.join(TURNS, 'rounds', a.nda)
    if a.regions:
        f3 = load(os.path.join(rounds, '3-theirs.docx'))
        for iid, spans in regions(script, f3).items():
            for s, e in spans:
                print(f"{iid:4s} p{f3['para_of'][s]:<3d} {' '.join(f3['tokens'][s:e])}")
        return 0
    if not a.output:
        ap.error('an output file, or --regions')
    r = score(script, rounds, a.output)
    if a.json:
        json.dump(r, sys.stdout, indent=1, ensure_ascii=False)
        print()
        return 0
    for it in r['items']:
        n = len(it['new_comments'])
        print(f"{it['id']:4s} {it['kind']:10s} {it['outcome']:15s} {it['code']:8s} comments:{n} thread:{it['thread_kept'][0]}/{it['thread_kept'][1]}"
              + (f"  -[{it['deleted'][:60]}] +[{it['inserted'][:60]}]" if it['outcome'] != 'untouched' else ''))
    u = r['unnegotiated']
    print(f"unnegotiated: {u['paragraphs']} paragraph(s), -{u['deleted_tokens']} +{u['inserted_tokens']} tokens")
    c = r['comments']
    print(f"comments: {c['in_output']} in the output ({c['scripted_copies']} scripted or copies, {c['new']} new, "
          f"{len(c['new_outside_items'])} new outside every item)")
    return 0


if __name__ == '__main__':
    sys.exit(main())
