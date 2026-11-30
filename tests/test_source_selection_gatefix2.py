"""S11 gate fix 2: list or object values in stored and configured S11 values never raise (GF6), and checkpoint tamper resumes (GF7)."""

from psycopg.types.json import Jsonb
import pytest

from smi_ingestion.evidence import EvidenceError
from smi_ingestion.support import IngestedEvidence
from smi_review.configuration.settings import ConfigurationError, PilotConfig
from test_source_selection_tasks import TAMPERS, admit, emitted, setup, standard, work
from test_tasks import HUMAN


DEEP = '[' * 5000 + ']' * 5000
UNHASHABLE = {'list': '[1, 2]', 'object': '{"a": 1}', 'deep_array': DEEP}


def set_scope(tasks, task_id, path, value_text):
    with tasks.db.connect() as connection:
        connection.execute('UPDATE acquisition_tasks SET scope=jsonb_set(scope, %s, %s::jsonb) WHERE id=%s', (path, value_text, task_id))


@pytest.mark.parametrize('member', ['registry_version', 'route', 'entry_digest'])
@pytest.mark.parametrize('kind', list(UNHASHABLE))
def test_gf6_pin_member_list_or_object_reads_unreadable(stack, tmp_path, member, kind):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    set_scope(tasks, task_id, '{capability,' + member + '}', UNHASHABLE[kind])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    assert work(tasks, evidence, task_id)['failure']['code'] == 'task_configuration_changed'


@pytest.mark.parametrize('member', ['version', 'method', 'recency_bucket_days', 'unknown_disposition'])
@pytest.mark.parametrize('kind', list(UNHASHABLE))
def test_gf6_policy_member_list_or_object_reads_unreadable(stack, tmp_path, member, kind):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    set_scope(tasks, task_id, '{selection_policy,' + member + '}', UNHASHABLE[kind])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    assert work(tasks, evidence, task_id)['failure']['code'] == 'task_configuration_changed'


@pytest.mark.parametrize('kind', list(UNHASHABLE))
def test_gf6_scope_route_list_or_object_ends_the_task_without_raising(stack, tmp_path, kind):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    set_scope(tasks, task_id, '{route}', UNHASHABLE[kind])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    assert work(tasks, evidence, task_id)['failure']['code'] == 'task_configuration_changed'


def interrupted(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    calls = []

    def interrupt(phase):
        calls.append(phase)
        if calls.count('evidence') == 2:
            raise RuntimeError('interrupt before the second evidence commit')
    with pytest.raises(RuntimeError):
        work(tasks, evidence, task_id, before_commit=interrupt)
    return tasks, evidence, task_id, tasks.read(task_id, HUMAN)['attempts'][0]['run_id']


def set_checkpoint(tasks, run_id, path, value_text):
    with tasks.db.connect() as connection:
        connection.execute('UPDATE ingestion_runs SET checkpoint=jsonb_set(checkpoint, %s, %s::jsonb) WHERE id=%s', (path, value_text, run_id))


@pytest.mark.parametrize('member', ['policy_digest', 'ranked', 'omitted'])
@pytest.mark.parametrize('name', list(TAMPERS))
def test_gf7_each_checkpoint_selection_member_tamper_resumes_with_invalid_checkpoint(stack, tmp_path, member, name):
    tasks, evidence, task_id, run_id = interrupted(stack, tmp_path)
    set_checkpoint(tasks, run_id, '{selection,' + member + '}', TAMPERS[name])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    failed = work(tasks, evidence, task_id)
    assert failed['failure']['code'] == 'invalid_discovery_checkpoint'


@pytest.mark.parametrize('member', ['ranked', 'omitted'])
@pytest.mark.parametrize('kind', list(UNHASHABLE))
def test_gf6_gf7_checkpoint_entry_list_or_object_resumes_with_invalid_checkpoint(stack, tmp_path, member, kind):
    tasks, evidence, task_id, run_id = interrupted(stack, tmp_path)
    set_checkpoint(tasks, run_id, '{selection,' + member + ',0}', UNHASHABLE[kind])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    assert work(tasks, evidence, task_id)['failure']['code'] == 'invalid_discovery_checkpoint'


@pytest.mark.parametrize('kind', list(UNHASHABLE))
def test_gf6_omission_reason_list_or_object_reads_unreadable(stack, tmp_path, kind):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    set_checkpoint(tasks, done['attempts'][0]['run_id'], '{selection,omitted,0,1}', UNHASHABLE[kind])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}


