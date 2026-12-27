"""S11 on the live keyword route: one ranked record, omissions, gates and recorded schedule authority (AC7-AC10)."""

from dataclasses import replace
from datetime import datetime, timedelta, UTC
import json

import pytest

from smi_ingestion.adapters import capabilities
from smi_ingestion.contracts import RunLimits
from smi_tasks import AcquisitionTasks, OfflineRoute, OfflineTaskWorker, TaskAuthority
from smi_tasks.discovery import SelectionPolicy
from smi_tasks.schedules import ScheduledDiscovery
from test_keyword_discovery import approved_task
from test_live_discovery import enabled, http_boundary, live_costs, live_setup, post
from test_schedules import Clock, config
from test_tasks import HUMAN, WORKER


POLICY = {'version': 'pilot-selection-1', 'method': 'bounded-recency-engagement-v1', 'recency_rule': 'published_at_desc',
          'recency_bucket_days': 1, 'engagement_rule': 'route_primary_metric_desc', 'trend_baseline': 'none',
          'unknown_disposition': 'after_known'}
POLICY_DIGEST = '886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a'


def live(stack, tmp_path, *, limits=None, policy=POLICY):
    tasks, evidence = live_setup(stack, tmp_path)
    route = replace(tasks.route, selection=SelectionPolicy(**policy) if policy else None, **({'limits': limits} if limits else {}))
    return AcquisitionTasks(tasks.db, route=route, authority=tasks.authority, live_discovery_enabled=True), evidence


def observations(tasks, task_id):
    run_id = tasks.read(task_id, HUMAN)['attempts'][0]['run_id']
    with tasks.db.connect() as connection:
        return [row['c'] for row in connection.execute('SELECT coverage AS c FROM source_observations WHERE run_id=%s ORDER BY item_index',
                                                         (run_id,)).fetchall()]


@pytest.mark.parametrize('max_records', [1, 10, 100])
def test_r9_policy_never_raises_the_live_request_size(stack, tmp_path, monkeypatch, max_records):
    tasks, evidence = live(stack, tmp_path, limits=RunLimits(max_requests=10, max_pages=max_records, max_records=max_records))
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [(200, [post()])])
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(approved_task(tasks), WORKER)
    assert done['outcome'] == 'usable_update'
    assert len(requests) == 1
    assert json.loads(requests[0].data) == {'input': [{'search_keyword': 'sunscreen review', 'num_of_posts': 1}], 'limit_per_input': 1}


def test_ac7_live_record_gets_rank_one_and_rank_inputs(stack, tmp_path, monkeypatch):
    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    http_boundary(monkeypatch, [(200, [post()])])
    task_id = approved_task(tasks)
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(task_id, WORKER)
    discovery = observations(tasks, task_id)[0]['discovery']
    assert discovery['selection_rank'] == 1 and discovery['priority'] == 'selection_policy'
    assert discovery['selection_policy']['policy_digest'] == POLICY_DIGEST
    assert discovery['rank_inputs'] == {'published_at': '2026-10-03T00:00:00+00:00', 'recency_bucket': 20729,
                                        'engagement': {'metric': 'brightdata.tiktok.play_count.v1', 'value': 42},
                                        'trend': 'unknown_no_supported_baseline', 'unknowns': []}
    assert done['selection'] == {'status': 'recorded', 'policy': POLICY, 'capability': capabilities.pin('brightdata-tiktok-keyword'),
                                 'ranked_count': 1, 'omissions': []}


def test_r87_out_of_window_live_record_keeps_history_but_gets_no_rank(stack, tmp_path, monkeypatch):
    tasks, evidence = live(stack, tmp_path)
    costs = live_costs(tasks)
    requests = http_boundary(monkeypatch, [(200, [post(create_time='2026-11-20T00:00:00Z')])])
    task_id = approved_task(tasks)
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(task_id, WORKER)
    covers = observations(tasks, task_id)
    assert len(covers) == 1 and len(requests) == 1
    assert covers[0]['discovery']['selection_status'] == 'outside_scope'
    assert not {'selection_rank', 'rank_inputs', 'selection_policy'} & set(covers[0]['discovery'])
    assert costs.list(HUMAN, task_id=task_id)
    assert done['selection']['omissions'] == [{'source_position': 1, 'reason': 'outside_query_scope'}]
    assert done['selection']['ranked_count'] == 0


