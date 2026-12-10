"""S13 AC14 docs (E54-E57) and the documented S13 commands (E58)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).parents[1]
GIT = shutil.which('git') or 'git'
DOCS = ('docs/tasks.md', 'docs/data-model.md', 'docs/local-review.md', 'docs/architecture.md')
AGENTS = ('src/smi_tasks/AGENTS.md', 'src/smi_tasks/lineage/AGENTS.md', 'src/smi_review/AGENTS.md', 'src/smi_review/api/AGENTS.md',
          'src/smi_review/static/client/AGENTS.md')


def text(path):
    return (ROOT / path).read_text()


def test_e54_the_docs_state_the_changed_behaviour():
    tasks = text('docs/tasks.md')
    assert 'returns at most the 100 newest workspace tasks' in tasks and '`page(actor, *, status=None' in tasks
    assert 'It adds no stage and no timeline.' not in tasks
    assert 'S13 adds the event timeline (TR3) and the task screen T1' in tasks
    for heading in ('## Task progress events and task reads', '### TR1 task list page', '### TR2 task status', '### TR3 task events',
                    '### TR4 task lineage', '### T1 state'):
        assert heading in tasks, heading
    assert 'task_progress_events' in text('docs/data-model.md') and 'task_progress_events' in text('docs/architecture.md')
    review = text('docs/local-review.md')
    for route in ('/api/v1/tasks', '/api/v1/tasks/{task_id}/events', '/api/v1/tasks/{task_id}/lineage'):
        assert route in review, route
    for path in AGENTS:
        assert 'S13' in text(path), path
        assert (ROOT / path).with_name('CLAUDE.md').resolve() == (ROOT / path).resolve(), path


def test_e55_the_docs_state_each_bound_and_no_other_value():
    tasks = text('docs/tasks.md')
    for bound in ('newest 1,000 events', '`limit` is 1–100, and the default is 25', 'from 1 to 100, and the default is 50',
                  'from 0 to 2,147,483,647', 'at most 20', '10,000'):
        assert bound in tasks, bound
    assert 'With `support_count` at most 10,000, the read checks all items.' in tasks
    assert 'With `support_count` above 10,000, the read checks only the first 100 items.' in tasks
    assert 'It shows the first 100 remaining items' in tasks
    for path in DOCS + AGENTS:
        content = text(path)
        assert not re.search(r'(?:retain|keeps?) (?:the )?newest (?!1,000)[0-9,]+ events', content), path
        assert not re.search(r'TR1[^.\n]*default (?!25\b)\d+', content), path
        assert not re.search(r'TR3[^.\n]*default (?!50\b)\d+', content), path


def test_e56_e57_old_route_phrases_and_the_retired_route_table():
    review = text('docs/local-review.md')
    table = review[review.index('### Task routes retired by S13'):review.index('### T1 browser checklist')]
    assert '| `GET /tasks/{id}/lineage`, also with `?include_synthetic=yes` | 404 `record_not_found`, writes nothing |' in table
    assert '| Legacy HTML of `GET /tasks` |' in table and '| Legacy HTML of `GET /tasks/{id}` |' in table
    found = subprocess.run([GIT, 'grep', '-n', r'href="/tasks/[^"]*/lineage\|](/tasks/[^)]*/lineage\|Task pipeline lineage', '--', 'docs', 'src'],
                           capture_output=True, text=True, cwd=ROOT)
    assert found.stdout == '', found.stdout
    assert '#task-pipeline-lineage' not in ''.join(text(path) for path in DOCS + ('docs/user-guide.md',))


def test_r4_c3_the_t1_value_rule_matches_the_display_schema():
    """R4-C3 (AC14, E25): the T1 facts rule states the progress status fallback and the unknown entry of the first map."""
    review = text('docs/local-review.md')
    start = review.index('### Task screen T1')
    section = review[start:review.index('\n### ', start + 1)]
    facts = next(line for line in section.splitlines() if line.startswith('- `[data-task-facts]`'))
    assert 'A code that the client does not know shows `task.value.unknown`, never the code.' not in section
    assert '`task.lifecycle.*` text for the status fallback of an empty stored progress' in facts
    assert ('A code that the client does not know shows the `unknown` entry of its first map (`task.phase.unknown` for '
            '`progress`), else `task.value.unknown`, never the code.') in facts


def test_e58_the_documented_migration_and_inspect_task_commands(stack, tmp_path):
    """`smi-ingest migrate` (run two times) backfills one `snapshot` per legacy task; `inspect-task` reopens the task."""
    from task_events_support import HUMAN, all_events, campaign_task, run
    from test_cli import _cli

    status_before = subprocess.run([GIT, 'status', '--porcelain'], capture_output=True, text=True, cwd=ROOT).stdout
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    with tasks.db.connect() as connection:
        connection.execute('DROP TABLE task_progress_events')
    for _ in range(2):
        migrated = _cli(tasks.db, evidence.root, 'migrate')
        assert migrated.returncode == 0, migrated.stderr
    events = all_events(tasks, task_id)
    assert [(e['sequence'], e['phase'], e['status'], e['outcome'], e['recorded_at']) for e in events] == [
        (1, 'snapshot', 'completed', 'usable_update', None)]
    inspected = _cli(tasks.db, evidence.root, 'inspect-task', task_id)
    assert inspected.returncode == 0, inspected.stderr
    assert json.loads(inspected.stdout) == json.loads(json.dumps(tasks.read(task_id, HUMAN)))
    assert subprocess.run([GIT, 'status', '--porcelain'], capture_output=True, text=True, cwd=ROOT).stdout == status_before
