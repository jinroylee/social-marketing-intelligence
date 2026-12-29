"""L1 AC2, AC3 and AC4: two mapper versions, tasks that are open at the upgrade, retained rows and schedules."""

from dataclasses import replace
from datetime import datetime, timedelta
import json

import pytest

from l1_support import V1, V2, Keyword, assertions, derivations, progress, published, query, reply, started, v1_state
from s27_legacy import restore
from s27_support import LIVE, PLAN_TABLES, PROFILE, Interrupted, Live, interrupt, plan_rows, result, rows, work
from s28_support import scripted
from smi_ingestion.adapters import capabilities
from smi_knowledge import KnowledgePublications
from smi_tasks import OfflineTaskWorker
from test_live_discovery import enabled, live_costs
from test_live_schedules import live_schedule
from test_schedules import Clock, config
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

CONTEXT_CHANGED = 'retrieval_or_processing_context_changed'
UNCONFIGURED = 'freshness_policy_unconfigured'
KEPT_TABLES = ('derivations', 'field_assertions', 'metric_observations', 'knowledge_publications', 'knowledge_publication_support',
               'discovery_history', 'ingestion_issues')


@pytest.fixture
def keyword(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Keyword(stack, tmp_path, monkeypatch, *replies, **options)


def reason(done):
    return done['discovery_history']['decision'], done['discovery_history']['reason']


def moment(value):
    """A time of the file and the same time of the database in one form; each other value stays."""
    try:
        return datetime.fromisoformat(value) if isinstance(value, str) else value
    except ValueError:
        return value


def ordered(item):
    return str(sorted(item.items()))


# --- AC2 and AC3: retained rows ---

@pytest.mark.parametrize('name', ['terminal', 'terminal-stale', 'terminal-fresh'])
def test_e17_the_upgrade_and_the_reads_change_no_row_of_v1(stack, tmp_path, verification_clock, name):
    tasks, _, task_id, document = restore(name, stack, tmp_path, verification_clock)
    done = tasks.read(task_id, HUMAN)
    assert done['plan']['state'] == tasks.status(task_id, HUMAN)['plan']['state'] == 'legacy'
    assert done['publication_ids']
    for publication_id in done['publication_ids']:
        [first, *_] = KnowledgePublications(tasks.db).read(publication_id, HUMAN)['members']
        assert first['availability'] == 'available'
    tasks.migrate()
    compared = 0
    for table in KEPT_TABLES:
        recorded = document['tables'].get(table, [])
        columns = list(recorded[0]) if recorded else []
        found = [{key: moment(value) for key, value in json.loads(item).items() if key in columns} for item in rows(tasks, table)]
        expected = [{key: moment(value) for key, value in item.items()} for item in recorded]
        assert sorted(found, key=ordered) == sorted(expected, key=ordered), table
        compared += len(expected)
    assert compared >= 10 and V1 in derivations(tasks) and V2 not in derivations(tasks)
    assert plan_rows(tasks) == dict.fromkeys(PLAN_TABLES, [])


def test_e18_e19_e38_equal_tasks_after_the_upgrade(keyword, monkeypatch):
    owner = keyword(*[reply()] * 3, reply(timestamp='2026-10-24T04:00:00.000Z'))
    publications = KnowledgePublications(owner.db)
    with v1_state(monkeypatch):
        old = owner.run('v1')
        assert published(owner, old)['handle'][:2] == ('observed', 'example')
        before = publications.read(old['publication_ids'][0], HUMAN)
    second = owner.run('second')
    published(owner, second)
    assert reason(second) == ('retrieve', CONTEXT_CHANGED) and derivations(owner) == [V1, V2]
    after = publications.read(old['publication_ids'][0], HUMAN)
    assert after == before and after['members'][0]['availability'] == 'available'
    assert owner.tasks.read(old['task_id'], HUMAN)['discovery_history']['retrieval_context']['mapper_key'] == V1
    third = owner.run('third')
    assert (third['outcome'], third['coverage']['unchanged_members'], third['publication_ids']) == ('no_usable_update', 1, [])
    assert reason(third) == ('retrieve', UNCONFIGURED)
    fourth = owner.run('fourth')
    published(owner, fourth)
    assert reason(fourth) == ('retrieve', UNCONFIGURED) and len(owner.calls) == 4


def test_e39_the_same_bytes_under_each_version_give_one_new_member(keyword, monkeypatch):
    owner = keyword(*[reply(profile_username='example')] * 2)
    with v1_state(monkeypatch):
        published(owner, owner.run('v1'))
    published(owner, owner.run('v2'))
    assert derivations(owner) == [V1, V2]
    assert len({found['payload_hash'] for found in query(owner, 'SELECT payload_hash FROM source_observations')}) == 1


def test_e20_a_quarantined_observation_of_v1_stays(keyword, monkeypatch):
    owner = keyword(reply(), reply())
    with v1_state(monkeypatch, conflict=True):
        old = owner.run('v1')
    assert (old['outcome'], old['failure']['code']) == ('failure', 'discovery_identity_conflict')
    [observation], [issue] = rows(owner, 'source_observations'), rows(owner, 'ingestion_issues')
    assert json.loads(issue)['code'] == 'discovery_identity_conflict' and derivations(owner) == []
    assert owner.work(old['task_id']) == old
    published(owner, owner.run('v2'))
    assert observation in rows(owner, 'source_observations') and rows(owner, 'ingestion_issues') == [issue]
    assert query(owner, 'SELECT count(*) AS n FROM derivations WHERE observation_id=%s', (json.loads(observation)['id'],)) == [{'n': 0}]
    assert derivations(owner) == [V2]


def test_e37_a_withdrawn_source_of_v1_stops_an_equal_task(keyword, monkeypatch):
    owner = keyword(reply())
    with v1_state(monkeypatch):
        published(owner, owner.run('v1'))
    [observation] = query(owner, 'SELECT id FROM source_observations')
    owner.evidence.revoke(str(observation['id']))
    done = owner.run('v2')
    assert reason(done) == ('skip', 'prior_support_unavailable')
    assert (done['outcome'], len(owner.calls), derivations(owner)) == ('no_usable_update', 1, [V1])


# --- AC2: tasks that are open at the upgrade ---

OLD_SHAPE = {'profile_username': 'example', 'account_id': ...}


def test_e21_a_saved_observation_is_mapped_by_v2(keyword, monkeypatch):
    owner = keyword(reply(**OLD_SHAPE))
    task_id = owner.submit()
    with v1_state(monkeypatch), pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('canonical'))
    assert len(rows(owner, 'source_observations')) == 1 and derivations(owner) == []
    done = owner.work(task_id)
    assert published(owner, done)['handle'] == ('not_returned', None, '$[0].account_id')
    assert (derivations(owner), len(owner.calls)) == ([V2], 1)
    assert done['discovery_history']['retrieval_context']['mapper_key'] == V1


