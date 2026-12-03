import json, zipfile, re, html, sys, collections
root = sys.argv[1]
total_bad = 0
for nda in ['halcyon', 'vantage', 'cascade', 'brightmark']:
    s = json.load(open(f'{root}/scripts/{nda}.json'))
    x = zipfile.ZipFile(f'{root}/ndas/docx/{nda}.docx').read('word/document.xml').decode()
    paras = [html.unescape(re.sub(r'<[^>]+>', '', p)) for p in re.findall(r'<w:p[ >].*?</w:p>', x, flags=re.S)]
    deleted = {}
    bad = []
    def one(pred, what, iid):
        hits = [i for i, p in enumerate(paras) if pred(p)]
        if len(hits) != 1 or (what and paras[hits[0]].count(what) != 1):
            bad.append((iid, what or 'paragraph', hits)); return None
        return hits[0]
    for turn in ['turn1', 'turn2', 'turn3']:
        for it in s['items']:
            for e in it.get(turn, {}).get('edits', []):
                iid = f"{it['id']}/{turn}"
                if 'find' in e:
                    f = e['find']; i = one(lambda p: f in p, f, iid)
                    if i is None: continue
                    if 'replace' in e: new = e['replace']
                    elif 'insert_after' in e: new = f + e['insert_after']
                    elif 'insert_before' in e: new = e['insert_before'] + f
                    elif e.get('delete'): new = ''
                    else: bad.append((iid, 'no op', [])); continue
                    paras[i] = paras[i].replace(f, new)
                elif 'insert_paragraph' in e:
                    k = e.get('after_paragraph_starting'); c = e.get('after_paragraph_containing')
                    i = one((lambda p: p.strip().startswith(k)) if k else (lambda p: c in p), None, iid)
                    if i is not None: paras.insert(i + 1, e['insert_paragraph'])
                elif 'delete_paragraph_starting' in e:
                    k = e['delete_paragraph_starting']; i = one(lambda p: p.startswith(k), None, iid)
                    if i is not None: deleted[k] = (i, paras.pop(i))
                elif 'restore_paragraph_starting' in e:
                    k = e['restore_paragraph_starting']
                    if k in deleted: paras.insert(*deleted.pop(k))
                    else: bad.append((iid, 'nothing to restore', []))
                else: bad.append((iid, 'unknown edit', list(e)))
    kinds = collections.Counter(it['kind'] for it in s['items'])
    need = {'conceded','won','rejected','countered','open','new-bad','new-ok','thread'}
    print(nda, len(s['items']), 'items', dict(kinds), '| missing kinds:', sorted(need - set(kinds)), '| problems:', bad)
    total_bad += len(bad)
print('TOTAL problems:', total_bad)
