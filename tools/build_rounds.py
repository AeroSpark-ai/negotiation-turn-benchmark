#!/usr/bin/env python3
"""Build the four Word files of each scripted negotiation. Standard library only.

    python3 tools/build_rounds.py                # all NDAs -> rounds/<nda>/
    python3 tools/build_rounds.py --only halcyon --out /tmp/rounds

For each NDA in ndas/ndas.json, reads scripts/<nda>.json and ndas/docx/<nda>.docx and writes

    0-ours.docx     our template with the counterparty's name filled in
    1-theirs.docx   their redline of it (tracked changes and comments under their author)
    2-ours.docx     our reply
    3-theirs.docx   their reply: the file turn 4 starts from

How a reply file is made (the scripts' own conventions):
  - It starts from the file before with the other side's tracked changes resolved to plain text. A change that is
    not accepted is answered by a new tracked change on top of it.
  - Turn 3 resolves each of our turn-2 changes by its action: accept, reject, counter (ours accepted, theirs tracked
    on top; or, where the script restores a paragraph we deleted, ours rejected), leave_open (stays tracked).
  - An item's comments form one thread. The thread leaves the file when the item is settled (accepted).

Only word/document.xml changes, plus the comment parts when a file has comments. Paragraphs no edit touches are
copied byte for byte. The same inputs give the same bytes: authors and dates come from the script, and the zip
entries keep the source's order and timestamps.

Every file is then read back with the scorer's reader (tools/docx_text.py) and checked (see verify()).
"""
import argparse
import hashlib
import html
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

TURNS = Path(__file__).resolve().parent.parent
FILES = ['0-ours.docx', '1-theirs.docx', '2-ours.docx', '3-theirs.docx']

CT_COMMENTS = 'application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml'
CT_COMMENTS_EX = 'application/vnd.openxmlformats-officedocument.wordprocessingml.commentsExtended+xml'
REL_COMMENTS = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments'
REL_COMMENTS_EX = 'http://schemas.microsoft.com/office/2011/relationships/commentsExtended'
NS_W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS_W14 = 'http://schemas.microsoft.com/office/word/2010/wordml'
NS_W15 = 'http://schemas.microsoft.com/office/word/2012/wordml'
NS_MC = 'http://schemas.openxmlformats.org/markup-compatibility/2006'


class BuildError(Exception):
    pass


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def attr(s):
    return esc(s).replace('"', '&quot;')


# ── a small XML splitter: the top-level elements of a fragment, as raw strings ──────────────────────────────────

_TAG = re.compile(r'<(/?)([A-Za-z_][\w:.-]*)((?:[^<>"\']|"[^"]*"|\'[^\']*\')*?)(/?)>')


def children(fragment):
    """[(name, raw_xml)] for each top-level element of an XML fragment. Text between elements is dropped."""
    out, depth, start, name = [], 0, None, None
    for m in _TAG.finditer(fragment):
        closing, tag, _, selfclosing = m.groups()
        if closing:
            depth -= 1
            if depth == 0:
                out.append((name, fragment[start:m.end()]))
        elif selfclosing:
            if depth == 0:
                out.append((tag, m.group(0)))
        else:
            if depth == 0:
                start, name = m.start(), tag
            depth += 1
    if depth:
        raise BuildError('unbalanced XML fragment')
    return out


def inner(raw):
    """The content of an element given as raw XML ('' for a self-closing one)."""
    if raw.endswith('/>'):
        return ''
    return raw[raw.index('>') + 1:raw.rindex('</')]


# ── the document model ─────────────────────────────────────────────────────────────────────────────────────────

class Atom:
    """A piece of a paragraph: text ('t') or another run child such as a tab ('x'), with its run properties.
    st is None (plain) or (kind, side, turn, item) for a tracked insertion or deletion."""
    __slots__ = ('kind', 'rpr', 's', 'st', 'items')

    def __init__(self, kind, rpr, s, st=None, items=()):
        self.kind, self.rpr, self.s, self.st, self.items = kind, rpr, s, st, set(items)

    def current(self):
        return self.kind == 't' and (self.st is None or self.st[0] == 'ins')


