"""Strategies for catalog class C2 (composition-order): explicit input, caps, bounds, partial sections and seeds."""

import string
import uuid

from hypothesis import strategies as st

# C2.2 row E10: function words, one run longer than 256 letters and one single-character CJK run.
FILLER_RUNS = ('about', 'and', 'any', 'not', 'the', 'y' * 257, '가')
TERM_CAP = 64
# C2.4 and C2.7: the documented member limit 1-100 and text bound of QueryScope.
LIMIT_VALUES = (-1, 0, 1, 100, 101, 2**63, True)
# C2.5: the RunLimits fields and their documented defaults.
RUN_LIMIT_DEFAULTS = {'max_requests': 10, 'max_pages': 10, 'max_records': 100, 'max_bytes': 1048576}
# C2.8: the documented value cap of index_terms.
INDEX_VALUE_CAP = 1024


def explicit_text():
    """C2.1: explicit control text of 1-500 characters, without NUL, that is not whitespace only."""
    return st.text(st.characters(exclude_characters='\x00'), min_size=1, max_size=500).filter(lambda value: value.strip() != '')


def explicit_with_derivable():
    """C2.1: explicit text for ``QueryScope(text=...)`` beside a question that has derivable interests."""
    return explicit_text()


def capped_filtered_terms():
    """C2.2: ``(question, words)``: 70 distinct ``w`` words of 10-12 letters and the filler runs, in any order."""
    word = st.text(string.ascii_lowercase, min_size=9, max_size=11).map(lambda value: 'w' + value)
    words = st.lists(word, min_size=70, max_size=70, unique=True)
    return words.flatmap(lambda chosen: st.permutations([*chosen, *FILLER_RUNS]).map(lambda runs: (' '.join(runs), tuple(chosen))))


def added_exclusion():
    """C2.3: ``(catalog document, brief, exclude criterion)`` with one-word ASCII aliases.

    The brief mentions every alias and two plain words. The criterion excludes one brand alias or one plain word.
    Multi-word aliases are excluded (known limit KL9).
    """
    word = st.text(string.ascii_lowercase, min_size=4, max_size=8).map(lambda value: 'q' + value)
    def build(values):
        aliases, plain = values[:-2], values[-2:]
        brands = [{'id': f'b{number}', 'name': f'B{number}', 'aliases': [alias]} for number, alias in enumerate(aliases)]
        document = {'catalog_id': 'one', 'digest': 'd1', 'document': {'brands': brands, 'products': [], 'topics': []}}
        objective = ' '.join([*aliases, *plain])
        brief = {'catalog_id': 'one', 'brand_id': None, 'product_ids': [], 'objective': objective, 'original_input': objective, 'criteria': []}
        choices = [{'operator': 'exclude', 'kind': 'brand', 'value': alias} for alias in aliases]
        choices += [{'operator': 'exclude', 'kind': 'topic', 'value': value} for value in plain]
        return st.sampled_from(choices).map(lambda criterion: (document, brief, criterion))
    return st.lists(word, min_size=3, max_size=5, unique=True).flatmap(build)


def literal_extension():
    """C2.3: ``(literal, suffix)``. The suffix has ASCII letters and digits only.

    Suffixes that start with a combining mark or a conjoining jamo are excluded (known limit KL8).
    """
    literal = st.text(string.ascii_lowercase + 'éü', min_size=1, max_size=4)
    return st.tuples(literal, st.text(string.ascii_letters + string.digits, min_size=1, max_size=3))


def around_bound():
    """C2.4 and C2.7: a member limit below, at and above the documented range 1-100, and non-integer forms."""
    return st.one_of(st.sampled_from(LIMIT_VALUES), st.integers(-3, 104))


def partial_sections():
    """C2.5: a non-empty subset of the ``offline.limits`` fields, each with a value from 1 to 2**63-1."""
    value = st.one_of(st.integers(1, 2**63 - 1), st.sampled_from((1, 2**63 - 1)))
    return st.dictionaries(st.sampled_from(sorted(RUN_LIMIT_DEFAULTS)), value, min_size=1, max_size=4)


def seed_controls():
    """C2.6: keyword arguments of a ``QueryScope`` that sets exactly one seed control."""
    return st.one_of(explicit_text().map(lambda value: {'text': value}), st.just({'logical_terms': ('zzz',)}),
                     st.just({'derived_targets': (('x', 'brand', 'y'),)}), st.just({'continuation': str(uuid.UUID(int=1))}))


def cap_overflow():
    """C2.8: ``(values, reached)``: 1-2048 filler values, then ``'target'``.

    Fillers have 1-16 ASCII lowercase letters and are never ``target``. ``reached`` is the documented result:
    the target is inside the cap of 1,024 values.
    """
    filler = st.text(string.ascii_lowercase, min_size=1, max_size=16).filter(lambda value: value != 'target')
    def build(parts):
        count, fillers = parts
        return [fillers[i % len(fillers)] for i in range(count)] + ['target'], count < INDEX_VALUE_CAP
    return st.tuples(st.one_of(st.integers(1, 2048), st.sampled_from((1023, 1024))), st.lists(filler, min_size=1, max_size=8)).map(build)
