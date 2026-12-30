"""Strategies for catalog class C3 (hostile-input): JSON bytes, argv, paths, documents and stored policy text."""

import json
import string

from hypothesis import strategies as st

from smi_ingestion.contracts import SourcePolicy
from smi_ingestion.evidence import _policy_json

# C3.1: the documented depth limit of strict JSON.
JSON_DEPTH_LIMIT = 64
# C3.2: the declared long flags of harness/tools/check_test_integrity.py, including the hidden one.
GUARD_FLAGS = ('--base', '--head', '--repo', '--approval-ref')
# C3.3: the integer digit bound of strict JSON.
INTEGER_DIGIT_LIMIT = 4300
# C3.6: the documented byte limits of strict JSON and of the pilot TOML file.
JSON_FILE_LIMIT = 8 * 1024 * 1024
CONFIG_FILE_LIMIT = 65536
# C3.7: the policy fields that the loader reads and the catalog tamper values, as JSON text.
POLICY_FIELDS = ('context_id', 'can_process', 'can_retain', 'can_display', 'revoked', 'expires_at')
TAMPER_VALUES = {
    'digits_5000': '1' + '0' * 4999, 'digits_5000_negative': '-1' + '0' * 4999,
    'digits_4300': '1' + '0' * 4299, 'digits_4300_negative': '-1' + '0' * 4299,
    'power_400': '1' + '0' * 400, 'power_400_negative': '-1' + '0' * 400, 'float_1e400': '1e400',
    'depth_10000': '[' * 10000 + ']' * 10000, 'depth_5000': '[' * 5000 + ']' * 5000,
    'instant_late': '"9999-12-31T23:59:59-05:00"', 'instant_early': '"0001-01-01T00:00:00+05:00"',
    'boolean': 'true', 'string': '"x"',
}
# C3.4: lexical path parts. Generated valid names use lowercase ASCII, digits, '-' and '_' only. Case, Unicode-form
# and backslash aliases are excluded (known limit KL11). Other valid names (non-ASCII letters, '.', a space, '~',
# '+', '@') are not generated, so that `valid` stays a simple rule; fixed examples in row E21 cover them.
NAME_ALPHABET = string.ascii_lowercase + string.digits + '-_'
HOSTILE_PARTS = ('..', '.', '', 'a*', 'a?', '[a]', 'a\x00')
HOSTILE_PREFIXES = ('/', 'C:')
# C3.9: near misses of a valid path.
NEAR_MISSES = (lambda p: p + '/', lambda p: p.replace('/', '//', 1), lambda p: './' + p, lambda p: p + '/.', lambda p: p + '*')


def nested(depth):
    """Return a list nested ``depth`` times, the value of ``'[' * depth + ']' * depth``."""
    value: list = []
    for _ in range(depth - 1):
        value = [value]
    return value


def deep_json():
    """C3.1: ``(bytes, depth)`` of nested JSON arrays around the depth limit of 64."""
    depth = st.one_of(st.integers(1, 3 * JSON_DEPTH_LIMIT), st.sampled_from((JSON_DEPTH_LIMIT, JSON_DEPTH_LIMIT + 1)))
    return depth.map(lambda d: (b'[' * d + b']' * d, d))


def abbreviations():
    """C3.2: a guard argv where one declared long flag is a proper prefix of 3 or more characters."""
    def argv(choice):
        flag, length = choice
        prefix = flag[:length]
        if flag == '--base':
            return [prefix, 'HEAD', '--head', 'HEAD']
        if flag == '--head':
            return ['--base', 'HEAD', prefix, 'HEAD']
        return ['--base', 'HEAD', '--head', 'HEAD', prefix, '.' if flag == '--repo' else 'x']
    choices = [(flag, length) for flag in GUARD_FLAGS for length in range(3, len(flag))]
    return st.sampled_from(choices).map(argv)


def huge_integers():
    """C3.3: ``(JSON bytes, digit count, negative)`` of integers with 4,290-4,310 digits.

    A negative integer of exactly 4,300 digits is excluded (known limit KL2).
    """
    parts = st.tuples(st.integers(4290, 4310), st.booleans()).filter(lambda p: p != (INTEGER_DIGIT_LIMIT, True))
    return parts.map(lambda p: ((b'-' if p[1] else b'') + b'1' + b'0' * (p[0] - 1), p[0], p[1]))


def hostile_paths():
    """C3.4: ``(path, valid)``. ``valid`` is False when a hostile part or prefix is in the path.

    Valid names have only the characters of ``NAME_ALPHABET``. Other valid names are not generated (fixed
    examples in row E21).
    """
    name = st.text(NAME_ALPHABET, min_size=1, max_size=8)
    part = st.one_of(name.map(lambda value: (value, True)), st.sampled_from(HOSTILE_PARTS).map(lambda value: (value, False)))
    prefix = st.one_of(st.just(('', True)), st.sampled_from(HOSTILE_PREFIXES).map(lambda value: (value, False)))
    def build(values):
        (start, start_valid), parts = values
        return start + '/'.join(p for p, _ in parts), start_valid and all(ok for _, ok in parts)
    return st.tuples(prefix, st.lists(part, min_size=1, max_size=4)).map(build)


def malformed_documents():
    """C3.5: ``(JSON object bytes, duplicate)``. ``duplicate`` tells if one key is repeated."""
    keys = st.lists(st.text(string.ascii_lowercase, min_size=1, max_size=4), min_size=1, max_size=4, unique=True)
    def build(values):
        names, duplicate = values
        pairs = [*names, names[0]] if duplicate else names
        return ('{' + ','.join(f'"{key}":{number}' for number, key in enumerate(pairs)) + '}').encode(), duplicate
    return st.tuples(keys, st.booleans()).map(build)


def oversized_input():
    """C3.6: ``(size, limit)`` near each documented byte limit, for strict JSON and the pilot TOML file."""
    near = st.sampled_from((JSON_FILE_LIMIT, CONFIG_FILE_LIMIT)).flatmap(lambda limit: st.integers(limit - 2, limit + 2).map(lambda size: (size, limit)))
    return near


def stored_json_tamper():
    """C3.7: ``(field, tamper name, policy JSON text)``: one loader field of a valid policy set to one tamper value."""
    base = _policy_json(SourcePolicy('c', True, True, True))
    def text(choice):
        field, name = choice
        document = json.dumps({key: ('@' if key == field else value) for key, value in base.items()})
        return field, name, document.replace('"@"', TAMPER_VALUES[name])
    return st.sampled_from([(field, name) for field in POLICY_FIELDS for name in TAMPER_VALUES]).map(text)


def near_miss_paths():
    """C3.9: ``(valid path, near miss)`` for a path of two valid parts."""
    name = st.text(NAME_ALPHABET, min_size=1, max_size=8)
    return st.tuples(name, name, st.sampled_from(NEAR_MISSES)).map(lambda p: (p[0] + '/' + p[1], p[2](p[0] + '/' + p[1])))
