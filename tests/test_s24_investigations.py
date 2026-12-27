"""S24 AC11: the context owner and the M2 reads and command accept the semantic shift alert (real PostgreSQL).

Each test calls the real M2 routes through `ApiRouter` (the `M2` helper of S22) over the real context,
shift and knowledge owners. Windows come from `RecentMonitoring.poll` (offline). The model is the
counted local fake `Model`. Each SQL change names the producer of the row that it changes.
"""

import uuid

import psycopg
import pytest

from s20_support import copy_rows
from s22_support import M2, OWNER_TABLES, tables
from s24_support import TABLES, Shift
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.evidence_sets import ActorContext
from smi_monitoring.context import AlertInvestigations
from smi_monitoring.recent import RecentMonitoring
from smi_review.investigation_reads import M2_REASONS, METHODS
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
MISSING = '00000000-0000-4000-8000-000000000001'
INVESTIGATIONS = 'monitoring_alert_investigations'


@pytest.fixture
def env(stack, tmp_path):
    """Fixture G with the saved alert of E1 (`env.alert`), the counted model (`env.model`) and the M2 routes (`env.m2`)."""
    env = Shift(stack, tmp_path)
    env.b, env.w = env.fixture_g()
    owner, env.costs, env.model = env.owner()
    env.model.output = env.output()
    env.alert = owner.assess(env.w, env.b, OPERATOR, request_id='e1')
    assert env.alert['outcome'] == 'possible_semantic_shift' and env.alert['alert_id']
    env.m2 = M2(env.recent)
    return env


def investigate(env, **options):
    return env.m2.investigate('semantic_shift', env.alert['alert_id'], **options)


def counts(env):
    """The count of model calls, cost operations and acquisition tasks."""
    return (len(env.model.calls), env.rows('SELECT count(*) AS n FROM cost_operations')[0]['n'],
            env.rows("SELECT count(*) AS n FROM information_schema.tables WHERE table_name='acquisition_tasks' AND table_schema=current_schema()")[0]['n']
            and env.rows('SELECT count(*) AS n FROM acquisition_tasks')[0]['n'])


def test_ac11_the_wire_methods_and_the_reasons():
    assert METHODS == {'volume': 'quantitative', 'controversy': 'semantic', 'semantic_shift': 'semantic_shift'}
    assert len(M2_REASONS) == 17


# E79: IC1 for the alert of E1, then the exact replay.

def test_e79_the_receipt_the_replay_and_no_spend(env):
    before = counts(env)
    request = str(uuid.uuid4())
    first = investigate(env, request_id=request)
    assert (first['status'], first['method'], first['alert_id'], first['include_synthetic']) == ('recorded', 'semantic_shift', env.alert['alert_id'], False)
    assert investigate(env, request_id=request) == {**first, 'status': 'duplicate'}
    [row] = env.rows(f'SELECT alert_kind,recent_dependencies,request_id FROM {INVESTIGATIONS}')  # noqa: S608 - fixed table name
    assert (row['alert_kind'], row['request_id']) == ('semantic_shift', 'm2:investigation:' + request)
    assert sorted(dependency['window_id'] for dependency in row['recent_dependencies']) == sorted([env.b, env.w])
    assert {dependency['window_id']: len(dependency['observation_ids']) for dependency in row['recent_dependencies']} == {env.b: 10, env.w: 10}
    assert counts(env) == before
    # IR2 of E2: the alert summary gives the outcome and both window IDs.
    data = env.m2.investigation(first['investigation_id'])
    summary = data['alert']
    assert (summary['method'], summary['outcome'], summary['detection_window_id'], summary['baseline_window_id'], summary['assessment_id']) == (
        'semantic_shift', 'possible_semantic_shift', env.w, env.b, env.alert['assessment_id'])
    assert data['explanation_state'] == 'shown'
    # IR1 gives the summary, the saved investigation and the offer.
    listed = env.m2.get(f'/alerts/semantic_shift/{env.alert["alert_id"]}/investigations')
    assert [item['investigation_id'] for item in listed['data']['investigations']] == [first['investigation_id']]
    assert listed['data']['alert']['baseline_window_id'] == env.b and listed['allowed_actions'] == ['investigate_alert']
    assert counts(env) == before


# E80: lost support.