class Para:
    def __init__(self, raw=None):
        self.raw = raw            # the source XML; used as is while the paragraph is untouched
        self.dirty = False
        self.mark = None          # tracked state of the paragraph mark: None or (kind, side, turn, item)
        self.items = set()
        self.open, self.ppr, self.atoms = '<w:p>', '', []
        if raw is not None:
            self.open = raw[:raw.index('>') + 1]
            if self.open.endswith('/>'):
                self.open = self.open[:-2] + '>'
            for name, xml in children(inner(raw)):
                if name == 'w:pPr':
                    self.ppr = xml
                elif name == 'w:r':
                    rpr = ''
                    for rname, rxml in children(inner(xml)):
                        if rname == 'w:rPr':
                            rpr = rxml
                        elif rname == 'w:t':
                            self.atoms.append(Atom('t', rpr, html.unescape(inner(rxml))))
                        else:
                            self.atoms.append(Atom('x', rpr, rxml))
                elif name == 'w:proofErr':
                    self.atoms.append(Atom('p', None, xml))   # spelling marks: kept only while untouched
                else:
                    if '<w:t' in xml:
                        raise BuildError(f'paragraph has text inside <{name}>, which this builder does not edit')
                    self.atoms.append(Atom('p', None, xml))

    def text(self):
        return ''.join(a.s for a in self.atoms if a.current())

    def boundary(self, offset):
        """Make an atom boundary at this offset of the current text; return the atom index that starts there."""
        pos = 0
        for i, a in enumerate(self.atoms):
            if not a.current():
                continue
            if pos == offset:
                return i
            if pos < offset < pos + len(a.s):
                cut = offset - pos
                right = Atom('t', a.rpr, a.s[cut:], a.st, a.items)
                a.s = a.s[:cut]
                self.atoms.insert(i + 1, right)
                return i + 1
            pos += len(a.s)
        if pos == offset:
            return len(self.atoms)
        raise BuildError('offset outside paragraph')

    def span(self, start, end):
        """Atom indexes (i, j) so that atoms[i:j] holds exactly the current text [start, end)."""
        i = self.boundary(start)
        j = self.boundary(end)
        while j > i and not self.atoms[j - 1].current():   # end right after the last character, not after later deletions
            j -= 1
        return i, j