@pytest.mark.parametrize('terminal', ['failed', 'canceled'])
def test_r88_terminal_snapshot_has_no_rank_and_no_omission(stack, tmp_path, monkeypatch, terminal):
    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    at = [datetime(2026, 10, 23, 4, 0, tzinfo=UTC)]
    http_boundary(monkeypatch, [(202, {'snapshot_id': 'sd_delayed'}, {'Retry-After': '30'}),
                                (200, {'snapshot_id': 'sd_delayed', 'dataset_id': 'gd_lu702nij2f790tmv9h', 'status': terminal})])
    task_id = approved_task(tasks)

    def worker():
        return OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled(), clock=lambda: at[0]).run_one(task_id, WORKER)
    worker()
    at[0] += timedelta(seconds=30)
    failed = worker()
    assert failed['failure'] == {'phase': 'collection', 'code': 'provider_snapshot_' + terminal}
    assert all('discovery' not in cover for cover in observations(tasks, task_id))
    assert (failed['selection']['ranked_count'], failed['selection']['omissions']) == (0, [])


def test_r72_waiting_live_task_before_its_first_collect_is_not_started(stack, tmp_path, monkeypatch):
    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    http_boundary(monkeypatch, [(202, {'snapshot_id': 'sd_wait'}, {'Retry-After': '30'})])
    task_id = approved_task(tasks)
    waiting = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(task_id, WORKER)
    assert waiting['progress']['code'] == 'provider_pending'
    assert waiting['selection'] == {'status': 'not_started', 'policy': POLICY, 'capability': capabilities.pin('brightdata-tiktok-keyword'),
                                    'ranked_count': 0, 'omissions': []}


def test_r69_removed_source_use_permission_waits_without_http(stack, tmp_path, monkeypatch):
    from smi_tasks import LiveDiscoveryConfig

    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [])
    task_id = approved_task(tasks)
    withdrawn = LiveDiscoveryConfig(enabled=True, operation_authorized=True, source_use_authorized=False, api_key='dummy-secret')
    waiting = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=withdrawn).run_one(task_id, WORKER)
    assert waiting['outcome'] is None and waiting['status'] == 'waiting'
    assert waiting['progress']['reason'] == 'live_source_use_authorization_required'
    assert requests == []


@pytest.fixture
def installed_entry(monkeypatch):
    def change(route, **changes):
        monkeypatch.setitem(capabilities._BY_ID, route, capabilities.replace_entry(capabilities.entry(route), **changes))
    return change


def test_r82_changed_capability_wins_over_a_disabled_live_switch_before_dispatch(stack, tmp_path, monkeypatch, installed_entry):
    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [])
    task_id = approved_task(tasks)
    installed_entry('brightdata-tiktok-keyword', metrics=('brightdata.tiktok.play_count.v1',))
    failed = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert failed['outcome'] == 'failure' and failed['status'] == 'failed'
    assert failed['failure'] == {'phase': 'collection', 'code': 'source_capability_changed'}
    assert requests == []


def test_r81_dispatched_live_task_is_not_rechecked_and_waits_on_the_switch(stack, tmp_path, monkeypatch, installed_entry):
    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [(202, {'snapshot_id': 'sd_wait'}, {'Retry-After': '30'})])
    task_id = approved_task(tasks)
    first = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(task_id, WORKER)
    assert first['progress']['code'] == 'provider_pending'
    installed_entry('brightdata-tiktok-keyword', metrics=('brightdata.tiktok.play_count.v1',))
    waiting = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert waiting['outcome'] is None
    assert waiting['progress']['reason'] == 'live_discovery_disabled'
    assert len(requests) == 1


def test_r67_unknown_live_capture_records_publication_time_but_never_fresh(stack, tmp_path, monkeypatch):
    from smi_tasks import DiscoveryPolicy

    tasks, evidence = live(stack, tmp_path)
    tasks = AcquisitionTasks(tasks.db, route=replace(tasks.route, discovery_policy=DiscoveryPolicy(86400)),
                             authority=tasks.authority, live_discovery_enabled=True)
    live_costs(tasks)
    http_boundary(monkeypatch, [(200, [post()]), (200, [post()])])
    worker = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled())
    first = approved_task(tasks, request_id='first')
    assert worker.run_one(first, WORKER)['outcome'] == 'usable_update'
    assert observations(tasks, first)[0]['discovery']['rank_inputs']['published_at'] == '2026-10-03T00:00:00+00:00'
    second = approved_task(tasks, request_id='second')
    repeated = worker.run_one(second, WORKER)
    assert repeated['discovery_history']['reason'] == 'capture_time_unknown'
    assert repeated['discovery_history']['decision'] == 'retrieve'


