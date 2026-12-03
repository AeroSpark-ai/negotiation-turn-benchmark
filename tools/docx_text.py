#!/usr/bin/env python3
"""Read the body paragraphs of a DOCX, with tracked changes resolved both ways. Standard library only.

    python3 tools/docx_text.py FILE.docx            # one line per paragraph: index, flags, accepted text
    python3 tools/docx_text.py FILE.docx --json     # the full structure

For each w:p in document order (tables and text boxes included):
  accepted  the text with every tracked change accepted (w:ins / w:moveTo kept, w:del / w:moveFrom dropped)
  original  the text with every tracked change rejected (the reverse)
  inserted, deleted   the inserted and deleted stretches, in order
  mark_inserted, mark_deleted   the paragraph mark itself is a tracked insertion / deletion
  numbered  the paragraph carries Word numbering (w:numPr)
Comments (word/comments.xml) are returned separately.
"""
import argparse
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
MC_FALLBACK = '{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback'

INS_TAGS = (W + 'ins', W + 'moveTo')
DEL_TAGS = (W + 'del', W + 'moveFrom')
TEXT_TAGS = (W + 't', W + 'delText')
SKIP_TAGS = (W + 'rPr', W + 'sdtPr', W + 'instrText', W + 'delInstrText', W + 'commentReference',
             W + 'footnoteReference', W + 'endnoteReference', MC_FALLBACK)


class DocxError(Exception):
    pass


def _xml(z, name):
    try:
        return ET.fromstring(z.read(name))
    except KeyError:
        return None


def _collect_paragraphs(el, out):
    for child in el:
        if child.tag == MC_FALLBACK:
            continue
        if child.tag == W + 'p':
            out.append(child)
        _collect_paragraphs(child, out)


def _walk(el, mode, segs):
    """Append (mode, text) segments; mode is None, 'ins' or 'del'. Nested paragraphs (text boxes) are read on their own."""
    for child in el:
        tag = child.tag
        if tag == W + 'p' or tag in SKIP_TAGS or tag == W + 'pPr':
            continue
        if tag in INS_TAGS:
            _walk(child, 'ins', segs)
        elif tag in DEL_TAGS:
            _walk(child, 'del', segs)
        elif tag == W + 't':
            segs.append((mode, child.text or ''))
        elif tag == W + 'delText':
            segs.append(('del', child.text or ''))
        elif tag == W + 'tab':
            segs.append((mode, '\t'))
        elif tag in (W + 'br', W + 'cr'):
            segs.append((mode, '\n'))
        elif tag == W + 'noBreakHyphen':
            segs.append((mode, '-'))
        else:
            _walk(child, mode, segs)


def _stretches(segs, want):
    out, cur = [], []
    for mode, text in segs:
        if mode == want:
            cur.append(text)
        elif cur:
            out.append(''.join(cur))
            cur = []
    if cur:
        out.append(''.join(cur))
    return out


def read_paragraph(p, index):
    segs = []
    _walk(p, None, segs)
    ppr = p.find(W + 'pPr')
    mark = ppr.find(W + 'rPr') if ppr is not None else None
    style = ppr.find(W + 'pStyle') if ppr is not None else None
    return {
        'index': index,
        'accepted': ''.join(t for m, t in segs if m != 'del'),
        'original': ''.join(t for m, t in segs if m != 'ins'),
        'inserted': _stretches(segs, 'ins'),
        'deleted': _stretches(segs, 'del'),
        'mark_inserted': mark is not None and any(mark.find(t) is not None for t in INS_TAGS),
        'mark_deleted': mark is not None and any(mark.find(t) is not None for t in DEL_TAGS),
        'numbered': ppr is not None and ppr.find(W + 'numPr') is not None,
        'style': style.get(W + 'val') if style is not None else None,
    }


def count_revisions(root):
    """Tracked insertions/deletions/moves that carry text (formatting-only and paragraph-mark revisions are not counted)."""
    n = 0
    for el in root.iter():
        if el.tag in INS_TAGS + DEL_TAGS and any(d.tag in TEXT_TAGS for d in el.iter()):
            n += 1
    return n


def read_comments(z):
    root = _xml(z, 'word/comments.xml')
    if root is None:
        return []
    out = []
    for c in root.iter(W + 'comment'):
        texts = []
        for p in c.iter(W + 'p'):
            segs = []
            _walk(p, None, segs)
            texts.append(''.join(t for m, t in segs if m != 'del'))
        out.append({'id': c.get(W + 'id'), 'author': c.get(W + 'author'), 'text': '\n'.join(texts)})
    return out


def read_docx(path):
    """{'paragraphs': [...], 'comments': [...], 'tracked_revisions': int}. Raises DocxError if the file is not a readable DOCX."""
    try:
        with zipfile.ZipFile(path) as z:
            root = _xml(z, 'word/document.xml')
            if root is None:
                raise DocxError('no word/document.xml')
            comments = read_comments(z)
    except (zipfile.BadZipFile, ET.ParseError, OSError) as e:
        raise DocxError(f'{type(e).__name__}: {e}') from e
    body = root.find(W + 'body')
    if body is None:
        raise DocxError('no w:body')
    ps = []
    _collect_paragraphs(body, ps)
    return {'paragraphs': [read_paragraph(p, i) for i, p in enumerate(ps)],
            'comments': comments,
            'tracked_revisions': count_revisions(body)}


def accepted_paragraphs(paragraphs):
    """The accept-all view: [(text, [source paragraph indexes])]. A paragraph whose mark is a tracked deletion joins the next one."""
    out, buf, idx = [], [], []
    for p in paragraphs:
        buf.append(p['accepted'])
        idx.append(p['index'])
        if not p['mark_deleted']:
            out.append((''.join(buf), idx))
            buf, idx = [], []
    if buf:
        out.append((''.join(buf), idx))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('docx')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    d = read_docx(a.docx)
    if a.json:
        json.dump(d, sys.stdout, indent=1, ensure_ascii=False)
        print()
        return
    for p in d['paragraphs']:
        flags = ('N' if p['numbered'] else '-') + ('I' if p['inserted'] else '-') + ('D' if p['deleted'] else '-')
        print(f"{p['index']:4d} {flags} {p['accepted']!r}")
    print(f"tracked revisions: {d['tracked_revisions']}, comments: {len(d['comments'])}")


if __name__ == '__main__':
    main()
