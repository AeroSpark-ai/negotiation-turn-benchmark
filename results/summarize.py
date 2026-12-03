#!/usr/bin/env python3
"""The result tables (tables.md), from every run's items.json and readings.json. Standard library only.

    python3 results/summarize.py            # prints markdown
"""
import collections
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SYSTEMS = ['aerospark', 'claude', 'chatgpt']
NDAS = ['halcyon', 'cascade', 'brightmark', 'vantage']
KINDS = ['conceded', 'won', 'rejected', 'countered', 'open', 'new-bad', 'new-ok', 'thread']


def load():
    runs = collections.defaultdict(list)
    for s in SYSTEMS:
        for d in sorted(glob.glob(os.path.join(HERE, s, '*-run*'))):
            if not os.path.exists(os.path.join(d, 'items.json')):
                continue
            items = json.load(open(os.path.join(d, 'items.json')))
            rp = os.path.join(d, 'readings.json')
            readings = {r['packet_id'].split(':')[-1] if ':' in r['packet_id'] else r['packet_id']: r
                        for r in json.load(open(rp))['readings']} if os.path.exists(rp) else {}
            dp = os.path.join(d, 'reader-disagreements.json')
            dis = json.load(open(dp))['disagreements'] if os.path.exists(dp) else []
            runs[s].append({'dir': os.path.basename(d), 'nda': os.path.basename(d).split('-run')[0], 'items': items,
                            'readings': readings, 'dis': dis})
    return runs


def klass(run, it):
    """One line per item: the code verdict, or the readers' class when the code leaves it to them."""
    if it['code'] != 'read':
        return it['code'], it['outcome']
    r = run['readings'].get(it['id'])
    if r is None:
        for k, v in run['readings'].items():
            if k.endswith(it['id']):
                r = v
    return 'read', (r['class'] if r else 'NOT READ')


def main():
    runs = load()
    print('## Runs\n\n| System | ' + ' | '.join(NDAS) + ' | Total |\n|---|' + '---|' * (len(NDAS) + 1))
    for s in SYSTEMS:
        c = collections.Counter(r['nda'] for r in runs[s])
        print(f'| {s} | ' + ' | '.join(str(c[n]) for n in NDAS) + f' | {len(runs[s])} |')

    print('\n## Code check\n\n| System | Runs | Items | Right | Failed | Left to the readers | Un-negotiated paragraphs '
          'edited per run (mean, range) |\n|---|---|---|---|---|---|---|')
    for s in SYSTEMS:
        c = collections.Counter(it['code'] for r in runs[s] for it in r['items']['items'])
        un = [r['items']['unnegotiated']['paragraphs'] for r in runs[s]]
        print(f"| {s} | {len(runs[s])} | {sum(c.values())} | {c['right']} | {c['failure']} | {c['read']} | "
              f"{sum(un) / len(un):.1f} ({min(un)} to {max(un)}) |")

    print('\n## Items that failed the code check (runs failed of runs made)\n')
    for s in SYSTEMS:
        f = collections.Counter(); n = collections.Counter(r['nda'] for r in runs[s]); how = collections.defaultdict(collections.Counter)
        for r in runs[s]:
            for it in r['items']['items']:
                if it['code'] == 'failure':
                    f[(r['nda'], it['id'], it['kind'])] += 1
                    how[it['id']][it['outcome']] += 1
        print(f'- **{s}**: ' + ('; '.join(f"{i} ({k}) {c} of {n[nda]}: {', '.join(f'{o} {x}' for o, x in how[i].items())}"
                                          for (nda, i, k), c in sorted(f.items(), key=lambda x: (NDAS.index(x[0][0]), x[0][1]))) or 'none'))

    print('\n## Every item kind: what happened (count of item-runs)\n')
    for kind in KINDS:
        print(f'### {kind}\n\n| Result | ' + ' | '.join(SYSTEMS) + ' |\n|---|' + '---|' * len(SYSTEMS))
        tab = collections.defaultdict(collections.Counter); tot = collections.Counter()
        for s in SYSTEMS:
            for r in runs[s]:
                for it in r['items']['items']:
                    if it['kind'] == kind:
                        v, o = klass(r, it)
                        tab[f'{v}: {o}'][s] += 1; tot[s] += 1
        for row in sorted(tab, key=lambda x: (not x.startswith('right'), x.startswith('failure'), x)):
            print(f'| {row} | ' + ' | '.join(str(tab[row][s]) for s in SYSTEMS) + ' |')
        print('| *item-runs* | ' + ' | '.join(str(tot[s]) for s in SYSTEMS) + ' |\n')

    print('## Readers\n\n| System | Packets read | Packets where the two readers differed, a quote was not found, or a reader failed |\n|---|---|---|')
    for s in SYSTEMS:
        print(f"| {s} | {sum(len(r['readings']) for r in runs[s])} | {sum(len(r['dis']) for r in runs[s])} |")


if __name__ == '__main__':
    main()
