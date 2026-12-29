"""D1 AC5: each row of the table "Documents" of the contract has its new statement. Row E37."""

from __future__ import annotations

import re

import pytest

from d1_support import ROOT

GUIDE = 'docs/user-guide.md'
ROWS = [
    (GUIDE, '### 2.2 First startup', ['also installs the review packets, the conversations, the preferences, the runtime state and the notifications']),
    (GUIDE, '### 4.4 Acknowledge and execute one independent offline task', [
        'also works with a configuration file', 'smi-ingest --config pilot.toml submit-campaign-task',
        'the manifest of the flag replaces the manifest of the file', 'the simulated keyword route is off for this command',
        'A command with another configuration needs a new request ID', '`task_request_conflict`']),
    (GUIDE, '### File configuration and readiness', [
        'Explicit flags override the corresponding file fields and update the effective non-secret digest of the file. There is one exception.',
        '`submit-campaign-task` with an explicit `--offline-manifest`', '(#44-acknowledge-and-execute-one-independent-offline-task)']),
    (GUIDE, '### 12.2 Execute one returned task', [
        '**Expected outcome.**', 'the first publication of this post in the workspace gives `usable_update` with one published post',
        'An equal later run with new request IDs gives `no_usable_update`', '2026-10-03']),
    (GUIDE, '## 14. Configure keywords and acknowledge due work', [
        'gives `no_usable_update` when its lookback does not include 2026-10-03', '(#12-proposals-task-acknowledgment-worker-and-recovery)']),
    ('docs/tasks.md', '## Local operation', [
        '`submit-campaign-task` also works with `smi-ingest --config FILE`', 'its resolved mode is `simulated`', 'A file with no `mode` key has this mode',
        'the keyword route is off for this one command', '`incompatible_route_mode`', '`task_request_conflict`']),
    ('docs/evaluation.md', '## Operational result-review packets', [
        '`smi-ingest migrate` installs the two review tables', 'The tool keeps its own `migrate()` call',
        'After `smi-ingest migrate`, a separate call of `migrate()` is not necessary']),
    ('docs/local-review.md', '### D1 screen', [
        'Stopped instances with an equal schedule switch value share one line', 'the newest "last recorded" time',
        'The runtime health panel keeps one block for each instance']),
]


def section(path: str, heading: str) -> str:
    """The text of one section, with each run of white space as one space."""
    text = (ROOT / path).read_text(encoding='utf-8')
    level = len(heading.split(' ')[0])
    found = re.search(rf'^{re.escape(heading)}$(.*?)(?=^#{{1,{level}}} |\Z)', text, re.M | re.S)
    assert found, (path, heading)
    return ' '.join(found[1].split())


@pytest.mark.parametrize(('path', 'heading', 'statements'), ROWS, ids=[f'{path}-{heading.strip("# ")[:12]}' for path, heading, _ in ROWS])
def test_e37_the_section_has_the_new_statement(path, heading, statements):
    text = section(path, heading)
    assert [statement for statement in statements if statement not in text] == []


def test_e37_no_document_tells_the_reader_to_migrate_the_review_tables_separately():
    documents = [*(ROOT / 'docs').rglob('*.md'), *ROOT.glob('*.md'), *(ROOT / 'src').rglob('AGENTS.md')]
    assert len(documents) > 50
    found = [path for path in documents if 'They call `migrate()` one time' in path.read_text(encoding='utf-8')]
    assert found == []

