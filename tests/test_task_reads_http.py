"""S13 task reads TR1-TR4 over loopback HTTP (AC5, AC6, AC7, AC8): bounds, path IDs, budget, support and the no-write oracle."""

from __future__ import annotations

import json
import uuid

import pytest

from smi_ingestion.evidence_sets import ActorContext
from smi_tasks import AcquisitionTasks, OfflineRoute, TaskLineage
from task_events_support import (HUMAN, SimulatedWait, all_events, campaign_task, run, served_tasks, sql, table_rows)

MIB = 1_048_576
TR2_KEYS = {'task_id', 'workspace_id', 'origin', 'campaign_id', 'state', 'status', 'outcome', 'submitted_at', 'finished_at', 'initiator',
            'proposal_approval', 'scope_version', 'scope', 'limits', 'attempt_limit', 'execution', 'failure', 'waiting',
            'historical_coverage', 'attempts', 'attempt_count', 'attempts_truncated', 'publication_ids', 'publication_count',
            'publications_truncated', 'completion', 'head', 'progress', 'interpretation', 'discovery_history', 'daily_allowance',
            'plan'}
TR4_KEYS = {'task_id', 'authority', 'limits', 'stages', 'attempts', 'attempt_count', 'attempts_truncated', 'publications',
            'publication_count', 'publications_truncated', 'support', 'support_count', 'support_truncated', 'support_restricted',
            'support_visible', 'costs_href', 'include_synthetic'}
RUN_KEYS = {'run_id', 'status', 'input_complete', 'requests_used', 'bytes_used', 'records_used', 'issue_count', 'counts', 'waiting', 'sources'}


def fits(body):
    return len(json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode()) <= MIB


def bad_request(result):
    status, body = result
    assert status == 400, body
    assert (body['error']['code'], body['error']['reason']) == ('invalid_request', None)


class Calls:
    """Records each owner read that a route makes, to show that a refused request makes none."""

    def __init__(self, monkeypatch):
        self.names = []
        for owner, name in ((AcquisitionTasks, 'page'), (AcquisitionTasks, 'status'), (AcquisitionTasks, 'events'), (TaskLineage, 'current')):
            original = getattr(owner, name)

            def recorded(*args, _original=original, _name=name, **kwargs):
                self.names.append(_name)
                return _original(*args, **kwargs)
            monkeypatch.setattr(owner, name, recorded)


def test_ac5_tr1_to_tr4_answer_200_with_the_wire_keys(stack, tmp_path):
    tasks, campaign, evidence, task_id = campaign_task(stack, tmp_path)
    completed = run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        status, listed = client.get('/tasks')
        assert status == 200 and listed['content_state'] == 'source_free' and listed['allowed_actions'] == []
        assert listed['data'] == {'tasks': [{'task_id': task_id, 'origin': 'campaign', 'campaign_id': campaign['campaign_id'],
                                             'state': 'completed_usable', 'status': 'completed', 'outcome': 'usable_update',
                                             'submitted_at': listed['data']['tasks'][0]['submitted_at'],
                                             'finished_at': listed['data']['tasks'][0]['finished_at']}], 'next_cursor': None}
        status, detail = client.get(f'/tasks/{task_id}')
        assert status == 200 and set(detail['data']) == TR2_KEYS and detail['content_state'] == 'source_free'
        assert detail['data'] == tasks.status(task_id, HUMAN)
        status, events = client.get(f'/tasks/{task_id}/events')
        assert status == 200 and [e['sequence'] for e in events['data']['events']] == list(range(1, 9))
        assert (events['data']['cursor'], events['data']['head'], events['data']['removed_through'], events['data']['reset']) == (8, 8, 0, None)
        status, lineage = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
        assert status == 200 and lineage['content_state'] == 'governed' and set(lineage['data']) == TR4_KEYS
        # The F13 account input has no caption, so the task has no interpretation claim and only the ingestion port is called.
        assert set(lineage['frontier']) == {'ingestion'} and lineage['allowed_actions'] == []
        data = lineage['data']
        assert data['stages'] == {'queue': 'accepted', 'source': 'completed', 'ingestion': 'completed', 'publication': 'published',
                                  'completion': 'usable_update'}
        [attempt] = data['attempts']
        assert set(attempt['run']) == RUN_KEYS and attempt['run']['run_id'] == completed['attempts'][0]['run_id']
        assert attempt['phases'] == completed['attempts'][0]['phases'] and attempt['producer'] == {'actor_id': 'offline-task-worker', 'kind': 'automation'}
        assert data['publications'] == [{'publication_id': completed['publication_ids'][0], 'availability': 'available',
                                         'available_members': 1, 'unavailable_members': 0}]
        assert (data['support_count'], data['support_restricted'], data['support_truncated'], len(data['support'])) == (1, 0, False, 1)
        assert data['support'][0]['state'] == 'usable' and data['support'][0]['run_id'] == attempt['run_id']
        assert data['costs_href'] == f'/tasks/{task_id}/costs' and data['include_synthetic'] is True
        assert data['limits'] == {'max_requests': 10, 'max_pages': 10, 'max_records': 10, 'max_bytes': 1048576}