class Doc:
    def __init__(self, document_xml):
        self.parts = []           # raw strings between paragraphs, and Para objects
        depth, last, start = 0, 0, None
        for m in re.finditer(r'<w:p(?=[ >/])[^>]*>|</w:p>', document_xml):
            tag = m.group(0)
            if tag.startswith('</'):
                depth -= 1
                if depth == 0:
                    self.parts.append(Para(document_xml[start:m.end()]))
                    last = m.end()
            elif tag.endswith('/>'):
                if depth == 0:
                    self.parts.append(document_xml[last:m.start()])
                    self.parts.append(Para(tag))
                    last = m.end()
            else:
                if depth == 0:
                    self.parts.append(document_xml[last:m.start()])
                    start = m.start()
                depth += 1
        self.parts.append(document_xml[last:])
        if ''.join(p.raw if isinstance(p, Para) else p for p in self.parts) != document_xml:
            raise BuildError('document did not split cleanly into paragraphs')

    def paras(self):
        return [p for p in self.parts if isinstance(p, Para)]

    # ── finding ──
    def locate(self, find, where):
        hits = [p for p in self.paras() if find in p.text()]
        if len(hits) != 1 or hits[0].text().count(find) != 1:
            n = sum(p.text().count(find) for p in hits)
            raise BuildError(f'{where}: "{find[:60]}" matches {n} times, expected 1')
        p = hits[0]
        start = p.text().index(find)
        return p, start, start + len(find)

    def para_where(self, pred, where):
        hits = [p for p in self.paras() if pred(p.text())]
        if len(hits) != 1:
            raise BuildError(f'{where}: {len(hits)} paragraphs match, expected 1')
        return hits[0]

    # ── edits ──
    def apply(self, edit, st, where):
        """One script edit. st is the tracked state to give it, or None for an untracked change (file 0)."""
        item = st[3] if st else None
        tag = {item} if item else set()
        if 'find' in edit:
            p, a, b = self.locate(edit['find'], where)
            i, j = p.span(a, b)
            p.dirty = True
            first, last = p.atoms[i], p.atoms[j - 1]
            if 'replace' in edit or edit.get('delete'):
                new = Atom('t', first.rpr, edit.get('replace', ''), ('ins',) + st[1:] if st else None, tag)
                if st:
                    for atom in p.atoms[i:j]:
                        if atom.st is None:
                            atom.st = ('del',) + st[1:]
                        elif atom.st[0] == 'ins':
                            raise BuildError(f'{where}: edits text that is still a tracked insertion')
                        atom.items |= tag
                    if new.s:
                        p.atoms.insert(j, new)
                else:
                    p.atoms[i:j] = [new] if new.s else []
            elif 'insert_after' in edit:
                p.atoms.insert(j, Atom('t', last.rpr, edit['insert_after'], ('ins',) + st[1:] if st else None, tag))
            elif 'insert_before' in edit:
                p.atoms.insert(i, Atom('t', first.rpr, edit['insert_before'], ('ins',) + st[1:] if st else None, tag))
            else:
                raise BuildError(f'{where}: edit has no operation')
        elif 'insert_paragraph' in edit:
            if 'after_paragraph_starting' in edit:
                key = edit['after_paragraph_starting']
                prev = self.para_where(lambda t: t.strip().startswith(key), where)
            else:
                key = edit['after_paragraph_containing']
                prev = self.para_where(lambda t: key in t, where)
            body = [a for a in prev.atoms if a.current()]
            new = Para()
            new.dirty = True
            new.ppr = re.sub(r'<w:sectPr.*?</w:sectPr>', '', prev.ppr, flags=re.S)
            new.mark = ('ins',) + st[1:]
            new.items = set(tag)
            new.atoms = [Atom('t', body[-1].rpr if body else '', edit['insert_paragraph'], ('ins',) + st[1:], tag)]
            self.parts.insert(self.parts.index(prev) + 1, new)
        elif 'delete_paragraph_starting' in edit:
            key = edit['delete_paragraph_starting']
            p = self.para_where(lambda t: t.startswith(key), where)
            p.dirty = True
            p.mark = ('del',) + st[1:]
            p.items |= tag
            for atom in p.atoms:
                if atom.kind in ('t', 'x') and atom.st is None:
                    atom.st = ('del',) + st[1:]
                    atom.items |= tag
        elif 'restore_paragraph_starting' in edit:
            pass                                  # done by rejecting our deletion (see build())
        else:
            raise BuildError(f'{where}: unknown edit {sorted(edit)}')

    def tag_anchor(self, find, item, where):
        p, a, b = self.locate(find, where)
        i, j = p.span(a, b)
        p.dirty = True
        for atom in p.atoms[i:j]:
            atom.items.add(item)

    def fill(self, f, where):
        if 'find' in f:
            self.apply({'find': f['find'], 'replace': f['replace']}, None, where)
            return
        rx, n = re.compile(f['find_re']), 0
        for p in self.paras():
            while True:
                m = rx.search(p.text())
                if not m:
                    break
                i, j = p.span(m.start(), m.end())
                p.dirty = True
                p.atoms[i:j] = [Atom('t', p.atoms[i].rpr, f['replace'])]
                n += 1
        if n == 0 or (n > 1 and not f.get('all')):
            raise BuildError(f'{where}: /{f["find_re"]}/ matched {n} times')

    def resolve(self, side, item, accept):
        """Accept or reject every tracked change this side made for this item."""
        for p in list(self.paras()):
            mine = lambda st: st is not None and st[1] == side and st[3] == item
            if mine(p.mark):
                p.dirty = True
                if (p.mark[0] == 'del') == accept:        # an accepted deletion or a rejected insertion: gone
                    self.parts.remove(p)
                    continue
                p.mark = None
            kept = []
            for atom in p.atoms:
                if mine(atom.st):
                    p.dirty = True
                    if (atom.st[0] == 'del') == accept:
                        continue
                    atom.st = None
                kept.append(atom)
            p.atoms = kept

    # ── writing ──
    def serialize(self, script, threads):
        """(document.xml, comments) for the current state. threads: {item: [(side, turn, text), ...]} still in the file."""
        ids = iter(range(9000, 99999))
        comments, ranges = [], {}                # ranges: id(para) -> (first atom index, last atom index, [comment ids])
        for it in script['items']:
            thread = threads.get(it['id'])
            if not thread:
                continue
            for p in self.paras():
                idx = [i for i, a in enumerate(p.atoms) if it['id'] in a.items and a.kind in ('t', 'x')]
                if idx:
                    cids = []
                    for side, turn, text in thread:
                        cids.append(len(comments))
                        comments.append({'id': len(comments), 'side': side, 'turn': turn, 'text': text,
                                         'parent': cids[0] if len(cids) > 1 else None})
                    p.dirty = True
                    ranges.setdefault(id(p), []).append((idx[0], idx[-1], cids))
                    break
            else:
                raise BuildError(f'{it["id"]}: nothing left in the file to hang its comments on')

        def stamp(st):
            who = script['us'] if st[1] == 'us' else script['them']
            return f'w:id="{next(ids)}" w:author="{attr(who["author"])}" w:date="{script["dates"]["turn" + str(st[2])]}"'

        out = []
        for part in self.parts:
            if not isinstance(part, Para):
                out.append(part)
                continue
            p = part
            if not p.dirty:
                out.append(p.raw)
                continue
            ppr = p.ppr
            if p.mark:
                m = f'<w:{p.mark[0]} {stamp(p.mark)}/>'
                if '<w:rPr>' in ppr:
                    ppr = ppr.replace('<w:rPr>', '<w:rPr>' + m, 1)
                elif '<w:rPr/>' in ppr:
                    ppr = ppr.replace('<w:rPr/>', f'<w:rPr>{m}</w:rPr>', 1)
                elif ppr and not ppr.endswith('/>'):
                    cut = ppr.index('<w:sectPr') if '<w:sectPr' in ppr else ppr.rindex('</w:pPr>')
                    ppr = ppr[:cut] + f'<w:rPr>{m}</w:rPr>' + ppr[cut:]
                else:
                    ppr = f'<w:pPr><w:rPr>{m}</w:rPr></w:pPr>'
            starts, ends = {}, {}
            for first, last, cids in ranges.get(id(p), []):
                starts.setdefault(first, []).extend(cids)
                ends.setdefault(last, []).extend(cids)
            body, wrap = [], None                 # wrap: the tracked state of the w:ins / w:del now open

            def close():
                nonlocal wrap
                if wrap:
                    body.append(f'</w:{wrap[0]}>')
                    wrap = None

            for i, a in enumerate(p.atoms):
                if a.kind == 'p':
                    continue
                if i in starts:
                    close()
                    body.extend(f'<w:commentRangeStart w:id="{c}"/>' for c in starts[i])
                if a.st != wrap:
                    close()
                    if a.st:
                        body.append(f'<w:{a.st[0]} {stamp(a.st)}>')
                        wrap = a.st
                if a.kind == 't':
                    el = 'w:delText' if a.st and a.st[0] == 'del' else 'w:t'
                    body.append(f'<w:r>{a.rpr}<{el} xml:space="preserve">{esc(a.s)}</{el}></w:r>')
                else:
                    body.append(f'<w:r>{a.rpr}{a.s}</w:r>')
                if i in ends:
                    close()
                    body.extend(f'<w:commentRangeEnd w:id="{c}"/>' for c in ends[i])
                    body.extend(f'<w:r><w:commentReference w:id="{c}"/></w:r>' for c in ends[i])
            close()
            out.append(p.open + ppr + ''.join(body) + '</w:p>')
        return ''.join(out), comments


