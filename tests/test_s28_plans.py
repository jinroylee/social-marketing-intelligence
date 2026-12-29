"""S28 AC2 to AC9: the detail step of a task with the kinds ``profile_metrics`` and ``post_history``. Simulated HTTP only."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
import http.client
import json
from pathlib import Path
import ssl
import threading
from urllib.error import URLError

import psycopg
import pytest

from s27_support import LIVE, Interrupted, execute, interrupt, query, readonly_after, result, rows, run_id, step
from s28_support import (METRICS, PM, POST_METRICS, POSTS, ROUTE, UNSUPPORTED, URL, VERSION, Detail, Raw, broad, metrics_row, ph, post_row, posts)
from smi_costs import CostScope
from smi_ingestion.adapters.bright_data import BrightDataTikTokCollector, BrightDataHTTPResponse, BrightDataTikTokMapper
from smi_ingestion.adapters.registry import AdapterRegistry
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, MetricCandidate, NormalizedBatch, ObservationDraft, RunLimits, SourcePolicy, SourceReference
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.runner import IngestionRunner
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications
from smi_tasks.plans import AcquisitionPlan
from smi_tasks.supplementation import policy as policies
from support.clock import BASE
from test_s27_avoidance import newer_tasks
from test_costs import END, START
from test_keyword_discovery import approved_task, proposal
from test_supplementation import profile, target
from test_tasks import HUMAN, WORKER

ELEVEN = {'max_requests': 10, 'max_pages': 10, 'max_records': 11}
COMPLETED = ('completed', 'field_observed', None)
KEYWORD, PROFILES, POSTS_DATASET = 'gd_lu702nij2f790tmv9h', 'gd_l1villgoiiidt09ci', 'gd_m7n5v2gq296pex2f5m'


@pytest.fixture
def detail(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Detail(stack, tmp_path, monkeypatch, *replies, **options)


def datasets(owner):
    return [call.full_url.split('dataset_id=')[1].split('&')[0] for call in owner.calls]


def members(owner, task):
    return KnowledgePublications(owner.db).read(task['publication_ids'][0], HUMAN)['members']


def support_of(task):
    return step(task, 2)['field_support']


def counts(names, observed=0, not_returned=0, unavailable=0):
    return [{'name': name, 'observed': observed, 'not_returned': not_returned, 'unavailable': unavailable} for name in names]


def refused(owner, task):
    """The refused detail result of the contract."""
    found = step(task, 2)
    assert (*result(task, 2), found['source_outcome']) == ('stopped', 'source_failure', 'source_failed', 'response_not_eligible')
    assert found['field_support'] is None and found['field_state'] is None
    assert (task['outcome'], task['failure']) == ('partial_update', {'phase': 'ingestion', 'code': 'normalization_failed'})
    assert (owner.evidence.run(run_id(owner.tasks, task['task_id']))['records_used'], task['coverage']['published_members']) == (2, 1)


# --- AC3, AC4, AC6, AC13: the two kinds ---

def test_e2_e60_e63_e83_e186_profile_metrics_complete_the_step(detail):
    owner = detail(broad(), PM)
    done = owner.run()
    assert (done['outcome'], len(owner.calls), result(done, 1)[0], result(done, 2)) == ('usable_update', 2, 'completed', COMPLETED)
    primary, extra = members(owner, done)
    assert sorted((m['namespace'], m['kind'], m['native_id'], m['definition'], m['value'], m['measured_at']) for m in extra['metrics']) == [
        ('tiktok:public', 'account', '9876', name, value, None) for name, value in zip(METRICS, (100, 3, 20, 2), strict=True)]
    assert extra['assertions'] == [] and extra['captured_at'] is None and {m['namespace'] for m in primary['metrics']} == {'brightdata:tiktok-posts'}
    assert support_of(done) == {'state': 'recorded', 'requested': 1, 'returned': 1, 'records': 1, 'fields': counts(METRICS, 1), 'unresolved': [],
                                'unsupported': UNSUPPORTED}
    stored, = query(owner, 'SELECT field_support FROM acquisition_plan_steps WHERE number=2')
    assert stored['field_support'] == {key: value for key, value in support_of(done).items() if key != 'state'}
    assert {key: done['coverage'][key] for key in ('returned_records', 'selection_eligible_records', 'eligible_records', 'admitted_records',
                                                   'failed_records', 'published_records')} == {
        'returned_records': 2, 'selection_eligible_records': 2, 'eligible_records': 2, 'admitted_records': 2, 'failed_records': 0, 'published_records': 2}
    assert done['coverage']['source_missing_fields'] == ['account_equivalence_unestablished', 'biography', 'collect_count', 'comment_count',
                                                         'comparison_grade_post_history', 'digg_count', 'nickname']
    assert owner.evidence.run(run_id(owner.tasks, done['task_id']))['records_used'] == 2
    assert (owner.outstanding(), step(done, 2)['bounds']['charge_units'], step(done, 2)['bounds']['records']) == ('2', '1', 1)
    assert [step(done, 2)[key] for key in ('field', 'route', 'purpose', 'namespace')] == ['profile_metrics', ROUTE, 'fill_missing_field', 'tiktok:public']


def test_e3_e21_e61_e83_post_history_completes_the_step(detail):
    owner = detail(broad(), ph(10), kind='post_history', limits=ELEVEN, ceiling='20')
    done = owner.run()
    assert (done['outcome'], len(owner.calls), result(done, 2), len(members(owner, done))) == ('usable_update', 2, COMPLETED, 2)
    extra = members(owner, done)[1]
    assert len(extra['metrics']) == 50 and len({m['native_id'] for m in extra['metrics']}) == 10
    assert {(a['field'], a['state']) for a in extra['assertions']} == {('author_account', 'observed'), ('post_url', 'observed'), ('published_at', 'observed')}
    assert support_of(done) == {'state': 'recorded', 'requested': 10, 'returned': 10, 'records': 10, 'fields': counts(POSTS, 10), 'unresolved': [],
                                'unsupported': UNSUPPORTED}
    assert [done['coverage'][key] for key in ('returned_records', 'selection_eligible_records', 'eligible_records', 'admitted_records',
                                              'failed_records', 'published_records')] == [2, 2, 2, 2, 0, 2]
    assert owner.body(1) == {'input': [{'url': URL, 'num_of_posts': 10}], 'limit_per_input': 10, 'custom_output_fields':
        'post_id|profile_id|profile_url|url|create_time|play_count|digg_count|comment_count|share_count|collect_count'}
    assert (owner.outstanding(), step(done, 2)['bounds']['charge_units'], datasets(owner)) == ('11', '10', [KEYWORD, POSTS_DATASET])
    saved, = query(owner, "SELECT count(*) AS n FROM source_observations WHERE adapter_id='brightdata-tiktok-detail'")
    assert saved['n'] == 1


@pytest.mark.parametrize(('records', 'bound'), [(2, 1), (4, 3), (10, 9), (11, 10), (100, 10)])
def test_e22_e83_one_number_bounds_the_request_the_step_and_the_charge(detail, records, bound):
    owner = detail(broad(), ph(bound), kind='post_history', limits={**ELEVEN, 'max_records': records})
    done = owner.run()
    bounds = step(done, 2)['bounds']
    assert (owner.body(1)['input'][0]['num_of_posts'], owner.body(1)['limit_per_input'], bounds['records'], bounds['charge_units']) == (
        bound, bound, bound, str(bound))
    assert (bounds['basis'], bounds['requests'], bounds['pages'], owner.outstanding(), result(done, 2)) == (
        'original_run_remaining', 1, 1, str(bound + 1), COMPLETED)


@pytest.mark.parametrize(('limits', 'reason'), [({'max_records': 1}, 'record_limit_reached'), ({'max_pages': 1}, 'record_limit_reached'),
                                                ({'max_requests': 1}, 'request_limit_reached')])
@pytest.mark.parametrize('kind', ['profile_metrics', 'post_history'])
def test_e23_a_used_limit_stops_the_step(detail, kind, limits, reason):
    owner = detail(broad(), kind=kind, limits={**ELEVEN, **limits})
    assert result(owner.run(), 2) == ('stopped', reason, 'hard_bound_exhausted') and len(owner.calls) == 1


@pytest.mark.parametrize('remaining', [5_000, 20, 1])
def test_e24_the_remaining_bytes_bound_the_request(detail, remaining):
    size = len(json.dumps(broad()[1]).encode())
    owner = detail(broad(), PM, limits={**ELEVEN, 'max_bytes': size + remaining})
    done = owner.run()
    assert (len(owner.calls), owner.calls[1].response_read_limits, step(done, 2)['bounds']['bytes']) == (2, [remaining], remaining)
    expected = COMPLETED if remaining == 5_000 else ('stopped', 'source_failure', 'hard_bound_exhausted')
    assert result(done, 2) == expected and step(done, 2)['source_outcome'] == (None if remaining == 5_000 else 'response_byte_bound_reached')


def test_e24_no_remaining_byte_makes_no_request(detail):
    owner = detail(broad())
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_selection'))
    # The strict bound of the broad request always leaves one byte, so the used bytes of the run are set here.
    execute(owner, "UPDATE ingestion_runs SET bytes_used=(limits->>'max_bytes')::bigint WHERE id=%s", (run_id(owner.tasks, task_id),))
    assert result(owner.work(task_id), 2) == ('stopped', 'byte_limit_reached', 'hard_bound_exhausted') and len(owner.calls) == 1


# --- AC2 and AC3: selection ---

@pytest.mark.parametrize(('kind', 'route'), [
    ('post_history', 'brightdata-tiktok-profile'), ('nickname', ROUTE), ('profile_metrics', 'tiktok-web'), ('profile_metrics', 'tiktok-oembed'),
    ('profile_metrics', 'brightdata-tiktok'), ('profile_metrics', 'brightdata-tiktok-keyword'), ('post_history', 'offline-keyword-json')])
def test_e8_a_pair_that_is_not_installed_makes_no_request(detail, kind, route):
    owner = detail(broad(), kind=kind, route=route)
    done = owner.run()
    assert result(done, 2) == ('stopped', 'capability_unavailable', 'capability_unavailable')
    assert (len(owner.calls), done['outcome'], done['failure'], len(members(owner, done))) == (1, 'usable_update', None, 1)


def test_e12_a_task_runs_with_its_pinned_kind(detail):
    owner = detail(broad(), PM, broad(1235), (200, [profile()]))
    first = owner.submit('one')
    owner.configure('nickname')
    second = owner.submit('two')
    owner.configure('post_history')
    assert result(owner.work(first), 2) == COMPLETED
    done = owner.work(second)
    assert datasets(owner) == [KEYWORD, PROFILES, KEYWORD, PROFILES] and owner.body(3)['custom_output_fields'] == 'id|account_id|url|nickname'
    assert step(done, 2)['field'] == 'nickname'


def test_e13_e14_check_steps_compares_the_approved_kind(detail):
    owner = detail(broad(), PM)
    done = owner.run()
    limits = {'max_requests': 1, 'max_pages': 1, 'max_records': 1, 'max_bytes': 1}
    proposed = {'kind': 'detail', 'route': ROUTE, 'query': None, 'subject_ids': None, 'published_from': None, 'published_before': None,
                'field': 'profile_metrics', 'target': {'profile_url': URL, 'native_id': '9876'}, 'limits': limits}
    plan = AcquisitionPlan(owner.db)
    assert plan.check_steps(done['task_id'], [proposed], HUMAN) == {'status': 'authorized', 'steps': [{'number': 2, 'reasons': []}]}
    for field in ('post_history', 'nickname', 'x'):
        assert plan.check_steps(done['task_id'], [{**proposed, 'field': field}], HUMAN) == {
            'status': 'successor_required', 'steps': [{'number': 2, 'reasons': ['step_field_not_approved']}]}
    with pytest.raises(EvidenceError, match='^invalid_acquisition_plan_steps$'):
        plan.check_steps(done['task_id'], [proposed, {**proposed, 'field': 'post_history'}], HUMAN)


def test_e11_a_changed_policy_is_another_proposal(detail):
    owner = detail()
    owner.tasks.save_proposal(proposal(profile_supplement=target()), WORKER, request_id='same')
    owner.configure('post_history')
    with pytest.raises(EvidenceError, match='^proposal_request_conflict$'):
        owner.tasks.save_proposal(proposal(profile_supplement=target()), WORKER, request_id='same')
    assert query(owner, 'SELECT count(*) AS n FROM enrichment_proposals')[0]['n'] == 1


def test_e15_a_policy_with_no_target_stops(detail):
    owner = detail(broad())
    done = owner.work(approved_task(owner.tasks, proposal()))
    assert result(done, 2) == ('stopped', 'profile_target_not_approved', 'policy_denied') and len(owner.calls) == 1


def test_e18_another_discovered_account_stops(detail):
    owner = detail(broad(profile_id='5555'))
    assert result(owner.run(), 2) == ('stopped', 'approved_profile_not_discovered', 'policy_denied') and len(owner.calls) == 1


@pytest.mark.parametrize('points', [{'expected_information_value': 0}, {'expected_information_value': 1, 'minimum_information_value': 2}])
def test_e19_the_operator_points_stop_the_step(detail, points):
    owner = detail(broad(), **points)
    assert result(owner.run(), 2) == ('stopped', 'insufficient_information_value', 'low_marginal_value') and len(owner.calls) == 1


# --- AC5 and AC6: responses ---

@pytest.mark.parametrize('kind', ['profile_metrics', 'post_history'])
@pytest.mark.parametrize(('body', 'returned'), [
    (Raw(b'{}'), None), (Raw(b'null'), None), (Raw(b'"x"'), None), (Raw(b'x'), None), (Raw(b''), None), (Raw(b'[' * 10_000 + b']' * 10_000), None),
    (Raw(b'[{"id": "9876", "followers": ' + b'1' * 5000 + b'}]'), None), ([1], 2)],
    ids=['object', 'null', 'text', 'not JSON', 'empty', 'too deep', 'too many digits', 'not an object'])
def test_e48_e190_a_response_that_is_not_mapped_is_refused(detail, kind, body, returned):
    body = Raw(body.replace(b'followers', b'play_count')) if isinstance(body, Raw) and kind == 'post_history' else body
    owner = detail(broad(), (200, body), kind=kind, limits=ELEVEN)
    done = owner.run()
    refused(owner, done)
    assert done['coverage']['returned_records'] == returned and len(owner.calls) == 2


@pytest.mark.parametrize(('kind', 'rows_'), [
    ('post_history', posts(11)), ('profile_metrics', [metrics_row(), metrics_row()]), ('profile_metrics', []),
    ('post_history', [{'error': 'x'}] * 3), ('post_history', posts(1, {'profile_url': 'https://www.tiktok.com/@Example'})),
    ('post_history', posts(1, {'profile_url': 'http://www.tiktok.com/@example'})), ('profile_metrics', [metrics_row(url='https://www.tiktok.com/@Example')]),
    ('profile_metrics', [metrics_row(account_id='other_name')])])
def test_e47_e48_e49_e97_e180_e182_a_refused_list_counts_one_failed_record(detail, kind, rows_):
    owner = detail(broad(), (200, rows_), kind=kind, limits=ELEVEN)
    done = owner.run()
    refused(owner, done)
    assert (done['coverage']['returned_records'], done['coverage']['failed_records'], len(members(owner, done))) == (2, 1, 1)
    assert owner.outstanding() == ('11' if kind == 'post_history' else '2')


@pytest.mark.parametrize(('changes', 'state'), [(dict.fromkeys(('followers', 'following', 'likes', 'videos_count'), ...), 'not_returned'),
                                                (dict.fromkeys(('followers', 'following', 'likes', 'videos_count'), 'x'), 'unavailable')])
def test_e41_e63_no_metric_completes_the_step_as_unknown(detail, changes, state):
    owner = detail(broad(), (200, [metrics_row(**changes)]))
    done = owner.run()
    assert (result(done, 2), step(done, 2)['field_state'], done['outcome']) == (('completed', 'field_still_unknown', None), state, 'usable_update')
    assert support_of(done)['fields'] == counts(METRICS, **{state: 1})
    extra = members(owner, done)[1]
    assert sorted((a['field'], a['state'], a['value']) for a in extra['assertions']) == [
        (f'metric:{name}', state, None) for name in ('followers', 'following', 'likes', 'videos_count')] and extra['metrics'] == []


def test_e42_e63_the_counts_of_the_plan_are_those_of_the_member(detail):
    owner = detail(broad(), ph(3, {'share_count': ...}, {'share_count': 'x'}), kind='post_history', limits=ELEVEN)
    done = owner.run()
    found = {item['name']: item for item in support_of(done)['fields']}
    assert found['brightdata.share_count.v1'] == {'name': 'brightdata.share_count.v1', 'observed': 1, 'not_returned': 1, 'unavailable': 1}
    assert result(done, 2) == COMPLETED
    extra = members(owner, done)[1]
    for name in POST_METRICS:
        assert len([m for m in extra['metrics'] if m['definition'] == name]) == found[name]['observed']
    assert sorted((a['field'], a['state']) for a in extra['assertions'] if a['state'] != 'observed') == [
        ('metric:share_count', 'not_returned'), ('metric:share_count', 'unavailable')]


def test_e44_e200_the_unresolved_rows_are_counted_by_reason(detail):
    owner = detail(broad(), ph(4, {'profile_id': '5555'}, {'author_id': '9876', 'profile_id': '5555'}, {'profile_id': ...}), kind='post_history',
                   limits=ELEVEN)
    done = owner.run()
    found = support_of(done)
    assert (found['returned'], found['records'], found['unresolved']) == (4, 1, [
        {'reason': 'missing_stable_id', 'count': 1}, {'reason': 'conflicting_author_ids', 'count': 1}, {'reason': 'author_identity_mismatch', 'count': 1}])
    assert [done['coverage'][key] for key in ('returned_records', 'selection_eligible_records', 'eligible_records', 'admitted_records',
                                              'failed_records', 'published_records')] == [2, 2, 2, 2, 0, 2]


def test_e200_nine_rows_of_another_account(detail):
    owner = detail(broad(), ph(10, *[{'profile_id': '5555'}] * 9), kind='post_history', limits=ELEVEN)
    found = support_of(owner.run())
    assert (found['requested'], found['returned'], found['records'], found['unresolved']) == (10, 10, 1, [
        {'reason': 'author_identity_mismatch', 'count': 9}])


@pytest.mark.parametrize('changes', [{'create_time': ...}, {'create_time': 'yesterday'}, {'create_time': '9999-12-31T23:59:59-05:00'}, {'url': 'x'},
                                     {'url': URL + '/video/8001\x00'}, {'create_time': '2020-01-01T00:00:00Z'}])
def test_e50_e51_e52_e181_a_time_or_an_address_does_not_change_the_result(detail, changes):
    owner = detail(broad(), ph(1, changes), kind='post_history', limits=ELEVEN)
    done = owner.run()
    assert (result(done, 2), done['outcome'], done['failure'], support_of(done)['records']) == (COMPLETED, 'usable_update', None, 1)


def test_e52_a_lone_surrogate_ends_the_task(detail):
    owner = detail(broad(), ph(2, {'profile_url': URL + '\ud800'}), kind='post_history', limits=ELEVEN)
    done = owner.run()
    assert (done['outcome'], support_of(done)['unresolved']) == ('usable_update', [{'reason': 'missing_or_invalid_profile_url', 'count': 1}])


@pytest.mark.parametrize(('kind', 'row'), [('profile_metrics', metrics_row), ('post_history', lambda **changes: post_row(1, **changes))])
def test_e53_the_payload_is_saved_as_received(detail, kind, row):
    body = Raw(json.dumps([row(nickname='Extra name', description='Extra text', biography='Extra', video_url='https://x.invalid/v')], indent=3).encode())
    owner = detail(broad(), (200, body), kind=kind, limits=ELEVEN)
    done = owner.run()
    extra = members(owner, done)[1]
    assert not {'nickname', 'caption', 'biography', 'video_url'} & {a['field'] for a in extra['assertions']} and result(done, 2) == COMPLETED
    _, payload = owner.evidence.load(extra['observation_id'])
    assert payload == bytes(body)


@pytest.mark.parametrize('value', ['1' * 5000, '[' * 100 + ']' * 100], ids=['long integer', 'deep list'])
@pytest.mark.parametrize(('kind', 'row', 'names'), [('profile_metrics', metrics_row(), METRICS), ('post_history', post_row(1), POSTS)])
def test_ac4_an_unrequested_value_that_is_not_readable_does_not_stop_the_step(detail, kind, row, names, value):
    body = Raw(('[' + json.dumps(row)[:-1] + f', "validator_extra": {value}' + '}]').encode())
    owner = detail(broad(), (200, body), kind=kind, limits=ELEVEN)
    done = owner.run()
    assert (result(done, 2), done['outcome'], done['failure'], len(owner.calls)) == (COMPLETED, 'usable_update', None, 2)
    assert support_of(done)['fields'] == counts(names, 1)
    _, payload = owner.evidence.load(members(owner, done)[1]['observation_id'])
    assert payload == bytes(body)


def test_e185_an_empty_history_completes_with_no_observation(detail):
    owner = detail(broad(), (200, []), kind='post_history', limits={**ELEVEN, 'max_records': 10})
    done = owner.run()
    assert (result(done, 2), step(done, 2)['field_state']) == (('completed', 'field_still_unknown', None), 'not_returned')
    assert support_of(done) == {'state': 'no_rows_returned', 'requested': 9, 'returned': 0, 'records': 0, 'fields': counts(POSTS), 'unresolved': [],
                                'unsupported': UNSUPPORTED}
    assert query(owner, "SELECT count(*) AS n FROM source_observations WHERE adapter_id='brightdata-tiktok-detail'") == [{'n': 0}]
    assert (done['coverage']['returned_records'], done['coverage']['published_members'], done['outcome'], done['failure']) == (
        1, 1, 'usable_update', None)
    run = owner.evidence.run(run_id(owner.tasks, done['task_id']))
    assert (run['records_used'], run['requests_used'], owner.outstanding()) == (1, 2, '10')


@pytest.mark.parametrize(('changes', 'outcome', 'state'), [
    ([dict.fromkeys(('play_count', 'digg_count', 'comment_count', 'share_count', 'collect_count', 'create_time'), ...)] * 10, 'field_still_unknown', 'not_returned'),
    ([{**dict.fromkeys(('play_count', 'digg_count', 'comment_count', 'collect_count'), ...), 'share_count': 'x'}] * 2, 'field_still_unknown', 'not_returned'),
    ([{**dict.fromkeys(('digg_count', 'comment_count', 'share_count', 'collect_count'), ...), 'play_count': 0},
      dict.fromkeys(('play_count', 'digg_count', 'comment_count', 'share_count', 'collect_count'), ...)], 'field_observed', 'observed'),
    ([dict.fromkeys(('play_count', 'digg_count', 'comment_count', 'share_count', 'collect_count'), 'x')], 'field_still_unknown', 'unavailable')])
def test_e187_only_the_five_metrics_decide_the_field_state(detail, changes, outcome, state):
    owner = detail(broad(), ph(len(changes), *changes), broad(1235), ph(1), kind='post_history', limits=ELEVEN)
    done = owner.run('one')
    assert (result(done, 2)[1], step(done, 2)['field_state']) == (outcome, state)
    later = owner.run('two')
    assert result(later, 2)[1] == ('field_already_supported' if state == 'observed' else 'field_observed')


# --- AC7: the retained support ---

def test_e70_e75_a_second_task_uses_the_retained_support(detail):
    owner = detail(broad(), PM, broad(1235))
    owner.run('one')
    kept = {table: rows(owner, table) for table in ('source_observations', 'metric_observations')}
    done = owner.run('two')
    assert result(done, 2) == ('stopped', 'field_already_supported', 'low_marginal_value')
    assert (step(done, 2)['avoidance']['matched'], step(done, 2)['avoidance']['reason'], step(done, 2)['earlier_unknown']) == (1, 'capture_unknown', 0)
    assert (len(owner.calls), done['outcome']) == (3, 'usable_update')
    assert all(set(before) <= set(rows(owner, table)) for table, before in kept.items())


@pytest.mark.parametrize(('first', 'second'), [('profile_metrics', 'post_history'), ('post_history', 'profile_metrics'), ('nickname', 'profile_metrics'),
                                               ('nickname', 'post_history'), ('profile_metrics', 'nickname'), ('post_history', 'nickname')])
def test_e71_e72_support_of_one_kind_never_matches_another_kind(detail, first, second):
    replies = {'nickname': (200, [profile()]), 'profile_metrics': PM, 'post_history': ph(2)}
    owner = detail(broad(), replies[first], broad(1235), replies[second], limits=ELEVEN)
    owner.configure(first)
    assert result(owner.run('one'), 2) == COMPLETED
    owner.configure(second)
    done = owner.run('two')
    assert (result(done, 2), step(done, 2)['avoidance']['matched'], len(owner.calls)) == (COMPLETED, 0, 4)


ACCOUNT = ExternalKey('tiktok', 'tiktok:public', 'account', '9876')


def retain(owner, batch, *, captured=None, label='retained'):
    """Publish one ordinary observation (the producer is the canonical writer); return its observation ID."""
    run = owner.evidence.start_run(Path(f'{label}.json'), 's28-' + label, 'offline-test', RunLimits())
    observation = owner.evidence.save(run, 0, ObservationDraft(
        label, 'offline-test', 'simulated-source', 'v1', SourceReference(f'https://example.test/{label}'), b'{}', 'application/json',
        captured, None, SourcePolicy('s28', True, True, True), False, {'scope': 'one'}), {'index': 1}, complete=True)
    CanonicalWriter(owner.db).apply(observation.id, batch, 's28:v1')
    owner.evidence.finish(run, 'completed')
    KnowledgePublications(owner.db).publish(IngestedEvidence(owner.db).select_run(run, HUMAN), HUMAN, request_id=label)
    return str(observation.id)


def metric(subject, name, value=1):
    key = name.split('.')[1]
    return MetricCandidate(subject, name, key, value, str(value), 'exact', 'count', None, '$.x')


def post_batch(author='9876', metrics=('brightdata.play_count.v1',), namespace='tiktok:public', platform='tiktok'):
    """A post with its author, as the direct mapper writes it."""
    subject = ExternalKey(platform, namespace, 'content', '7001')
    account = ExternalKey(platform, namespace, 'account', author)
    value = {'platform': platform, 'namespace': namespace, 'kind': 'account', 'native_id': author}
    return NormalizedBatch((subject, account), (FieldCandidate(subject, 'author_account', 'observed', value, '$.a'),),
                           tuple(metric(subject, name) for name in metrics))


@pytest.mark.parametrize('kind', ['profile_metrics', 'post_history'])
@pytest.mark.parametrize(('age', 'reason', 'stop_class'), [
    (timedelta(hours=1), 'fresh_support', 'sufficient_fresh'), (timedelta(seconds=86_400), 'fresh_support', 'sufficient_fresh'),
    (timedelta(seconds=86_401), 'capture_stale', 'low_marginal_value'), (timedelta(days=2), 'capture_stale', 'low_marginal_value'),
    (-timedelta(seconds=10), 'capture_unknown', 'low_marginal_value')])
def test_e73_e75_support_of_the_direct_adapter_matches_with_its_capture_age(detail, kind, age, reason, stop_class):
    owner = detail(broad(), kind=kind)
    direct_run(owner, BASE - age)
    before = {table: rows(owner, table) for table in ('source_observations', 'canonical_entities', 'field_assertions')}
    done = owner.run(options={'clock': lambda: BASE})
    assert (result(done, 2), step(done, 2)['avoidance']['reason'], step(done, 2)['avoidance']['matched']) == (
        ('stopped', 'field_already_supported', stop_class), reason, 1)
    assert len(owner.calls) == 1 and all(set(saved) <= set(rows(owner, table)) for table, saved in before.items())


def direct_run(owner, at):
    """Run and publish the installed direct adapter for the profile and one post of the target."""
    class Transport:
        def fetch(self, dataset, url, count, token, limit):
            row = [metrics_row(nickname='Example')] if dataset == PROFILES else [post_row(1)]
            return BrightDataHTTPResponse(200, json.dumps(row).encode())
    registry = AdapterRegistry()
    registry.register('brightdata-tiktok', BrightDataTikTokCollector(Transport(), lambda: at, lambda: 'dummy'), BrightDataTikTokMapper())
    path = owner.evidence.root / 'direct.json'
    path.write_text(json.dumps({'adapter': 'brightdata-tiktok', 'references': [URL], 'num_of_posts': 1}))
    report = IngestionRunner(owner.evidence, CanonicalWriter(owner.db), registry).ingest(path)
    assert report['applied'] == 2
    KnowledgePublications(owner.db).publish(IngestedEvidence(owner.db).select_run(report['run_id'], HUMAN), HUMAN, request_id='direct')


@pytest.mark.parametrize(('kind', 'batch', 'other'), [
    ('profile_metrics', lambda: account_batch('web:public'), 1), ('profile_metrics', lambda: account_batch('tiktok:public', platform='x'), 0),
    ('profile_metrics', lambda: account_batch('tiktok:public', native_id='09876'), 0),
    ('profile_metrics', lambda: account_batch('tiktok:public', name='brightdata.likes.v1'), 0),
    ('post_history', lambda: post_batch(author='09876'), 0), ('post_history', lambda: post_batch(metrics=()), 0),
    ('post_history', lambda: post_batch(metrics=('brightdata.tiktok.play_count.v1',)), 0),
    ('post_history', lambda: post_batch(namespace='brightdata:tiktok-posts'), 0), ('post_history', lambda: post_batch(platform='x'), 0)])
def test_e74_other_retained_support_is_no_match(detail, kind, batch, other):
    owner = detail(broad(), PM if kind == 'profile_metrics' else ph(1), kind=kind)
    retain(owner, batch(), captured=BASE)
    done = owner.run(options={'clock': lambda: BASE})
    assert (step(done, 2)['avoidance']['matched'], step(done, 2)['avoidance']['other_namespace'], result(done, 2)) == (0, other, COMPLETED)


def account_batch(namespace, *, platform='tiktok', native_id='9876', name='brightdata.followers.v1'):
    subject = ExternalKey(platform, namespace, 'account', native_id)
    return NormalizedBatch((subject,), (), (metric(subject, name),))


@pytest.mark.parametrize('name', POST_METRICS)
def test_e78_one_metric_of_one_post_is_a_match(detail, name):
    owner = detail(broad(), kind='post_history')
    retain(owner, post_batch(metrics=(name,)), captured=BASE)
    done = owner.run(options={'clock': lambda: BASE})
    assert (result(done, 2), step(done, 2)['avoidance']['matched']) == (('stopped', 'field_already_supported', 'sufficient_fresh'), 1)


def test_e76_more_earlier_tasks_than_the_scan_stop_the_step(detail):
    owner = detail(broad())
    first = owner.submit('one')
    newer_tasks(owner, 101)
    done = owner.work(first)
    assert result(done, 2) == ('stopped', 'prior_support_scan_limit', 'hard_bound_exhausted') and len(owner.calls) == 1


def test_e77_withdrawn_support_stops_the_step(detail):
    owner = detail(broad(), PM, broad(1235))
    first = owner.run('one')
    extra = members(owner, first)[1]
    owner.evidence.revoke(extra['observation_id'])
    # Another query, because the discovery history skips a query whose earlier support is withdrawn.
    done = owner.run('two', scope={'search_queries': ('sunscreen daily',)})
    assert (result(done, 2), step(done, 2)['avoidance']['reason']) == (('stopped', 'source_support_unavailable', 'policy_denied'), 'support_withdrawn')
    assert len(owner.calls) == 3


def test_e195_only_the_follower_count_is_a_match(detail):
    owner = detail(broad(), (200, [metrics_row(followers='1,000')]), broad(1235), PM)
    first = owner.run('one')
    assert result(first, 2) == COMPLETED
    done = owner.run('two')
    assert (result(done, 2), step(done, 2)['avoidance']['matched'], len(owner.calls)) == (COMPLETED, 0, 4)


# --- AC8: stops and no retry ---

STOPS = [
    ((202, {'snapshot_id': 'sd_safe123'}), 'provider_pending_unresumed', 'response_unknown'),
    *[((status, {'error': 'x'}), 'source_http_failure', 'source_failed') for status in (400, 401, 402, 429, 500, 301, 307, 201, 204, 206)],
    ((302, {}, {'Location': 'https://example.invalid/'}), 'source_http_failure', 'source_failed'),
    *[(error, 'provider_operation_ambiguous', 'response_unknown') for error in (
        TimeoutError(), URLError('x'), ConnectionResetError(), http.client.IncompleteRead(b''), http.client.BadStatusLine('x'), ssl.SSLError(),
        UnicodeEncodeError('ascii', 'x', 0, 1, 'x'), RecursionError(), ValueError())],
    ((200, [metrics_row()], {'Content-Type': 'text/html'}), 'provider_operation_ambiguous', 'response_unknown'),
    ((202, Raw(b'x' * 262_144)), 'response_byte_bound_reached', 'hard_bound_exhausted'),
    ((500, Raw(b'x' * 262_144)), 'response_byte_bound_reached', 'hard_bound_exhausted')]


@pytest.mark.parametrize(('reply', 'outcome', 'stop_class'), STOPS)
def test_e90_e91_e92_e97_e189_e190_a_failed_reply_is_never_asked_again(detail, reply, outcome, stop_class):
    owner = detail(broad(), reply)
    done = owner.run()
    assert (*result(done, 2), step(done, 2)['source_outcome']) == ('stopped', 'source_failure', stop_class, outcome)
    assert (done['outcome'], done['failure']) == ('partial_update', {'phase': 'collection', 'code': 'supplementary_source_failure'})
    assert support_of(done) is None and len(members(owner, done)) == 1 and owner.outstanding() == '2'
    for _ in range(2):
        assert owner.work(done['task_id']) == done
    assert datasets(owner) == [KEYWORD, PROFILES] and {call.host for call in owner.calls} == {'api.brightdata.com'}
    assert 'sd_safe123' not in json.dumps([rows(owner, table) for table in ('acquisition_plans', 'acquisition_plan_steps', 'acquisition_plan_decisions')])


def test_e93_e97_a_stop_after_the_dispatch_is_an_unknown_response(detail):
    owner = detail(broad(), PM)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_decision', 2))
    assert len(owner.calls) == 2
    done = owner.work(task_id)
    assert result(done, 2) == ('stopped', 'cost_operation_in_flight_or_uncertain', 'response_unknown')
    assert (support_of(done), done['outcome'], done['failure'], len(owner.calls), owner.outstanding()) == (None, 'usable_update', None, 2, '2')


@pytest.mark.parametrize(('phase', 'number'), [('evidence', 2), ('canonical', 2), ('plan_result', 1), ('publication', 1), ('completion', 1)])
def test_e94_a_stop_at_a_later_commit(detail, phase, number):
    owner = detail(broad(), PM)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt(phase, number))
    done = owner.work(task_id)
    assert (done['outcome'], len(owner.calls), owner.outstanding()) == ('usable_update', 2, '2')
    assert (support_of(done)['fields'], support_of(done)['state']) == (counts(METRICS, 1), 'recorded')
    if phase == 'evidence':
        assert result(done, 2) == ('stopped', 'cost_operation_in_flight_or_uncertain', 'response_unknown')
        assert step(done, 2)['support']['collected'] == []
    else:
        assert result(done, 2) == COMPLETED


def test_e95_e97_a_failed_save_keeps_the_counts(detail):
    owner = detail(broad(), PM)
    task_id = owner.submit()
    with readonly_after(1, owner.evidence.root) as observe:
        done = owner.work(task_id, before_commit=observe)
    assert (*result(done, 2), step(done, 2)['source_outcome']) == ('stopped', 'source_failure', 'source_failed', 'evidence_not_saved')
    assert (done['outcome'], done['failure'], len(members(owner, done))) == (
        'partial_update', {'phase': 'collection', 'code': 'supplementary_source_failure'}, 1)
    assert support_of(done)['fields'] == counts(METRICS, 1) and step(done, 2)['support']['collected'] == [] and owner.outstanding() == '2'


def test_e96_a_second_worker_sends_the_saved_bound(detail):
    owner = detail(broad(), ph(3), kind='post_history', limits={**ELEVEN, 'max_records': 4})
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_permission'))
    assert query(owner, "SELECT state,bounds->'records' AS records FROM acquisition_plan_steps WHERE number=2") == [{'state': 'selected', 'records': 3}]
    done = owner.work(task_id)
    assert (result(done, 2), len(owner.calls), owner.body(1)['input'][0]['num_of_posts'], owner.outstanding()) == (COMPLETED, 2, 3, '4')
    assert step(done, 2)['bounds']['charge_units'] == '3'


def test_e154_a_withdrawn_permission_stops_a_selected_step(detail):
    owner = detail(broad())
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_permission'))
    done = owner.work(task_id, live=replace(LIVE, profile_supplementation_authorized=False))
    assert result(done, 2) == ('stopped', 'profile_supplementation_authorization_required', 'policy_denied') and len(owner.calls) == 1


def test_e192_a_new_task_can_ask_again_and_shows_the_earlier_unknown_result(detail):
    owner = detail(broad(), (202, {'snapshot_id': 'sd_x'}), broad(1235), PM, broad(1236), ph(1), limits=ELEVEN)
    first = owner.run('one')
    second = owner.run('two')
    assert (result(second, 2), step(second, 2)['earlier_unknown'], owner.outstanding()) == (COMPLETED, 1, '4')
    owner.configure('post_history')
    third = owner.run('three')
    assert (result(third, 2), step(third, 2)['earlier_unknown'], step(third, 1)['earlier_unknown']) == (COMPLETED, 0, None)
    # A later task never changes the count of an earlier one.
    assert step(owner.tasks.read(first['task_id'], HUMAN), 2)['earlier_unknown'] == 0


# --- AC9: costs ---

@pytest.mark.parametrize('units', ['1', '9', '11', '0', '10.5'])
def test_e80_the_binding_has_exactly_ten_units(detail, units):
    owner = detail(bind=False)
    with pytest.raises(EvidenceError):
        owner.costs.configure_route(ROUTE, 'live-oct', HUMAN, max_units=units)
    assert owner.costs.route_control(ROUTE, HUMAN) is None
    assert owner.costs.configure_route(ROUTE, 'live-oct', HUMAN, max_units='10') == {'adapter_id': ROUTE, 'scope_id': 'live-oct', 'max_units': '10'}


@pytest.mark.parametrize('changes', [{'unit': 'declared-post-bound'}, {'provider': 'x'}, {'service': 'recent-search'}, {'measurement_basis': 'synthetic'}])
def test_e81_the_binding_needs_the_scope_of_the_broad_route(detail, changes):
    owner = detail(bind=False)
    values = {'provider': 'brightdata', 'service': 'tiktok-keyword', 'unit': 'declared-record-bound', 'measurement_basis': 'provider_reported', **changes}
    owner.costs.configure_scope(CostScope('other', values['provider'], values['service'], 'metered', 'USD', START, END, unit=values['unit'],
                                          rate_version='x', unit_rate='1', measurement_basis=values['measurement_basis']), HUMAN)
    with pytest.raises(EvidenceError, match='^unsupported_cost_route_contract$'):
        owner.costs.configure_route(ROUTE, 'other', HUMAN, max_units='10')


@pytest.mark.parametrize(('route', 'units'), [(ROUTE, 1), ('brightdata-tiktok-profile', 10), ('x-recent-search', 1), ('fixture-json', 10)])
def test_e82_the_check_refuses_another_number_of_units(detail, route, units):
    owner = detail(bind=False)
    execute(owner, 'DELETE FROM cost_route_controls')
    with pytest.raises(psycopg.errors.CheckViolation):
        execute(owner, "INSERT INTO cost_route_controls(workspace_id,adapter_id,scope_id,max_units,operator_id) VALUES ('local',%s,'live-oct',%s,'x')",
                (route, units))


@pytest.mark.parametrize(('ceiling', 'reason', 'calls'), [('10', 'cost_allowance_exhausted', 1), ('11', 'field_observed', 2)])
def test_e84_the_ceiling_bounds_the_commitment(detail, ceiling, reason, calls):
    owner = detail(broad(), ph(10), kind='post_history', limits=ELEVEN, ceiling=ceiling)
    done = owner.run()
    assert (result(done, 2)[1], len(owner.calls), done['outcome'], done['failure']) == (reason, calls, 'usable_update', None)
    assert result(done, 2)[2] == ('monetary_refusal' if calls == 1 else None)


@pytest.mark.parametrize('case', ['none', 'other'])
def test_e85_the_route_needs_the_shared_scope(detail, case):
    owner = detail(broad(), bind=False)
    if case == 'other':
        owner.costs.configure_scope(CostScope('other', 'brightdata', 'tiktok-keyword', 'metered', 'USD', START, END, unit='declared-record-bound',
                                              rate_version='x', unit_rate='1', measurement_basis='provider_reported'), HUMAN)
        owner.costs.configure_route(ROUTE, 'other', HUMAN, max_units='10')
    assert result(owner.run(), 2) == ('stopped', 'shared_cost_configuration_required', 'monetary_refusal') and len(owner.calls) == 1


def test_e83_the_operation_has_the_contract_identity(detail):
    owner = detail(broad(), PM)
    done = owner.run()
    found = query(owner, "SELECT request_id,method FROM cost_operations WHERE method='brightdata-tiktok-detail-http-v1'")
    assert len(found) == 1 and found[0]['request_id'].startswith(f'task:{done["task_id"]}:detail:') and len(found[0]['request_id'].split(':')[-1]) == 64


@pytest.mark.parametrize(('ceiling', 'details', 'outstanding'), [('12', 1, '12'), ('30', 2, '22')])
def test_e87_two_tasks_share_only_the_ceiling(detail, ceiling, details, outstanding):
    owner = detail(*[lambda request: ph(10) if b'num_of_posts' in request.data and b'"url"' in request.data else broad(1234 + len(owner.calls))] * 4,
                   kind='post_history', limits=ELEVEN, ceiling=ceiling)
    tasks = [owner.submit('one'), owner.submit('two')]
    barrier = threading.Barrier(2)

    def run(task_id):
        waited = []

        def observe(phase):
            if phase == 'plan_permission' and not waited:
                waited.append(phase)
                barrier.wait(60)
        return owner.work(task_id, before_commit=observe)
    with ThreadPoolExecutor(2) as pool:
        done = list(pool.map(run, tasks))
    assert sorted(result(task, 2)[1] for task in done) == (['cost_allowance_exhausted', 'field_observed'] if details == 1 else ['field_observed'] * 2)
    assert (datasets(owner).count(POSTS_DATASET), owner.outstanding()) == (details, outstanding)


def sent_once(owner, done, outstanding):
    """One detail request, one cost operation and no duplicate publication member."""
    assert (result(done, 2), len(owner.calls), owner.outstanding()) == (COMPLETED, 2, outstanding)
    assert query(owner, "SELECT count(*) AS n FROM cost_operations WHERE method='brightdata-tiktok-detail-http-v1'") == [{'n': 1}]
    found = [member['observation_id'] for member in members(owner, done)]
    assert len(done['publication_ids']) == 1 and len(found) == len(set(found)) == 2


TWO_KINDS = [('profile_metrics', PM, '2'), ('post_history', ph(10), '11')]


@pytest.mark.parametrize(('kind', 'reply', 'outstanding'), TWO_KINDS)
def test_d8_two_workers_that_start_together_send_one_request(detail, kind, reply, outstanding):
    owner = detail(broad(), reply, kind=kind, limits=ELEVEN)
    task_id, barrier = owner.submit(), threading.Barrier(2, timeout=20)

    def run(_):
        barrier.wait()
        return owner.work(task_id)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(run, range(2)))
    sent_once(owner, owner.tasks.read(task_id, HUMAN), outstanding)


@pytest.mark.parametrize(('phase', 'number'), [('plan_permission', 1), ('cost_dispatch', 2)])
@pytest.mark.parametrize(('kind', 'reply', 'outstanding'), TWO_KINDS)
def test_d8_a_second_worker_at_the_dispatch_sends_nothing(detail, kind, reply, outstanding, phase, number):
    owner = detail(broad(), reply, kind=kind, limits=ELEVEN)
    task_id, seen, other = owner.submit(), [], []

    def observe(current):
        # The first worker holds the task directly before the commit of the phase. The other worker runs in this time.
        seen.append(current)
        if current == phase and seen.count(phase) == number:
            other.append(pool.submit(owner.work, task_id).result(60))
    with ThreadPoolExecutor(1) as pool:
        done = owner.work(task_id, before_commit=observe)
    assert [(found['outcome'], result(found, 2)[0]) for found in other] == [(None, 'selected')]
    sent_once(owner, done, outstanding)


# --- AC15: the credential of the new kinds ---

@pytest.mark.parametrize('key', ['', '  ', 'a\r\nb', 'é', 'x' * 4097])
def test_e191_a_credential_that_is_not_usable_stops_before_the_dispatch(detail, key):
    owner = detail(broad())
    done = owner.run(options={'live': replace(LIVE, profile_api_key=key)})
    assert result(done, 2) == ('stopped', 'live_discovery_credentials_required', 'capability_unavailable')
    assert len(owner.calls) == 1 and query(owner, "SELECT count(*) AS n FROM cost_operations WHERE request_id LIKE '%%:detail:%%'") == [{'n': 0}]


@pytest.mark.parametrize(('key', 'sent'), [(None, 'dummy-secret'), ('profile-key', 'profile-key'), ('x' * 4096, 'x' * 4096)])
def test_e191_the_profile_key_comes_before_the_keyword_key(detail, key, sent):
    owner = detail(broad(), PM)
    assert result(owner.run(options={'live': replace(LIVE, profile_api_key=key)}), 2) == COMPLETED
    assert owner.calls[1].get_header('Authorization') == f'Bearer {sent}'


@pytest.mark.parametrize('change', [{'enabled': False}, {'operation_authorized': False}, {'source_use_authorized': False}, {'api_key': None}])
def test_e150_a_missing_permission_makes_no_detail_request(detail, change):
    owner = detail(broad())
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_selection'))
    done = owner.work(task_id, live=replace(LIVE, **change, profile_supplementation_authorized=False))
    assert len(owner.calls) == 1 and result(done, 2)[0] in {'stopped', 'planned'}


def test_e150_no_permission_stops_the_step(detail):
    owner = detail(broad())
    done = owner.run(options={'live': replace(LIVE, profile_supplementation_authorized=False)})
    assert result(done, 2) == ('stopped', 'profile_supplementation_authorization_required', 'policy_denied')
    assert (len(owner.calls), done['outcome']) == (1, 'usable_update')


# --- AC2 and AC17: versions and the nickname step ---

def test_e197_an_approval_under_another_version_does_not_run(detail, monkeypatch):
    owner = detail(broad(), PM, broad(1235), broad(1236), PM)
    first = owner.run('one')
    second = owner.submit('two', native_id='9876')
    new = 'supplementary-detail-v2'
    monkeypatch.setitem(policies.DETAIL_NAMES, new, {'profile_metrics': METRICS[:3]})
    monkeypatch.setattr(policies, 'INSTALLED_DETAILS', frozenset({(new, 'profile_metrics', ROUTE)}))
    done = owner.work(second)
    # The retained support of task one comes first in the order of the checks.
    assert result(done, 2)[1] in {'capability_unavailable', 'field_already_supported'} and len(owner.calls) == 3
    stored = support_of(owner.tasks.read(first['task_id'], HUMAN))
    assert (stored['state'], [item['name'] for item in stored['fields']]) == ('recorded', list(METRICS))


def test_e197_a_new_version_requests_its_own_names(detail, monkeypatch):
    new = 'supplementary-detail-v2'
    owner = detail(broad(), broad(1235), PM)
    old = owner.submit('old')
    monkeypatch.setitem(policies.DETAIL_NAMES, new, {'profile_metrics': METRICS[:3]})
    monkeypatch.setattr(policies, 'INSTALLED_DETAILS', frozenset({(new, 'profile_metrics', ROUTE)}))
    assert result(owner.work(old), 2) == ('stopped', 'capability_unavailable', 'capability_unavailable') and len(owner.calls) == 1
    owner.configure('profile_metrics', version=new)
    done = owner.run('new')
    assert (result(done, 2), [item['name'] for item in support_of(done)['fields']]) == (COMPLETED, list(METRICS[:3]))
    assert owner.body(2)['custom_output_fields'] == 'id|account_id|url|followers|following|likes'


def retire(monkeypatch):
    """Install only the version 2 of the two new kinds."""
    new = 'supplementary-detail-v2'
    monkeypatch.setitem(policies.DETAIL_NAMES, new, {'profile_metrics': METRICS[:3], 'post_history': POSTS[:4]})
    monkeypatch.setattr(policies, 'INSTALLED_DETAILS', frozenset({(new, 'profile_metrics', ROUTE), (new, 'post_history', ROUTE)}))


KINDS = [('profile_metrics', PM, '2'), ('post_history', ph(10), '11'), ('nickname', (200, [profile()]), '2')]


def of_kind(detail, kind, reply):
    changes = {'version': 'missing-nickname-v1', 'route': 'brightdata-tiktok-profile'} if kind == 'nickname' else {}
    return detail(broad(), reply, kind=kind, limits=ELEVEN, **changes)


@pytest.mark.parametrize('ceiling', [None, '1'], ids=['allowance', 'no allowance'])
@pytest.mark.parametrize(('kind', 'reply', '_'), KINDS)
def test_e197_a_selected_step_of_a_retired_version_makes_no_request(detail, monkeypatch, kind, reply, _, ceiling):
    owner = of_kind(detail, kind, reply)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_permission'))
    assert query(owner, 'SELECT state FROM acquisition_plan_steps WHERE number=2') == [{'state': 'selected'}] and len(owner.calls) == 1
    retire(monkeypatch)
    if ceiling:
        owner.ceiling(ceiling)
    done = owner.work(task_id)
    assert result(done, 2) == ('stopped', 'capability_unavailable', 'capability_unavailable')
    assert (len(owner.calls), owner.outstanding(), done['outcome'], done['failure'], support_of(done)) == (1, '1', 'usable_update', None, None)


@pytest.mark.parametrize(('kind', 'reply', 'outstanding'), KINDS)
def test_e93_e197_a_dispatched_step_of_a_retired_version_stays_an_unknown_response(detail, monkeypatch, kind, reply, outstanding):
    owner = of_kind(detail, kind, reply)
    task_id = owner.submit()
    with pytest.raises(Interrupted):
        owner.work(task_id, before_commit=interrupt('plan_decision', 2))
    assert (len(owner.calls), owner.outstanding()) == (2, outstanding)
    retire(monkeypatch)
    done = owner.work(task_id)
    assert result(done, 2) == ('stopped', 'cost_operation_in_flight_or_uncertain', 'response_unknown')
    assert (len(owner.calls), owner.outstanding(), done['outcome'], done['failure'], support_of(done)) == (2, outstanding, 'usable_update', None, None)


def test_e62_e171_e196_the_nickname_step_does_not_change(detail):
    owner = detail(broad(), (200, [profile()]))
    owner.configure('nickname', version=VERSION)
    done = owner.run()
    assert result(done, 2) == COMPLETED and owner.body(1) == {'input': [{'url': URL}], 'limit_per_input': 1,
                                                               'custom_output_fields': 'id|account_id|url|nickname'}
    assert support_of(done) == {'state': 'recorded', 'requested': 1, 'returned': 1, 'records': 1, 'fields': counts(['nickname'], 1), 'unresolved': [],
                                'unsupported': ['account_equivalence_unestablished', 'biography', 'profile_metrics']}
    assert step(done, 2)['earlier_unknown'] is None
    operation, = query(owner, "SELECT request_id,method FROM cost_operations WHERE method='brightdata-profile-nickname-http-v1'")
    assert operation['request_id'].startswith(f'task:{done["task_id"]}:profile:') and owner.outstanding() == '2'


def test_e27_no_row_and_no_text_holds_the_credential(detail, caplog):
    caplog.set_level('DEBUG')
    owner = detail(broad(), (202, {'snapshot_id': 'sd_hidden1'}), broad(1235), PM)
    done = [owner.run(name, options={'live': replace(LIVE, profile_api_key='profile-dummy-key')}) for name in ('one', 'two')]
    tables = [row['name'] for row in query(owner, "SELECT table_name AS name FROM information_schema.tables WHERE table_schema=current_schema()")]
    stored = json.dumps([rows(owner, table) for table in tables], default=str) + json.dumps(done, default=str) + caplog.text
    assert {'ingestion_runs', 'cost_operations', 'acquisition_plan_steps', 'task_progress_events'} <= set(tables)
    assert not [text for text in ('profile-dummy-key', 'dummy-secret', 'sd_hidden1') if text in stored]


def test_e202_a_provider_row_does_not_change_the_policy(detail):
    owner = detail(broad(field='post_history', route='x', supplementation_policy={'field': 'post_history'}), PM)
    task_id = owner.submit()
    before = owner.tasks.read(task_id, HUMAN)['scope']
    done = owner.work(task_id)
    assert (done['scope'], result(done, 2)) == (before, COMPLETED) and done['scope']['supplementation_policy']['field'] == 'profile_metrics'


