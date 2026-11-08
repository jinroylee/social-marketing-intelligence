"""Pure, bounded literal terms shared by indexing and scope compilation."""

import unicodedata

NORMALIZATION_VERSION = 'nfkc-casefold-unicode-' + unicodedata.unidata_version + '-v1'
INDEX_VERSION = 'literal-terms-v1:' + NORMALIZATION_VERSION
MAX_TERMS = 4096
MAX_CHARACTERS = 65536
MAX_TOKEN = 256
MAX_VALUES = 1024


def normalize(value: str) -> str:
    """Normalize matching text only; never replace original source/span text."""
    return unicodedata.normalize('NFKC', value).casefold()


def cjk(character: str) -> bool:
    code = ord(character)
    if code < 128:
        return False
    return (0x3400 <= code <= 0x9fff or 0x20000 <= code <= 0x323af
            or 0x3040 <= code <= 0x30ff or 0x31f0 <= code <= 0x31ff
            or 0xac00 <= code <= 0xd7af or 0x1100 <= code <= 0x11ff
            or character in '々〆〇〻'
            or unicodedata.name(character, '').startswith(('CJK ', 'HIRAGANA ', 'KATAKANA ', 'KANA ', 'HANGUL ')))


def runs(value: str) -> tuple[str, ...]:
    """Split Unicode letters/numbers at punctuation and CJK/non-CJK boundaries."""
    result, current, script = [], '', None
    for char in normalize(value):
        if unicodedata.category(char)[0] not in 'LN':
            if current:
                result.append(current)
            current, script = '', None
            continue
        new_script = cjk(char)
        if current and script != new_script:
            result.append(current)
            current = ''
        current += char
        script = new_script
    if current:
        result.append(current)
    return tuple(result)


def keys(run: str) -> set[str]:
    if cjk(run[0]):
        return {'g:' + run[i:i + 2] for i in range(len(run) - 1)}
    return {'w:' + run}


def strings(value):
    """Visit literal values independently; keys and placeholders are not text."""
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings(item)
    elif value is not None:
        yield str(value)


def index_terms(value) -> tuple[list[str], bool]:
    """Return deduplicated terms and explicit truncation, with fixed storage bounds."""
    terms, size, limited = set(), 0, False
    for position, text in enumerate(strings(value)):
        if position == MAX_VALUES:
            limited = True
            break
        remaining = MAX_CHARACTERS - size
        if len(text) > remaining:
            limited = True
        text = text[:remaining]
        size += len(text)
        for run in runs(text):
            if len(run) > MAX_TOKEN:
                limited = True
                continue
            terms.update(keys(run))
        if len(terms) > MAX_TERMS:
            limited = True
            terms = set(sorted(terms)[:MAX_TERMS])
        # Continue the lazy value walk at zero remaining characters to disclose
        # nonempty strings beyond an exactly exhausted character budget.
    return sorted(terms), limited


def logical_hits(value, logical_terms: tuple[str, ...]) -> set[str]:
    """Qualify runs within one selected field; never combine grams across fields."""
    output = set()
    for text in strings(value):
        normalized = normalize(text[:MAX_CHARACTERS])
        available = set().union(*(keys(run) for run in runs(normalized)))
        for term in logical_terms:
            required = keys(term)
            if cjk(term[0]):
                if len(term) == 1:
                    continue
                qualifies = (term in normalized if len(required) == 1 and len(term) > 2
                             else len(required & available) >= min(2, len(required)))
            else:
                qualifies = bool(required & available)
            if qualifies:
                output.add(term)
    return output


def contains(value, literal: str) -> bool:
    """Explicit input remains an NFKC/casefold literal substring, without expansion."""
    return any(normalize(literal) in normalize(text[:MAX_CHARACTERS]) for text in strings(value))