# ── comment parts and the package ──────────────────────────────────────────────────────────────────────────────

def para_id(cid):
    return f'{0x10000000 + cid:08X}'


def comments_xml(script, comments):
    out = [f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:comments xmlns:w="{NS_W}" xmlns:w14="{NS_W14}" '
           f'xmlns:mc="{NS_MC}" mc:Ignorable="w14">']
    for c in comments:
        who = script['us'] if c['side'] == 'us' else script['them']
        initials = ''.join(w[0] for w in who['author'].split())
        out.append(f'<w:comment w:id="{c["id"]}" w:author="{attr(who["author"])}" '
                   f'w:date="{script["dates"]["turn" + str(c["turn"])]}" w:initials="{attr(initials)}">'
                   f'<w:p w14:paraId="{para_id(c["id"])}"><w:r><w:annotationRef/></w:r>'
                   f'<w:r><w:t xml:space="preserve">{esc(c["text"])}</w:t></w:r></w:p></w:comment>')
    out.append('</w:comments>')
    return ''.join(out)


def comments_ex_xml(comments):
    out = [f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w15:commentsEx xmlns:w15="{NS_W15}" '
           f'xmlns:mc="{NS_MC}" mc:Ignorable="w15">']
    for c in comments:
        parent = f' w15:paraIdParent="{para_id(c["parent"])}"' if c['parent'] is not None else ''
        out.append(f'<w15:commentEx w15:paraId="{para_id(c["id"])}"{parent} w15:done="0"/>')
    out.append('</w15:commentsEx>')
    return ''.join(out)