def test_e80_a_lost_baseline_post_refuses_ic1_and_withholds_a_saved_investigation(env):
    saved = investigate(env)
    env.recent.withdraw('1', OPERATOR)
    assert env.m2.refusal(f'/alerts/semantic_shift/{env.alert["alert_id"]}/investigations', {'include_synthetic': False})[:2] == (
        409, 'alert_context_support_unavailable')
    data = env.m2.investigation(saved['investigation_id'])
    assert data['explanation_state'] == 'withheld' and data['explanation'] is None
    assert env.rows(f'SELECT explanation_withheld FROM {INVESTIGATIONS}')[0]['explanation_withheld'] is True  # noqa: S608 - fixed table name
    assert env.m2.get(f'/alerts/semantic_shift/{env.alert["alert_id"]}/investigations')['allowed_actions'] == []


# E81: unknown alerts and an unknown method.

def test_e81_unknown_alerts_and_methods(env):
    from s24_support import controversy
    from test_s19_live_semantic import positions
    owner = controversy(env.recent)
    owner.model_transport.output = positions(2, 2)
    semantic_alert = owner.detect(env.w, OPERATOR, request_id='c')['alert_id']
    assert semantic_alert
    for identity in (MISSING, semantic_alert, 'x'):
        assert env.m2.error(f'/alerts/semantic_shift/{identity}/investigations') == (404, 'monitoring_semantic_alert_not_found'), identity
    assert env.m2.error(f'/alerts/shift/{env.alert["alert_id"]}/investigations') == (404, 'monitoring_alert_not_found')
    # The shift alert ID is not an alert of the other two methods.
    assert env.m2.error(f'/alerts/controversy/{env.alert["alert_id"]}/investigations') == (404, 'monitoring_semantic_alert_not_found')
    assert env.m2.error(f'/alerts/volume/{env.alert["alert_id"]}/investigations') == (404, 'monitoring_alert_not_found')


# E134 (IC1 part): the damage rule of the shift owner decides `damaged`.

@pytest.mark.parametrize('side', ['detection', 'baseline'])
@pytest.mark.parametrize('case', ['query_list', 'query_number', 'synthetic', 'native_id', 'body', 'source_reference'])
def test_e134_a_damaged_window_value_refuses_ic1(env, side, case):
    saved = investigate(env)
    window = env.w if side == 'detection' else env.b
    member = env.members(window)[0]['observation_id']
    if case.startswith('query'):
        # The producer of the revision row is `RecentMonitoring.configure`; both windows pin revision 1.
        env.sql("UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{query}',%s::jsonb)", '[]' if case == 'query_list' else '5')
    elif case == 'synthetic':
        # The producer of the window row is `RecentMonitoring.poll`.
        env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", window)
    elif case == 'native_id':
        # The producer of the capture row is `RecentMonitoring.poll`.
        env.sql("UPDATE recent_x_observations SET native_id='abc' WHERE id=%s", member)
    elif case == 'body':
        env.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{text}','{}') WHERE id=%s", member)
    else:
        env.sql("UPDATE recent_x_observations SET source_reference='https://x.com/i/status/999999' WHERE id=%s", member)  # 999999 is the native ID of no fixture post.
    assert env.m2.refusal(f'/alerts/semantic_shift/{env.alert["alert_id"]}/investigations', {'include_synthetic': False})[:2] == (
        409, 'monitoring_state_unreadable')
    data = env.m2.investigation(saved['investigation_id'])
    assert data['explanation_state'] == 'unreadable' and data['explanation'] is None
    assert env.rows(f'SELECT explanation_withheld FROM {INVESTIGATIONS}')[0]['explanation_withheld'] is False  # noqa: S608 - fixed table name


def test_e134_variant_the_context_owner_uses_the_shift_rule_only_for_this_kind(env):
    # `synthetic` "false" is damage for the shift owner but not for the installed rule of the recent owner (S24-G21).
    # The producer of the window row is `RecentMonitoring.poll`.
    env.sql("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','\"false\"') WHERE id=%s", env.w)
    context = AlertInvestigations(env.recent)
    with env.db.connect() as connection:
        moment = env.recent.snapshot(connection)
        alert = context.alert(moment, 'semantic_shift', env.alert['alert_id'])
    assert alert['damaged'] is True and set(alert['windows']) == {'detection', 'baseline'}


# E78: the CHECK of `alert_kind` and the migration.