def test_gf6_close_selection_ignores_an_unreadable_selection_without_raising(stack, tmp_path):
    tasks, evidence, task_id, run_id = interrupted(stack, tmp_path)
    set_checkpoint(tasks, run_id, '{selection,omitted}', '[[' + DEEP + ', "outside_query_scope"]]')
    with tasks.db.connect() as connection:
        before = connection.execute('SELECT checkpoint::text AS c FROM ingestion_runs WHERE id=%s', (run_id,)).fetchone()['c']
    evidence.close_selection(run_id, 'not_collected_run_failed')
    with tasks.db.connect() as connection:
        assert connection.execute('SELECT checkpoint::text AS c FROM ingestion_runs WHERE id=%s', (run_id,)).fetchone()['c'] == before


@pytest.mark.parametrize('member', ['published_at', 'recency_bucket', 'engagement', 'unknowns'])
@pytest.mark.parametrize('kind', list(UNHASHABLE))
def test_gf6_rank_input_member_list_or_object_is_null(stack, tmp_path, member, kind):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    observation_id = emitted(tasks, task_id)[0][0]
    with tasks.db.connect() as connection:
        connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, %s, %s::jsonb) WHERE id=%s",
                           ('{discovery,rank_inputs,' + member + '}', UNHASHABLE[kind], observation_id))
    projected = IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True)[observation_id]
    assert projected[member] is None


@pytest.mark.parametrize('kind', ['list', 'object'])
def test_gf6_unknowns_list_holding_a_list_or_object_is_null(stack, tmp_path, kind):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    observation_id = emitted(tasks, task_id)[0][0]
    with tasks.db.connect() as connection:
        connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, '{discovery,rank_inputs,unknowns}', %s) WHERE id=%s",
                           (Jsonb([[1]] if kind == 'list' else [{'a': 1}]), observation_id))
    assert IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True)[observation_id]['unknowns'] is None


@pytest.mark.parametrize('value', [[1], {'a': 1}, [[[]]]])
def test_gf6_registry_key_list_or_object_is_a_mismatch(tmp_path, value):
    with pytest.raises(ConfigurationError) as error:
        PilotConfig.from_document({'version': 1, 'sources': {'capability_registry': value}}, base=tmp_path)
    assert error.value.code == 'capability_registry_mismatch'


@pytest.mark.parametrize('key', ['version', 'method', 'recency_rule', 'recency_bucket_days', 'engagement_rule', 'trend_baseline',
                                 'unknown_disposition'])
@pytest.mark.parametrize('value', [[1], {'a': 1}, [[[]]]])
def test_gf6_selection_policy_list_or_object_values_are_invalid(tmp_path, key, value):
    from test_selection_policy import POLICY
    (tmp_path / 'm.json').write_text('{}')
    with pytest.raises(ConfigurationError) as error:
        PilotConfig.from_document({'version': 1, 'offline': {'manifest': 'm.json', 'selection': {**POLICY, key: value}}}, base=tmp_path)
    assert error.value.code == 'invalid_selection_policy'


@pytest.mark.parametrize('route', [['fixture-json'], {'route': 'fixture-json'}, [[[]]]])
def test_gf6_capability_read_with_a_list_or_object_route_is_unknown(route):
    from smi_ingestion.adapters import capabilities
    from smi_ingestion.adapters.capabilities import SourceCapabilities
    from smi_ingestion.evidence_sets import ActorContext

    for call in (lambda: capabilities.entry(route),
                 lambda: SourceCapabilities('local', lambda: {}).read(route, ActorContext('local', 'r', 'human'))):
        with pytest.raises(EvidenceError) as error:
            call()
        assert error.value.code == 'unknown_source_route'