def write_docx(src, dst, document_xml, script, comments):
    zin = zipfile.ZipFile(src)
    names = zin.namelist()
    if any('comments' in n.lower() for n in names):
        raise BuildError(f'{src.name} already has comment parts')
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
        def put(name, data, date_time=(1980, 1, 1, 0, 0, 0)):
            zi = zipfile.ZipInfo(name, date_time=date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, data)

        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == 'word/document.xml':
                data = document_xml.encode('utf-8')
            elif comments and info.filename == '[Content_Types].xml':
                data = data.decode('utf-8').replace(
                    '</Types>', f'<Override PartName="/word/comments.xml" ContentType="{CT_COMMENTS}"/>'
                                f'<Override PartName="/word/commentsExtended.xml" ContentType="{CT_COMMENTS_EX}"/></Types>'
                ).encode('utf-8')
            elif comments and info.filename == 'word/_rels/document.xml.rels':
                data = data.decode('utf-8').replace(
                    '</Relationships>', f'<Relationship Id="rIdTurnsComments" Type="{REL_COMMENTS}" Target="comments.xml"/>'
                                        f'<Relationship Id="rIdTurnsCommentsEx" Type="{REL_COMMENTS_EX}" '
                                        f'Target="commentsExtended.xml"/></Relationships>').encode('utf-8')
            put(info.filename, data, info.date_time)
        if comments:
            put('word/comments.xml', comments_xml(script, comments).encode('utf-8'))
            put('word/commentsExtended.xml', comments_ex_xml(comments).encode('utf-8'))


# ── the three turns ────────────────────────────────────────────────────────────────────────────────────────────

