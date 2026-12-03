#!/usr/bin/env python3
"""Score every filed run: the code check (items.json), then the two readers (readings.json).

    python3 results/score_all.py [--system aerospark|claude|chatgpt] [--no-readers] [--jobs 4]
    python3 results/score_all.py --check        # re-make every code check and compare it with the filed items.json

A run that already has items.json / readings.json is skipped, so it can be re-run after more runs are filed.
The readers need ANTHROPIC_API_KEY and OPENAI_API_KEY and the `anthropic` package (run with a Python that has it).
Chat systems' reply.md is given to the readers; AeroSpark has no reply (its comments are in the file).
"""
import argparse
import concurrent.futures as cf
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
SCORE = os.path.join(REPO, 'tools/score_items.py')
READ = os.path.join(REPO, 'readers/read_items.py')
ENV = {k: os.environ[k] for k in ('ANTHROPIC_API_KEY', 'OPENAI_API_KEY', 'PATH', 'HOME') if k in os.environ}


def one(d, readers):
    nda = os.path.basename(d).split('-run')[0]
    docx = os.path.join(d, 'turn4.docx')
    out = []
    items = os.path.join(d, 'items.json')
    if not os.path.exists(items):
        r = subprocess.run([sys.executable, SCORE, nda, docx, '--json'], capture_output=True, text=True, env=ENV)
        if r.returncode:
            return f'{d}: SCORE FAILED {r.stderr[-300:]}'
        with open(items, 'w') as f:
            f.write(r.stdout)
        out.append('scored')
    if readers and not os.path.exists(os.path.join(d, 'readings.json')):
        cmd = [sys.executable, READ, nda, docx, '--out', d]
        reply = os.path.join(d, 'reply.md')
        if os.path.exists(reply):
            cmd += ['--reply', reply]
        r = subprocess.run(cmd, capture_output=True, text=True, env=ENV)
        with open(os.path.join(d, 'readers.log'), 'w') as f:
            f.write(r.stdout + r.stderr)
        if r.returncode:
            return f'{d}: READERS FAILED {r.stderr[-300:]}'
        out.append('read: ' + r.stdout.strip().splitlines()[-1][:160])
    return f'{os.path.relpath(d, HERE)}: {"; ".join(out) or "already done"}'


def check(d):
    """Re-make the code check for one run and compare it with the filed items.json. No model call."""
    nda = os.path.basename(d).split('-run')[0]
    r = subprocess.run([sys.executable, SCORE, nda, os.path.join(d, 'turn4.docx'), '--json'], capture_output=True,
                       text=True, env=ENV)
    if r.returncode:
        return False, f'{os.path.relpath(d, HERE)}: SCORE FAILED {r.stderr[-300:]}'
    with open(os.path.join(d, 'items.json')) as f:
        same = json.load(f) == json.loads(r.stdout)
    return same, f'{os.path.relpath(d, HERE)}: {"same" if same else "DIFFERENT"}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--system')
    ap.add_argument('--no-readers', action='store_true')
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    dirs = [d for d in sorted(glob.glob(os.path.join(HERE, a.system or '*', '*-run*')))
            if os.path.exists(os.path.join(d, 'turn4.docx'))]
    if a.check:
        with cf.ThreadPoolExecutor(a.jobs) as ex:
            res = list(ex.map(check, dirs))
        for same, line in res:
            if not same:
                print(line)
        print(f'{sum(1 for same, _ in res if same)} of {len(res)} runs: code check identical to the filed items.json')
        sys.exit(0 if all(same for same, _ in res) else 1)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for line in ex.map(lambda d: one(d, not a.no_readers), dirs):
            print(line, flush=True)


if __name__ == '__main__':
    main()