@pytest.mark.parametrize(('limit', 'count'), [('1', 1), ('25', 25), ('100', 100)])
def test_e05_tr1_limit_bounds(stack, tmp_path, limit, count):
    tasks, campaign, _, _ = campaign_task(stack, tmp_path)
    for index in range(100):
        tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id=f'l{index}')
    with served_tasks(tasks) as client:
        status, body = client.get(f'/tasks?limit={limit}')
        assert status == 200 and len(body['data']['tasks']) == count and fits(body)
        assert body['data']['next_cursor'] == body['data']['tasks'][-1]['task_id']
        assert len(client.get('/tasks')[1]['data']['tasks']) == 25


@pytest.mark.parametrize('query', ['limit=0', 'limit=101', 'limit=050', 'limit=' + '9' * 4300, 'status=running', 'origin=api', 'outcome=',
                                   'campaign_id=xyz', 'page=1', 'limit=1&limit=2', 'status=queued&status=failed',
                                   'campaign_id=6F9619FF-8B86-D011-B42D-00C04FC964FF', 'cursor={00000000-0000-0000-0000-000000000000}'])
def test_e05_e16_e65_tr1_refuses_a_bad_query_before_the_owner_call(stack, tmp_path, monkeypatch, query):
    tasks, _, _, _ = campaign_task(stack, tmp_path)
    before = table_rows(tasks)
    calls = Calls(monkeypatch)
    with served_tasks(tasks) as client:
        bad_request(client.get(f'/tasks?{query}'))
    assert calls.names == [] and table_rows(tasks) == before


def test_e16_e28_a_cursor_the_owner_refuses_is_400(stack, tmp_path):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    other = AcquisitionTasks(tasks.db, 'other')
    with served_tasks(tasks) as client:
        bad_request(client.get(f'/tasks?cursor={uuid.uuid4()}'))
        assert other.page(ActorContext('other', 'reader', 'human')) == {'tasks': [], 'next_cursor': None}
        assert client.get(f'/tasks?cursor={task_id}')[1]['data'] == {'tasks': [], 'next_cursor': None}


def test_e34_tr1_status_paths_keep_one_shape(stack, tmp_path, monkeypatch):
    tasks, campaign, _, first = campaign_task(stack, tmp_path)
    second = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id='second')['task_id']
    with served_tasks(tasks) as client:
        assert client.get('/tasks?status=failed')[1]['data'] == {'tasks': [], 'next_cursor': None}
        page = client.get('/tasks?limit=1')[1]['data']
        assert [t['task_id'] for t in page['tasks']] == [second] and page['next_cursor'] == second
        last = client.get(f'/tasks?limit=1&cursor={second}')[1]['data']
        assert [t['task_id'] for t in last['tasks']] == [first] and last['next_cursor'] is None
        assert client.get(f'/tasks?cursor={first}')[1]['data'] == {'tasks': [], 'next_cursor': None}


@pytest.mark.parametrize(('after', 'ok'), [('2147483647', True), ('2147483648', False), ('9' * 4300, False), ('-1', False), ('01', False),
                                           ('+1', False), ('abc', False), ('1&after=2', False)])