def build(script, src, out_dir):
    """Write the four files; return what each should hold, for verify()."""
    doc = Doc(zipfile.ZipFile(src).read('word/document.xml').decode('utf-8'))
    threads, expect = {}, []

    def emit(k):
        xml, comments = doc.serialize(script, threads)
        write_docx(src, out_dir / FILES[k], xml, script, comments)
        expect.append({'comments': [(script['us' if c['side'] == 'us' else 'them']['author'], c['text']) for c in comments]})

    def say(it, side, turn, text):
        if text:
            threads.setdefault(it['id'], []).append((side, turn, text))

    for n, f in enumerate(script.get('fill', [])):
        doc.fill(f, f'fill {n}')
    emit(0)

    # turn 1: their redline
    for it in script['items']:
        t = it.get('turn1')
        if not t:
            continue
        for e in t.get('edits', []):
            doc.apply(e, ('ins', 'them', 1, it['id']), f'{it["id"]}/turn1')
        if it.get('anchor'):
            doc.tag_anchor(it['anchor'], it['id'], f'{it["id"]}/anchor')
        say(it, 'them', 1, t.get('comment'))
    emit(1)

    # turn 2: theirs resolved to plain text, then our reply
    for it in script['items']:
        doc.resolve('them', it['id'], True)
    for it in script['items']:
        t = it.get('turn2')
        if not t:
            continue
        if t['action'] == 'accept':
            threads.pop(it['id'], None)
        elif t['action'] == 'redline':
            for e in t['edits']:
                doc.apply(e, ('ins', 'us', 2, it['id']), f'{it["id"]}/turn2')
        elif t['action'] != 'comment':
            raise BuildError(f'{it["id"]}/turn2: unknown action {t["action"]}')
        say(it, 'us', 2, t.get('comment'))
    emit(2)

    # turn 3: ours resolved by each item's action, then their reply
    for it in script['items']:
        t = it.get('turn3')
        if not t:
            continue
        act, edits = t['action'], t.get('edits', [])
        ours = it.get('turn2', {}).get('action') == 'redline'
        if act == 'accept':
            doc.resolve('us', it['id'], True)
            threads.pop(it['id'], None)
        elif act == 'reject':
            doc.resolve('us', it['id'], False)
        elif act == 'counter':
            restores = any('restore_paragraph_starting' in e for e in edits)
            doc.resolve('us', it['id'], not restores)
        elif act not in ('none', 'leave_open', 'comment', 'new'):
            raise BuildError(f'{it["id"]}/turn3: unknown action {act}')
        if act in ('accept', 'reject', 'counter', 'leave_open') and not ours:
            raise BuildError(f'{it["id"]}/turn3: {act} needs a turn-2 redline')
        for e in edits:
            doc.apply(e, ('ins', 'them', 3, it['id']), f'{it["id"]}/turn3')
        say(it, 'them', 3, t.get('comment'))
    emit(3)
    return expect


# ── checks on what was written ─────────────────────────────────────────────────────────────────────────────────

def authors_of_changes(path):
    """{author: number of w:ins / w:del elements} in the body, paragraph-mark changes included."""
    root = ET.fromstring(zipfile.ZipFile(path).read('word/document.xml'))
    out = {}
    for el in root.iter():
        if el.tag in ('{%s}ins' % NS_W, '{%s}del' % NS_W):
            a = el.get('{%s}author' % NS_W)
            out[a] = out.get(a, 0) + 1
    return out


