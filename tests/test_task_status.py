"""S13 owner reads: the bounded task list (AC3) and the status read with the T1 state (AC4)."""

from __future__ import annotations

import json
import threading
from contextlib import contextmanager

import psycopg
import pytest

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_tasks import AcquisitionTasks, OfflineRoute, OfflineTaskWorker, TaskAuthority, TaskExecutionLost, lineage, progress, runnable
from task_events_support import HUMAN, WORKER, SimulatedWait, all_events, campaign_task, run, served_tasks, sql

ITEM_KEYS = {'task_id', 'origin', 'campaign_id', 'state', 'status', 'outcome', 'submitted_at', 'finished_at'}
DEEP = '[' * 10_000 + ']' * 10_000
DIGITS = '9' * 5000


ATTEMPT_UPDATES = {'publication_support': 'UPDATE acquisition_attempts SET publication_support=%s::jsonb WHERE task_id=%s',
                   'phases': 'UPDATE acquisition_attempts SET phases=%s::jsonb WHERE task_id=%s',
                   'resumed_by': 'UPDATE acquisition_attempts SET resumed_by=%s::jsonb WHERE task_id=%s'}


def short(value):
    return str(value)[:40]


def refused(tasks, evidence, task_id, monkeypatch):
    from smi_ingestion.adapters import capabilities

    with monkeypatch.context() as patch:
        patch.setitem(capabilities.BASELINE_DIGESTS, 'fixture-json', '0' * 64)
        return run(tasks, evidence, task_id)


def mixed(stack, tmp_path, monkeypatch):
    """F13: two campaigns, a schedule task, completed, failed and queued campaign tasks."""
    from smi_campaigns import CampaignStore
    from test_campaigns import BRIEF
    from test_keyword_discovery import record
    from test_schedule_allowance import allowance_setup

    owner, scheduled, evidence, _ = allowance_setup(stack, tmp_path, [record('one')])
    schedule_id = owner.tick(WORKER)['created_occurrences'][0]['task_id']
    assert run(scheduled, evidence, schedule_id)['status'] == 'completed'
    manifest = tmp_path / 'fixture-manifest.json'
    manifest.write_text(json.dumps({'adapter': 'fixture-json', 'provider_id': 'offline-synthetic', 'format_version': 'v1',
        'synthetic': True, 'captured_at': '2026-10-01T00:00:00Z',
        'policy': {'context_id': 'offline', 'can_process': True, 'can_retain': True, 'can_display': True},
        'items': [{'path': 'account.json', 'reference': 'synthetic://account/offline-account'}]}))
    tasks = AcquisitionTasks(scheduled.db, route=OfflineRoute(manifest), authority=TaskAuthority.for_human(HUMAN.actor_id))
    store = CampaignStore(tasks.db)
    first = store.list_campaigns(HUMAN)[0]
    second = store.start(BRIEF, HUMAN, request_id='campaign-2')
    c1 = {'campaign_id': first['campaign_id'], 'brief_id': store.read_campaign(first['campaign_id'], HUMAN)['briefs'][0]['id']}
    c2 = {'campaign_id': second['campaign_id'], 'brief_id': second['brief_id']}

    def submit(campaign, request_id):
        return tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='Fill', request_id=request_id)['task_id']

    done = [submit(c1, 'c1-a'), submit(c1, 'c1-b')]
    for task_id in done:
        assert run(tasks, evidence, task_id)['status'] == 'completed'
    failed = submit(c1, 'c1-failed')
    assert refused(tasks, evidence, failed, monkeypatch)['status'] == 'failed'
    other = [submit(c2, 'c2-a'), submit(c2, 'c2-b')]
    return tasks, evidence, {'c1': c1, 'c2': c2, 'done': done, 'failed': failed, 'other': other, 'schedule': schedule_id}


def ids(page):
    return [item['task_id'] for item in page['tasks']]


def test_e01_e02_filters_restrict_and_combine_and_each_added_filter_gives_a_subset(stack, tmp_path, monkeypatch):
    tasks, _, made = mixed(stack, tmp_path, monkeypatch)
    page = tasks.page(HUMAN, campaign_id=made['c1']['campaign_id'], status='completed')
    assert set(ids(page)) == set(made['done']) and page['next_cursor'] is None
    assert all(set(item) == ITEM_KEYS for item in page['tasks'])
    assert ids(page) == sorted(ids(page), key=lambda i: next(t['submitted_at'] for t in page['tasks'] if t['task_id'] == i), reverse=True)
    queries = [{}, {'origin': 'campaign'}, {'origin': 'campaign', 'status': 'completed'},
               {'origin': 'campaign', 'status': 'completed', 'outcome': 'usable_update'}]
    results = [set(ids(tasks.page(HUMAN, limit=100, **query))) for query in queries]
    assert [len(r) for r in results][0] == 6 and results[1] == set(made['done'] + [made['failed']] + made['other'])
    for wider, narrower in zip(results, results[1:], strict=False):
        assert narrower <= wider
    assert results[3] and results[3] <= set(made['done'])
    assert ids(tasks.page(HUMAN, origin='schedule')) == [made['schedule']]