def test_e13_tr3_after_bounds(stack, tmp_path, monkeypatch, after, ok):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    before = table_rows(tasks)
    calls = Calls(monkeypatch)
    with served_tasks(tasks) as client:
        result = client.get(f'/tasks/{task_id}/events?after={after}')
        if ok:
            assert result[0] == 200 and result[1]['data']['reset'] == {'oldest_sequence': 1}
            assert [e['phase'] for e in result[1]['data']['events']] == ['accepted']
        else:
            bad_request(result)
            assert calls.names == []
    assert table_rows(tasks) == before


@pytest.mark.parametrize(('limit', 'ok'), [('1', True), ('100', True), ('0', False), ('101', False), ('050', False), ('9' * 4300, False)])
def test_e14_tr3_limit_bounds(stack, tmp_path, limit, ok):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        result = client.get(f'/tasks/{task_id}/events?limit={limit}')
        if ok:
            assert result[0] == 200 and len(result[1]['data']['events']) == min(int(limit), 8)
        else:
            bad_request(result)


@pytest.mark.parametrize('path', ['/tasks/{id}', '/tasks/{id}/events', '/tasks/{id}/lineage'])
def test_e17_e65_path_ids(stack, tmp_path, monkeypatch, path):
    tasks, campaign, _, task_id = campaign_task(stack, tmp_path)
    calls = Calls(monkeypatch)
    with served_tasks(tasks) as client:
        for bad in ('not-a-uuid', task_id.upper(), task_id.replace('-', ''), '{' + task_id + '}'):
            bad_request(client.get(path.replace('{id}', bad)))
        assert calls.names == []
        sql(tasks, "UPDATE acquisition_tasks SET workspace_id='other' WHERE id=%s", (task_id,))
        for missing in (str(uuid.uuid4()), task_id):
            status, body = client.get(path.replace('{id}', missing))
            assert status == 404, body
            assert (body['error']['code'], body['error']['retry_kind'], body['error']['reason']) == ('not_found', 'same-read', None)


@pytest.mark.parametrize('query', ['synthetic=yes', 'synthetic=True', 'synthetic=', 'synthetic=true&synthetic=true', 'include_synthetic=yes'])
def test_e18_tr4_synthetic_values(stack, tmp_path, monkeypatch, query):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    calls = Calls(monkeypatch)
    with served_tasks(tasks) as client:
        bad_request(client.get(f'/tasks/{task_id}/lineage?{query}'))
    assert calls.names == []


def test_e17_tr2_and_tr3_refuse_any_unknown_query_key(stack, tmp_path):
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    with served_tasks(tasks) as client:
        bad_request(client.get(f'/tasks/{task_id}?actor_id=forged'))
        bad_request(client.get(f'/tasks/{task_id}/events?cursor=1'))


def test_e73_e78_tr4_synthetic_visibility_and_distinct_items(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, inputs=3)
    run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        status, hidden = client.get(f'/tasks/{task_id}/lineage')
        assert status == 200 and hidden['content_state'] == 'governed'
        data = hidden['data']
        assert (data['support'], data['support_count'], data['support_restricted'], data['support_truncated']) == ([], 3, 3, False)
        assert data['stages']['publication'] == 'published' and len(data['attempts']) == 1 and data['include_synthetic'] is False
        assert data['publications'][0]['availability'] == 'synthetic_evidence_excluded'
        read = client.get(f'/tasks/{task_id}/lineage?synthetic=true')[1]
        assert read['content_state'] == 'governed', read['data']
        shown = read['data']
        pairs = [(s['observation_id'], s['derivation_id']) for s in shown['support']]
        assert (shown['support_count'], shown['support_restricted'], len(pairs), len(set(pairs))) == (3, 0, 3, 3)
        prepared = [(s['observation_id'], s['derivation_id']) for s in tasks.read(task_id, HUMAN)['attempts'][0]['publication_support']]
        assert pairs == prepared


def test_e41_e48_denied_support_is_restricted_and_the_frontier_changes(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path, inputs=3)
    run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        before = client.get(f'/tasks/{task_id}/lineage?synthetic=true')[1]
        coverage = client.get(f'/tasks/{task_id}')[1]['data']['historical_coverage']
        revoked = before['data']['support'][1]['observation_id']
        evidence.revoke(revoked)
        after = client.get(f'/tasks/{task_id}/lineage?synthetic=true')[1]
        assert (after['data']['support_count'], after['data']['support_restricted'], len(after['data']['support'])) == (3, 1, 2)
        assert revoked not in [s['observation_id'] for s in after['data']['support']]
        assert after['frontier']['ingestion'] != before['frontier']['ingestion']
        assert after['data']['publications'][0]['unavailable_members'] == 1
        assert client.get(f'/tasks/{task_id}')[1]['data']['historical_coverage'] == coverage


