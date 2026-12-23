"""S09 AC1–AC3: the strict `[runtime]` table, blocked readiness and composed authority."""

import pytest

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_review.configuration import ConfigurationError, PilotConfig, compose
from smi_review.configuration.readiness import runtime_readiness

STANDARD = """version = 1
[runtime]
automation_id = "local-runtime"
components = ["schedule", "tasks", "polling", "volume", "maintenance"]
restart_policy = "on-failure"
max_backoff_seconds = 600
[runtime.tick]
max_tasks = 3
max_polls = 2
max_concurrency = 2
max_seconds = 30
[runtime.maintenance]
cadence_seconds = 3600
max_items = 10
"""


def load(tmp_path, text):
    path = tmp_path / 'pilot.toml'
    path.write_text(text)
    return PilotConfig.load(path)


def refused(tmp_path, text):
    with pytest.raises(ConfigurationError) as caught:
        load(tmp_path, text)
    return caught.value.code, caught.value.prerequisite


def replace(old, new, text=STANDARD):
    assert old in text
    return text.replace(old, new)


def test_standard_runtime_table_loads_into_immutable_settings(tmp_path):
    config = load(tmp_path, STANDARD)
    runtime = config.runtime
    assert runtime.automation_id == 'local-runtime'
    assert runtime.components == ('schedule', 'tasks', 'polling', 'volume', 'maintenance')
    assert (runtime.tick.max_tasks, runtime.tick.max_polls, runtime.tick.max_concurrency, runtime.tick.max_seconds) == (3, 2, 2, 30)
    assert (runtime.maintenance.cadence_seconds, runtime.maintenance.max_items) == (3600, 10)
    assert load(tmp_path, 'version = 1\n').runtime is None


def test_runtime_table_enters_the_configuration_digest(tmp_path):
    base = load(tmp_path, STANDARD).digest
    assert load(tmp_path, replace('max_tasks = 3', 'max_tasks = 4')).digest != base
    assert load(tmp_path, 'version = 1\n').digest != base


@pytest.mark.parametrize('old,new,expected', [
    ('max_tasks = 3', 'max_tasks = 101', ('invalid_bound', 'runtime.tick.max_tasks')),
    ('max_tasks = 3', 'max_tasks = 0', ('invalid_bound', 'runtime.tick.max_tasks')),
    ('max_concurrency = 2', 'max_concurrency = 9', ('invalid_bound', 'runtime.tick.max_concurrency')),
    ('max_polls = 2', 'max_polls = 51', ('invalid_bound', 'runtime.tick.max_polls')),
    ('max_seconds = 30', 'max_seconds = 3601', ('invalid_bound', 'runtime.tick.max_seconds')),
    ('cadence_seconds = 3600', 'cadence_seconds = 59', ('invalid_bound', 'runtime.maintenance.cadence_seconds')),
    ('max_items = 10', 'max_items = 10001', ('invalid_bound', 'runtime.maintenance.max_items')),
    ('max_backoff_seconds = 600', 'max_backoff_seconds = 59', ('invalid_bound', 'runtime.max_backoff_seconds')),
])
def test_r8_bounds_outside_their_ranges_are_refused(tmp_path, old, new, expected):
    assert refused(tmp_path, replace(old, new)) == expected


@pytest.mark.parametrize('old,expected', [
    ('max_tasks = 3\n', ('invalid_bound', 'runtime.tick.max_tasks')),
    ('max_items = 10\n', ('invalid_bound', 'runtime.maintenance.max_items')),
    ('max_backoff_seconds = 600\n', ('invalid_bound', 'runtime.max_backoff_seconds')),
    ('automation_id = "local-runtime"\n', ('invalid_text', 'runtime.automation_id')),
    ('restart_policy = "on-failure"\n', ('invalid_text', 'runtime.restart_policy')),
    ('components = ["schedule", "tasks", "polling", "volume", "maintenance"]\n', ('invalid_runtime_components', 'runtime.components')),
])
def test_every_runtime_key_is_required(tmp_path, old, expected):
    assert refused(tmp_path, replace(old, '')) == expected