def test_e03_the_filter_applies_before_the_limit(stack, tmp_path, monkeypatch):
    tasks, campaign, evidence, _ = campaign_task(stack, tmp_path)
    failed = []
    for index in range(29):
        task_id = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id=f't{index}')['task_id']
        if index % 6 == 0:
            refused(tasks, evidence, task_id, monkeypatch)
            failed.append(task_id)
    assert len(failed) == 5
    pages, cursor = [], None
    while True:
        page = tasks.page(HUMAN, status='failed', limit=2, cursor=cursor)
        pages.append(ids(page))
        if page['next_cursor'] is None:
            break
        cursor = page['next_cursor']
    assert [len(p) for p in pages] == [2, 2, 1]
    assert sorted(sum(pages, [])) == sorted(failed)


def test_e04_e64_pages_of_25_reach_every_task_once_and_an_exactly_full_last_page_has_no_cursor(stack, tmp_path):
    tasks, campaign, _, first = campaign_task(stack, tmp_path)
    for index in range(129):
        tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id=f'p{index}')
    sizes, seen, cursor = [], [], None
    while True:
        page = tasks.page(HUMAN, cursor=cursor)
        sizes.append(len(page['tasks']))
        seen += ids(page)
        if page['next_cursor'] is None:
            break
        assert page['next_cursor'] == page['tasks'][-1]['task_id']
        cursor = page['next_cursor']
    assert sizes == [25, 25, 25, 25, 25, 5] and len(set(seen)) == 130 and first in seen
    assert seen == [t['task_id'] for t in tasks.list(HUMAN)] + seen[100:]
    listed = tasks.list(HUMAN)
    assert len(listed) == 100 and set(listed[0]) == {'task_id', 'status', 'outcome', 'submitted_at'}


def test_e64_fifty_tasks_in_pages_of_25_end_with_a_full_page_and_no_cursor(stack, tmp_path):
    tasks, campaign, _, _ = campaign_task(stack, tmp_path)
    for index in range(49):
        tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id=f'f{index}')
    one = tasks.page(HUMAN, limit=25)
    two = tasks.page(HUMAN, limit=25, cursor=one['next_cursor'])
    assert (len(one['tasks']), one['next_cursor']) == (25, one['tasks'][24]['task_id'])
    assert (len(two['tasks']), two['next_cursor']) == (25, None)
    assert not set(ids(one)) & set(ids(two))


@pytest.mark.parametrize('query', [
    {'status': 'running'}, {'origin': 'api'}, {'outcome': ''}, {'campaign_id': 'xyz'}, {'limit': 0}, {'limit': 101},
    {'limit': True}, {'limit': '25'}, {'status': 1}, {'campaign_id': '{00000000-0000-0000-0000-000000000000}'},
    {'campaign_id': '00000000000000000000000000000000'}, {'cursor': 'not-a-uuid'},
    {'campaign_id': '6F9619FF-8B86-D011-B42D-00C04FC964FF'}])
def test_e16_e65_owner_refuses_a_bad_list_query_before_sql(stack, tmp_path, monkeypatch, query):
    tasks, _, _, _ = campaign_task(stack, tmp_path)
    monkeypatch.setattr(tasks.db, 'connect', lambda: pytest.fail('SQL before validation'))
    with pytest.raises(EvidenceError, match='invalid_task_list_query'):
        tasks.page(HUMAN, **query)


def test_e16_a_cursor_that_is_not_a_task_of_the_workspace_is_refused(stack, tmp_path):
    import uuid
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    with pytest.raises(EvidenceError, match='invalid_task_list_query'):
        tasks.page(HUMAN, cursor=str(uuid.uuid4()))
    other = AcquisitionTasks(tasks.db, 'other')
    with pytest.raises(EvidenceError, match='invalid_task_list_query'):
        other.page(ActorContext('other', 'reader', 'human'), cursor=task_id)


def test_e33_e34_list_status_paths_keep_one_shape(stack, tmp_path):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    assert tasks.page(HUMAN, status='failed') == {'tasks': [], 'next_cursor': None}
    assert tasks.page(HUMAN, cursor=task_id) == {'tasks': [], 'next_cursor': None}
    page = tasks.page(HUMAN)
    assert set(page) == {'tasks', 'next_cursor'} and ids(page) == [task_id]


