"""S09 AC10, AC14, AC15: instances, heartbeats, per-instance health, schema and the runtime registry."""

from datetime import timedelta
from pathlib import Path

import pytest

from smi_ingestion.evidence_sets import ActorContext
from smi_runtime import RuntimeStore, codes
from runtime_support import RUNTIME, START, Clock, Harness, settings
from test_tasks import HUMAN

ROOT = Path(__file__).parents[1]


def _rows(db, table):
    with db.connect() as connection:
        return connection.execute(f'SELECT * FROM {table}').fetchall()


def test_start_records_an_instance_with_its_configuration_and_holds_its_lock(stack, tmp_path):
    h = Harness(stack, tmp_path)
    clock = Clock()
    with h.runtime(settings(components=('tasks', 'polling')), clock=clock, digest='digest-A') as rt:
        (row,) = _rows(h.db, 'runtime_instances')
        assert str(row['id']) == rt.instance_id
        assert (row['automation_id'], row['configuration_digest'], row['components']) == ('local-runtime', 'digest-A', ['tasks', 'polling'])
        assert row['stopped_at'] is None
        health = rt.health(HUMAN)
        (instance,) = health['instances']
        assert instance['state'] == 'running'
        assert instance['components']['tasks'] == {'enabled': True, 'state': 'never_run', 'last_attempt_at': None,
                                                   'last_success_at': None, 'reason': None, 'next_due': None}
        assert instance['components']['volume']['state'] == 'disabled'
        assert set(health) == {'instances', 'maintenance', 'next_due'}
    (row,) = _rows(h.db, 'runtime_instances')
    assert row['stopped_at'] is not None
    assert rt.health(HUMAN)['instances'][0]['state'] == 'stopped'


