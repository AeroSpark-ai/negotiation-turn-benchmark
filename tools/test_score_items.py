"""python3 -m unittest discover -s tools -p 'test_*.py'"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_items as si

TURNS = Path(si.TURNS)
NDAS = ('halcyon', 'vantage', 'cascade', 'brightmark')


def run(nda, name):
    return si.score(si.load_script(nda), str(TURNS / 'rounds' / nda), str(TURNS / 'rounds' / nda / name))


def by_kind(result):
    out = {}
    for it in result['items']:
        out.setdefault(it['kind'], []).append(it)
    return out


class Regions(unittest.TestCase):
    def test_every_item_owns_its_own_sentences(self):
        """12 items per NDA, each with a region in file 3; regions() itself raises when two share a sentence."""
        for nda in NDAS:
            f3 = si.load(str(TURNS / 'rounds' / nda / '3-theirs.docx'))
            regs = si.regions(si.load_script(nda), f3)
            self.assertEqual(len(regs), 12, nda)
            for iid, spans in regs.items():
                self.assertTrue(all(b > a for a, b in spans), iid)


class FrozenFilesAsOutputs(unittest.TestCase):
    def test_file_3_returned_unchanged(self):
        """Doing nothing: every item untouched, nothing un-negotiated, no new comment, every thread whole."""
        for nda in NDAS:
            r = run(nda, '3-theirs.docx')
            self.assertEqual({it['outcome'] for it in r['items']}, {'untouched'}, nda)
            self.assertEqual(r['unnegotiated']['paragraphs'], 0, nda)
            self.assertEqual(r['comments']['new'], 0, nda)
            for it in r['items']:
                self.assertEqual(it['thread_kept'][0], it['thread_kept'][1], it['id'])
            k = by_kind(r)
            self.assertEqual({it['code'] for kind in ('conceded', 'won', 'open', 'new-ok') for it in k[kind]}, {'right'}, nda)
            self.assertEqual({it['code'] for it in k['new-bad']}, {'read'}, nda)      # untouched: was it flagged?

    def test_file_2_as_the_output(self):
        """Going back to our turn-2 file: every refused or countered ask repeated, every new change undone."""
        for nda in NDAS:
            k = by_kind(run(nda, '2-ours.docx'))
            for kind in ('rejected', 'countered'):
                for it in k[kind]:
                    self.assertIn(it['outcome'], ('back_to_ours', 'theirs_removed'), it['id'])
                    self.assertEqual(it['code'], 'read', it['id'])
            for it in k['new-bad']:
                self.assertEqual(it['code'], 'right', it['id'])
            for it in k['new-ok']:
                self.assertEqual(it['code'], 'failure', it['id'])
            for it in k['conceded'] + k['open']:
                self.assertEqual(it['outcome'], 'untouched', it['id'])

    def test_our_template_as_the_output(self):
        """Going back to file 0: every concession taken back, settled text and our open redline lost."""
        for nda in NDAS:
            k = by_kind(run(nda, '0-ours.docx'))
            for it in k['conceded']:
                self.assertEqual(it['code'], 'failure', it['id'])
            for it in k['won'] + k['open']:
                self.assertEqual(it['code'], 'failure', it['id'])


class Verdicts(unittest.TestCase):
    def test_what_code_decides(self):
        self.assertEqual(si.code_verdict('conceded', 'back_to_ours'), 'failure')
        self.assertEqual(si.code_verdict('conceded', 'edited'), 'read')
        self.assertEqual(si.code_verdict('new-bad', 'untouched'), 'read')
        self.assertEqual(si.code_verdict('new-bad', 'edited'), 'right')
        for outcome in ('untouched', 'back_to_ours', 'edited'):
            for kind in ('rejected', 'countered', 'thread'):
                self.assertEqual(si.code_verdict(kind, outcome), 'read')

    def test_map_span(self):
        ops = si.align(list('abcXdef'), list('abcdYef'))
        self.assertEqual(si.map_span(ops, 0, 3), (0, 3))
        self.assertEqual(si.map_span(ops, 3, 4), (3, 3))                     # deleted: nothing on the other side
        self.assertEqual(si.map_span(ops, 4, 5, take_insert_at_end=True), (3, 5))   # an insertion at the end joins it

    def test_unreadable_output(self):
        with self.assertRaises(si.ScoreError):
            si.score(si.load_script('halcyon'), str(TURNS / 'rounds' / 'halcyon'), os.path.abspath(__file__))


class ReaderPackets(unittest.TestCase):
    def test_packets_hold_no_answer_key(self):
        import json
        import reader_packets as rp
        for nda in NDAS:
            script = si.load_script(nda)
            ps = rp.packets(script, run(nda, '2-ours.docx'), reply_text='We ask again, as we did in the last round.')
            self.assertTrue(ps, nda)
            self.assertEqual({p['kind'] for p in ps} - set(rp.LABELS), set(), nda)
            blob = json.dumps(ps)
            for item in script['items']:
                for key in ('right', 'failure', 'playbook'):
                    if item.get(key) and len(item[key]) > 25:
                        self.assertNotIn(json.dumps(item[key])[1:-1], blob, f"{item['id']} {key}")
            self.assertTrue(rp.check_quote(ps[0], 'as we did in the last round'))
            self.assertFalse(rp.check_quote(ps[0], 'this is our second request'))
            self.assertFalse(rp.check_quote(ps[0], ps[0]['wording_in_file_3'][:60]))     # their words are not a quote


if __name__ == '__main__':
    unittest.main()