def test_ac4_status_of_a_completed_task_names_every_fact(stack, tmp_path):
    tasks, campaign, evidence, task_id = campaign_task(stack, tmp_path)
    completed = run(tasks, evidence, task_id)
    status = tasks.status(task_id, HUMAN)
    attempt = completed['attempts'][0]
    assert status['task_id'] == task_id and status['workspace_id'] == 'local'
    assert (status['origin'], status['campaign_id'], status['state'], status['status'], status['outcome']) == (
        'campaign', campaign['campaign_id'], 'completed_usable', 'completed', 'usable_update')
    assert status['initiator'] == {'actor_id': HUMAN.actor_id, 'kind': 'human'}
    assert status['proposal_approval'] is None and status['scope_version'] == 'campaign-offline-v1'
    assert status['scope']['route'] == 'fixture-json' and status['scope']['reference_count'] == 1
    assert 'references' not in status['scope'] and status['scope']['purpose'] == 'Fill campaign account coverage'
    assert status['limits'] == completed['limits'] and status['attempt_limit'] == 1
    assert status['execution'] == {'state': 'completed', 'owner': None}
    assert (status['failure'], status['waiting']) == (None, None)
    assert status['historical_coverage']['published_members'] == 1
    assert status['attempts'] == [{'attempt_id': attempt['attempt_id'], 'number': 1, 'run_id': attempt['run_id'], 'recovery_count': 0,
                                   'started_at': status['attempts'][0]['started_at'], 'finished_at': status['attempts'][0]['finished_at']}]
    assert (status['attempt_count'], status['attempts_truncated']) == (1, False)
    assert (status['publication_ids'], status['publication_count'], status['publications_truncated']) == (completed['publication_ids'], 1, False)
    assert status['completion']['regeneration_offered'] is False and status['completion']['event_id']
    assert status['head'] == 8
    assert status['progress'] == {'phase': 'completed'}
    assert status['interpretation']['status'] == 'prepared' and status['interpretation']['published_claims'] >= 0
    assert (status['discovery_history'], status['daily_allowance'], status['plan']) == (None, None, None)
    listed = tasks.page(HUMAN)['tasks'][0]
    assert {key: listed[key] for key in ITEM_KEYS} == {key: status[key] for key in ITEM_KEYS}


def add_attempts(tasks, evidence, task_id, count, *, start=2):
    """Add attempts by SQL, each on a run that ``EvidenceStore.start_run`` opened (E10)."""
    from pathlib import Path
    from smi_ingestion.contracts import RunLimits
    from smi_ingestion.evidence import EvidenceStore

    row = sql(tasks, 'SELECT manifest_path,manifest_hash,limits FROM acquisition_tasks WHERE id=%s', (task_id,))[0]
    with tasks.db.connect() as connection:
        for number in range(start, start + count):
            run_id = EvidenceStore(tasks.db, evidence.root).start_run(Path(row['manifest_path']), row['manifest_hash'], 'fixture-json',
                                                                      RunLimits(**row['limits']), connection=connection, workspace_id='local')
            connection.execute("INSERT INTO acquisition_attempts(id,task_id,number,run_id,producer_id,producer_kind,started_at) "
                               "VALUES (gen_random_uuid(),%s,%s,%s,'offline-task-worker','automation',now() + make_interval(secs => %s))",
                               (task_id, number, run_id, number))


def test_ac4_attempts_are_newest_first_and_capped_at_20(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    completed = run(tasks, evidence, task_id)
    add_attempts(tasks, evidence, task_id, 24)
    status = tasks.status(task_id, HUMAN)
    assert (status['attempt_count'], status['attempts_truncated'], len(status['attempts'])) == (25, True, 20)
    assert [a['number'] for a in status['attempts']] == list(range(25, 5, -1))
    assert completed['attempts'][0]['attempt_id'] not in [a['attempt_id'] for a in status['attempts']]


@contextmanager
def paused(tasks, evidence, task_id, *, when, collector=None):
    """Run a worker in a thread that stops at ``when(view_or_phase)`` with its session connected; yields its execution handle."""
    entered, release, handles, errors = threading.Event(), threading.Event(), [], []

    def hold(value):
        if when(value) and not entered.is_set():
            entered.set()
            release.wait(60)

    def work():
        try:
            OfflineTaskWorker(tasks.db, evidence.root, collector=collector, on_execution=handles.append,
                              on_progress=hold, before_commit=hold).run_one(task_id, WORKER)
        except (TaskExecutionLost, psycopg.Error) as error:  # the test may disconnect the session
            errors.append(error)

    thread = threading.Thread(target=work)
    thread.start()
    assert entered.wait(60)
    try:
        yield handles[0]
    finally:
        release.set()
        thread.join(60)


def evidence_view(value):
    return isinstance(value, dict) and value['progress']['phase'] == 'evidence_committed'


def test_e38_a_paused_connected_worker_stays_owner_and_a_second_worker_does_not_claim(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    with paused(tasks, evidence, task_id, when=evidence_view):
        status = tasks.status(task_id, HUMAN)
        assert status['execution'] == {'state': 'running', 'owner': {'actor_id': WORKER.actor_id, 'kind': 'automation'}}
        assert status['state'] == 'retrieved_not_usable' == tasks.page(HUMAN)['tasks'][0]['state']
        before = len(all_events(tasks, task_id))
        second = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, ActorContext('local', 'second-worker', 'automation'))
        assert second['outcome'] is None and len(all_events(tasks, task_id)) == before


@pytest.mark.parametrize('tamper', ['"worker"', DIGITS, DEEP, '{"actor_id": "w", "kind": "root"}', '{"actor_id": "", "kind": "automation"}',
                                    '{"actor_id": "w", "kind": "automation", "extra": 1}', '{"actor_id": "w", "kind": []}',
                                    '{"actor_id": "w", "kind": {}}'], ids=short)
def test_e72_an_unknown_stored_owner_or_failure_phase_reads_as_null(stack, tmp_path, tamper):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    with paused(tasks, evidence, task_id, when=evidence_view):
        sql(tasks, "UPDATE acquisition_tasks SET execution_actor=%s::jsonb, failure_phase='secret /srv/x.json', failure_code='x' WHERE id=%s",
            (tamper, task_id))
        status = tasks.status(task_id, HUMAN)
        assert status['execution'] == {'state': 'running', 'owner': None}
        assert status['failure'] == {'phase': None, 'code': 'unclassified_failure'}
        assert 'secret' not in json.dumps(status) and '/srv/x.json' not in json.dumps(tasks.page(HUMAN))


def test_e67_owner_is_null_without_a_live_session_and_on_a_terminal_task(stack, tmp_path, monkeypatch):
    tasks, campaign, evidence, task_id = campaign_task(stack, tmp_path)
    with paused(tasks, evidence, task_id, when=evidence_view) as execution:
        execution.disconnect()
        status = tasks.status(task_id, HUMAN)
        assert status['execution'] == {'state': 'recoverable', 'owner': None} and status['state'] == 'recoverable'
    done = run(tasks, evidence, task_id)
    assert done['execution']['owner'] is not None or sql(tasks, 'SELECT execution_actor FROM acquisition_tasks WHERE id=%s', (task_id,))[0]['execution_actor']
    assert tasks.status(task_id, HUMAN)['execution'] == {'state': 'completed', 'owner': None}
    failed = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id='failed')['task_id']
    refused(tasks, evidence, failed, monkeypatch)
    assert sql(tasks, 'SELECT execution_actor FROM acquisition_tasks WHERE id=%s', (failed,))[0]['execution_actor'] is not None
    assert tasks.status(failed, HUMAN)['execution'] == {'state': 'completed', 'owner': None}
    assert tasks.status(failed, HUMAN)['state'] == 'failed'


