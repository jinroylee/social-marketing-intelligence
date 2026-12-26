"""S27 AC5 and AC9: the comparison with retained support and the shared bounds of concurrent tasks."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
import itertools
import json
from pathlib import Path
import threading
import urllib.error
from urllib.request import OpenerDirector

import pytest

from s27_support import LIVE, PROFILE, Interrupted, Live, execute, interrupt, result, rows, step, work
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications
from support.clock import BASE
from test_keyword_discovery import record
from test_live_discovery import post
from test_schedule_allowance import allowance_setup
from test_tasks import HUMAN, WORKER

ACCOUNT = ('tiktok', 'tiktok:public', 'account')


def broad(number, *, handle='example', **changes):
    """A reply with one new post of the approved profile."""
    return 200, [post(post_id=str(number), url=f'https://www.tiktok.com/@{handle}/video/{number}', profile_username=handle, **changes)]


@pytest.fixture
def live(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Live(stack, tmp_path, monkeypatch, replies or (broad(1), PROFILE), **options)


def retain(owner, *, key=ACCOUNT, native_id='9876', captured=None, field='nickname', value='Known name', label='retained'):
    """Publish one ordinary observation that holds one field; return its observation ID."""
    run = owner.evidence.start_run(Path(f'{label}.json'), 's27-' + label, 'offline-test', RunLimits())
    observation = owner.evidence.save(run, 0, ObservationDraft(
        label, 'offline-test', 'simulated-source', 'v1', SourceReference(f'https://example.test/{label}'), b'{}', 'application/json',
        captured, None, SourcePolicy('s27', True, True, True), False, {'scope': 'one'}), {'index': 1}, complete=True)
    entity = ExternalKey(*key, native_id)
    CanonicalWriter(owner.db).apply(observation.id, NormalizedBatch((entity,), (FieldCandidate(entity, field, 'observed', value, '$.x'),), ()), 's27:v1')
    owner.evidence.finish(run, 'completed')
    support = IngestedEvidence(owner.db).select_run(run, HUMAN)
    KnowledgePublications(owner.db).publish(support, HUMAN, request_id=label)
    return str(observation.id)


def avoidance(matched=0, other_namespace=0, unavailable=0, superseded=0, reusable=False, reason='no_support'):
    return {'matched': matched, 'other_namespace': other_namespace, 'unavailable': unavailable, 'superseded': superseded,
            'reusable': reusable, 'reason': reason}


SUPPORT = ('source_observations', 'canonical_entities', 'field_assertions')  # E56: a comparison changes no row of these.
SECOND, DAY = timedelta(seconds=1), timedelta(seconds=86_400)
MICRO = timedelta(microseconds=1)
AGES = [
    ('E42 unknown', [None], 1, 'capture_unknown'), ('E43 fresh', [timedelta(0)], 1, 'fresh_support'), ('E44 stale', [2 * DAY], 1, 'capture_stale'),
    ('E45 at the maximum', [DAY], 1, 'fresh_support'), ('E45 past the maximum', [DAY + MICRO], 1, 'capture_stale'),
    ('E46 future', [-MICRO], 1, 'capture_unknown'), ('E57 stale and unknown', [2 * DAY, None], 2, 'capture_stale'),
    ('E57 fresh and unknown', [timedelta(0), None], 2, 'fresh_support'), ('E209 behind', [-SECOND], 1, 'capture_unknown'),
    ('E209 ahead', [SECOND], 1, 'fresh_support')]


@pytest.mark.parametrize(('ages', 'matched', 'reason'), [case[1:] for case in AGES], ids=[case[0] for case in AGES])
def test_e42_to_e46_e56_e57_e209_a_match_stops_the_step_with_its_capture_age(live, ages, matched, reason):
    owner = live()
    kept = [retain(owner, captured=None if age is None else BASE - age, label=f'kept-{n}') for n, age in enumerate(ages)]
    before = {table: rows(owner, table) for table in SUPPORT}
    done = owner.run(options={'clock': lambda: BASE})
    fresh = reason == 'fresh_support'
    assert step(done, 2)['avoidance'] == avoidance(matched, reusable=fresh, reason=reason)
    assert result(done, 2) == ('stopped', 'field_already_supported', 'sufficient_fresh' if fresh else 'low_marginal_value')
    assert (len(owner.calls), step(done, 2)['support_count'], step(done, 2)['estimate']['marginal']) == (1, matched, 0)
    assert [r['observation_id'] for r in step(done, 2)['support']['matched']] == sorted(kept)
    assert all(before[table] and set(before[table]) <= set(rows(owner, table)) for table in SUPPORT)


OTHERS = [
    ('E47', {'key': ('tiktok', 'brightdata:tiktok-posts', 'account')}, avoidance(other_namespace=1, reason='namespace_differs')),
    ('E48', {'native_id': '09876'}, avoidance()),
    ('E49', {'native_id': '5555', 'field': 'handle', 'value': 'example'}, avoidance()),
    ('E193 content', {'key': ('tiktok', 'tiktok:public', 'content')}, avoidance()),
    ('E193 platform', {'key': ('x', 'tiktok:public', 'account')}, avoidance()),
    ('E194 other zero', {'key': ('tiktok', 'brightdata:tiktok-posts', 'account'), 'native_id': '09876'}, avoidance())]


@pytest.mark.parametrize(('support', 'expected'), [case[1:] for case in OTHERS], ids=[case[0] for case in OTHERS])
def test_e47_to_e49_e56_e193_e194_other_support_does_not_replace_the_request(live, support, expected):
    owner = live()
    retain(owner, captured=BASE, **support)
    before = {table: rows(owner, table) for table in SUPPORT}
    done = owner.run(options={'clock': lambda: BASE})
    assert all(before[table] and set(before[table]) <= set(rows(owner, table)) for table in SUPPORT)
    assert step(done, 2)['avoidance'] == expected
    assert result(done, 2) == ('completed', 'field_observed', None) and len(owner.profile_calls()) == 1


@pytest.mark.parametrize('native_id', ['9876 ', '09876', '９８７６'])
@pytest.mark.parametrize('namespace', ['tiktok:public', 'brightdata:tiktok-posts'])
def test_e194_a_near_native_id_is_another_account(live, native_id, namespace):
    owner = live()
    kept = retain(owner, key=('tiktok', namespace, 'account'), captured=BASE)
    execute(owner, 'UPDATE external_identities SET native_id=%s WHERE entity_id IN (SELECT f.entity_id FROM field_assertions f '
            'JOIN derivations d ON d.id=f.derivation_id WHERE d.observation_id=%s)', (native_id, kept))
    assert step(owner.run(options={'clock': lambda: BASE}), 2)['avoidance'] == avoidance()


def test_e194_a_target_with_a_leading_zero_matches_its_own_text(live):
    owner = live(broad(1, profile_id='09876'))
    retain(owner, native_id='09876', captured=BASE)
    done = owner.run(options={'clock': lambda: BASE}, native_id='09876')
    assert step(done, 2)['avoidance'] == avoidance(1, reusable=True, reason='fresh_support')


def test_e193_another_field_name_is_no_match(live):
    owner = live()
    kept = retain(owner, captured=BASE)
    execute(owner, "UPDATE field_assertions SET field='Nickname' WHERE derivation_id IN (SELECT id FROM derivations WHERE observation_id=%s)", (kept,))
    assert step(owner.run(options={'clock': lambda: BASE}), 2)['avoidance'] == avoidance()


# Earlier tasks --------------------------------------------------------------------------------------------------------

def test_e50_withdrawn_earlier_support_stops_the_step(live):
    owner = live(broad(1), PROFILE, broad(2))
    first = owner.run()
    owner.evidence.revoke(step(first, 2)['support']['collected'][0]['observation_id'])
    # Another query, because the discovery history skips a query whose earlier support is withdrawn.
    done = owner.run('second', scope={'search_queries': ('sunscreen daily',)})
    assert result(done, 2) == ('stopped', 'source_support_unavailable', 'policy_denied') and len(owner.profile_calls()) == 1
    assert (step(done, 2)['avoidance']['unavailable'], step(done, 2)['avoidance']['reason']) == (1, 'support_withdrawn')


def test_e51_superseded_earlier_support_does_not_stop_the_step(live):
    owner = live(broad(1), PROFILE, broad(2), PROFILE)
    first = owner.run()
    observation = step(first, 2)['support']['collected'][0]['observation_id']
    entity = ExternalKey(*ACCOUNT, '9876')
    CanonicalWriter(owner.db).apply(observation, NormalizedBatch((entity,), (FieldCandidate(entity, 'handle', 'observed', 'example', '$.x'),), ()), 'other:v2')
    done = owner.run('second')
    found = step(done, 2)['avoidance']
    assert (found['matched'], found['superseded'], found['reason']) == (0, 1, 'support_superseded')
    assert result(done, 2)[1] == 'field_observed' and len(owner.profile_calls()) == 2


def test_e52_an_earlier_unknown_response_does_not_stop_a_new_task(live, monkeypatch):
    owner, send, late = live(broad(1), broad(2), PROFILE), OpenerDirector.open, [True]

    def timeout(opener, request, data=None, timeout=None):
        if 'gd_l1villgoiiidt09ci' in request.full_url and late:
            late.pop()
            raise urllib.error.URLError(TimeoutError('late'))
        return send(opener, request, data, timeout)
    monkeypatch.setattr(OpenerDirector, 'open', timeout)
    assert result(owner.run(), 2)[2] == 'response_unknown'
    done = owner.run('second')
    assert step(done, 2)['avoidance'] == avoidance(other_namespace=1, reason='namespace_differs')
    assert result(done, 2)[1] == 'field_observed' and len(owner.profile_calls()) == 1


def newer_tasks(owner, count):
    """Submit ``count`` tasks with the same target, each with one attempt on an empty run."""
    for number in range(count):
        task_id = owner.submit(f'newer-{number}')
        run = owner.evidence.start_run(Path(f'newer-{number}.json'), f'newer-{number}', 'offline-test', RunLimits())
        execute(owner, "INSERT INTO acquisition_attempts(id,task_id,number,run_id,producer_id,producer_kind) "
                "VALUES (gen_random_uuid(),%s,1,%s,'w','automation')", (task_id, run))


@pytest.mark.parametrize(('copies', 'supported', 'expected'), [
    (100, False, ('stopped', 'prior_support_scan_limit', 'hard_bound_exhausted')), (99, False, ('completed', 'field_observed', None)),
    (99, True, ('stopped', 'field_already_supported', 'low_marginal_value')), (100, True, ('stopped', 'prior_support_scan_limit', 'hard_bound_exhausted'))],
    ids=['101 tasks', '100 tasks', 'match is number 100', 'match is number 101'])
def test_e53_e54_only_the_newest_100_earlier_tasks_are_read(live, copies, supported, expected):
    replies = (broad(1), PROFILE, broad(2), PROFILE) if supported else (broad(1), broad(2), PROFILE)
    owner = live(*replies)
    first = owner.submit()
    if supported:
        owner.work(first)
        # The search must not find the support: only the scan of the earlier tasks can.
        execute(owner, "DELETE FROM knowledge_publication_support WHERE position=1")
    else:
        owner.work(first, live=replace(LIVE, profile_supplementation_authorized=False))
    newer_tasks(owner, copies)
    asked = len(owner.profile_calls())
    assert result(owner.run('second'), 2) == expected
    assert len(owner.profile_calls()) - asked == (expected[0] == 'completed')


def test_e55_a_full_search_result_stops_the_step(live):
    owner = live()
    for number in range(101):
        retain(owner, key=('tiktok', 'other', 'content'), native_id=f'p{number}', field='caption', value='id 9876', label=f'post-{number}')
    done = owner.run()
    assert result(done, 2) == ('stopped', 'knowledge_scan_limit', 'hard_bound_exhausted') and owner.profile_calls() == []


@pytest.mark.parametrize('state', ['in progress', 'failed', 'no publication'])
def test_e189_to_e191_support_of_an_unfinished_task_is_not_matched(live, state):
    owner = live(broad(1), PROFILE, broad(2), PROFILE)
    first = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(first, before_commit=interrupt('plan_result'))
    if state != 'in progress':
        status, outcome = ('failed', 'failure') if state == 'failed' else ('completed', 'no_usable_update')
        execute(owner, 'UPDATE acquisition_tasks SET status=%s,outcome=%s,finished_at=now() WHERE id=%s', (status, outcome, first))
    done = owner.run('second')
    assert step(done, 2)['avoidance'] == avoidance(unavailable=1)
    assert result(done, 2)[1] == 'field_observed' and len(owner.profile_calls()) == 2


@pytest.mark.parametrize('handle', ['new', 'Old'])
def test_e192_a_new_handle_of_the_same_account_is_a_match(live, handle):
    owner = live(broad(1, handle='old'), (200, [{**PROFILE[1][0], 'account_id': 'old', 'url': 'https://www.tiktok.com/@old'}]), broad(2, handle=handle))
    assert result(owner.run(profile_url='https://www.tiktok.com/@old'), 2)[1] == 'field_observed'
    done = owner.run('second', profile_url=f'https://www.tiktok.com/@{handle}')
    assert (result(done, 2)[1], step(done, 2)['avoidance']['matched'], len(owner.profile_calls())) == ('field_already_supported', 1, 1)


# Concurrent tasks -----------------------------------------------------------------------------------------------------

def concurrent(owner, monkeypatch, targets):
    """Run one task for each target; both wait at a barrier after the detail step is selected."""
    numbers, lock, send = itertools.count(1), threading.Lock(), OpenerDirector.open

    def answer(opener, request, data=None, timeout=None):
        with lock:
            if 'gd_l1villgoiiidt09ci' in request.full_url:
                url = json.loads(request.data)['input'][0]['url']
                owner.replies.insert(0, (200, [{**PROFILE[1][0], 'account_id': url.split('@')[1], 'url': url,
                                                'id': next(t['native_id'] for t in targets if t['profile_url'] == url)}]))
            else:
                number = next(numbers)
                found = [broad(number * 10 + n, handle=t['profile_url'].split('@')[1], profile_id=t['native_id'])[1][0] for n, t in enumerate(targets)]
                owner.replies.insert(0, (200, found[number - 1:number] if targets[0] != targets[1] else found[:1]))
            return send(opener, request, data, timeout)
    monkeypatch.setattr(OpenerDirector, 'open', answer)
    barrier, tasks = threading.Barrier(2, timeout=20), []
    tasks = [owner.submit(f'task-{n}', **t) for n, t in enumerate(targets)]

    def run(task_id):
        seen = []

        def observe(phase):
            if phase == 'plan_permission' and not seen:
                seen.append(phase)
                barrier.wait()
        return owner.work(task_id, before_commit=observe)
    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(run, tasks))


SAME = [{'profile_url': 'https://www.tiktok.com/@example', 'native_id': '9876'}] * 2


@pytest.mark.parametrize(('ceiling', 'requests'), [('4', 2), ('3', 1)])
def test_e195_two_tasks_with_one_target_stay_inside_the_ceiling(live, monkeypatch, ceiling, requests):
    owner = live(ceiling=ceiling)
    done = concurrent(owner, monkeypatch, SAME)
    reasons = sorted(result(task, 2)[1] for task in done)
    assert reasons == sorted(['field_observed'] * requests + ['cost_allowance_exhausted'] * (2 - requests))
    assert (len(owner.profile_calls()), owner.outstanding()) == (requests, ceiling)


def test_e195_e83_one_ceiling_bounds_the_steps_of_all_tasks(live, monkeypatch):
    owner = live(ceiling='3')
    done = concurrent(owner, monkeypatch, [SAME[0], {'profile_url': 'https://www.tiktok.com/@other', 'native_id': '5555'}])
    assert sorted(result(task, 2) for task in done) == [('completed', 'field_observed', None), ('stopped', 'cost_allowance_exhausted', 'monetary_refusal')]
    assert (len(owner.calls), owner.outstanding()) == (3, '3')


def test_e84_two_scheduled_tasks_share_the_daily_cap(stack, tmp_path):
    keywords = [{'key': key, 'query': key, 'subject_ids': ['product:sunscreen']} for key in ('morning', 'evening')]
    records = [record('one', caption='morning sunscreen'), record('two', caption='evening sunscreen')]
    schedule, tasks, evidence, _ = allowance_setup(stack, tmp_path, records, allowance=1, keywords=keywords)
    created = [occurrence['task_id'] for occurrence in schedule.tick(WORKER)['created_occurrences']]
    barrier = threading.Barrier(2, timeout=20)

    def run(task_id):
        seen = []

        def observe(phase):
            if phase == 'evidence' and not seen:
                seen.append(phase)
                barrier.wait()
        return work(tasks, evidence, task_id, before_commit=observe)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run, created))
    done = [tasks.read(task_id, HUMAN) for task_id in created]
    assert [result(task, 1) for task in done] == [('completed', 'broad_sample_collected', None)] * 2
    assert [task['daily_allowance']['used'] for task in done] == [1, 1]
    assert sum(task['daily_allowance']['occurrence_counts']['new_posts'] for task in done) == 1