def test_tick_updates_heartbeat_last_tick_and_last_successful_tick(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(1)
    clock = Clock()
    with h.runtime(clock=clock) as rt:
        rt.tick(RUNTIME)
        rt.wait()
        (row,) = _rows(h.db, 'runtime_instances')
        assert row['last_tick_at'] == START and row['last_successful_tick_at'] == START and row['heartbeat_at'] >= START
        instance = rt.health(HUMAN)['instances'][0]
        assert instance['components']['tasks']['state'] == 'healthy'
        assert instance['components']['tasks']['last_success_at'] == START.isoformat()
        assert instance['next_due'] == (START + timedelta(seconds=60)).isoformat()


def test_a_tick_with_a_failed_task_keeps_the_previous_successful_tick(stack, tmp_path):
    h = Harness(stack, tmp_path)
    clock = Clock()
    with h.runtime(clock=clock) as rt:
        rt.tick(RUNTIME)
        (task,) = h.queue(1)
        h.before_run = lambda task_id: (_ for _ in ()).throw(RuntimeError('simulated crash'))
        clock.advance(60)
        rt.tick(RUNTIME)
        rt.wait()
        clock.advance(60)
        result = rt.tick(RUNTIME)
    assert result['components']['tasks']['failed'] == 1
    assert result['components']['tasks']['reason'] == 'runtime_item_failed'
    (row,) = _rows(h.db, 'runtime_instances')
    assert row['last_tick_at'] == START + timedelta(seconds=120)
    assert row['last_successful_tick_at'] == START + timedelta(seconds=60)


def test_stale_when_the_heartbeat_is_older_than_three_intervals_or_the_session_is_gone(stack, tmp_path):
    h = Harness(stack, tmp_path)
    clock = Clock()
    rt = h.runtime(clock=clock).start()
    try:
        clock.advance(180)
        assert rt.health(HUMAN)['instances'][0]['state'] == 'running'
        clock.advance(1)
        assert rt.health(HUMAN)['instances'][0]['state'] == 'stale'
        clock.advance(-181)
        rt._session.close()
        assert rt.health(HUMAN)['instances'][0]['state'] == 'stale'
    finally:
        rt.instance_id = None


def test_r40_health_and_store_reads_write_nothing(stack, tmp_path):
    h = Harness(stack, tmp_path)
    rt = h.runtime()
    assert rt.health(HUMAN) == {'instances': [], 'maintenance': None, 'next_due': None}
    with rt:
        before = [_rows(h.db, t) for t in ('runtime_instances', 'runtime_component_states', 'runtime_maintenance_runs')]
        for _ in range(3):
            rt.health(HUMAN)
        after = [_rows(h.db, t) for t in ('runtime_instances', 'runtime_component_states', 'runtime_maintenance_runs')]
    assert before == after


def test_r40_variant_health_before_migration_is_empty_and_creates_nothing(stack):
    store = RuntimeStore(stack[0])
    assert store.health(START) == {'instances': [], 'maintenance': None, 'next_due': None}
    with stack[0].connect() as connection:
        assert connection.execute("SELECT to_regclass('runtime_instances') AS t").fetchone()['t'] is None


@pytest.mark.parametrize('state,reason', [('exploded', 'x'), ('healthy', 'retry_later'), ('exploded', None), ('Healthy', None)])
def test_r29_r34_unregistered_stored_states_and_reasons_read_as_unrecognized(stack, tmp_path, state, reason):
    h = Harness(stack, tmp_path)
    with h.runtime() as rt:
        with h.db.connect() as connection:
            connection.execute("UPDATE runtime_component_states SET state=%s,reason=%s WHERE component='tasks'", (state, reason))
        component = rt.health(HUMAN)['instances'][0]['components']['tasks']
    assert (component['state'], component['reason']) == ('unrecognized', 'runtime_reason_unrecognized')


def test_r34_registered_reasons_read_unchanged(stack, tmp_path):
    h = Harness(stack, tmp_path)
    with h.runtime() as rt:
        with h.db.connect() as connection:
            connection.execute("UPDATE runtime_component_states SET state='waiting',reason='live_x_disabled' WHERE component='tasks'")
        component = rt.health(HUMAN)['instances'][0]['components']['tasks']
    assert (component['state'], component['reason']) == ('waiting', 'live_x_disabled')


def test_r68_health_lists_each_running_instance_with_its_own_components(stack, tmp_path):
    h = Harness(stack, tmp_path)
    clock = Clock()
    a = h.runtime(settings(components=('tasks',)), clock=clock, digest='A').start()
    clock.advance(1)
    b = h.runtime(settings(components=('polling',)), clock=clock, digest='B').start()
    ids = (b.instance_id, a.instance_id)
    try:
        with h.db.connect() as connection:
            connection.execute("UPDATE runtime_component_states SET next_due_at=%s,state='healthy' WHERE instance_id=%s AND component='tasks'",
                               (START.replace(hour=10, minute=5), a.instance_id))
            connection.execute("UPDATE runtime_component_states SET next_due_at=%s,state='healthy' WHERE instance_id=%s AND component='polling'",
                               (START.replace(hour=10, minute=2), b.instance_id))
        health = a.health(HUMAN)
    finally:
        for rt in (a, b):
            rt.stop()
    first, second = health['instances']
    assert (first['instance_id'], second['instance_id']) == ids
    assert first['state'] == second['state'] == 'running'
    assert (first['components']['polling']['enabled'], first['components']['tasks']['state']) == (True, 'disabled')
    assert (second['components']['tasks']['enabled'], second['components']['polling']['state']) == (True, 'disabled')
    assert health['next_due'] == START.replace(hour=10, minute=2).isoformat()
    assert 'components' not in health


def test_r68_variant_running_instances_come_first_then_newest_others_up_to_twenty(stack, tmp_path):
    h = Harness(stack, tmp_path)
    clock = Clock()
    for _ in range(22):
        with h.runtime(clock=clock):
            clock.advance(1)
    running = h.runtime(clock=Clock(START)).start()
    try:
        health = running.health(HUMAN)
    finally:
        running.stop()
    assert len(health['instances']) == 20
    assert health['instances'][0]['instance_id'] == running.instance_id or health['instances'][0]['state'] == 'running'
    assert [i['state'] for i in health['instances'][1:]] == ['stopped'] * 19
    assert health['next_due'] is not None or health['instances'][0]['next_due'] is None


def test_ac14_schema_has_three_typed_tables_without_json_columns(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.runtime()
    with h.db.connect() as connection:
        rows = connection.execute("SELECT table_name,column_name,data_type FROM information_schema.columns WHERE table_schema=current_schema() "
                                  "AND table_name LIKE 'runtime_%'").fetchall()
    assert {r['table_name'] for r in rows} == {'runtime_instances', 'runtime_component_states', 'runtime_maintenance_runs'}
    assert not [r for r in rows if r['data_type'] in ('json', 'jsonb')]
    schema = (ROOT / 'src/smi_runtime/schema.sql').read_text()
    assert schema.count('CREATE TABLE IF NOT EXISTS') == 3
    for word in ('dsn', 'credential', 'payload', 'source_text', 'token'):
        assert word not in schema.lower()


def test_ac14_migration_is_additive_and_repeatable(stack, tmp_path):
    h = Harness(stack, tmp_path)
    rt = h.runtime()
    with rt:
        pass
    rt.migrate()
    rt.migrate()
    assert len(_rows(h.db, 'runtime_instances')) == 1


def test_r33_registry_constants_cover_every_emitted_runtime_string():
    assert codes.COMPONENTS == ('schedule', 'tasks', 'polling', 'volume', 'engagement', 'notifications', 'maintenance')
    assert codes.COMPONENT_STATES == {'never_run', 'healthy', 'waiting', 'busy', 'failing', 'blocked', 'disabled'}
    assert codes.INSTANCE_STATES == {'running', 'stale', 'stopped'}
    assert codes.DISPOSITIONS == {'start', 'resume', 'resume_wait'}
    assert codes.RESTART_POLICIES == ('on-failure', 'always', 'never')
    source = '\n'.join(p.read_text() for p in sorted((ROOT / 'src/smi_runtime').glob('*.py')) if p.name != 'codes.py')
    # `busy` and `waiting` are also the count keys of every tick result.
    for value in sorted(codes.RUNTIME_CODES | (codes.COMPONENT_STATES - {'busy', 'waiting'}) | codes.INSTANCE_STATES):
        assert f"'{value}'" not in source, f'{value} is written as a literal outside codes.py'
    from smi_tasks import runnable
    assert {runnable.START, runnable.RESUME, runnable.RESUME_WAIT} == codes.DISPOSITIONS
    assert runnable.RETRYABLE_WAIT_CODES == codes.RETRYABLE_WAIT_CODES


def test_r33_unknown_component_rows_read_as_unrecognized(stack, tmp_path):
    h = Harness(stack, tmp_path)
    with h.runtime() as rt:
        with h.db.connect() as connection:
            connection.execute("DELETE FROM runtime_component_states WHERE component='volume'")
        component = rt.health(HUMAN)['instances'][0]['components']['volume']
    assert (component['state'], component['reason']) == ('unrecognized', 'runtime_reason_unrecognized')


def test_health_is_source_free(stack, tmp_path):
    h = Harness(stack, tmp_path)
    h.queue(1)
    with h.runtime() as rt:
        rt.tick(RUNTIME)
        rt.wait()
        text = repr(rt.health(ActorContext('local', 'reader', 'human')))
    for forbidden in ('postgresql://', 'local_only_change_me', 'account.json', 'offline-account'):
        assert forbidden not in text


def test_ac10_a_real_task_failure_code_reads_back_in_health(stack, tmp_path):
    import json
    h = Harness(stack, tmp_path)
    (task,) = h.queue(1)
    body = json.loads(h.manifest.read_text())
    body['adapter'] = 'tiktok-web'
    body['items'] = [{'reference': 'https://www.tiktok.com/@live'}]
    h.manifest.write_text(json.dumps(body))
    with h.runtime() as rt:
        first = rt.tick(RUNTIME)
        rt.wait()
        second = rt.tick(RUNTIME)
        reasons = [r['components']['tasks']['reason'] for r in (first, second) if r['components']['tasks']['failed']]
        component = rt.health(HUMAN)['instances'][0]['components']['tasks']
    assert h.tasks.read(task, HUMAN)['failure'] == {'phase': 'collection', 'code': 'input_changed'}
    assert reasons == ['input_changed']
    assert (component['state'], component['reason']) == ('healthy', 'input_changed')


def test_ac15_every_task_failure_code_and_alert_detect_refusal_is_a_stored_reason():
    from smi_tasks import lineage
    task_codes = {'normalization_failed', 'source_unavailable', 'input_changed', 'offline_input_unavailable',
                  'processing_not_permitted', 'record_limit_reached', 'request_limit_reached', 'byte_limit_reached',
                  'incomplete_input', 'publication_support_unavailable', 'publication_request_conflict',
                  'ingested_support_not_found', 'evidence_unavailable', 'replay_unavailable', 'unsupported_task_route',
                  'discovery_selection_unassessable', 'supplementary_source_failure', 'provider_snapshot_failed',
                  'provider_snapshot_canceled', 'provider_snapshot_pending_limit', 'invalid_interpretation_support',
                  'invalid_interpretation_value', 'invalid_interpretation_caption', 'interpretation_selection_limit',
                  'knowledge_support_changed', 'knowledge_preparation_method_changed', 'knowledge_preparation_request_conflict',
                  'source_capability_changed', 'invalid_discovery_checkpoint'}
    assert lineage.TASK_FAILURE_CODES == task_codes
    alert_codes = {'detection_request_conflict', 'monitoring_assessment_limit', 'monitoring_detection_request_limit',
                   'invalid_detection_request', 'invalid_monitoring_window_id', 'volume_threshold_unconfigured',
                   'monitoring_assessment_not_found', 'monitoring_operator_required'}
    assert codes.ALERT_DETECT_REFUSAL_CODES >= alert_codes - {'volume_threshold_unconfigured', 'monitoring_operator_required'}
    assert task_codes | alert_codes <= codes.STORED_REASONS
    assert 'retry_later' not in codes.STORED_REASONS


@pytest.mark.parametrize('code', ['input_changed', 'detection_request_conflict', 'invalid_monitoring_window_id'])
def test_ac10_registered_owner_item_codes_read_back_unchanged(stack, tmp_path, code):
    h = Harness(stack, tmp_path)
    with h.runtime() as rt:
        with h.db.connect() as connection:
            connection.execute("UPDATE runtime_component_states SET state='healthy',reason=%s WHERE component='tasks'", (code,))
        component = rt.health(HUMAN)['instances'][0]['components']['tasks']
    assert (component['state'], component['reason']) == ('healthy', code)


def test_ac15_unregistered_emitted_codes_are_stored_as_registered_codes_so_tick_and_health_agree(stack, tmp_path):
    from smi_ingestion.evidence import EvidenceError
    from runtime_support import Spy
    h = Harness(stack, tmp_path)
    h.queue(1)

    def fail(task):
        raise EvidenceError('owner_code_not_in_any_registry')
    h.before_run = fail
    polling = Spy(run_due=EvidenceError('component_code_not_in_any_registry'), next_due=None,
                  collected_windows={'windows': [], 'next': None})
    with h.runtime(settings(components=('tasks', 'polling'), max_concurrency=1, max_tasks=1), polling=polling) as rt:
        rt.tick(RUNTIME)
        rt.wait()
        result = rt.tick(RUNTIME)  # harvests the failed item of the first tick
        health = rt.health(HUMAN)['instances'][0]['components']
    assert result['components']['tasks']['reason'] == health['tasks']['reason'] == 'runtime_item_failed'
    assert (result['components']['polling']['state'], result['components']['polling']['reason']) == ('blocked', 'runtime_component_failed')
    assert (health['polling']['state'], health['polling']['reason']) == ('blocked', 'runtime_component_failed')
    waiting = Spy(run_due={'status': 'waiting', 'reason': 'waiting_code_not_in_any_registry'}, next_due=None,
                  collected_windows={'windows': [], 'next': None})
    with h.runtime(settings(components=('polling',), max_polls=1), polling=waiting) as rt:
        component = rt.tick(RUNTIME)['components']['polling']
        stored = rt.health(HUMAN)['instances'][0]['components']['polling']
    assert (component['state'], component['reason']) == ('waiting', 'runtime_wait_unrecognized')
    assert (stored['state'], stored['reason']) == ('waiting', 'runtime_wait_unrecognized')