def test_e74_tr4_without_support_is_source_free(stack, tmp_path, monkeypatch):
    from smi_ingestion.adapters import capabilities

    tasks, campaign, evidence, queued = campaign_task(stack, tmp_path)
    refused = tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id='refused')['task_id']
    with monkeypatch.context() as patch:
        patch.setitem(capabilities.BASELINE_DIGESTS, 'fixture-json', '0' * 64)
        run(tasks, evidence, refused)
    with served_tasks(tasks) as client:
        for task_id in (queued, refused):
            status, body = client.get(f'/tasks/{task_id}/lineage')
            assert status == 200 and body['content_state'] == 'source_free' and body['frontier'] is None
            assert (body['data']['support'], body['data']['support_count']) == ([], 0)


def test_e74_tr4_with_support_but_no_claims_has_only_the_ingestion_owner(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, "UPDATE acquisition_tasks SET coverage=jsonb_set(coverage,'{interpretation,interpretation_ids}','[]') WHERE id=%s", (task_id,))
    with served_tasks(tasks) as client:
        body = client.get(f'/tasks/{task_id}/lineage?synthetic=true')[1]
        assert body['content_state'] == 'governed' and set(body['frontier']) == {'ingestion'}


def test_e10_worst_tr2_fits_with_capped_lists(stack, tmp_path):
    from test_task_status import add_attempts

    tasks, campaign, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    add_attempts(tasks, evidence, task_id, 24)
    # 24 other real publications of the same workspace: each worker run reads a new account input, so each publishes.
    for index in range(24):
        (tmp_path / f'other-{index}.json').write_text(json.dumps({'account': {'id': f'other-{index}', 'handle': f'other-{index}'}}))
        manifest = json.loads((tmp_path / 'manifest.json').read_text())
        manifest['items'] = [{'path': f'other-{index}.json', 'reference': f'synthetic://account/other-{index}'}]
        (tmp_path / f'manifest-{index}.json').write_text(json.dumps(manifest))
        route = AcquisitionTasks(tasks.db, route=OfflineRoute(tmp_path / f'manifest-{index}.json'), authority=tasks.authority)
        other = route.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id=f'p{index}')
        assert run(route, evidence, other['task_id'])['outcome'] == 'usable_update'
    sql(tasks, 'INSERT INTO acquisition_task_publications(task_id,publication_id) '
               'SELECT %s,publication_id FROM acquisition_task_publications WHERE task_id<>%s', (task_id, task_id))
    smile = '\U0001f600'
    sql(tasks, "UPDATE acquisition_tasks SET scope=scope || jsonb_build_object('purpose',repeat(%s,1000),"
               "'subject_ids',(SELECT jsonb_agg(repeat(%s,99) || g) FROM generate_series(1,30) g),"
               "'search_queries',(SELECT jsonb_agg(repeat(%s,500)) FROM generate_series(1,30))) WHERE id=%s",
        (smile, smile, smile, task_id))
    with served_tasks(tasks) as client:
        status, body = client.get(f'/tasks/{task_id}')
        assert status == 200 and fits(body)
        data = body['data']
        assert (data['attempt_count'], data['attempts_truncated'], len(data['attempts'])) == (25, True, 20)
        assert (data['publication_count'], data['publications_truncated'], len(data['publication_ids'])) == (25, True, 20)
        assert data['publication_ids'] == sorted(data['publication_ids'])
        assert data['scope']['purpose'] == smile * 1000 and len(data['scope']['search_queries']) == 30
        assert 'unreadable' not in json.dumps(data)


def test_e83_an_oversized_stored_scope_reads_as_unreadable_and_fits(stack, tmp_path):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    sql(tasks, "UPDATE acquisition_tasks SET scope=jsonb_set(scope,'{purpose}',to_jsonb(repeat('x',2000000))) WHERE id=%s", (task_id,))
    with served_tasks(tasks) as client:
        status, body = client.get(f'/tasks/{task_id}')
        assert status == 200 and fits(body)
        assert body['data']['scope'] == {'state': 'unreadable', 'code': 'task_status_unreadable'}
        assert body['data']['task_id'] == task_id and body['data']['attempt_count'] == 1