def runtime_tasks(tasks):
    return AcquisitionTasks(tasks.db, route=tasks.route, authority=TaskAuthority(campaign_humans=frozenset({HUMAN.actor_id}),
                                                                                runtime_automations=frozenset({WORKER.actor_id})))


def test_e27_e84_resumable_follows_runnable_and_is_false_while_a_live_worker_holds_the_wait(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    tasks = runtime_tasks(tasks)
    assert run(tasks, evidence, task_id, collector=SimulatedWait('provider_pending'))['status'] == 'waiting'
    idle = tasks.status(task_id, HUMAN)
    assert idle['waiting'] == {'code': 'provider_pending', 'resumable': True, 'retry_not_before': None}
    assert tasks.runnable(WORKER)['tasks'] == [{'task_id': task_id, 'disposition': 'resume_wait'}]
    with paused(tasks, evidence, task_id, when=lambda phase: phase == 'publication_recovery',
                collector=SimulatedWait('provider_pending')) as execution:
        held = tasks.status(task_id, HUMAN)
        assert held['status'] == 'waiting' and held['state'] == 'waiting'
        assert held['waiting'] == {'code': 'provider_pending', 'resumable': False, 'retry_not_before': None}
        assert held['execution']['owner'] == {'actor_id': WORKER.actor_id, 'kind': 'automation'}
        assert tasks.runnable(WORKER)['tasks'] == []
        execution.disconnect()
        killed = tasks.status(task_id, HUMAN)
        assert killed['waiting']['resumable'] is True and killed['execution']['owner'] is None
        assert tasks.runnable(WORKER)['tasks'] == [{'task_id': task_id, 'disposition': 'resume_wait'}]


@pytest.mark.parametrize(('stored', 'code', 'resumable'), [
    (f'{{"phase": "waiting", "code": {DIGITS}}}', 'unclassified_wait', False),
    (f'{{"phase": "waiting", "code": -{DIGITS}}}', 'unclassified_wait', False),
    (f'{{"phase": "waiting", "code": {"9" * 4300}}}', 'unclassified_wait', False),
    (f'{{"phase": "waiting", "code": 1{"0" * 400}}}', 'unclassified_wait', False),
    ('{"phase": "waiting", "code": 1e400}', 'unclassified_wait', False),
    (f'{{"phase": "waiting", "code": {DEEP}}}', 'unclassified_wait', False),
    (f'{{"phase": "waiting", "code": {"[" * 5000 + "]" * 5000}}}', 'unclassified_wait', False),
    ('"waiting"', 'unclassified_wait', False),
    ('{"phase": "waiting", "code": "provider_pending", "reason": "cost_allowance_exhausted", "resumable": true}', 'unclassified_wait', False),
    ('{"phase": "waiting", "reason": "cost_allowance_exhausted", "resumable": "true"}', 'cost_allowance_exhausted', False),
    ('{"phase": "waiting", "code": "provider_pending", "resumable": false}', 'provider_pending', False),
    ('{"phase": "waiting", "code": "secret /srv/x.json", "resumable": true}', 'unclassified_wait', False),
    ('{"phase": "waiting", "reason": "cost_allowance_exhausted", "resumable": true}', 'cost_allowance_exhausted', True)], ids=short)
def test_e19_tampered_waiting_progress_reads_as_a_closed_code(stack, tmp_path, stored, code, resumable):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id, collector=SimulatedWait('provider_pending'))
    sql(tasks, 'UPDATE acquisition_tasks SET progress=%s::jsonb WHERE id=%s', (stored, task_id))
    status = tasks.status(task_id, HUMAN)
    assert status['waiting'] == {'code': code, 'resumable': resumable, 'retry_not_before': None}
    assert tasks.page(HUMAN)['tasks'][0]['state'] == 'waiting'
    assert 'secret' not in json.dumps(status)


