"""python3 -m unittest discover -s tools -p 'test_*.py'"""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_rounds as br


class BuildRounds(unittest.TestCase):
    def test_builds_verify_and_match_the_committed_files(self):
        """A fresh build passes every check and gives the bytes recorded in rounds/SHA256SUMS."""
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(br.main(['--out', tmp]), 0)
            recorded = (br.TURNS / 'rounds' / 'SHA256SUMS').read_text().split('\n')
            for line in filter(None, recorded):
                digest, name = line.split('  ')
                self.assertEqual(hashlib.sha256((Path(tmp) / name).read_bytes()).hexdigest(), digest, name)

    def test_paragraph_split_and_span(self):
        p = br.Para('<w:p><w:pPr><w:jc w:val="both"/></w:pPr><w:r><w:rPr><w:b/></w:rPr><w:t>Term.</w:t></w:r>'
                    '<w:r><w:t xml:space="preserve"> Two years &amp; no more.</w:t></w:r></w:p>')
        self.assertEqual(p.text(), 'Term. Two years & no more.')
        i, j = p.span(6, 15)
        self.assertEqual(''.join(a.s for a in p.atoms[i:j]), 'Two years')
        self.assertEqual(p.atoms[0].rpr, '<w:rPr><w:b/></w:rPr>')

    def test_children_handles_nesting_and_self_closing(self):
        kids = br.children('<w:a x="1"><w:a/><w:b>t</w:b></w:a><w:c/>')
        self.assertEqual([n for n, _ in kids], ['w:a', 'w:c'])


if __name__ == '__main__':
    unittest.main()
