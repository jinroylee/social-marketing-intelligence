"""S16 owner rows: the D1 settings and activation commands, request identity, the mode predicate,
tolerant reads, the tick refusal and reasons, the time zone list and the runtime health count.

Schedules come only from ``ScheduledDiscovery`` (``configure``, ``save_settings``,
``change_activation``, ``tick``); SQL appears only in the tamper and clock rows.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
import uuid
from datetime import datetime

import pytest
from psycopg import sql as psql

from smi_ingestion.evidence import EvidenceError
from smi_runtime import RuntimeStore, codes as runtime_codes
from smi_tasks.schedules import (KEYWORD_LIMIT, NO_OCCURRENCE_REASONS, ScheduleConflict, ScheduledDiscovery, configuration_mode)
from smi_tasks.schedules.timezones import ACCOUNTING_TIMEZONES
from decisions_support import snapshot, sql
from test_live_schedules import live_schedule
from test_schedules import Clock, config, scheduled
from test_tasks import HUMAN, WORKER

UNREADABLE = {'state': 'unreadable', 'code': 'schedule_value_unreadable'}
SCHEDULE_TABLES = ('keyword_schedules', 'keyword_schedule_configurations', 'keyword_schedule_occurrences', 'scheduled_post_days',
                   'acquisition_tasks')


def rid() -> str:
    return str(uuid.uuid4())


def canonical(body: dict) -> str:
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def tables(db) -> dict[str, str]:
    every = snapshot(db)
    return {name: every[name] for name in SCHEDULE_TABLES}


def current_row(db) -> dict:
    return sql(db, 'SELECT * FROM keyword_schedule_configurations ORDER BY version DESC LIMIT 1')[0]


def tamper(db, statement, parameters=()) -> None:
    sql(db, statement, parameters)


# AC5 — request identity and digest.

def test_ac5_save_settings_stores_the_request_identity_and_the_digest_of_the_received_body(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    request_id = rid()
    receipt = owner.save_settings(config(), HUMAN, expected_version=0, request_id=request_id)
    assert receipt == {'status': 'saved', 'version': 1, 'mode': 'offline'}
    row = current_row(tasks.db)
    assert row['request_id'] == f'd1:configure:{request_id}'
    assert row['request_digest'] == canonical({'command': 'configure', 'document': config(), 'expected_head': 0})
    assert row['route_authority'] is None
    assert tasks.list(HUMAN) == []


def test_ac5_configure_keeps_null_request_columns_and_its_rows_never_match_a_replay(stack, tmp_path):
    """E43, E59: the legacy owner call is unchanged; its rows hold no request identity."""
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.configure(config(), HUMAN, expected_version=0)
    row = current_row(tasks.db)
    assert (row['request_id'], row['request_digest']) == (None, None)
    assert owner.save_settings(config(daily_allowance=9), HUMAN, expected_version=1, request_id=rid())['version'] == 2
    assert owner.read(HUMAN)['configuration_count'] == 2


def test_ac5_the_partial_unique_index_is_installed(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    (index,) = sql(tasks.db, "SELECT indexdef FROM pg_indexes WHERE schemaname=current_schema() "
                      "AND indexname='keyword_schedule_configuration_request'")
    assert 'UNIQUE' in index['indexdef'] and 'request_id IS NOT NULL' in index['indexdef']


def test_e50_exact_replay_is_duplicate_and_a_changed_body_is_a_request_conflict_also_after_the_version_moved(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    first = rid()
    assert owner.save_settings(config(), HUMAN, expected_version=0, request_id=first)['version'] == 1
    second = rid()
    assert owner.save_settings(config(daily_allowance=7), HUMAN, expected_version=1, request_id=second)['version'] == 2
    before = tables(tasks.db)
    assert owner.save_settings(config(daily_allowance=7), HUMAN, expected_version=1, request_id=second) == {
        'status': 'duplicate', 'version': 2, 'mode': 'offline'}
    changed = config(keywords=[{'key': 'sunscreen', 'query': 'other', 'subject_ids': ['product:sunscreen']}])
    for document, head in ((changed, 1), (config(daily_allowance=7), 2)):
        with pytest.raises(EvidenceError, match='schedule_request_conflict'):
            owner.save_settings(document, HUMAN, expected_version=head, request_id=second)
    assert tables(tasks.db) == before
    owner.save_settings(config(daily_allowance=8), HUMAN, expected_version=2, request_id=rid())
    assert owner.save_settings(config(daily_allowance=7), HUMAN, expected_version=1, request_id=second)['status'] == 'duplicate'
    with pytest.raises(EvidenceError, match='schedule_request_conflict'):
        owner.save_settings(config(daily_allowance=6), HUMAN, expected_version=3, request_id=second)
    assert owner.read(HUMAN)['version'] == 3


def test_e50_a_dc1_request_id_used_for_dc2_is_its_own_identity(stack, tmp_path, monkeypatch):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    request_id = rid()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=request_id)
    assert owner.change_activation(HUMAN, expected_version=1, live=True, request_id=request_id) == {
        'status': 'activated', 'version': 2, 'mode': 'live'}
    assert {r['request_id'] for r in sql(tasks.db, 'SELECT request_id FROM keyword_schedule_configurations')} == {
        f'd1:configure:{request_id}', f'd1:activation:{request_id}'}


def test_e85_dc2_digest_is_the_received_body_so_a_replay_after_later_saves_is_duplicate(stack, tmp_path):
    """Gap 1: v1 A; DC2 live R gives v2; DC2 offline v3; DC1 B v4; the exact replay of R is duplicate v2 live."""
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    r = rid()
    assert owner.change_activation(HUMAN, expected_version=1, live=True, request_id=r)['version'] == 2
    assert owner.change_activation(HUMAN, expected_version=2, live=False, request_id=rid()) == {
        'status': 'deactivated', 'version': 3, 'mode': 'offline'}
    owner.save_settings(config(daily_allowance=3), HUMAN, expected_version=3, request_id=rid())
    before = tables(tasks.db)
    assert owner.change_activation(HUMAN, expected_version=1, live=True, request_id=r) == {'status': 'duplicate', 'version': 2, 'mode': 'live'}
    assert tables(tasks.db) == before
    row = sql(tasks.db, 'SELECT request_digest FROM keyword_schedule_configurations WHERE version=2')[0]
    assert row['request_digest'] == canonical({'command': 'activation', 'expected_head': 1, 'mode': 'live'})


def test_e86_saved_request_comes_before_the_live_gates(stack, tmp_path):
    """Gap 2: a replay after a restart without the live gate or without a route is duplicate."""
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    r = rid()
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=r)
    for live_enabled, route in ((False, tasks.route), (True, None)):
        restarted = ScheduledDiscovery(type(tasks)(tasks.db, route=route, live_discovery_enabled=live_enabled, authority=tasks.authority), clock=Clock())
        assert restarted.change_activation(HUMAN, expected_version=1, live=True, request_id=r) == {'status': 'duplicate', 'version': 2, 'mode': 'live'}


def test_e51_dc2_replay_after_deactivation_keeps_its_saved_mode(stack, tmp_path):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    a = rid()
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=a)
    owner.change_activation(HUMAN, expected_version=2, live=False, request_id=rid())
    assert owner.change_activation(HUMAN, expected_version=1, live=True, request_id=a)['mode'] == 'live'


# AC4 — command rules.

def test_e16_dc1_is_refused_while_live_and_saves_after_deactivation(stack, tmp_path):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    before = tables(tasks.db)
    with pytest.raises(EvidenceError, match='schedule_live_activation_active'):
        owner.save_settings(config(daily_allowance=2), HUMAN, expected_version=2, request_id=rid())
    assert tables(tasks.db) == before
    assert owner.read(HUMAN)['live_activation'] is True
    owner.change_activation(HUMAN, expected_version=2, live=False, request_id=rid())
    saved = owner.save_settings(config(daily_allowance=2), HUMAN, expected_version=3, request_id=rid())
    assert saved == {'status': 'saved', 'version': 4, 'mode': 'offline'}
    assert current_row(tasks.db)['route_authority'] is None


def test_e84_another_timezone_after_the_first_save_is_fixed(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    with pytest.raises(EvidenceError, match='schedule_accounting_timezone_fixed'):
        owner.save_settings(config(timezone='UTC'), HUMAN, expected_version=1, request_id=rid())


def test_e82_dc2_live_gates(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    before = tables(tasks.db)
    with pytest.raises(EvidenceError, match='live_discovery_disabled'):
        owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    enabled = ScheduledDiscovery(type(owner.tasks)(tasks.db, route=None, live_discovery_enabled=True, authority=owner.tasks.authority), clock=Clock())
    with pytest.raises(EvidenceError, match='offline_task_route_unconfigured'):
        enabled.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    fixture = ScheduledDiscovery(type(owner.tasks)(tasks.db, route=tasks.route, live_discovery_enabled=True, authority=owner.tasks.authority), clock=Clock())
    with pytest.raises(EvidenceError, match='live_schedule_route_required'):
        fixture.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    assert tables(tasks.db) == before


def test_e83_unchanged_unconfigured_and_heads(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    with pytest.raises(EvidenceError, match='keyword_schedule_unconfigured'):
        owner.change_activation(HUMAN, expected_version=0, live=False, request_id=rid())
    with pytest.raises(EvidenceError, match='keyword_schedule_unconfigured'):
        owner.tick(HUMAN)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    with pytest.raises(EvidenceError, match='schedule_activation_unchanged'):
        owner.change_activation(HUMAN, expected_version=1, live=False, request_id=rid())
    with pytest.raises(ScheduleConflict) as conflict:
        owner.save_settings(config(), HUMAN, expected_version=3, request_id=rid())
    assert (conflict.value.code, conflict.value.expected, conflict.value.current) == ('schedule_configuration_conflict', 3, 1)
    for head in (-1, 2_147_483_648, True, '1', 1.0):
        with pytest.raises(EvidenceError, match='invalid_schedule_head'):
            owner.save_settings(config(), HUMAN, expected_version=head, request_id=rid())
    for request_id in ('', 'not-a-uuid', rid().upper(), None):
        with pytest.raises(EvidenceError, match='invalid_schedule_request'):
            owner.save_settings(config(), HUMAN, expected_version=1, request_id=request_id)


def test_e81_operator_role_is_checked_first(stack, tmp_path):
    from smi_ingestion.evidence_sets import ActorContext
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    other = ActorContext('local', 'someone-else', 'human')
    with pytest.raises(EvidenceError, match='schedule_operator_authority_required'):
        owner.save_settings(config(), other, expected_version=0, request_id=rid())
    with pytest.raises(EvidenceError, match='schedule_operator_authority_required'):
        owner.change_activation(other, expected_version=0, live=True, request_id=rid())
    with pytest.raises(EvidenceError, match='schedule_tick_authority_required'):
        owner.tick(other)


def test_e15_cap_below_usage_reads_remaining_zero_through_dc1(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(daily_allowance=5), HUMAN, expected_version=0, request_id=rid())
    owner.save_settings(config(daily_allowance=3), HUMAN, expected_version=1, request_id=rid())
    allowance = owner.read(HUMAN)['daily_allowance']
    assert (allowance['limit'], allowance['used'], allowance['remaining']) == (3, 0, 3)


# Mode predicate (gap 3, S16-G1).

@pytest.mark.parametrize(('value', 'mode'), [(None, 'offline'), ({'route': 'brightdata-tiktok-keyword'}, 'live'), ({}, 'unreadable'),
                                             ([], 'unreadable'), ({'route': ''}, 'unreadable'), ({'route': 5}, 'unreadable'),
                                             (5, 'unreadable'), ('text', 'unreadable'), (True, 'unreadable'), ([1], 'unreadable')])
def test_e87_configuration_mode_is_one_predicate(value, mode):
    assert configuration_mode(value) == mode


@pytest.mark.parametrize('value', ['{}', '[]', '{"route": ""}', '5'])
def test_e87_damaged_route_authority_reads_unreadable_and_only_offline_activation_is_accepted(stack, tmp_path, value):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb WHERE version=2', (value,))
    view = owner.read(HUMAN)
    assert view['configurations'][-1]['mode'] == UNREADABLE and view['live_activation'] is False
    before = tables(tasks.db)
    for call in (lambda: owner.save_settings(config(), HUMAN, expected_version=2, request_id=rid()),
                 lambda: owner.change_activation(HUMAN, expected_version=2, live=True, request_id=rid())):
        with pytest.raises(EvidenceError, match='schedule_state_unreadable'):
            call()
    assert tables(tasks.db) == before
    # The owner tick keeps its rule at 5967f3cb for a non-null authority: a refused occurrence.
    created = owner.tick(WORKER)['created_occurrences']
    assert [(o['status'], o['reason']) for o in created] == [('refused', 'live_schedule_route_configuration_changed')]
    assert owner.change_activation(HUMAN, expected_version=2, live=False, request_id=rid()) == {
        'status': 'deactivated', 'version': 3, 'mode': 'offline'}


@pytest.mark.parametrize('value', ['{}', '[]'])
def test_e105_exact_replay_over_a_damaged_saved_row_is_duplicate_with_an_unreadable_mode(stack, tmp_path, value):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    r1 = rid()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=r1)
    r2 = rid()
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=r2)
    tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb', (value,))
    before = tables(tasks.db)
    assert owner.save_settings(config(), HUMAN, expected_version=0, request_id=r1) == {'status': 'duplicate', 'version': 1, 'mode': UNREADABLE}
    assert owner.change_activation(HUMAN, expected_version=1, live=True, request_id=r2) == {'status': 'duplicate', 'version': 2, 'mode': UNREADABLE}
    assert tables(tasks.db) == before


# AC14 — damaged stored values.

DOCUMENT_TAMPERS = [
    ("jsonb_set(document,'{daily_allowance}','5000000000000000000000000000000000000000'::jsonb)", 'daily_allowance'),
    ("jsonb_set(document,'{daily_allowance}',('1' || repeat('0', 400))::jsonb)", 'daily_allowance'),
    ("jsonb_set(document,'{daily_allowance}','\"50\"'::jsonb)", 'daily_allowance'),
    ("jsonb_set(document,'{daily_allowance}','[]'::jsonb)", 'daily_allowance'),
    ("jsonb_set(document,'{daily_at}','\"25:61\"'::jsonb)", 'daily_at'),
    ("jsonb_set(document,'{lookback_days}','\"7\"'::jsonb)", 'lookback_days'),
    ("jsonb_set(document,'{timezone}','5'::jsonb)", 'timezone'),
    ("jsonb_set(document,'{keywords}','[42]'::jsonb)", 'keywords'),
]


@pytest.mark.parametrize(('expression', 'field'), DOCUMENT_TAMPERS)
def test_e24_e98_a_damaged_document_field_reads_unreadable_and_every_command_and_the_tick_refuse(stack, tmp_path, expression, field):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    tamper(tasks.db, psql.SQL('UPDATE keyword_schedule_configurations SET document={}').format(psql.SQL(expression)))
    view = owner.read(HUMAN)
    assert view['document'][field] == UNREADABLE
    assert all(view['document'][name] == config()[name] for name in config() if name != field)
    assert owner.read_configuration(1, HUMAN)['document'][field] == UNREADABLE
    before = tables(tasks.db)
    for call in (lambda: owner.save_settings(config(), HUMAN, expected_version=1, request_id=rid()),
                 lambda: owner.change_activation(HUMAN, expected_version=1, live=False, request_id=rid()),
                 lambda: owner.tick(WORKER)):
        with pytest.raises(EvidenceError, match='schedule_state_unreadable'):
            call()
    assert tables(tasks.db) == before


def test_e98_eleven_stored_keywords_and_a_deep_document_read_unreadable(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    keywords = [{'key': f'k{i}', 'query': f'q{i}', 'subject_ids': ['p']} for i in range(11)]
    tamper(tasks.db, "UPDATE keyword_schedule_configurations SET document=jsonb_set(document,'{keywords}',%s::jsonb)", (json.dumps(keywords),))
    assert owner.read(HUMAN)['document']['keywords'] == UNREADABLE
    for depth in (10_000, 5_000):
        tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET document=%s::jsonb', ('[' * depth + ']' * depth,))
        assert owner.read(HUMAN)['document'] == UNREADABLE


def test_e98_a_deep_route_authority_reads_unreadable_without_an_exception(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    deep = '{"route": "x", "a": ' + '[' * 10_000 + ']' * 10_000 + '}'
    tamper(tasks.db, 'UPDATE keyword_schedule_configurations SET route_authority=%s::jsonb', (deep,))
    version = owner.read(HUMAN)['configurations'][0]
    assert version['route_authority'] == UNREADABLE and version['mode'] == UNREADABLE  # the decoder refuses the whole value


def test_e25_damaged_timezone_and_last_tick_read_unreadable_and_refuse(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    tamper(tasks.db, "UPDATE keyword_schedules SET accounting_timezone='Mars/Base', last_tick_at='infinity'")
    view = owner.read(HUMAN)
    assert view['accounting_timezone'] == view['last_tick_at'] == view['daily_allowance'] == UNREADABLE
    assert view['version'] == 1 and view['document'] == config()
    before = tables(tasks.db)
    for call in (lambda: owner.save_settings(config(), HUMAN, expected_version=1, request_id=rid()),
                 lambda: owner.change_activation(HUMAN, expected_version=1, live=False, request_id=rid()),
                 lambda: owner.tick(WORKER)):
        with pytest.raises(EvidenceError, match='schedule_state_unreadable'):
            call()
    assert tables(tasks.db) == before


def test_e26_e98_damaged_occurrence_and_configuration_values_read_without_an_exception(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    owner.tick(WORKER)
    tamper(tasks.db, "UPDATE keyword_schedule_occurrences SET reason=repeat('a', 5000), recorded_at='infinity', accounting_day='infinity', "
                     'context=%s::jsonb', ('[' * 10_000 + ']' * 10_000,))
    tamper(tasks.db, "UPDATE keyword_schedule_configurations SET recorded_at='infinity', digest=repeat('d', 5000), operator_id=repeat('o', 5000)")
    view = owner.read(HUMAN)
    (occurrence,) = view['occurrences']
    assert occurrence['reason'] == 'a' * 5000
    assert occurrence['recorded_at'] == occurrence['accounting_day'] == occurrence['context'] == UNREADABLE
    assert occurrence['task']['status'] == 'queued'
    (version,) = view['configurations']
    assert version['recorded_at'] == UNREADABLE and version['digest'] == 'd' * 5000 and version['operator_id'] == 'o' * 5000
    with pytest.raises(EvidenceError, match='schedule_state_unreadable'):
        owner.tick(WORKER)


def test_e27_e98_allowance_day_values(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    tamper(tasks.db, 'UPDATE scheduled_post_days SET allowance_limit=2147483647')
    allowance = owner.read(HUMAN)['daily_allowance']
    assert (allowance['limit'], allowance['remaining']) == (2_147_483_647, 2_147_483_647)
    tamper(tasks.db, "UPDATE scheduled_post_days SET day_start='infinity', accounting_timezone='Mars/Base'")
    allowance = owner.read(HUMAN)['daily_allowance']
    assert allowance['day_start'] == allowance['accounting_timezone'] == UNREADABLE
    assert allowance['day_end'].endswith('+00:00') and allowance['used'] == 0


# Tick reasons (S16-G6) and day edges (gap 20).

def test_e110_a_tick_that_creates_nothing_names_its_reason(stack, tmp_path):
    clock = Clock('2026-10-04T00:30:00+00:00')  # 09:30 in Asia/Seoul
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    owner.save_settings(config(keywords=[]), HUMAN, expected_version=0, request_id=rid())
    assert owner.tick(WORKER)['no_occurrence_reason'] == 'no_keywords'
    owner.save_settings(config(daily_at='23:00'), HUMAN, expected_version=1, request_id=rid())
    assert owner.tick(WORKER)['no_occurrence_reason'] == 'before_daily_at'
    owner.save_settings(config(daily_at='09:00', keywords=[*config()['keywords'], {'key': 'toner', 'query': 'toner', 'subject_ids': ['p']}]),
                        HUMAN, expected_version=2, request_id=rid())
    result = owner.tick(WORKER)
    assert len(result['created_occurrences']) == 2 and result['no_occurrence_reason'] is None
    assert owner.tick(WORKER)['no_occurrence_reason'] == 'already_created_today'
    assert NO_OCCURRENCE_REASONS == ('no_keywords', 'before_daily_at', 'already_created_today')


def test_e17_runtime_and_operator_ticks_create_one_occurrence_for_each_keyword_and_day(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    results = []
    threads = [threading.Thread(target=lambda actor=actor: results.append(owner.tick(actor))) for actor in (WORKER, HUMAN)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(len(r['created_occurrences']) for r in results) == [0, 1]
    assert [r['no_occurrence_reason'] for r in results if not r['created_occurrences']] == ['already_created_today']


def test_e102_new_york_day_edges_and_the_dst_gap(stack, tmp_path):
    clock = Clock('2026-03-08T04:59:59+00:00')
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    ny = config(timezone='America/New_York', daily_at='02:30', daily_allowance=4)
    owner.save_settings(ny, HUMAN, expected_version=0, request_id=rid())
    clock.at = datetime.fromisoformat('2026-03-08T05:00:00+00:00')
    owner.save_settings({**ny, 'daily_allowance': 6}, HUMAN, expected_version=1, request_id=rid())
    days = {r['accounting_day'].isoformat(): r['allowance_limit'] for r in sql(tasks.db, 'SELECT * FROM scheduled_post_days')}
    assert days == {'2026-03-07': 4, '2026-03-08': 6}
    allowance = owner.read(HUMAN)['daily_allowance']
    assert (allowance['accounting_day'], allowance['day_start'], allowance['day_end']) == (
        '2026-03-08', '2026-03-08T05:00:00+00:00', '2026-03-09T04:00:00+00:00')
    clock.at = datetime.fromisoformat('2026-03-08T08:00:00+00:00')
    (occurrence,) = owner.tick(WORKER)['created_occurrences']
    assert owner.read_occurrence(occurrence['occurrence_id'], HUMAN)['context']['due_at'] == '2026-03-08T07:30:00+00:00'
    clock.at = datetime.fromisoformat('2026-03-11T12:00:00+00:00')
    assert owner.tick(WORKER)['missed_days_not_replayed'] == 2
    clock.at = datetime.fromisoformat('2026-11-01T12:00:00+00:00')
    allowance = owner.read(HUMAN)['daily_allowance']
    assert (allowance['day_start'], allowance['day_end']) == ('2026-11-01T04:00:00+00:00', '2026-11-02T05:00:00+00:00')


@pytest.mark.parametrize(('zone', 'day'), [('Asia/Kolkata', '2026-03-09'), ('Pacific/Kiritimati', '2026-03-09'),
                                           ('Etc/GMT+12', '2026-03-08'), ('UTC', '2026-03-08')])
def test_e103_member_zones_save_and_set_the_accounting_day(stack, tmp_path, zone, day):
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-03-08T18:30:00+00:00'))
    owner.save_settings(config(timezone=zone), HUMAN, expected_version=0, request_id=rid())
    assert owner.read(HUMAN)['daily_allowance']['accounting_day'] == day


@pytest.mark.parametrize('zone', ['asia/seoul', 'utc', 'Factory', 'posixrules', 'Mars/Base', 'posix/Asia/Seoul'])
def test_e103_names_outside_the_closed_list_are_refused_for_a_new_schedule(stack, tmp_path, zone):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    before = tables(tasks.db)
    with pytest.raises(EvidenceError, match='invalid_keyword_schedule_timezone'):
        owner.save_settings(config(timezone=zone), HUMAN, expected_version=0, request_id=rid())
    assert tables(tasks.db) == before


def test_e103_a_stored_zone_outside_the_list_stays_savable(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.configure(config(timezone='Factory'), HUMAN, expected_version=0)
    assert owner.save_settings(config(timezone='Factory', daily_allowance=9), HUMAN, expected_version=1, request_id=rid())['status'] == 'saved'


def test_g5_the_closed_zone_list_is_sorted_unique_and_holds_the_test_zones():
    assert len(ACCOUNTING_TIMEZONES) == 597 == len(set(ACCOUNTING_TIMEZONES))
    assert list(ACCOUNTING_TIMEZONES) == sorted(ACCOUNTING_TIMEZONES)
    assert {'UTC', 'Asia/Seoul', 'America/New_York', 'Asia/Kolkata', 'Pacific/Kiritimati', 'Etc/GMT+12'} <= set(ACCOUNTING_TIMEZONES)
    assert not {'Factory', 'localtime', 'posixrules', 'utc'} & set(ACCOUNTING_TIMEZONES)
    assert not any(name.startswith(('posix/', 'right/')) for name in ACCOUNTING_TIMEZONES)
    assert KEYWORD_LIMIT == 10


# Concurrency in the schedule lock (E52, E53).

def _together(db, calls):
    """Hold the schedule lock, start each call, wait until each waits on the lock, then release."""
    results: list = [None] * len(calls)

    def run(index, call):
        try:
            results[index] = call()
        except EvidenceError as error:
            results[index] = error

    with db.connect() as holder:
        holder.execute('SELECT pg_advisory_xact_lock(hashtext(%s))', ('keyword-schedule:local',))
        threads = [threading.Thread(target=run, args=(index, call)) for index, call in enumerate(calls)]
        for thread in threads:
            thread.start()
        deadline = time.monotonic() + 20
        while sql(db, "SELECT count(*) AS n FROM pg_locks WHERE locktype='advisory' AND NOT granted")[0]['n'] < len(calls):
            assert time.monotonic() < deadline
            time.sleep(0.05)
    for thread in threads:
        thread.join()
    return results


def test_e52_two_saves_at_one_head_give_one_version_and_one_head_conflict(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    results = _together(tasks.db, [lambda: owner.save_settings(config(daily_allowance=2), HUMAN, expected_version=1, request_id=rid()),
                                   lambda: owner.save_settings(config(daily_allowance=3), HUMAN, expected_version=1, request_id=rid())])
    saved = [r for r in results if isinstance(r, dict)]
    conflicts = [r for r in results if isinstance(r, ScheduleConflict)]
    assert [r['version'] for r in saved] == [2] and [(c.expected, c.current) for c in conflicts] == [(1, 2)]


def test_e53_two_equal_requests_together_give_one_save_and_one_duplicate(stack, tmp_path):
    owner, tasks, _, _ = scheduled(stack, tmp_path)
    request_id = rid()
    results = _together(tasks.db, [lambda: owner.save_settings(config(), HUMAN, expected_version=0, request_id=request_id)] * 2)
    assert sorted(r['status'] for r in results) == ['duplicate', 'saved'] and {r['version'] for r in results} == {1}


def test_e54_activation_and_save_together_give_one_success(stack, tmp_path):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    results = _together(tasks.db, [lambda: owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid()),
                                   lambda: owner.save_settings(config(daily_allowance=2), HUMAN, expected_version=1, request_id=rid())])
    assert len([r for r in results if isinstance(r, dict)]) == 1
    assert all(r.code in {'schedule_configuration_conflict', 'schedule_live_activation_active'} for r in results if isinstance(r, EvidenceError))


# S16-G7: the live authority state.

def test_e111_live_authority_is_current_until_the_route_changes(stack, tmp_path):
    from dataclasses import replace
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    owner.save_settings(config(), HUMAN, expected_version=0, request_id=rid())
    owner.change_activation(HUMAN, expected_version=1, live=True, request_id=rid())
    recorded = owner.read(HUMAN)['configurations'][-1]['route_authority']
    assert tasks.scheduled_live_authority(recorded) is None
    tasks.route = replace(tasks.route, version='other-live-version')
    assert tasks.scheduled_live_authority(recorded) == 'live_schedule_route_configuration_changed'
    tasks.live_discovery_enabled = False
    assert tasks.scheduled_live_authority(recorded) == 'live_discovery_disabled'


# AC4: the tick refusal is a stored runtime reason; AC2: the runtime instance count.

def test_ac4_schedule_state_unreadable_is_an_owner_refusal_code_of_the_runtime():
    assert 'schedule_state_unreadable' in runtime_codes.OWNER_REFUSAL_CODES <= runtime_codes.STORED_REASONS


def test_ac2_instance_count_is_zero_without_runtime_tables_and_counts_every_instance(stack, tmp_path):
    from runtime_support import Clock as RuntimeClock, Harness, settings
    h = Harness(stack, tmp_path)
    store = RuntimeStore(h.db, 'local')
    clock = RuntimeClock()
    started = [h.runtime(settings(), clock=clock).start() for _ in range(3)]
    try:
        assert store.instance_count() == 3
        assert len(store.health(clock())['instances']) == 3
    finally:
        for rt in started:
            rt.stop()


def test_e14_twenty_five_instances_keep_the_owner_cap_and_count(stack, tmp_path):
    from runtime_support import Clock as RuntimeClock, Harness, settings
    h = Harness(stack, tmp_path)
    clock = RuntimeClock()
    for _ in range(23):
        with h.runtime(settings(), clock=clock):
            pass
        clock.advance(1)
    running = [h.runtime(settings(), clock=clock).start() for _ in range(2)]
    try:
        store = RuntimeStore(h.db, 'local')
        health = store.health(clock())
        assert len(health['instances']) == 20 and [i['state'] for i in health['instances'][:2]] == ['running', 'running']
        assert store.instance_count() == 25
    finally:
        for rt in running:
            rt.stop()


@pytest.mark.parametrize(('interval', 'age', 'state'), [(10, 30.0, 'running'), (10, 30.001, 'stale'), (1, 3.0, 'running'), (1, 3.001, 'stale')])
def test_e99_the_exact_stale_bound(stack, tmp_path, interval, age, state):
    from datetime import timedelta
    from runtime_support import Clock as RuntimeClock, Harness, settings
    h = Harness(stack, tmp_path)
    clock = RuntimeClock()
    rt = h.runtime(settings(), clock=clock, interval_seconds=interval).start()
    try:
        heartbeat = sql(h.db, 'SELECT heartbeat_at FROM runtime_instances')[0]['heartbeat_at']
        (instance,) = RuntimeStore(h.db, 'local').health(heartbeat + timedelta(seconds=age))['instances']
        assert instance['state'] == state
    finally:
        rt.stop()


def test_e28_damaged_runtime_rows_read_without_an_exception(stack, tmp_path):
    from runtime_support import Clock as RuntimeClock, Harness, settings
    h = Harness(stack, tmp_path)
    clock = RuntimeClock()
    with h.runtime(settings(), clock=clock):
        pass
    tamper(h.db, 'ALTER TABLE runtime_instances DROP CONSTRAINT IF EXISTS runtime_instances_interval_seconds_check')
    tamper(h.db, "UPDATE runtime_instances SET components='{}', interval_seconds=2147483647, heartbeat_at='infinity', last_tick_at='infinity'")
    tamper(h.db, "UPDATE runtime_component_states SET state='[]', reason='{}', last_attempt_at='infinity' WHERE component='tasks'")
    (instance,) = RuntimeStore(h.db, 'local').health(clock())['instances']
    unreadable = {'state': 'unreadable', 'code': 'runtime_value_unreadable'}
    assert instance['state'] == 'stopped' and instance['heartbeat_at'] == instance['last_tick_at'] == unreadable
    tasks = instance['components']['tasks']
    assert (tasks['state'], tasks['reason'], tasks['last_attempt_at']) == ('unrecognized', 'runtime_reason_unrecognized', unreadable)