def test_e41_a_saved_observation_without_a_handle_starts_no_detail_step(stack, tmp_path, monkeypatch):
    owner = Live(stack, tmp_path, monkeypatch, (reply(**OLD_SHAPE),))
    task_id = owner.submit()
    with v1_state(monkeypatch), pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('canonical'))
    done = owner.work(task_id)
    published(owner, done)
    assert result(done, 2) == ('stopped', 'approved_profile_not_discovered', 'policy_denied')
    assert (derivations(owner), len(owner.calls)) == ([V2], 1)
    assert done['discovery_history']['retrieval_context']['mapper_key'] == V1


@pytest.mark.parametrize(('authorized', 'expected', 'requests'), [
    (True, ('completed', 'field_observed', None), 3),
    (False, ('stopped', 'profile_supplementation_authorization_required', 'policy_denied'), 2)], ids=['authorized', 'not authorized'])
def test_e22_a_waiting_snapshot_of_v1_continues(stack, tmp_path, monkeypatch, verification_clock, authorized, expected, requests):
    tasks, evidence, task_id, document = restore('waiting-snapshot', stack, tmp_path, verification_clock)
    [found] = query(tasks, "SELECT checkpoint->>'snapshot_id' AS snapshot FROM ingestion_runs")
    ready = (200, {**progress('ready')[1], 'snapshot_id': found['snapshot']})
    calls = scripted(monkeypatch, [ready, reply(), *([PROFILE] if authorized else [])])
    at = datetime.fromisoformat(document['clock']) + timedelta(seconds=20)
    live = replace(LIVE, profile_supplementation_authorized=authorized)
    assert work(tasks, evidence, task_id, live=live, clock=lambda: at)['status'] == 'waiting'
    done = work(tasks, evidence, task_id, live=live, clock=lambda: at)
    assert (done['outcome'], result(done, 2)) == ('usable_update', expected)
    assert (derivations(tasks), assertions(tasks)['handle']) == ([V2], ('observed', 'example', '$[0].account_id'))
    assert [call.get_method() for call in calls] == ['GET', 'GET', 'POST'][:requests]
    assert f'/progress/{found["snapshot"]}' in calls[0].full_url and f'/snapshot/{found["snapshot"]}' in calls[1].full_url
    assert not any('gd_lu702nij2f790tmv9h' in call.full_url for call in calls if call.get_method() == 'POST')


