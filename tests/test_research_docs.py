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


def test_user_guide_describes_separate_approval_and_submission():
    """S14 C6 (AC15, E35, E37): the user guide gap sequence approves and submits in two separate steps."""
    guide = (Path(__file__).resolve().parents[1] / 'docs' / 'user-guide.md').read_text(encoding='utf-8')
    section = guide.split('**Exact gap-to-update sequence.**', 1)[1].split('\n## ', 1)[0]
    assert 'queues immediately' not in guide and 'approval and submission owners' not in guide
    assert 'submit(' in section and '/proposals/PROPOSAL_ID' in section
    steps = [line for line in section.splitlines() if line[:2].rstrip('.').isdigit() and line[1:3] == '. ']
    approval = next(line for line in steps if 'Approve' in line)
    assert 'task_id' not in approval and 'approval_id' in approval
    assert any('task_id' in line and 'Submit' in line for line in steps)