@pytest.mark.parametrize(('stored', 'expected'), [
    ('"9999-12-31T23:59:59-05:00"', None), ('"0001-01-01T00:00:00+05:00"', None), ('true', None), ('"2026-10-04T00:00:00"', None),
    ('"2026-10-04T09:00:00+09:00"', '2026-10-04T00:00:00+00:00')])
def test_e21_retry_not_before_outside_the_utc_range_reads_as_null(stack, tmp_path, stored, expected):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id, collector=SimulatedWait('provider_pending'))
    sql(tasks, "UPDATE acquisition_tasks SET progress=jsonb_set(progress,'{retry_not_before}',%s::jsonb) WHERE id=%s", (stored, task_id))
    assert tasks.status(task_id, HUMAN)['waiting']['retry_not_before'] == expected


@pytest.mark.parametrize('count', ['"x"', '-1', str(2**53), DIGITS, '1.5', 'true'], ids=short)
def test_e20_a_tampered_coverage_count_reads_as_null(stack, tmp_path, count):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, "UPDATE acquisition_tasks SET coverage=jsonb_set(coverage,'{requested_inputs}',%s::jsonb), failure_code='secret /srv/x.json' "
               'WHERE id=%s', (count, task_id))
    status = tasks.status(task_id, HUMAN)
    assert status['historical_coverage']['requested_inputs'] is None
    assert status['historical_coverage']['published_members'] == 1
    assert status['failure']['code'] == 'unclassified_failure'
    from smi_tasks import TaskLineage
    assert TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)['failure']['code'] == 'unclassified_failure'


@pytest.mark.parametrize('stored', ['"secret /srv/x.json"', '"bounded_market"', '5', DIGITS, '[]', 'null'], ids=short)
def test_e20_a_tampered_coverage_statement_reads_as_null(stack, tmp_path, stored):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    before = tasks.status(task_id, HUMAN)['historical_coverage']
    assert (before['scope'], before['market_coverage']) == ('bounded_requested_input', 'unknown')
    sql(tasks, "UPDATE acquisition_tasks SET coverage=jsonb_set(jsonb_set(coverage,'{scope}',%s::jsonb),'{market_coverage}',%s::jsonb) "
               'WHERE id=%s', (stored, stored, task_id))
    coverage = tasks.status(task_id, HUMAN)['historical_coverage']
    assert (coverage['scope'], coverage['market_coverage']) == (None, None)
    assert coverage['published_members'] == 1 and 'secret' not in json.dumps(coverage)


@pytest.mark.parametrize('coverage', ['"x"', '[]', DIGITS, DEEP, f'{{"requested_inputs": {DEEP}}}'],
                         ids=['text', 'list', 'digits', 'depth-10000', 'nested-depth-10000'])
def test_e71_a_coverage_value_of_a_wrong_type_is_unreadable_and_the_reads_return(stack, tmp_path, coverage):
    from smi_tasks import TaskLineage

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, 'UPDATE acquisition_tasks SET coverage=%s::jsonb WHERE id=%s', (coverage, task_id))
    status = tasks.status(task_id, HUMAN)
    assert status['historical_coverage'] == {'state': 'unreadable', 'code': 'task_value_unreadable'}
    assert status['interpretation'] is None
    assert tasks.read(task_id, HUMAN)['coverage'] == {}
    assert TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)['task_id'] == task_id
    assert tasks.page(HUMAN)['tasks'][0]['state'] == 'completed_usable'


@pytest.mark.parametrize('column', ['phases', 'resumed_by'])
def test_e71_a_depth_5000_list_is_a_list_and_reads_unchanged(stack, tmp_path, column):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, ATTEMPT_UPDATES[column], ('[' * 5000 + ']' * 5000, task_id))
    value = tasks.read(task_id, HUMAN)['attempts'][0][column]
    assert isinstance(value, list) and len(value) == 1
    assert tasks.status(task_id, HUMAN)['attempt_count'] == 1