# --- AC2 and AC4: schedules ---

def schedule(stack, tmp_path, monkeypatch, *replies):
    clock = Clock()
    owner, tasks, evidence = live_schedule(stack, tmp_path, clock=clock)
    live_costs(tasks)
    calls = scripted(monkeypatch, list(replies))
    return clock, owner, tasks, calls, lambda task_id: OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled(), clock=clock).run_one(task_id, WORKER)


def test_e26_a_schedule_from_before_the_upgrade_is_admitted(stack, tmp_path, monkeypatch):
    _, owner, tasks, calls, _ = schedule(stack, tmp_path, monkeypatch)
    with v1_state(monkeypatch):
        owner.configure(config(), HUMAN, expected_version=0, live=True)
    [occurrence] = owner.tick(WORKER)['created_occurrences']
    assert occurrence['task_id'] and occurrence['reason'] != 'live_schedule_route_configuration_changed'
    assert [task['task_id'] for task in tasks.list(HUMAN)] == [occurrence['task_id']] and calls == []


def test_e26_a_changed_capability_entry_refuses_the_occurrence(stack, tmp_path, monkeypatch):
    _, owner, tasks, calls, _ = schedule(stack, tmp_path, monkeypatch)
    owner.configure(config(), HUMAN, expected_version=0, live=True)
    route = 'brightdata-tiktok-keyword'
    entry = capabilities.entry(route)
    limits = tuple((name, 2 if name == 'records_per_request' else value) for name, value in entry.limits)
    monkeypatch.setitem(capabilities._BY_ID, route, replace(entry, limits=limits))
    [occurrence] = owner.tick(WORKER)['created_occurrences']
    assert (occurrence['status'], occurrence['reason'], occurrence['task_id']) == ('refused', 'live_schedule_route_configuration_changed', None)
    assert (tasks.list(HUMAN), calls) == ([], [])


NEW_POST = reply(post_id='5555', url='https://www.tiktok.com/@example/video/5555')


def two_days(stack, tmp_path, monkeypatch, *replies):
    """Day 1: v1 publishes the post 1234. Day 2 has the occurrences A and B with one daily new post."""
    clock, owner, tasks, calls, run = schedule(stack, tmp_path, monkeypatch, reply(), *replies)
    owner.configure(config(daily_allowance=1), HUMAN, expected_version=0, live=True)
    with v1_state(monkeypatch):
        [first] = owner.tick(WORKER)['created_occurrences']
        assert run(first['task_id'])['daily_allowance']['used'] == 1
    keywords = config()['keywords'] + [{'key': 'review', 'query': 'review', 'subject_ids': ['product:sunscreen']}]
    owner.configure(config(daily_allowance=1, keywords=keywords), HUMAN, expected_version=1, live=True)
    clock.at += timedelta(days=1)
    a, b = (found['task_id'] for found in owner.tick(WORKER)['created_occurrences'])
    return clock, tasks, calls, run, a, b


def test_e43_a_known_post_of_v1_uses_no_new_daily_post(stack, tmp_path, monkeypatch):
    clock, tasks, calls, run, a, b = two_days(stack, tmp_path, monkeypatch, started(), NEW_POST, progress('ready'), reply())
    assert run(a)['progress']['code'] == 'provider_pending'
    assert run(b)['daily_allowance']['used'] == 1
    clock.at += timedelta(seconds=30)
    run(a)
    done = run(a)
    published(tasks, done)
    counts = done['daily_allowance']['occurrence_counts']
    assert (counts['known_refreshes'], counts['new_posts'], done['daily_allowance']['used']) == (1, 0, 1)
    assert derivations(tasks) == [V1, V2, V2] and len(calls) == 5


def test_e44_a_used_day_stops_the_first_request(stack, tmp_path, monkeypatch):
    _, _, calls, run, a, b = two_days(stack, tmp_path, monkeypatch, NEW_POST)
    assert run(b)['daily_allowance']['used'] == 1
    waiting = run(a)
    assert (waiting['status'], waiting['progress']['reason']) == ('waiting', 'scheduled_daily_new_post_allowance_exhausted')
    assert len(calls) == 2