def test_r11_maintenance_table_follows_the_component_list(tmp_path):
    without_table = STANDARD.split('[runtime.maintenance]')[0]
    assert refused(tmp_path, without_table) == ('invalid_runtime_components', 'runtime.maintenance')
    without_component = replace('"volume", "maintenance"]', '"volume"]')
    assert refused(tmp_path, without_component) == ('invalid_runtime_components', 'runtime.maintenance')
    both_absent = replace('"volume", "maintenance"]', '"volume"]', without_table)
    assert load(tmp_path, both_absent).runtime.maintenance is None


def test_r12_missing_tick_table_is_an_invalid_table(tmp_path):
    text = STANDARD.replace('[runtime.tick]\nmax_tasks = 3\nmax_polls = 2\nmax_concurrency = 2\nmax_seconds = 30\n', '')
    assert refused(tmp_path, text) == ('invalid_table', 'runtime.tick')


@pytest.mark.parametrize('old,new,expected', [
    ('max_tasks = 3', 'max_task = 3', ('unknown_key', 'runtime.tick')),
    ('max_items = 10', 'max_items = 10\nmax_item = 1', ('unknown_key', 'runtime.maintenance')),
    ('max_backoff_seconds = 600', 'max_backoff_seconds = 600\ninterval = 60', ('unknown_key', 'runtime')),
])
def test_r17_unknown_keys_are_refused(tmp_path, old, new, expected):
    assert refused(tmp_path, replace(old, new)) == expected


@pytest.mark.parametrize('new', ['automation_id = "local-runtime"\nautomation_id = "again"', 'max_tasks = 3\nmax_tasks = 4'])
def test_r18_duplicate_keys_make_the_file_unreadable(tmp_path, new):
    old = new.split('\n')[0]
    assert refused(tmp_path, replace(old, new)) == ('configuration_unreadable', 'configuration')


@pytest.mark.parametrize('components,code', [
    ('[]', 'invalid_runtime_components'), ('["tasks", "tasks"]', 'invalid_runtime_components'),
    ('["tasks", 1]', 'invalid_runtime_components'), ('"tasks"', 'invalid_runtime_components'),
    ('["delivery"]', 'runtime_component_uninstalled'), ('["Tasks"]', 'runtime_component_uninstalled'),
    ('["tasks "]', 'runtime_component_uninstalled'), ('["inbox", "tasks"]', 'runtime_component_uninstalled'),
])
def test_r19_component_lists(tmp_path, components, code):
    text = replace('components = ["schedule", "tasks", "polling", "volume", "maintenance"]', f'components = {components}')
    text = text.split('[runtime.maintenance]')[0]
    assert refused(tmp_path, text) == (code, 'runtime.components')


@pytest.mark.parametrize('value', ['"60"', 'true', '1.5', '[30]', '{a = 1}'])
def test_r20_wrong_typed_integers_are_invalid_bounds(tmp_path, value):
    assert refused(tmp_path, replace('max_seconds = 30', f'max_seconds = {value}')) == ('invalid_bound', 'runtime.tick.max_seconds')


def test_r21_huge_integers(tmp_path):
    assert refused(tmp_path, replace('max_tasks = 3', 'max_tasks = ' + '9' * 5000)) == ('configuration_unreadable', 'configuration')
    assert refused(tmp_path, replace('max_tasks = 3', 'max_tasks = 9223372036854775808')) == ('invalid_bound', 'runtime.tick.max_tasks')
    assert refused(tmp_path, replace('max_tasks = 3', 'max_tasks = -9223372036854775809')) == ('invalid_bound', 'runtime.tick.max_tasks')


def test_r22_deep_nesting_is_the_bounded_parser_diagnostic(tmp_path):
    deep = '{a = ' * 10000 + '1' + '}' * 10000
    assert refused(tmp_path, replace('max_seconds = 30', f'max_seconds = 30\nextra = {deep}')) == ('configuration_unreadable', 'configuration')


@pytest.mark.parametrize('value,code', [
    ('"local-marketer"', 'invalid_runtime_actor'), ('"  "', 'invalid_text'), ('""', 'invalid_text'),
    ('"line\\nbreak"', 'invalid_text'), ('5', 'invalid_text'), ('"' + 'x' * 201 + '"', 'invalid_text'),
])
def test_r23_runtime_actor_must_be_a_distinct_valid_text(tmp_path, value, code):
    assert refused(tmp_path, replace('automation_id = "local-runtime"', f'automation_id = {value}')) == (code, 'runtime.automation_id')


