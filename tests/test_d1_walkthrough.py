"""D1 AC3: the guide sections 12.1 and 12.2 give a result on each date, and a schedule over the bundled corpus does not. Rows E23 to E26."""

from __future__ import annotations

import hashlib
import re
import shlex
import uuid
from datetime import datetime

import pytest

from d1_support import KEYWORD_MANIFEST, ROOT, empty_workspace
from smi_ingestion.evidence_sets import ActorContext
from smi_knowledge import KnowledgeQueries, QueryScope
from smi_tasks import AcquisitionTasks, OfflineRoute, OfflineTaskWorker, TaskAuthority
from smi_tasks.schedules import ScheduledDiscovery

HUMAN = ActorContext('local', 'local-marketer', 'human')
WORKER = ActorContext('local', 'local-offline-task-worker', 'automation')
SCHEDULE = {'timezone': 'Asia/Seoul', 'daily_at': '09:00', 'lookback_days': 7, 'daily_allowance': 50,
            'keywords': [{'key': 'sunscreen', 'query': 'sunscreen review', 'subject_ids': ['product:sunscreen']}]}


@pytest.fixture
def workspace(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)  # the commands of the guide name files from the root of the repository
    with empty_workspace(tmp_path / 'evidence', capsys) as value:
        value.ok('migrate')
        yield value


def commands(heading: str) -> list[list[str]]:
    """The `smi-ingest` commands of the first bash block of one guide section, without their common start."""
    guide = (ROOT / 'docs/user-guide.md').read_text(encoding='utf-8')
    block = re.search(rf'^### {re.escape(heading)} .*?^```bash\n(.*?)^```$', guide, re.M | re.S)
    assert block, heading
    words = [shlex.split(line) for line in block[1].splitlines()]
    assert all(line[:4] == ['uv', 'run', '--locked', 'smi-ingest'] for line in words)
    return [line[4:] for line in words]


def walkthrough(workspace, suffix: str) -> dict:
    """Walkthrough W as the guide writes it. ``suffix`` makes the request IDs new."""
    known: dict[str, str] = {}

    def run(words):
        after = [None, *words]
        document = workspace.ok(*(known.get(word, word + suffix if before == '--request-id' else word)
                                  for before, word in zip(after, words, strict=False)))
        for name in ('proposal_id', 'approval_id', 'task_id', 'scope_digest'):
            if isinstance(document.get(name), str):
                known[name.upper()] = document[name]
        return document

    submitted = [run(words) for words in commands('12.1')]
    executed = [run(words) for words in commands('12.2')]
    assert [words[0] for words in commands('12.1')] == ['save-proposal', 'inspect-proposal', 'approve-proposal', 'submit-approved-task']
    assert [words[0] for words in commands('12.2')] == ['inspect-task', 'run-offline-task', 'inspect-task']
    assert submitted[-1]['task_id'] == executed[1]['task_id']
    return executed[1]


def posts(workspace) -> list[tuple[str, str]]:
    """The native ID and the publication time of each published post, from the public knowledge search."""
    members = KnowledgeQueries(workspace.db).search(QueryScope(), HUMAN, request_id=uuid.uuid4().hex, include_synthetic=True)['members']
    times = [[(item['native_id'], item['value']) for item in member['assertions'] if item['field'] == 'published_at'] for member in members]
    assert all(len(found) == 1 for found in times)
    return [found[0] for found in times]


POST = ('keyword-post-1', '2026-10-03T00:00:00Z')


def test_e23_e24_the_walkthrough_publishes_one_post_and_an_equal_run_publishes_none(workspace):
    first = walkthrough(workspace, '')
    assert (first['status'], first['outcome']) == ('completed', 'usable_update')
    assert posts(workspace) == [POST]
    publications = workspace.rows('SELECT count(*) AS n FROM knowledge_publications')[0]['n']
    second = walkthrough(workspace, '-again')
    assert second['task_id'] != first['task_id']
    assert (second['status'], second['outcome']) == ('completed', 'no_usable_update')
    assert workspace.rows('SELECT count(*) AS n FROM knowledge_publications')[0]['n'] == publications == 1
    assert posts(workspace) == [POST]


@pytest.mark.parametrize(('now', 'outcome', 'published'), [
    ('2026-10-04T03:00:00+00:00', 'usable_update', [POST]),
    ('2026-12-29T04:00:00+00:00', 'no_usable_update', []),
])
def test_e25_a_schedule_gives_the_post_only_when_its_lookback_includes_the_date(workspace, now, outcome, published):
    tasks = AcquisitionTasks(workspace.db, route=OfflineRoute(KEYWORD_MANIFEST, 'offline-keyword-v1'),
                             authority=TaskAuthority(schedule_operators=frozenset({HUMAN.actor_id})))
    schedules = ScheduledDiscovery(tasks, clock=lambda: datetime.fromisoformat(now))
    schedules.configure(SCHEDULE, HUMAN, expected_version=0)
    created = schedules.tick(HUMAN)['created_occurrences']
    assert len(created) == 1
    task_id = workspace.rows('SELECT id FROM acquisition_tasks')[0]['id']
    done = OfflineTaskWorker(workspace.db, workspace.evidence).run_one(str(task_id), WORKER)
    assert (done['status'], done['outcome']) == ('completed', outcome)
    assert posts(workspace) == published


def test_e26_the_bundled_corpus_does_not_change():
    content = (ROOT / 'examples/synthetic/keyword-discovery-response.json').read_bytes()
    assert hashlib.sha256(content).hexdigest() == '4b2447e0cf5d5a72969277b1fb79a8f7a4deefb34a405a5cd44317aea09c8955'