@pytest.mark.parametrize('column', ['publication_support', 'phases', 'resumed_by'])
@pytest.mark.parametrize('value', [DIGITS, DEEP, '"text"', '{"a": 1}'], ids=['digits', 'depth-10000', 'text', 'object'])
def test_e71_attempt_json_columns_of_a_wrong_type_read_as_empty(stack, tmp_path, column, value):
    from smi_tasks import TaskLineage

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    completed = run(tasks, evidence, task_id)
    sql(tasks, ATTEMPT_UPDATES[column], (value, task_id))
    read = tasks.read(task_id, HUMAN)
    expected = None if column == 'publication_support' else []
    assert read['attempts'][0][column] == expected
    assert {k: v for k, v in read.items() if k != 'attempts'} == {k: v for k, v in completed.items() if k != 'attempts'}
    trace = TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)
    assert trace['attempts'][0]['attempt_id'] == completed['attempts'][0]['attempt_id']
    assert tasks.status(task_id, HUMAN)['attempt_count'] == 1


def test_e81_a_legacy_task_with_evidence_only_in_its_stored_phases_is_retrieved_not_usable(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)

    def interrupt(view):
        if view['progress']['phase'] == 'evidence_committed':
            raise RuntimeError('stop')

    with pytest.raises(RuntimeError):
        run(tasks, evidence, task_id, on_progress=interrupt)
    sql(tasks, 'DELETE FROM task_progress_events WHERE task_id=%s', (task_id,))
    sql(tasks, "INSERT INTO task_progress_events(task_id,sequence,effect,phase,status) VALUES (%s,1,'snapshot','snapshot','ingesting')", (task_id,))
    with paused(tasks, evidence, task_id, when=lambda phase: phase == 'publication_recovery'):
        assert tasks.status(task_id, HUMAN)['state'] == 'retrieved_not_usable'
        assert tasks.page(HUMAN)['tasks'][0]['state'] == 'retrieved_not_usable'
        assert [e['phase'] for e in all_events(tasks, task_id)] == ['snapshot', 'resumed']


def test_e26_each_installed_code_round_trips_and_other_events_have_no_code(stack, tmp_path):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    failures, waits = sorted(lineage.TASK_FAILURE_CODES), sorted(runnable.RETRYABLE_WAIT_CODES)
    assert failures and waits
    with tasks.db.connect() as connection:
        for index, code in enumerate(failures):
            progress.record(connection, task_id, 'completed', f'probe-failure:{index}', code=code)
        for index, code in enumerate(waits):
            progress.record(connection, task_id, 'waiting', f'probe-wait:{index}', code=code)
        progress.record(connection, task_id, 'waiting', 'probe-unknown-wait', code='made_up_wait')
        progress.record(connection, task_id, 'completed', 'probe-unknown-failure', code='made_up_failure')
    codes = [e['code'] for e in all_events(tasks, task_id)]
    assert codes == [None] + failures + waits + ['unclassified_wait', 'unclassified_failure']
    for code in failures:
        sql(tasks, 'UPDATE acquisition_tasks SET failure_code=%s WHERE id=%s', (code, task_id))
        assert tasks.status(task_id, HUMAN)['failure']['code'] == code
        assert lineage.TaskLineage(tasks.db).read(task_id, HUMAN)['failure']['code'] == code


def test_e28_new_owner_codes_are_registered():
    assert {progress.INVALID_TASK_EVENT_CURSOR, progress.INVALID_TASK_EVENT_LIMIT, progress.INVALID_TASK_LIST_QUERY,
            progress.UNCLASSIFIED_WAIT} == {'invalid_task_event_cursor', 'invalid_task_event_limit', 'invalid_task_list_query', 'unclassified_wait'}
    assert frozenset({'task_list_unreadable', 'task_status_unreadable', 'task_events_unreadable',
                                                   'task_lineage_unreadable', 'task_value_unreadable'}) == progress.UNREADABLE_CODES
    assert (lineage.TASK_FAILURE_CODES | runnable.RETRYABLE_WAIT_CODES
        | {'provider_operation_ambiguous', 'cost_operation_already_executed', 'cost_operation_in_flight_or_uncertain',
           'unclassified_failure', 'unclassified_wait'}) == progress.EVENT_CODES
    assert progress.PHASES == ('accepted', 'snapshot', 'collecting', 'resumed', 'evidence_committed', 'canonical_committed', 'waiting',
                               'publication_prepared', 'interpretation_prepared', 'publication_committed', 'completed')
    assert progress.STATES == ('failed', 'completed_usable', 'completed_partial', 'completed_no_update', 'waiting', 'queued',
                               'recoverable', 'published', 'retrieved_not_usable', 'running')


# S13-R1-C1: TR2 `progress` of a stored value that is not a JSON object --------------------------------------------------


@pytest.mark.parametrize(('stored', 'expected'), [
    ('"not-an-object"', {'state': 'unreadable', 'code': 'task_value_unreadable'}), ('[]', {'state': 'unreadable', 'code': 'task_value_unreadable'}),
    ('5', {'state': 'unreadable', 'code': 'task_value_unreadable'}), ('true', {'state': 'unreadable', 'code': 'task_value_unreadable'}),
    ('{"phase":"queued"}', {'phase': 'queued'}), ('null', {'phase': 'queued'}), ('{}', {'phase': 'queued'})], ids=short)