def test_r23_variant_the_named_human_operator_cannot_be_the_runtime(tmp_path):
    text = '[local]\nactor_id = "operator-1"\n[review]\nschedule_operator = true\nmonitoring_operator = true\n'
    text = STANDARD.replace('version = 1\n', 'version = 1\n' + text).replace('automation_id = "local-runtime"', 'automation_id = "operator-1"')
    assert refused(tmp_path, text) == ('invalid_runtime_actor', 'runtime.automation_id')


@pytest.mark.parametrize('policy', ['"on-failure"', '"always"', '"never"'])
def test_restart_policies(tmp_path, policy):
    assert load(tmp_path, replace('restart_policy = "on-failure"', f'restart_policy = {policy}')).runtime.restart_policy == policy.strip('"')


@pytest.mark.parametrize('policy', ['"On-failure"', '"sometimes"', '1'])
def test_unknown_restart_policies_are_refused(tmp_path, policy):
    assert refused(tmp_path, replace('restart_policy = "on-failure"', f'restart_policy = {policy}')) == ('invalid_text', 'runtime.restart_policy')


def test_r36_readiness_runtime_projection(tmp_path):
    assert runtime_readiness(load(tmp_path, 'version = 1\n')) == {'installed': True, 'state': 'blocked', 'missing_prerequisites': ['runtime']}
    assert runtime_readiness(load(tmp_path, STANDARD)) == {
        'installed': True, 'state': 'configured', 'automation_id': 'local-runtime',
        'components': ['schedule', 'tasks', 'polling', 'volume', 'maintenance'], 'restart_policy': 'on-failure'}


def test_r36_full_readiness_keeps_routes_and_writes_nothing(stack, tmp_path):
    from smi_review.configuration import readiness
    db = stack[0]
    blocked = readiness(load(tmp_path, 'version = 1\n'), environ={}, database=db)
    configured = readiness(load(tmp_path, STANDARD), environ={}, database=db)
    assert blocked['runtime']['state'] == 'blocked'
    assert configured['runtime']['state'] == 'configured'
    assert blocked['routes'] == configured['routes']
    for route in configured['routes'].values():
        assert route['state'] != 'live_accepted'
    with db.connect() as connection:
        assert connection.execute("SELECT to_regclass('runtime_instances') AS t").fetchone()['t'] is None


def test_ac3_composed_runtime_grants_only_its_automation(tmp_path):
    composed = compose(load(tmp_path, STANDARD), environ={})
    runtime = composed.runtime()
    automation = runtime.actor
    assert (automation.actor_id, automation.kind) == ('local-runtime', 'automation')
    assert runtime.tasks.authority.schedule_automations == frozenset({'local-runtime'})
    assert runtime.tasks.authority.runtime_automations == frozenset({'local-runtime'})
    assert runtime.tasks.authority.schedule_operators == frozenset()
    assert runtime.polling.workers == frozenset({composed.app.worker.actor_id, 'local-runtime'})
    assert runtime.alerts.automations == frozenset({'local-runtime'})
    assert runtime.alerts.method_version == 'distinct-post-volume-live-page-v1'
    assert composed.app.tasks.authority.runtime_automations == frozenset()
    assert composed.app.tasks.authority.schedule_automations == frozenset()
    assert runtime.instance_id is None


def test_ac3_unconfigured_runtime_is_refused_at_composition(tmp_path):
    composed = compose(load(tmp_path, 'version = 1\n'), environ={})
    with pytest.raises(ConfigurationError) as caught:
        composed.runtime()
    assert caught.value.code == 'runtime_unconfigured'


def test_r37_schedule_tick_authority_is_unchanged_for_other_actors(stack, tmp_path):
    from smi_tasks import AcquisitionTasks
    from smi_tasks.schedules import ScheduledDiscovery
    composed = compose(load(tmp_path, STANDARD), environ={})
    tasks = composed.runtime().tasks
    schedules = ScheduledDiscovery(AcquisitionTasks(stack[0], authority=tasks.authority))
    for actor in (ActorContext('local', 'local-other', 'automation'), ActorContext('local', 'local-runtime', 'human')):
        with pytest.raises(EvidenceError, match='schedule_tick_authority_required'):
            schedules.tick(actor)