def test_e12_worst_tr3_and_tr1_pages_fit_with_no_unreadable_item(stack, tmp_path):
    from smi_tasks import progress

    tasks, campaign, evidence, task_id = campaign_task(stack, tmp_path)
    completed = run(tasks, evidence, task_id)
    longest = max(progress.EVENT_CODES, key=len)
    with tasks.db.connect() as connection:
        for index in range(100):
            progress.record(connection, task_id, 'completed', f'worst:{index}', code=longest, publication_id=completed['publication_ids'][0])
    for index in range(99):
        tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='x', request_id=f'w{index}')
    with served_tasks(tasks) as client:
        status, events = client.get(f'/tasks/{task_id}/events?after=8&limit=100')
        assert status == 200 and fits(events) and len(events['data']['events']) == 100
        assert {e['code'] for e in events['data']['events']} == {longest}
        status, listed = client.get('/tasks?limit=100')
        assert status == 200 and fits(listed) and len(listed['data']['tasks']) == 100
        assert all('state' not in item or item['state'] != 'unreadable' for item in listed['data']['tasks'])


def test_e30_e45_reads_at_each_state_change_no_row_and_hold_no_source_value(stack, tmp_path, monkeypatch):
    from test_task_status import evidence_view, paused, refused as refuse

    tasks, campaign, evidence, done = campaign_task(stack, tmp_path)
    run(tasks, evidence, done)

    def submit(request_id):
        return tasks.submit_campaign(campaign['campaign_id'], HUMAN, brief_id=campaign['brief_id'], purpose='Fill', request_id=request_id)['task_id']

    queued, waiting, failed, recoverable = submit('q'), submit('w'), submit('f'), submit('r')
    wait = SimulatedWait('provider_pending')
    run(tasks, evidence, waiting, collector=wait)
    refuse(tasks, evidence, failed, monkeypatch)

    def stop(phase):
        if phase == 'completion':
            raise RuntimeError('fault before completion')

    with pytest.raises(RuntimeError):
        run(tasks, evidence, recoverable, before_commit=stop)
    states = {}
    forbidden = ('test-account', str(tmp_path), 'manifest.json', 'synthetic://account', 'simulated-operation', 'offline-account')
    with served_tasks(tasks) as client:
        def read_all(task_id):
            before = table_rows(tasks)
            bodies = [client.get(path)[1] for path in (f'/tasks/{task_id}', f'/tasks/{task_id}/events', f'/tasks/{task_id}/lineage',
                                                       f'/tasks/{task_id}/lineage?synthetic=true', '/tasks')]
            assert table_rows(tasks) == before
            for body in bodies:
                assert 'error' not in body, body
                text = json.dumps(body)
                assert [word for word in forbidden if word in text] == []
            return bodies[0]['data']['state']

        for task_id in (done, queued, waiting, failed, recoverable):
            states[task_id] = read_all(task_id)
        running = submit('running')
        with paused(tasks, evidence, running, when=evidence_view):
            states[running] = read_all(running)
    assert wait.starts == 1 and wait.resumes == 0
    assert list(states.values()) == ['completed_usable', 'queued', 'waiting', 'failed', 'recoverable', 'retrieved_not_usable']
    # The recoverable task reads the same input as the completed one: its support is unchanged, so it stops before completion
    # with no publication (the fault is in the completion transaction).
    assert [e['phase'] for e in all_events(tasks, recoverable)] == ['accepted', 'collecting', 'evidence_committed', 'canonical_committed',
                                                                    'publication_prepared']


def test_ac6_a_task_with_claims_reads_both_validity_ports(stack, tmp_path):
    from test_keyword_discovery import approved_task, discovery_setup, record

    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('post', caption='APRILSKIN sunscreen review')])
    task_id = run(tasks, evidence, approved_task(tasks))['task_id']
    with served_tasks(tasks) as client:
        status, body = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
        assert status == 200 and body['content_state'] == 'governed'
        assert set(body['frontier']) == {'ingestion', 'knowledge'}
        assert (body['data']['support_count'], len(body['data']['support'])) == (1, 1)
        assert 'APRILSKIN' not in json.dumps(body)
        assert client.get(f'/tasks/{task_id}')[1]['data']['interpretation']['published_claims'] == 1


