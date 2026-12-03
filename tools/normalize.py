"""Text normalisation and tokenisation shared by the clause map and the change extractor.

Differences that must never count as an edit: case, quote style, dash style, whitespace (including tabs, line breaks and the
spacing around punctuation), Markdown emphasis in text outputs, and leading list numbers ("1.", "(a)", "2.1", "iv.").
"""
import re
import unicodedata

QUOTES = {'‘': "'", '’': "'", '‚': "'", '‛': "'", '′': "'", '`': "'", '´': "'",
          '“': '"', '”': '"', '„': '"', '‟': '"', '″': '"', '«': '"', '»': '"'}
DASHES = '‐‑‒–—―−﹘﹣－'
INVISIBLE = '­​‌‍⁠﻿'
TRANS = {**{ord(k): v for k, v in QUOTES.items()}, **{ord(c): '-' for c in DASHES}, **{ord(c): None for c in INVISIBLE},
         ord('…'): '...', ord('*'): None}

# A list number at the start of a paragraph: 1.  1)  (1)  1.2  1.2.3.  (a)  a.  a)  (iv)  iv.  - may repeat: "1. (a)"
_NUM = r'(?:\(\s*(?:\d+|[a-z]{1,2}|[ivxlcdm]+)\s*\)|\d+(?:\.\d+)+[.)]?(?![\d.])|(?:\d+|[a-z]|[ivxlcdm]+)[.)](?!\d))'
LEADING_NUMBER = re.compile(r'^\s*(?:' + _NUM + r'\s*)+(?=\S)|^\s*(?:' + _NUM + r'\s*)+$', re.IGNORECASE)
MARKDOWN_LEAD = re.compile(r'^\s*(?:#{1,6}\s+|>\s*|[-+•▪●]\s+)')
UNDERSCORES = re.compile(r'_{2,}|\.{4,}')
TOKEN = re.compile(r'\w+|[^\w\s]')


def has_leading_number(text):
    return bool(LEADING_NUMBER.match(clean_chars(text)))


def clean_chars(text):
    return unicodedata.normalize('NFKC', text).translate(TRANS)


def normalize_paragraph(text):
    """One paragraph's text, normalised. Leading list numbers and Markdown list/heading marks are dropped."""
    t = clean_chars(text)
    t = MARKDOWN_LEAD.sub('', t)
    t = LEADING_NUMBER.sub('', t)
    t = UNDERSCORES.sub(' ___ ', t)   # blank lines to fill in: their length is not an edit
    return ' '.join(t.lower().split())


def tokens(text):
    """Word and punctuation tokens of already-normalised text. Punctuation is its own token, so spacing around it never matters."""
    return TOKEN.findall(text)