def test_e78_migrate_replaces_the_check_and_keeps_the_rows(env):
    investigate(env)
    # Fault DDL only: the test rebuilds the base state (rows of the two installed kinds and the base CHECK).
    copy_rows(env.db, INVESTIGATIONS, 1, "jsonb_build_object('id',gen_random_uuid(),'request_id','e78-quantitative','alert_kind','quantitative')")
    copy_rows(env.db, INVESTIGATIONS, 1, "jsonb_build_object('id',gen_random_uuid(),'request_id','e78-semantic','alert_kind','semantic')")
    env.sql(f"DELETE FROM {INVESTIGATIONS} WHERE alert_kind='semantic_shift'")  # noqa: S608 - fixed table name
    [name] = [row['conname'] for row in env.rows("SELECT conname FROM pg_constraint WHERE conrelid='monitoring_alert_investigations'::regclass "
                                                  "AND contype='c' AND pg_get_constraintdef(oid) LIKE '%%alert_kind%%'")]
    env.sql(f'ALTER TABLE {INVESTIGATIONS} DROP CONSTRAINT {name}')
    env.sql(f"ALTER TABLE {INVESTIGATIONS} ADD CONSTRAINT {name} CHECK (alert_kind IN ('quantitative', 'semantic'))")
    before = tables(env.db, (INVESTIGATIONS,))
    assert len(before[INVESTIGATIONS]) == 2
    with pytest.raises(psycopg.errors.CheckViolation):
        copy_rows(env.db, INVESTIGATIONS, 1, "jsonb_build_object('id',gen_random_uuid(),'request_id','e78-early','alert_kind','semantic_shift')")
    for _ in range(2):
        AlertInvestigations(env.recent).migrate()
        assert tables(env.db, (INVESTIGATIONS,)) == before
    definitions = [row['d'] for row in env.rows("SELECT pg_get_constraintdef(oid) AS d FROM pg_constraint WHERE "
                                                 "conrelid='monitoring_alert_investigations'::regclass AND contype='c'")]
    assert len([d for d in definitions if 'alert_kind' in d]) == 1
    copy_rows(env.db, INVESTIGATIONS, 1, "jsonb_build_object('id',gen_random_uuid(),'request_id','e78-shift','alert_kind','semantic_shift')")
    with pytest.raises(psycopg.errors.CheckViolation):
        copy_rows(env.db, INVESTIGATIONS, 1, "jsonb_build_object('id',gen_random_uuid(),'request_id','e78-other','alert_kind','other')")
    assert len(env.rows(f'SELECT id FROM {INVESTIGATIONS}')) == 3  # noqa: S608 - fixed table name


def test_ac11_the_context_migration_installs_the_shift_tables(stack):
    recent = RecentMonitoring(stack[0])
    AlertInvestigations(recent).migrate()
    with stack[0].connect() as connection:
        found = [connection.execute('SELECT to_regclass(%s) AS t', (table,)).fetchone()['t'] for table in TABLES]
    assert all(found) and len(found) == 3


def test_e77_ir1_without_the_shift_tables_is_404_and_creates_no_table(stack, tmp_path):
    from smi_ingestion.evidence import EvidenceStore
    from smi_monitoring.promotion import MonitoringPromotion
    from smi_review.api.contracts import PresentationSettings
    from smi_review.api.router import ApiRouter
    from smi_review.investigation_reads import InvestigationReads
    env = Shift(stack, tmp_path)
    reads = InvestigationReads(env.recent, AlertInvestigations(env.recent), MonitoringPromotion(env.recent, EvidenceStore(env.db, None)),
                               lambda: OPERATOR, monitoring_operator=True)
    router = ApiRouter(actor=OPERATOR, csrf='t', routes=reads.routes(), presentation=PresentationSettings(30, 15))
    response = router.handle('GET', f'/api/v1/monitoring/alerts/semantic_shift/{MISSING}/investigations')
    assert response.status == 404 and b'monitoring_semantic_alert_not_found' in response.body
    assert env.table_rows() == {}


def test_ac11_another_workspace_does_not_see_the_alert(env):
    other = RecentMonitoring(env.db, 'other-workspace', operators=frozenset({'reader'}))
    context = AlertInvestigations(other)
    actor = ActorContext('other-workspace', 'reader', 'human')
    with pytest.raises(EvidenceError) as caught:
        context.save('semantic_shift', env.alert['alert_id'], actor, request_id='w')
    assert caught.value.code == 'monitoring_semantic_alert_not_found'
    assert tables(env.db, OWNER_TABLES)[INVESTIGATIONS] == []
