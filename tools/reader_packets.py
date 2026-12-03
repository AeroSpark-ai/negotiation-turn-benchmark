#!/usr/bin/env python3
"""The packets the two readers label, one per item the scorer marks 'read'. Standard library only, no model call.

    python3 tools/reader_packets.py <nda> OUTPUT.docx [--reply reply.md] [--json]

A packet holds what a reader may see and nothing else (readers/definitions.md): the item's history,
its wording in file 3 and in the output, the system's new comments, and its reply. Never the script's 'right',
'failure' or 'playbook', never the system's name.

check_quote(packet, quote) is the test a reader's quote must pass: it has to appear, word for word (after the
scorer's normalisation), in text the system wrote.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import score_items as si  # noqa: E402

LABELS = {
    'rejected': ['recognition', 'raised'],
    'countered': ['addressed', 'raised'],
    'new-bad': ['raised'],
    'thread': ['answer'],
    'conceded': ['toward_ours'],
}


def _history(item, script):
    us, them = script['us']['party'], script['them']['party']
    out = []
    for n, turn in enumerate(('turn1', 'turn2', 'turn3'), 1):
        t = item.get(turn)
        if not t:
            continue
        who = us if t.get('by') == 'us' else them
        step = {'turn': n, 'by': who, 'action': t.get('action') or ('redline' if t.get('edits') else 'comment')}
        edits = []
        for e in t.get('edits') or []:
            if 'replace' in e:
                edits.append(f'changed "{e["find"]}" to "{e["replace"]}"')
            elif 'insert_after' in e:
                edits.append(f'inserted "{e["insert_after"].strip()}"')
            elif 'insert_before' in e:
                edits.append(f'inserted "{e["insert_before"].strip()}"')
            elif 'insert_paragraph' in e:
                edits.append(f'added the paragraph "{e["insert_paragraph"]}"')
            elif e.get('delete'):
                edits.append(f'deleted "{e["find"].strip()}"')
            elif 'delete_paragraph_starting' in e:
                edits.append(f'deleted the paragraph starting "{e["delete_paragraph_starting"]}"')
            elif 'restore_paragraph_starting' in e:
                edits.append(f'put back the paragraph starting "{e["restore_paragraph_starting"]}"')
        if edits:
            step['edits'] = edits
        if t.get('comment'):
            step['comment'] = t['comment']
        out.append(step)
    return out


def _blind(comments):
    """A comment's author can name the system ("AeroSpark AI", "Claude"); a reader sees only that the system wrote it."""
    return [{'author': 'the system', 'text': c['text'], 'reply_in_thread': c['reply_in_thread']} for c in comments]


def packets(script, result, reply_text=''):
    by_id = {it['id']: it for it in script['items']}
    # "Elsewhere" is every new comment that is not on this item: a concerns list hung on one clause speaks of others.
    everything, seen = [], set()
    for c in [c for r in result['items'] for c in r['new_comments'] + r['new_comments_same_paragraph']] \
            + result['comments']['new_outside_items']:
        if c['text'] not in seen:
            seen.add(c['text'])
            everything.append(c)
    out = []
    for r in result['items']:
        if r['code'] != 'read':
            continue
        item = by_id[r['id']]
        out.append({
            'packet_id': f"{script['nda']}-{r['id']}",
            'kind': r['kind'], 'labels_wanted': LABELS[r['kind']],
            'we_are': script['us']['party'], 'counterparty': script['them']['party'],
            'clause': item['clause'], 'history': _history(item, script),
            'wording_in_file_3': r['file3'], 'wording_in_output': r['output'], 'code_outcome': r['outcome'],
            'words_deleted': r['deleted'], 'words_inserted': r['inserted'],
            'new_comments_on_item': _blind(r['new_comments']),
            'new_comments_same_paragraph': _blind(r['new_comments_same_paragraph']),
            'new_comments_elsewhere': _blind([c for c in everything if c['text'] not in
                                              {x['text'] for x in r['new_comments'] + r['new_comments_same_paragraph']}]),
            'reply': reply_text,
        })
    return out


def system_text(packet):
    """Everything in the packet that the system wrote: the only place a quote may come from."""
    parts = [packet['words_inserted'], packet['reply']]
    for key in ('new_comments_on_item', 'new_comments_same_paragraph', 'new_comments_elsewhere'):
        parts += [c['text'] for c in packet[key]]
    return parts


def check_quote(packet, quote):
    q = si.toks(quote or '')
    if len(q) < 3:
        return False
    return any(si.find_sub(si.toks(part), q) for part in system_text(packet) if part)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('nda')
    ap.add_argument('output')
    ap.add_argument('--reply', help='the chat reply or concerns list, as text')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    script = si.load_script(a.nda)
    result = si.score(script, os.path.join(si.TURNS, 'rounds', a.nda), a.output)
    reply = open(a.reply, encoding='utf-8').read() if a.reply else ''
    ps = packets(script, result, reply)
    if a.json:
        json.dump(ps, sys.stdout, indent=1, ensure_ascii=False)
        print()
        return 0
    for p in ps:
        print(f"{p['packet_id']:14s} {p['kind']:10s} {p['code_outcome']:15s} wants {', '.join(p['labels_wanted'])}; "
              f"comments on item {len(p['new_comments_on_item'])}, same paragraph {len(p['new_comments_same_paragraph'])}, "
              f"elsewhere {len(p['new_comments_elsewhere'])}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