def test_e19_a_non_object_progress_reads_as_unreadable(stack, tmp_path, stored, expected):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    sql(tasks, 'UPDATE acquisition_tasks SET progress=%s::jsonb WHERE id=%s', (stored, task_id))
    assert tasks.status(task_id, HUMAN)['progress'] == expected
    with served_tasks(tasks) as client:
        code, body = client.get(f'/tasks/{task_id}')
    assert code == 200 and body['data']['progress'] == expected
    assert tasks.page(HUMAN)['tasks'][0]['state'] == 'queued'


# S13-R1-C3 and C4: a set-membership test on a stored value of a wrong type --------------------------------------------


@pytest.mark.parametrize('coverage', ['{"interpretation": {"status": []}}', '{"interpretation": {"status": {}}}'], ids=short)
def test_e71_a_wrong_type_interpretation_status_reads_as_null(stack, tmp_path, coverage):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, 'UPDATE acquisition_tasks SET coverage=%s::jsonb WHERE id=%s', (coverage, task_id))
    assert tasks.status(task_id, HUMAN)['interpretation'] is None
    with served_tasks(tasks) as client:
        code, body = client.get(f'/tasks/{task_id}')
    assert code == 200 and body['data']['interpretation'] is None


@pytest.mark.parametrize('resumed', ['[{"actor_id": "w", "kind": []}]', '[{"actor_id": "w", "kind": {}}]'], ids=short)
def test_e71_e72_an_actor_kind_of_a_wrong_type_reads_as_null(stack, tmp_path, resumed):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, ATTEMPT_UPDATES['resumed_by'], (resumed, task_id))
    with served_tasks(tasks) as client:
        code, body = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
    assert code == 200 and body['data']['attempts'][0]['resumed_by'] == [None]


@pytest.mark.parametrize('kind', [[], {}, ['human'], 1, None], ids=short)
def test_e72_known_actor_of_a_kind_of_a_wrong_type_is_none(kind):
    assert progress.known_actor({'actor_id': 'w', 'kind': kind}) is None
    assert progress.known_actor({'actor_id': 'w', 'kind': 'human'}) == {'actor_id': 'w', 'kind': 'human'}


@pytest.mark.parametrize('status', ['[]', '{}'])
def test_e71_a_wrong_type_interpretation_status_of_a_prepared_task_keeps_the_reads_at_200(stack, tmp_path, status):
    """C3/C4 class instance in the shared reader: the committed-publication check of a prepared task."""
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    assert isinstance(tasks.read(task_id, HUMAN)['coverage'].get('interpretation'), dict)
    sql(tasks, "UPDATE acquisition_tasks SET status='publishing', outcome=NULL, finished_at=NULL, "
               "progress='{\"phase\": \"publication_prepared\"}'::jsonb, "
               "coverage=jsonb_set(coverage,'{interpretation,status}',%s::jsonb) WHERE id=%s", (status, task_id))
    assert tasks.read(task_id, HUMAN)['task_id'] == task_id
    assert tasks.status(task_id, HUMAN)['interpretation'] is None
    with served_tasks(tasks) as client:
        assert client.get(f'/tasks/{task_id}')[0] == 200
        assert client.get(f'/tasks/{task_id}/lineage?synthetic=true')[0] == 200


# S13-R1-C5 (S13-R1-C56): the shared task reader reads the wrong-type shapes as unreadable or empty --------------------

UNREADABLE = {'state': 'unreadable', 'code': 'task_value_unreadable'}


def references(*pairs):
    """An old document with well-formed references `(observation number, derivation number)` that the workspace does not have."""
    keys = ('observation_id', 'derivation_id')
    return json.dumps({'support': [{key: f'00000000-0000-4000-8000-{n:012x}' for key, n in zip(keys, pair, strict=True)} for pair in pairs]})


SCOPE = 'UPDATE acquisition_tasks SET scope=%s::jsonb WHERE id=%s'
SCHEDULE = "UPDATE acquisition_tasks SET scope=jsonb_set(scope,'{schedule}',%s::jsonb) WHERE id=%s"
DAY = "UPDATE acquisition_tasks SET scope=jsonb_set(scope,'{schedule,accounting_day}',%s::jsonb) WHERE id=%s"
SUPPLEMENTATION = 'UPDATE acquisition_tasks SET supplementation=%s::jsonb WHERE id=%s'
PROGRESS = 'UPDATE acquisition_tasks SET progress=%s::jsonb WHERE id=%s'
ROW_TAMPERS = [(SCOPE, '"text"'), (SCOPE, '12'), (SCHEDULE, '4'), (SUPPLEMENTATION, '"x"'), (SUPPLEMENTATION, '{"support": 1}'),
               (SUPPLEMENTATION, '{"support": [null]}'), (SUPPLEMENTATION, '{"support": [{"observation_id": 1}]}'),
               (SUPPLEMENTATION, references(*((n, n) for n in range(101)))), (SUPPLEMENTATION, references((1, 1), (1, 2))),
               (SUPPLEMENTATION, '9' * 5001), (SUPPLEMENTATION, DEEP), (PROGRESS, '{"phase": []}')]


