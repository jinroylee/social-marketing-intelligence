"""Fixed schemas, diagnostics and bounded strict metadata parsing."""

from dataclasses import dataclass
import hashlib
import json

from tools.repository import Invalid

TOTAL_LIMIT = 32 * 1024 * 1024
RULES = frozenset({'ASSERTION_CHANGE', 'EXCEPTION_GUARD_CHANGE', 'PARAMETER_CHANGE', 'TEST_CHANGE',
    'SUPPRESSION_ADDED', 'BROAD_EXCEPT_ADDED', 'PROTECTED_CHANGE', 'APPROVAL_INVALID', 'INPUT_INVALID'})
REMEDIATION = 'Restore the change or request exact product-owner approval; agents cannot grant it.'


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


def shape(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise Invalid('APPROVAL_INVALID', '<approvals>')


def version(value):
    if type(value) is not int or value != 1:
        raise Invalid('APPROVAL_INVALID', '<approvals>')
