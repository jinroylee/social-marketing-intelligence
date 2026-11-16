"""Fixed schemas, diagnostics and bounded strict metadata parsing."""

from dataclasses import dataclass
import hashlib
import json

FILE_LIMIT = 8 * 1024 * 1024
TOTAL_LIMIT = 32 * 1024 * 1024
RULES = frozenset({'ASSERTION_CHANGE', 'EXCEPTION_GUARD_CHANGE', 'PARAMETER_CHANGE', 'TEST_CHANGE',
    'SUPPRESSION_ADDED', 'BROAD_EXCEPT_ADDED', 'PROTECTED_CHANGE', 'APPROVAL_INVALID', 'INPUT_INVALID'})
REMEDIATION = 'Restore the change or request exact product-owner approval; agents cannot grant it.'


class Invalid(Exception):
    """A sanitized boundary refusal; never carries inspected text or raw errors."""

    def __init__(self, rule='INPUT_INVALID', path='<input>'):
        self.rule, self.path = rule, path


@dataclass(frozen=True, order=True)
class Violation:
    path: str
    line: int
    rule: str

    def render(self):
        path = json.dumps(self.path, ensure_ascii=False).encode('utf-8', errors='backslashreplace').decode('utf-8').replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')
        path = ''.join(f'\\u{ord(c):04x}' if 0x7f <= ord(c) <= 0x9f else c for c in path)
        remediation = REMEDIATION
        if self.rule == 'INPUT_INVALID':
            remediation = ('Verify the selected comparison commit/history and supported source input; '
                'install the locked Node parser with npm ci --prefix tools --ignore-scripts.')
        return f'{path}:{self.line}: {self.rule}: {remediation}'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':'), allow_nan=False).encode()


def strict_json(data, path='<approvals>'):
    """Decode bounded UTF-8 JSON, rejecting duplicate keys and non-finite numbers."""
    if len(data) > FILE_LIMIT or data.startswith(b'\xef\xbb\xbf'):
        raise Invalid(path=path)
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise Invalid(path=path)
            result[key] = value
        return result
    def integer(value):
        if len(value) > 4300:
            raise Invalid(path=path)
        return int(value)
    def constant(_):
        raise Invalid(path=path)
    try:
        value = json.loads(data.decode('utf-8'), object_pairs_hook=pairs, parse_int=integer, parse_constant=constant)
        stack = [(value, 0)]
        while stack:
            item, depth = stack.pop()
            if isinstance(item, (dict, list)):
                depth += 1
            if depth > 64:
                raise Invalid(path=path)
            if isinstance(item, dict):
                stack.extend((v, depth) for v in item.values())
            elif isinstance(item, list):
                stack.extend((v, depth) for v in item)
        encoded(value)
        return value
    except (UnicodeError, ValueError, TypeError, RecursionError, OverflowError):
        raise Invalid(path=path) from None


def shape(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise Invalid('APPROVAL_INVALID', '<approvals>')


def version(value):
    if type(value) is not int or value != 1:
        raise Invalid('APPROVAL_INVALID', '<approvals>')
