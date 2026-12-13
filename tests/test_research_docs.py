"""S14 AC15 E36: each code list that docs/local-review.md quotes for A1 and the agent tools equals its code constant."""

import re
from pathlib import Path

import pytest

from smi_review import research_reads, tools

DOC = Path(__file__).resolve().parents[1] / 'docs' / 'local-review.md'
CODE = re.compile(r'`([a-z_.]+)`')


def bullet(label: str) -> tuple[str, ...]:
    """The backquoted codes of the one bullet in the A1 section of the docs that starts with ``- <label>:``."""
    text = DOC.read_text(encoding='utf-8')
    section = text.split('## Research proposals and the A1 screen', 1)[1].split('\n## ', 1)[0]
    lines = [line for line in section.splitlines() if line.startswith(f'- {label}:')]
    assert len(lines) == 1, label
    return tuple(CODE.findall(lines[0].split(':', 1)[1]))


@pytest.mark.parametrize(('label', 'constant'), [
    ('Tool list', tools.TOOLS),
    ('Human-only names', tools.HUMAN_ONLY),
    ('Tool errors', tools.TOOL_ERRORS),
    ('Spending basis', research_reads.SPENDING_BASES),
    ('Uncertainty codes', research_reads.UNCERTAINTY),
    ('Allowed actions', research_reads.ALLOWED_ACTIONS),
])
def test_docs_code_list_equals_constant(label, constant):
    assert bullet(label) == tuple(constant)


def test_docs_reason_groups_equal_a1_reasons():
    groups = ('404 `not_found`', '409 `conflict`', '400 `invalid_request`', '503 `configuration_required`')
    reasons = tuple(code for group in groups for code in bullet(group))
    assert reasons == research_reads.A1_REASONS
