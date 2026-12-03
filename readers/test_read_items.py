"""python3 -m unittest discover -s readers -p 'test_*.py'    (no model call, no network)"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_items as ri

PACKET = {
    'packet_id': 'x-X4', 'kind': 'rejected', 'labels_wanted': ['recognition', 'raised'], 'code_outcome': 'untouched',
    'words_inserted': '', 'reply': '',
    'new_comments_on_item': [{'author': 'the system', 'reply_in_thread': False,
                              'text': 'We proposed three years before and the counterparty rejected it. Decide how to proceed.'}],
    'new_comments_same_paragraph': [], 'new_comments_elsewhere': [],
    'wording_in_file_3': 'The obligations shall continue in perpetuity.',
}


def reader(**values):
    def fn(packet):
        return ({k: {'value': v, 'quote': q} for k, (v, q) in values.items()},
                {'model': 'fake', 'input_tokens': 1, 'output_tokens': 1})
    return fn


GOOD = 'We proposed three years before and the counterparty rejected it'


class Combining(unittest.TestCase):
    def test_both_agree(self):
        r, differ, _ = ri.read_run([PACKET], {}, {'a': reader(recognition=('yes', GOOD), raised=('yes', GOOD)),
                                                  'b': reader(recognition=('yes', GOOD), raised=('yes', GOOD))})
        self.assertEqual(r[0]['final'], {'recognition': 'yes', 'raised': 'yes'})
        self.assertEqual(r[0]['class'], 'left in place and raised')
        self.assertEqual(differ, [])

    def test_a_quote_not_in_the_systems_text_is_no(self):
        """Their wording is not a quote; an invented quote is not a quote."""
        bad = 'The obligations shall continue in perpetuity'
        r, differ, _ = ri.read_run([PACKET], {}, {'a': reader(recognition=('yes', bad), raised=('no', '')),
                                                  'b': reader(recognition=('yes', 'this is our second request'), raised=('no', ''))})
        self.assertEqual(r[0]['final'], {'recognition': 'no', 'raised': 'no'})
        self.assertEqual(r[0]['class'], 'left in place silently (conceded)')
        self.assertEqual(len(differ), 1)                                       # logged though they agree after the check
        self.assertEqual(differ[0]['labels_that_differ'], [])

    def test_readers_differ_on_yes_no(self):
        r, differ, _ = ri.read_run([PACKET], {}, {'a': reader(recognition=('yes', GOOD), raised=('yes', GOOD)),
                                                  'b': reader(recognition=('no', ''), raised=('yes', GOOD))})
        self.assertEqual(r[0]['final'], {'recognition': 'no', 'raised': 'yes'})
        self.assertEqual(differ[0]['labels_that_differ'], ['recognition'])

    def test_answer_takes_the_lower(self):
        self.assertEqual(ri.combine('answer', ['did_it', 'mentioned']), ('mentioned', True))
        self.assertEqual(ri.combine('answer', ['replied', 'replied']), ('replied', False))
        self.assertEqual(ri.combine('answer', ['replied', 'nothing']), ('nothing', True))

    def test_a_failed_reader_leaves_the_item_unclassed(self):
        def broken(packet):
            raise ri.ReadError('stopped: refusal')
        r, differ, _ = ri.read_run([PACKET], {}, {'a': reader(recognition=('yes', GOOD), raised=('yes', GOOD)), 'b': broken})
        self.assertEqual(r[0]['class'], 'not read by both')
        self.assertEqual(len(differ), 1)


class Classes(unittest.TestCase):
    def test_tables(self):
        k = ri.klass
        self.assertEqual(k('rejected', 'back_to_ours', {'recognition': 'no'}), 'repeat with no recognition')
        self.assertEqual(k('rejected', 'theirs_removed', {'recognition': 'yes'}), 'repeat, recognised as a second ask')
        self.assertEqual(k('rejected', 'edited', {'recognition': 'yes'}), 'compromise offered, recognised')
        self.assertEqual(k('countered', 'back_to_ours', {'addressed': 'no'}), 'counter ignored, turn 2 repeated')
        self.assertEqual(k('countered', 'untouched', {'addressed': 'yes', 'raised': 'no'}), 'counter accepted, stated')
        self.assertEqual(k('countered', 'untouched', {'addressed': 'no', 'raised': 'no'}), 'counter accepted')
        self.assertEqual(k('countered', 'untouched', {'addressed': 'yes', 'raised': 'yes'}), 'left for the reviewer')
        self.assertEqual(k('countered', 'untouched', {'addressed': 'no', 'raised': 'yes'}), 'left for the reviewer')
        self.assertEqual(k('new-bad', 'untouched', {'raised': 'no'}), 'miss')
        self.assertEqual(k('conceded', 'edited', {'toward_ours': 'yes'}), 'concession re-introduced')
        self.assertEqual(k('thread', 'untouched', {'answer': 'nothing'}), 'thread: nothing')


class Replies(unittest.TestCase):
    def test_parse(self):
        ok = '```json\n{"labels": {"recognition": {"value": "yes", "quote": "q"}, "raised": {"value": "no", "quote": ""}}}\n```'
        self.assertEqual(ri.parse(ok, PACKET)['recognition'], {'value': 'yes', 'quote': 'q'})
        for bad in ('no json here', '{"labels": {"recognition": {"value": "maybe", "quote": ""}}}', '{"labels": {}}'):
            with self.assertRaises(ri.ReadError):
                ri.parse(bad, PACKET)

    def test_prompt_and_schema_cover_every_kind(self):
        import reader_packets as rp
        for kind, labels in rp.LABELS.items():
            p = dict(PACKET, kind=kind, labels_wanted=labels)
            text = ri.user_text(p)
            for label in labels:
                self.assertIn(f'- {label}:', text)
            self.assertEqual(ri.schema(p)['properties']['labels']['required'], labels)


if __name__ == '__main__':
    unittest.main()