@pytest.mark.parametrize('suffix', ['?status=%00', '?status=queued%00', '?campaign_id=%ED%A0%80', '?origin=campaign%ED%A0%80',
                                    '/{task}?x=%00', '/{task}/events?after=%00', '/{task}/events?limit=1%ED%A0%80',
                                    '/{task}/lineage?synthetic=true%00', '/{task}/lineage?synthetic=%ED%A0%80', '/%00', '/%ED%A0%80/events'])
def test_c3_12_u0000_and_a_lone_surrogate_in_a_read_query_are_400_before_the_owner_call(stack, tmp_path, monkeypatch, suffix):
    """C3.12: the reads store no text; a query value or path ID with U+0000 or a lone surrogate is 400 and calls no owner."""
    tasks, _, _, task_id = campaign_task(stack, tmp_path)
    before = table_rows(tasks)
    calls = Calls(monkeypatch)
    with served_tasks(tasks) as client:
        bad_request(client.get('/tasks' + suffix.replace('{task}', task_id)))
    assert calls.names == [] and table_rows(tasks) == before


# S13-R1-C6 (S13-R1-C56): the TR2 scope and the TR4 authority keep only values of the closed shape -----------------------

PATH_TEXT = 'secret /srv/private.json'
URL_TEXT = 'https://provider.invalid/secret'
LEAKED = ('secret', 'private caption', 'https://provider.invalid', '/srv/private.json')


def scope_and_authority(client, task_id):
    tr2, tr4 = client.get(f'/tasks/{task_id}'), client.get(f'/tasks/{task_id}/lineage?synthetic=true')
    assert (tr2[0], tr4[0]) == (200, 200)
    return tr2[1]['data'], tr4[1]['data']


def test_e45_tampered_scope_metadata_is_not_echoed(stack, tmp_path):
    from smi_tasks.status import SCOPE_KEYS

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    stored = tasks.read(task_id, HUMAN)['scope']
    with served_tasks(tasks) as client:
        tr2, tr4 = scope_and_authority(client, task_id)
    # Control: the untampered task keeps its stored values (E82) and the installed authority.
    assert {k: v for k, v in tr2['scope'].items() if k in SCOPE_KEYS} == {k: stored[k] for k in SCOPE_KEYS if k in stored}
    assert tr4['authority'] == TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)['authority']
    assert tr2['scope']['route'] == 'fixture-json' and tr4['authority']['route'] == 'fixture-json'
    sql(tasks, 'UPDATE acquisition_tasks SET scope=scope || %s::jsonb WHERE id=%s', (json.dumps(
        {'route': PATH_TEXT, 'route_version': {'caption': 'private caption'}, 'manifest_hash': URL_TEXT, 'subject_ids': ['secret /tmp/private.json'],
         'schedule': {'operator_id': URL_TEXT}}), task_id))
    with served_tasks(tasks) as client:
        tr2, tr4 = scope_and_authority(client, task_id)
    body = json.dumps([tr2, tr4])
    assert not [text for text in LEAKED if text in body]
    assert tr2['scope']['route_version'] is None and tr4['authority']['route_version'] is None
    assert tr2['scope']['route'] is None and tr4['authority']['route'] is None
    assert tr2['scope']['subject_ids'] == [None] and tr2['scope']['schedule'] == {'operator_id': None} == tr4['authority']['schedule']


SCALAR_KEYS = ('route', 'route_version', 'manifest_hash', 'execution_digest', 'campaign_id', 'brief_id', 'brief_version', 'shortlist_id',
               'intent', 'published_from', 'published_before', 'coverage_profile', 'coverage_assessed_at', 'catalog_digest')
LIST_KEYS = ('subject_ids', 'platforms', 'unsearched_platforms')