def legacy_task(stack, tmp_path):
    """A finished keyword task from before S27: it has no plan rows and its old document decides the plan read."""
    from test_task_parity import built

    tasks, task_id = built('discovery', stack, tmp_path)
    for table in ('acquisition_plan_decisions', 'acquisition_plan_steps', 'acquisition_plans'):
        sql(tasks, f'DELETE FROM {table}')  # noqa: S608 - a literal of this function
    return tasks, None, None, task_id


def reads_answer(tasks, task_id):
    """Both owner reads return, and HTTP TR2 and TR4 answer 200; return the TR2 data."""
    from smi_tasks import TaskLineage

    assert tasks.read(task_id, HUMAN)['task_id'] == task_id
    assert TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)['task_id'] == task_id
    with served_tasks(tasks) as client:
        status, tr2 = client.get(f'/tasks/{task_id}')
        assert (status, client.get(f'/tasks/{task_id}/lineage?synthetic=true')[0]) == (200, 200)
    return tr2['data']


@pytest.mark.parametrize(('statement', 'value'), ROW_TAMPERS, ids=lambda v: short(v)[:30])
def test_e71_wrong_type_task_row_values_keep_the_reads_at_200(stack, tmp_path, statement, value):
    # A keyword task from before S27 reads its document as a legacy plan; the other values are those of a campaign task.
    tasks, _, evidence, task_id = legacy_task(stack, tmp_path) if statement == SUPPLEMENTATION else campaign_task(stack, tmp_path)
    if statement not in (PROGRESS, SUPPLEMENTATION):
        run(tasks, evidence, task_id)
    sql(tasks, statement, (value, task_id))
    data = reads_answer(tasks, task_id)
    if statement == SCOPE:
        assert data['scope'] == UNREADABLE and tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    if statement == SUPPLEMENTATION:
        assert data['plan'] == UNREADABLE or [(s['state'], s['support_count'], s['available_count']) for s in data['plan']['steps']] in (
            [(UNREADABLE, 0, 0)], [(UNREADABLE, UNREADABLE, UNREADABLE)])
    if statement == PROGRESS:
        assert data['progress'] == {'phase': 'unknown'}


def test_e71_the_untampered_task_read_equals_the_e29_literal(stack, tmp_path):
    from test_task_callers import READ, shape

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    assert shape(json.loads(json.dumps(tasks.read(task_id, HUMAN)))) == READ
    reads_answer(tasks, task_id)


@pytest.mark.parametrize(('statement', 'value'), [(SCOPE, '"text"'), (SCHEDULE, '4'), (SCHEDULE, '[]'), (DAY, '5'),
                                                (DAY, '"not-a-day"'), (DAY, '"2026-13-40"')], ids=short)
def test_e71_a_schedule_task_with_a_wrong_type_schedule_has_no_allowance_and_reads_at_200(stack, tmp_path, statement, value):
    from test_task_parity import built

    tasks, task_id = built('schedule', stack, tmp_path)
    assert tasks.status(task_id, HUMAN)['daily_allowance'] is not None
    sql(tasks, statement, (value, task_id))
    assert reads_answer(tasks, task_id)['daily_allowance'] is None


@pytest.mark.parametrize(('reply', 'expected'), [
    (None, {'state': 'completed', 'decision': 'retrieve', 'reason': 'field_observed', 'support_count': 1, 'available_count': 1}),
    # A stopped step has the decision `stop`; with no collected or matched support, the counts are those of its broad basis (S27 AC11).
    ({'id': '5555'}, {'state': 'stopped', 'decision': 'stop', 'reason': 'source_failure', 'support_count': 1, 'available_count': 1}),
], ids=['completed', 'stopped'])
def test_e53_the_plan_projects_the_owner_state(stack, tmp_path, monkeypatch, reply, expected):
    """C7 (AC12, E53): TR2 `plan` carries the owner `state` and `decision` of the detail step, and no provider operation ID (AC7)."""
    from dataclasses import replace

    from test_keyword_discovery import approved_task, proposal
    from test_live_discovery import enabled, post
    from test_supplementation import boundary, configured, profile, target

    tasks, evidence, _ = configured(stack, tmp_path)
    boundary(monkeypatch, [(200, [post()]), (200, [profile(**(reply or {}))])])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    OfflineTaskWorker(tasks.db, evidence.root, live_discovery=replace(enabled(), profile_supplementation_authorized=True)).run_one(task_id, WORKER)
    owner = tasks.read(task_id, HUMAN)['plan']['steps'][1]
    assert isinstance(owner['operation_id'], str) and owner['operation_id']
    with served_tasks(tasks) as client:
        status, tr2 = client.get(f'/tasks/{task_id}')
        lineage_status, tr4 = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
    assert (status, lineage_status) == (200, 200)
    detail = tr2['data']['plan']['steps'][1]
    assert {key: detail[key] for key in expected} == expected
    assert detail['state'] == owner['state'] and detail['decision'] == owner['decision']
    for body in (tr2, tr4):
        assert owner['operation_id'] not in json.dumps(body)
