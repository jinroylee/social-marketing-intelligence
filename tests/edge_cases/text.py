"""Strategies for catalog class C1 (text-unicode). Each strategy keeps to the character class that it names."""

import string
import unicodedata

from hypothesis import strategies as st

# C1.1: the CJK blocks of contract row E1. NFKC does not change these characters.
CJK_RANGES = ((0xAC00, 0xD7A3), (0x3041, 0x3096), (0x30A1, 0x30FA), (0x4E00, 0x9FFF))
# C1.3: Latin letters in U+0041-U+007A and U+00C0-U+00FF.
LATIN_LETTERS = tuple(chr(c) for start, end in ((0x41, 0x7A), (0xC0, 0xFF)) for c in range(start, end + 1)
                      if unicodedata.category(chr(c)).startswith('L'))
DECOMPOSABLE_LETTERS = tuple(c for c in LATIN_LETTERS if unicodedata.normalize('NFD', c) != c)
# C1.4: printable ASCII; its full-width form is the code point plus 0xFEE0.
FULL_WIDTH_OFFSET = 0xFEE0
# C1.5: case foldings that differ from lower-casing, with the Unicode CaseFolding.txt full folding.
CASEFOLD_SPECIALS = (('ß', 'ss'), ('ẞ', 'ss'), ('ς', 'σ'), ('ﬁ', 'fi'), ('İ', 'i̇'))
# C1.7: whitespace characters, punctuation and emoji without a compatibility decomposition. The generated emoji
# are single code points of the Emoticons block U+1F600-U+1F64F only. Other emoji, variation sequences, flags,
# skin-tone modifiers and ZWJ sequences are not generated; fixed examples in row E7 cover them.
WHITESPACE = tuple(chr(c) for c in range(0x110000) if chr(c).isspace())
EMOJI = tuple(chr(c) for c in range(0x1F600, 0x1F650) if unicodedata.decomposition(chr(c)) == '')
# C1.8: the exclusion value forms of row E8.
NEGATION_FORMS = ('Aster', 'ASTER', 'Ａｓｔｅｒ')


def _cjk_characters():
    return st.one_of(*(st.integers(start, end) for start, end in CJK_RANGES)).map(chr)


def cjk_attached_latin(term='Aster'):
    """C1.1: ``term`` with a run of 1-4 CJK characters attached directly before or after it."""
    run = st.text(_cjk_characters(), min_size=1, max_size=4)
    return st.tuples(run, st.booleans()).map(lambda value: value[0] + term if value[1] else term + value[0])


def embedded_latin_term(term='aster'):
    """C1.2: a word of ASCII lowercase letters that contains ``term`` with at least one more letter."""
    letters = st.text(string.ascii_lowercase, max_size=4)
    return st.tuples(letters, letters).filter(lambda parts: parts != ('', '')).map(lambda parts: parts[0] + term + parts[1])


def composed_decomposed():
    """C1.3: ``(NFC form, NFD form)`` of Latin text that has at least one letter with a decomposition."""
    letters = st.text(st.sampled_from(LATIN_LETTERS), max_size=6)
    text = st.tuples(letters, st.sampled_from(DECOMPOSABLE_LETTERS), letters).map(''.join)
    return text.map(lambda value: (unicodedata.normalize('NFC', value), unicodedata.normalize('NFD', value)))


def width_forms():
    """C1.4: ``(ASCII text, its full-width form)`` for text of U+0021-U+007E."""
    ascii_text = st.text(st.characters(min_codepoint=0x21, max_codepoint=0x7E), min_size=1, max_size=12)
    return ascii_text.map(lambda value: (value, ''.join(chr(ord(c) + FULL_WIDTH_OFFSET) for c in value)))


def casefold_specials():
    """C1.5: ``(text, expected casefold)`` with one special character between ASCII lowercase words."""
    words = st.text(string.ascii_lowercase, max_size=5)
    return st.tuples(words, st.sampled_from(CASEFOLD_SPECIALS), words).map(
        lambda parts: (parts[0] + parts[1][0] + parts[2], parts[0] + parts[1][1] + parts[2]))


def single_cjk_and_particle():
    """C1.6: one Hangul syllable or one CJK unified ideograph, as a complete question."""
    return st.one_of(st.integers(0xAC00, 0xD7A3), st.integers(0x4E00, 0x9FFF)).map(chr)


def empty_like_text():
    """C1.7: empty text, whitespace only, punctuation only, or 1-4 emoji of U+1F600-U+1F64F only.

    Emoji outside that block, and emoji sequences, are not generated (fixed examples in row E7).
    """
    return st.one_of(st.text(st.sampled_from(WHITESPACE), max_size=6), st.text(st.sampled_from(string.punctuation), min_size=1, max_size=6),
                     st.text(st.sampled_from(EMOJI), min_size=1, max_size=4))


def negated_term(term='aster'):
    """C1.8: an exclusion value for ``term``: a fixed form, or a mixed-case ASCII or full-width spelling."""
    def spelling(flags):
        return ''.join(c.upper() if upper else c for c, upper in zip(term, flags, strict=True))
    mixed = st.lists(st.booleans(), min_size=len(term), max_size=len(term)).map(spelling)
    full_width = mixed.map(lambda value: ''.join(chr(ord(c) + FULL_WIDTH_OFFSET) for c in value))
    return st.one_of(st.sampled_from(NEGATION_FORMS), mixed, full_width)