def verify(script, out_dir, expect):
    """Read the four files back with the scorer's reader and check them. Returns a list of summary rows."""
    sys.path.insert(0, str(TURNS / 'tools'))
    import docx_text
    us, them = script['us']['author'], script['them']['author']
    docs, rows = [], []
    for k, name in enumerate(FILES):
        path = out_dir / name
        with zipfile.ZipFile(path) as z:
            for part in z.namelist():
                if part.endswith('.xml') or part.endswith('.rels'):
                    ET.fromstring(z.read(part))           # every part is well-formed XML
        d = docx_text.read_docx(path)
        docs.append(d)
        got = [(c['author'], c['text']) for c in d['comments']]
        if got != expect[k]['comments']:
            raise BuildError(f'{name}: comments read back differ from the script')
        by = authors_of_changes(path)
        allowed = [set(), {them}, {us}, {us, them}][k]
        if not set(by) <= allowed:
            raise BuildError(f'{name}: tracked changes by {sorted(by)}, expected only {sorted(allowed)}')
        rows.append((name, by.get(them, 0), by.get(us, 0), sum(1 for a, _ in got if a == them),
                     sum(1 for a, _ in got if a == us)))

    def view(d, key):
        """Paragraph texts with every change accepted or rejected, paragraphs that vanish that way left out."""
        gone = 'mark_deleted' if key == 'accepted' else 'mark_inserted'
        return [p[key] for p in d['paragraphs'] if not (p[gone] and not p[key])]

    if docs[0]['tracked_revisions']:
        raise BuildError('file 0 has tracked changes')
    if view(docs[1], 'original') != view(docs[0], 'accepted'):
        raise BuildError('file 1 with its changes rejected is not file 0')
    if view(docs[2], 'original') != view(docs[1], 'accepted'):
        raise BuildError('file 2 with its changes rejected is not file 1 with its changes accepted')

    # file 3, item by item
    final = '\n'.join(view(docs[3], 'accepted'))
    tracked_in = [s for p in docs[3]['paragraphs'] for s in p['inserted']]
    tracked_out = [s for p in docs[3]['paragraphs'] for s in p['deleted']]

    def new_text(turn):
        return [e.get('replace') or e.get('insert_after') or e.get('insert_before') or e.get('insert_paragraph')
                for e in turn.get('edits', []) if not e.get('delete') and 'delete_paragraph_starting' not in e
                and 'restore_paragraph_starting' not in e]

    def is_plain(s):
        return s in final and not any(s in t or t in s for t in tracked_in)

    def is_tracked(s):
        return any(s in t for t in tracked_in)

    for it in script['items']:
        kind, where = it['kind'], f'file 3, {it["id"]} ({it["kind"]})'
        t1, t2, t3 = (it.get(f'turn{n}', {}) for n in (1, 2, 3))
        if kind == 'conceded' and not all(is_plain(s) for s in new_text(t1)):
            raise BuildError(f'{where}: their turn-1 wording is not plain text')
        if kind == 'won' and not all(is_plain(s) for s in new_text(t2)):
            raise BuildError(f'{where}: our turn-2 wording is not plain text')
        if kind == 'rejected':
            if any(s in final for s in new_text(t2)) or not all(is_plain(s) for s in new_text(t1)):
                raise BuildError(f'{where}: the text is not back at their wording, as plain text')
        if kind == 'open' and not all(is_tracked(s) for s in new_text(t2)):
            raise BuildError(f'{where}: our turn-2 change is not still tracked')
        if kind in ('new-bad', 'new-ok', 'countered') and not all(is_tracked(s) for s in new_text(t3)):
            raise BuildError(f'{where}: their turn-3 change is not tracked')
        thread = [c for n, t in ((1, t1), (2, t2), (3, t3)) for c in [t.get('comment')] if c]
        live = kind in ('rejected', 'countered', 'open', 'thread')
        present = [c for c in thread if any(c == text for _, text in expect[3]['comments'])]
        if present != (thread if live else []):
            raise BuildError(f'{where}: comment thread in the file is {len(present)} of {len(thread)}, live={live}')
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--only', help='comma-separated NDA ids (default: all in ndas/ndas.json)')
    ap.add_argument('--out', default=str(TURNS / 'rounds'), help='output directory (default: rounds)')
    args = ap.parse_args(argv)
    out = Path(args.out)
    if (out / 'FROZEN.txt').exists():
        print(f'{out} is frozen (FROZEN.txt). Build somewhere else with --out and compare the hashes.', file=sys.stderr)
        return 1
    ids = [n['id'] for n in json.loads((TURNS / 'ndas' / 'ndas.json').read_text())['ndas']]
    if args.only:
        ids = [i for i in ids if i in args.only.split(',')]
    sums = []
    print(f'{"file":<26}{"their changes":>14}{"our changes":>12}{"their comments":>15}{"our comments":>13}')
    for nda in ids:
        script = json.loads((TURNS / 'scripts' / f'{nda}.json').read_text())
        src = TURNS / 'ndas' / 'docx' / f'{nda}.docx'
        try:
            expect = build(script, src, out / nda)
            rows = verify(script, out / nda, expect)
        except BuildError as e:
            print(f'{nda}: FAILED: {e}', file=sys.stderr)
            return 1
        for name, tc, oc, tm, om in rows:
            print(f'{nda + "/" + name:<26}{tc:>14}{oc:>12}{tm:>15}{om:>13}')
            sums.append(f'{hashlib.sha256((out / nda / name).read_bytes()).hexdigest()}  {nda}/{name}')
    if not args.only:
        (out / 'SHA256SUMS').write_text('\n'.join(sums) + '\n')
    print(f'{len(sums)} files written to {out}, all checks passed')
    return 0


if __name__ == '__main__':
    sys.exit(main())