@pytest.mark.parametrize('value', [PATH_TEXT, URL_TEXT, 'private caption', ['x'], {'caption': 'private caption'}, 12.5, True], ids=str)
def test_e45_every_closed_scope_key_reads_a_tampered_value_as_null(stack, tmp_path, value):
    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    tamper = {**{key: value for key in SCALAR_KEYS}, **{key: [value] for key in LIST_KEYS}, 'purpose': 'kept as stored',
              'search_queries': ['kept as stored'],
              'discovery': {'query': 'kept as stored', 'subject_ids': [value], 'published_from': value, 'published_before': value},
              'schedule': {key: value for key in ('occurrence_id', 'configuration_version', 'keyword_key', 'accounting_day', 'operator_id')}}
    # An empty initiator ID is not a known actor (S13-G22); TR4 then shows null, as TR2 does.
    sql(tasks, "UPDATE acquisition_tasks SET scope=scope || %s::jsonb, initiator_id='' WHERE id=%s", (json.dumps(tamper), task_id))
    with served_tasks(tasks) as client:
        tr2, tr4 = scope_and_authority(client, task_id)
    scope, authority = tr2['scope'], tr4['authority']
    assert {key: scope[key] for key in SCALAR_KEYS} == dict.fromkeys(SCALAR_KEYS) and len(SCALAR_KEYS) == 14
    assert {key: scope[key] for key in LIST_KEYS} == dict.fromkeys(LIST_KEYS, [None])
    assert (scope['purpose'], scope['search_queries'], scope['discovery']['query']) == ('kept as stored', ['kept as stored'], 'kept as stored')
    assert scope['discovery'] == {'query': 'kept as stored', 'subject_ids': [None], 'published_from': None, 'published_before': None}
    assert set(scope['schedule'].values()) == {None} and authority['schedule'] == scope['schedule']
    keys = ('route', 'route_version', 'campaign_id', 'brief_id', 'brief_version', 'shortlist_id')
    assert {key: authority[key] for key in keys} == dict.fromkeys(keys)
    assert authority['initiator'] is None and tr2['initiator'] is None
    body = json.dumps([tr2, tr4])
    assert not [text for text in LEAKED if text in body]


def test_r4_c1_tr4_stays_governed_when_the_database_clock_leads_the_router_clock(stack, tmp_path):
    """R4-C1 (AC6, the S10 rule): TR4 takes its request time from the owner transaction, so a router clock behind the
    database clock keeps TR4 governed with its data and the S10 deadline rules; TR2 stays source-free."""
    from datetime import UTC, datetime, timedelta

    tasks, _, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    with served_tasks(tasks) as client:
        status, control = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
        assert status == 200 and control['content_state'] == 'governed', control
        client.app.api.clock = lambda: datetime.now(UTC) - timedelta(seconds=1)
        status, lineage = client.get(f'/tasks/{task_id}/lineage?synthetic=true')
        assert status == 200 and lineage['content_state'] == 'governed', lineage['data']
        assert lineage['data']['stages'] == control['data']['stages']
        assert lineage['data']['stages'] == {'queue': 'accepted', 'source': 'completed', 'ingestion': 'completed',
                                             'publication': 'published', 'completion': 'usable_update'}
        assert set(lineage['frontier']) == {'ingestion'}
        assert datetime.fromisoformat(lineage['display_valid_until']) > datetime.fromisoformat(lineage['checked_at'])
        status, detail = client.get(f'/tasks/{task_id}')
        assert status == 200 and detail['content_state'] == 'source_free'


def test_r4_c1_every_governed_read_passes_the_owner_request_time():
    """R4-C1 class check: each ``compose_governed`` call in ``src`` passes ``request_time``, so no governed read compares
    an owner ``checked_at`` with the process clock."""
    import ast
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / 'src'
    calls = [(path.relative_to(root).as_posix(), node.lineno, {k.arg for k in node.keywords})
             for path in sorted(root.rglob('*.py')) for node in ast.walk(ast.parse(path.read_text(), filename=str(path)))
             if isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', None)) == 'compose_governed']
    assert len(calls) == 11, calls
    assert {path for path, _, _ in calls} == {'smi_review/decisions/governed.py', 'smi_review/graph_routes.py', 'smi_review/workspace.py',
                                              'smi_review/task_reads.py', 'smi_review/research_reads.py',
                                              'smi_review/conversation_reads.py', 'smi_review/monitoring_reads.py',
                                              'smi_review/history_reads.py', 'smi_review/learning_reads.py', 'smi_review/investigation_reads.py',
                                              'smi_review/inbox_reads.py'}
    assert [(path, line) for path, line, keywords in calls if 'request_time' not in keywords] == []