def live_owner(stack, tmp_path, policy):
    tasks, evidence = live(stack, tmp_path, policy=policy)
    tasks = AcquisitionTasks(tasks.db, route=tasks.route, live_discovery_enabled=True,
                             authority=TaskAuthority(schedule_operators=frozenset({HUMAN.actor_id}),
                                                     schedule_automations=frozenset({WORKER.actor_id})))
    owner = ScheduledDiscovery(tasks, clock=Clock())
    owner.migrate()
    return owner, tasks, evidence


def activate_before_s11(owner, monkeypatch):
    """Record live authority exactly as the base commit did: no capability pin and no selection policy."""
    installed = OfflineRoute.discovery_configuration

    def base_commit_configuration(self, manifest):
        result = installed(self, manifest)
        result.pop('capability', None)
        result.pop('selection_policy', None)
        return result
    with monkeypatch.context() as patch:
        patch.setattr(OfflineRoute, 'discovery_configuration', base_commit_configuration)
        saved = owner.configure(config(), HUMAN, expected_version=0, live=True)
    assert 'capability' not in saved['configurations'][0]['route_authority']
    return saved


def test_r78_legacy_live_schedule_keeps_source_order_after_a_policy_is_added(stack, tmp_path, monkeypatch):
    owner, tasks, evidence = live_owner(stack, tmp_path, None)
    live_costs(tasks)
    http_boundary(monkeypatch, [(200, [post()])])
    activate_before_s11(owner, monkeypatch)
    tasks.route = replace(tasks.route, selection=SelectionPolicy(**POLICY))
    occurrence = owner.tick(WORKER)['created_occurrences'][0]
    assert occurrence.get('task_id'), occurrence
    task = tasks.read(occurrence['task_id'], HUMAN)
    assert task['scope']['capability']['entry_digest'] == capabilities.BASELINE_DIGESTS['brightdata-tiktok-keyword']
    assert 'selection_policy' not in task['scope']
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(task['task_id'], WORKER)
    assert done['outcome'] == 'usable_update'
    assert observations(tasks, task['task_id'])[0]['discovery'].get('priority', 'source_response_order') != 'selection_policy'
    assert done['selection'] == {'status': 'source_response_order', 'capability': task['scope']['capability']}


def test_r80_legacy_live_schedule_is_refused_after_a_material_registry_change(stack, tmp_path, monkeypatch, installed_entry):
    owner, tasks, evidence = live_owner(stack, tmp_path, None)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [])
    activate_before_s11(owner, monkeypatch)
    installed_entry('brightdata-tiktok-keyword', limits=(('records_per_request', 2),))
    refused = owner.tick(WORKER)['created_occurrences'][0]
    assert refused['reason'] == 'live_schedule_route_configuration_changed'
    assert tasks.list(HUMAN) == [] and requests == []


def test_r79_live_schedule_activated_after_s11_pins_and_dispatches_by_its_policy(stack, tmp_path, monkeypatch):
    owner, tasks, evidence = live_owner(stack, tmp_path, POLICY)
    live_costs(tasks)
    http_boundary(monkeypatch, [(200, [post()])])
    saved = owner.configure(config(), HUMAN, expected_version=0, live=True)
    authority = saved['configurations'][0]['route_authority']
    assert authority['capability'] == capabilities.pin('brightdata-tiktok-keyword')
    assert authority['selection_policy'] == POLICY
    occurrence = owner.tick(WORKER)['created_occurrences'][0]
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(occurrence['task_id'], WORKER)
    assert done['outcome'] == 'usable_update'
    assert observations(tasks, occurrence['task_id'])[0]['discovery']['selection_rank'] == 1


def test_r79_a_removed_policy_after_activation_is_a_changed_route_configuration(stack, tmp_path, monkeypatch):
    owner, tasks, evidence = live_owner(stack, tmp_path, POLICY)
    live_costs(tasks)
    http_boundary(monkeypatch, [])
    owner.configure(config(), HUMAN, expected_version=0, live=True)
    tasks.route = replace(tasks.route, selection=None)
    assert owner.tick(WORKER)['created_occurrences'][0]['reason'] == 'live_schedule_route_configuration_changed'


