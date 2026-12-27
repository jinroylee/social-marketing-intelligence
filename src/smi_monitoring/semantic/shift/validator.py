"""The independent validator of the coding output (S24 AC6), version `shift-output-validator-v1`.

Pure functions over a decoded output document and the pinned inputs. This module imports no
request builder, store or transport, and no other module stores a judgment: the owner calls
`validate_coding` through this module attribute. A passed validation says that the output is
complete and that its quotations are exact. It does not say that a code is true or useful.

The checks never recurse: each one reads fixed keys of fixed levels, so a deep value fails a type
check and no result depends on the depth of the value.
"""

from __future__ import annotations

from . import codes

VERSION = codes.VALIDATOR_VERSION
# The most judgments of one output: two windows of at most 20 captures.
MAX_JUDGMENTS = 40
# The most Unicode code points of one quoted span.
MAX_SPAN = 300
KEYS = frozenset({'observation_id', 'code', 'language', 'start', 'end', 'quote'})


def _closed(value, members) -> bool:
    return isinstance(value, str) and value in members


def _offset(value) -> bool:
    return value is None or type(value) is int


def _bounds(output) -> bool:
    """The exact keys and types of the schema, the closed sets and at most `MAX_JUDGMENTS` items."""
    if not isinstance(output, dict) or set(output) != {'judgments'} or not isinstance(output['judgments'], list):
        return False
    judgments = output['judgments']
    return len(judgments) <= MAX_JUDGMENTS and all(
        isinstance(j, dict) and set(j) == KEYS and isinstance(j['observation_id'], str) and _closed(j['code'], codes.ATTITUDE_CODES)
        and _closed(j['language'], codes.POST_LANGUAGES) and _offset(j['start']) and _offset(j['end'])
        and (j['quote'] is None or isinstance(j['quote'], str)) for j in judgments)


def _span(judgment: dict, text: str) -> bool:
    """Whether the null and non-null values agree with the code and the span is exact, in Unicode code points."""
    start, end, quote = judgment['start'], judgment['end'], judgment['quote']
    if judgment['code'] not in codes.SPAN_CODES:
        return start is None and end is None and quote is None
    return (type(start) is int and type(end) is int and isinstance(quote, str) and 0 <= start < end <= len(text)
            and end - start <= MAX_SPAN and quote == text[start:end])


def check_members(judgments: list[dict], inputs: list[dict]) -> dict:
    """Return `{checks: {membership, coverage}, code}` for judgments whose items have the closed keys and sets.

    `membership` fails (`coding_member_unknown`) when an `observation_id` is not exactly the text of
    an input ID, or when an ID occurs two times. `coverage` fails with `coding_member_missing` when an
    input has no judgment, else with `coding_post_conflict` when one group has two codes or two
    languages. A check after a failure is `not_run`; `code` is the first failing code or None. The
    validator and the read of the stored judgments call this function.
    """
    known = {o['observation_id'] for o in inputs}
    seen: set[str] = set()
    for judgment in judgments:
        identifier = judgment['observation_id']
        if identifier not in known or identifier in seen:
            return {'checks': {'membership': codes.FAILED, 'coverage': codes.NOT_RUN}, 'code': codes.CODING_MEMBER_UNKNOWN}
        seen.add(identifier)
    if seen != known:
        return {'checks': {'membership': codes.PASSED, 'coverage': codes.FAILED}, 'code': codes.CODING_MEMBER_MISSING}
    group = {o['observation_id']: o['group'] for o in inputs}
    posts: dict[str, tuple[str, str]] = {}
    for judgment in judgments:
        attitude = (judgment['code'], judgment['language'])
        if posts.setdefault(group[judgment['observation_id']], attitude) != attitude:
            return {'checks': {'membership': codes.PASSED, 'coverage': codes.FAILED}, 'code': codes.CODING_POST_CONFLICT}
    return {'checks': {'membership': codes.PASSED, 'coverage': codes.PASSED}, 'code': None}


def validate_coding(output, inputs: list[dict]) -> dict:
    """Return `{checks: {bounds, membership, coverage, spans}, code, judgments}` for one decoded output document.

    `inputs` holds the pinned inputs, each `{observation_id, group, text}`. The four checks run in
    this order; each reads the whole list before the next starts, and the first failing check stops
    the validation (the later checks are `not_run`). `code` is the code of the failing check or None.
    After a passed validation `judgments` holds the judgments without `quote`, in input order; else
    it is empty.
    """
    checks = dict.fromkeys(codes.OUTPUT_CHECKS, codes.NOT_RUN)

    def failed(check: str, code: str) -> dict:
        return {'checks': {**checks, check: codes.FAILED}, 'code': code, 'judgments': []}

    if not _bounds(output):
        return failed('bounds', codes.CODING_OUTPUT_BOUNDS_INVALID)
    checks['bounds'] = codes.PASSED
    judgments = output['judgments']
    members = check_members(judgments, inputs)
    checks.update(members['checks'])
    if members['code'] is not None:
        return {'checks': checks, 'code': members['code'], 'judgments': []}
    text = {o['observation_id']: o['text'] for o in inputs}
    if not all(_span(j, text[j['observation_id']]) for j in judgments):
        return failed('spans', codes.CODING_SPAN_INVALID)
    checks['spans'] = codes.PASSED
    by_id = {j['observation_id']: {key: j[key] for key in ('observation_id', 'code', 'language', 'start', 'end')} for j in judgments}
    return {'checks': checks, 'code': None, 'judgments': [by_id[o['observation_id']] for o in inputs]}