def test_r79_a_policy_added_after_post_s11_activation_is_a_changed_route_configuration(stack, tmp_path, monkeypatch):
    owner, tasks, evidence = live_owner(stack, tmp_path, None)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [])
    owner.configure(config(), HUMAN, expected_version=0, live=True)
    tasks.route = replace(tasks.route, selection=SelectionPolicy(**POLICY))
    assert owner.tick(WORKER)['created_occurrences'][0]['reason'] == 'live_schedule_route_configuration_changed'
    assert tasks.list(HUMAN) == []
    assert requests == []


@pytest.mark.parametrize('value', ['5', 'true', '1.5', '"text"', '[1]'])
def test_scalar_recorded_route_authority_is_a_refused_occurrence(stack, tmp_path, monkeypatch, value):
    owner, tasks, evidence = live_owner(stack, tmp_path, POLICY)
    live_costs(tasks)
    http_boundary(monkeypatch, [])
    owner.configure(config(), HUMAN, expected_version=0, live=True)
    with tasks.db.connect() as connection:
        connection.execute('UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb', (value,))
    created = owner.tick(WORKER)['created_occurrences']
    assert [(o['status'], o['reason']) for o in created] == [('refused', 'live_schedule_route_configuration_changed')]
    assert tasks.list(HUMAN) == []


def test_r29_extreme_offset_live_publication_time_ends_terminally(stack, tmp_path, monkeypatch):
    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    requests = http_boundary(monkeypatch, [(200, [post(description=None, create_time='0001-01-01T00:00:00+14:00')])])
    task_id = approved_task(tasks)
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=enabled()).run_one(task_id, WORKER)
    # The same terminal outcome as the route without a policy: the one record is unassessable.
    assert (done['status'], done['failure']) == ('failed', {'phase': 'ingestion', 'code': 'discovery_selection_unassessable'})
    assert len(requests) == 1


def supplemented(stack, tmp_path):
    from test_supplementation import configured
    tasks, evidence, _ = configured(stack, tmp_path)
    route = replace(tasks.route, selection=SelectionPolicy(**POLICY))
    return AcquisitionTasks(tasks.db, route=route, authority=tasks.authority, live_discovery_enabled=True), evidence


def test_ac8_supplemented_live_task_keeps_its_checkpoint_selection(stack, tmp_path, monkeypatch):
    from smi_ingestion.support import IngestedEvidence
    from test_keyword_discovery import proposal
    from test_supplementation import boundary, profile, target

    tasks, evidence = supplemented(stack, tmp_path)
    boundary(monkeypatch, [(200, [post()]), (200, [profile()])])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=replace(enabled(), profile_supplementation_authorized=True)).run_one(task_id, WORKER)
    assert done['plan']['steps'][1]['reason'] == 'field_observed'
    assert (done['selection']['status'], done['selection']['ranked_count'], done['selection']['omissions']) == ('recorded', 1, [])
    assert IngestedEvidence(tasks.db).run_selection(done['attempts'][0]['run_id'], HUMAN)['ranked'] == [1]


def test_ac8_supplemented_out_of_window_live_task_keeps_its_omission(stack, tmp_path, monkeypatch):
    from test_keyword_discovery import proposal
    from test_supplementation import boundary, target

    tasks, evidence = supplemented(stack, tmp_path)
    boundary(monkeypatch, [(200, [post(create_time='2026-11-20T00:00:00Z')])])
    task_id = approved_task(tasks, proposal(profile_supplement=target()))
    done = OfflineTaskWorker(tasks.db, evidence.root, live_discovery=replace(enabled(), profile_supplementation_authorized=True)).run_one(task_id, WORKER)
    assert done['plan']['steps'][1]['decision'] == 'stop'
    assert (done['selection']['status'], done['selection']['ranked_count'], done['selection']['omissions']) == (
        'recorded', 0, [{'source_position': 1, 'reason': 'outside_query_scope'}])


def test_first_live_evidence_save_failure_keeps_the_ranked_selection(stack, tmp_path, monkeypatch):
    tasks, evidence = live(stack, tmp_path)
    live_costs(tasks)
    http_boundary(monkeypatch, [(200, [post()])])
    task_id = approved_task(tasks)
    done = OfflineTaskWorker(tasks.db, None, live_discovery=enabled()).run_one(task_id, WORKER)
    assert done['failure']['code'] == 'payload_storage_unconfigured'
    assert (done['selection']['status'], done['selection']['ranked_count'], done['selection']['omissions']) == (
        'recorded', 1, [{'source_position': 1, 'reason': 'not_collected_run_failed'}])
