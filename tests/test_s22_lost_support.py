"""S22 rows of AC3, AC4 and AC9 about lost support in IR2: the alert support and the explanation state come from one
transaction during a policy change (E56), and three kinds of lost support withhold the explanation and keep every pinned
ID (E106).

The real owners make the alert, the investigation and the KB support. A test that writes a stored value says so beside
the write.
"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from psycopg.types.json import Jsonb

from s22_support import OPERATOR, READER, case, execute, kb_account, kb_post, rows, volume_case
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
from smi_ingestion.dependencies import SourceDependencies
from smi_knowledge import KnowledgeQueries, KnowledgeStore, QueryScope
from smi_monitoring.context import AlertInvestigations
from test_recent_monitoring import POLICY, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
# The rows that mix the bound Python clock with PostgreSQL now() are not in the shifted subset: a shift of
# SMI_TEST_CLOCK_SHIFT_DAYS moves only the Python clock, so their governed reads see two clocks that disagree.


def blocked_by(db, pid):
    """Wait until another backend waits for the backend `pid`; return the waiting backend."""
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        with db.connect() as observer:
            row = observer.execute('SELECT pid FROM pg_stat_activity WHERE %s=ANY(pg_blocking_pids(pid))', (pid,)).fetchone()
        if row:
            return row['pid']
        time.sleep(0.01)
    raise AssertionError('no backend waited for the held transaction')


def pause(monkeypatch, owner, name):
    """Hold the first call of `owner.name` inside its transaction; return `(reached, release, pids)`."""
    original, reached, release, pids = getattr(owner, name), threading.Event(), threading.Event(), []

    def paused(self, connection, *args, **kwargs):
        if not pids:
            pids.append(connection.info.backend_pid)
            reached.set()
            assert release.wait(30)
        return original(self, connection, *args, **kwargs)
    monkeypatch.setattr(owner, name, paused)
    return reached, release, pids


# --- E56: one transaction gives the alert support and the explanation state ---------------------------------------------

@pytest.mark.clock_sensitive
@pytest.mark.parametrize('change', [{'can_display': False}, {'revoked': True}], ids=['display', 'revoked'])
@pytest.mark.parametrize('first', ['read', 'change'])
def test_e56_the_alert_support_and_the_state_come_from_one_transaction(stack, tmp_path, monkeypatch, change, first):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e56')
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    path = '/alert-investigations/' + saved
    assert (m2.investigation(saved)['alert']['current_support'], m2.investigation(saved)['explanation_state']) == ('available', 'shown')
    if first == 'read':
        # IR2 has read the alert (`record` reads it before the KB result) and holds its transaction.
        reached, release, pids = pause(monkeypatch, AlertInvestigations, '_knowledge')
    else:
        # The policy change has written the new policy and holds its transaction.
        reached, release, pids = pause(monkeypatch, SourceDependencies, 'update_policy')
    read = lambda: m2.send('GET', path)  # noqa: E731
    policy = lambda: m2.recent.set_policy({**POLICY, **change}, OPERATOR, expected_version=1)  # noqa: E731
    with ThreadPoolExecutor(2) as pool:
        held = pool.submit(read if first == 'read' else policy)
        assert reached.wait(30)
        waiting = pool.submit(policy if first == 'read' else read)
        blocked_by(m2.db, pids[0])
        assert not waiting.done()
        release.set()
        answers = held.result(30), waiting.result(30)
    status, body = answers[0] if first == 'read' else answers[1]
    assert status == 200 and body['content_state'] == 'governed'
    data = body['data']
    expected = ('available', 'shown') if first == 'read' else ('unavailable', 'withheld')
    assert (data['alert']['current_support'], data['explanation_state']) == expected
    assert (data['explanation'] is None) is (first == 'change')
    after = m2.investigation(saved)
    assert (after['alert']['current_support'], after['explanation_state'], after['explanation']) == ('unavailable', 'withheld', None)


# --- E106: three records of lost support ---------------------------------------------------------------------------------

def supersede(m2, stack, post, account):
    """A second mapping of the account observation supersedes the pinned derivation (`CanonicalWriter.apply`)."""
    key = ExternalKey('test', 'public', 'account', 'cushion-context')
    CanonicalWriter(m2.db).apply(account.id, NormalizedBatch((key,), (FieldCandidate(key, 'handle', 'observed', 'cushion-corrected', '$.handle'),), ()),
                                 'corrected:v2')


def withdraw_claim(m2, stack, post, account):
    """The knowledge owner withdraws the supported claims of the post; the post keeps its source permission.

    A read of the claims while the source denies retention purges them (`KnowledgeStore.read_interpretations`); a
    purged claim stays withdrawn after the permission returns. The test writes the stored source policy of the post two
    times, as the installed policy tests do (`tests/test_current_comparisons.py`)."""
    [stored] = rows(m2.db, 'SELECT policy FROM source_observations WHERE id=%s', (post['observation_id'],))
    policy = stored['policy']
    statement = 'UPDATE source_observations SET policy=%s WHERE id=%s'
    execute(m2.db, statement, (Jsonb({**policy, 'can_retain': False}), post['observation_id']))
    KnowledgeStore(m2.db).read_interpretations(tuple(post['interpretation_ids']), READER)
    execute(m2.db, statement, (Jsonb(policy), post['observation_id']))
    states = KnowledgeQueries(m2.db).validity(post['interpretation_ids'], READER)['states']
    assert set(states.values()) == {'withdrawn'}


RECORDS = {'superseded_derivation': supersede, 'withdrawn_claim': withdraw_claim}


@pytest.mark.parametrize('record', ['superseded_derivation', 'withdrawn_claim', 'withdrawn_alert_window'])
def test_e106_lost_support_withholds_and_keeps_every_pinned_id(stack, tmp_path, record):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    post = kb_post(stack, 'e106', 'cushion Orbelle Lumen Serum routine')
    publication, account = kb_account(stack, 'e106-account')
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    before = m2.investigation(saved)
    knowledge = before['knowledge']
    assert before['explanation_state'] == 'shown' and knowledge['member_count'] == 2 and knowledge['claim_count'] >= 1
    kinds = {row['kind'] for row in knowledge['support']}
    assert kinds == {'assertion', 'interpretation'} and len(knowledge['support']) == knowledge['support_count']
    if record == 'withdrawn_alert_window':
        native = next(member['native_id'] for member in m2.data('/windows/' + detection)['members'] if member['state'] == 'available')
        m2.recent.withdraw(native, OPERATOR)
    else:
        RECORDS[record](m2, stack, post, account)
    # Each record loses one kind of support only: the KB owner and IR2 show which one.
    statuses = KnowledgeQueries(m2.db).statuses(knowledge['result_id'], READER)
    permitted = {key: all(value[name] for name in ('can_process', 'can_display', 'can_retain')) for key, value in statuses.items()}
    current = {key: value['current'] for key, value in statuses.items()}
    assert permitted == {post['observation_id']: True, account.id: True}
    assert current == {post['observation_id']: True, account.id: record != 'superseded_derivation'}
    assert m2.investigation(saved)['alert']['current_support'] == ('unavailable' if record == 'withdrawn_alert_window' else 'available')
    _, newer = kb_account(stack, 'e106-newer', native_id='cushion-newer')
    # The positive control of "no newer publication": a new search finds the newer publication.
    found = KnowledgeQueries(m2.db).search(QueryScope(text='cushion', limit=20), READER, request_id='e106-newer')['members']
    assert newer.id in {member['observation_id'] for member in found}
    for _ in range(2):
        after = m2.investigation(saved)
        assert (after['explanation_state'], after['explanation']) == ('withheld', None)
        assert after['knowledge']['result_id'] == knowledge['result_id']
        assert [m['observation_id'] for m in after['knowledge']['members']] == [m['observation_id'] for m in knowledge['members']]
        assert after['knowledge']['support'] == knowledge['support'] and after['knowledge']['support_count'] == knowledge['support_count']
    [row] = m2.data(f'/alerts/volume/{alert["alert_id"]}/investigations')['investigations']
    assert row['explanation_state'] == 'withheld'


# --- S22-R1 C3 (decision S22-R1D1): readable lost support of the alert beside a damaged capture ----------------------

def stored_flag(m2):
    return rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld']


@pytest.mark.parametrize('method', ['volume', 'controversy'])
def test_s22_r1_c3_readable_lost_support_beside_a_damaged_capture(stack, tmp_path, method):
    m2, alert, windows = case(method, stack, tmp_path)
    saved = m2.investigate(method, alert['alert_id'])['investigation_id']
    captures = m2.recent.read_window(windows[-1], OPERATOR)['observations']
    withdrawn = captures[0]
    damaged = next(capture for capture in captures[1:] if capture['native_id'] != withdrawn['native_id'])
    [kept] = rows(m2.db, 'SELECT body::text AS v FROM recent_x_observations WHERE id=%s', (damaged['observation_id'],))
    # The recent owner wrote the capture; the test writes the damaged body of E135.
    execute(m2.db, "UPDATE recent_x_observations SET body='5'::jsonb WHERE id=%s", (damaged['observation_id'],))
    # The control: damage alone gives `unreadable` and stores no flag.
    assert m2.investigation(saved)['explanation_state'] == 'unreadable' and stored_flag(m2) is False
    m2.recent.withdraw(withdrawn['native_id'], OPERATOR)
    data = m2.investigation(saved)
    assert (data['explanation_state'], data['explanation']) == ('withheld', None) and stored_flag(m2) is True
    execute(m2.db, 'UPDATE recent_x_observations SET body=%s::jsonb WHERE id=%s', (kept['v'], damaged['observation_id']))
    assert m2.investigation(saved)['explanation_state'] == 'withheld'


@pytest.mark.parametrize('change', [{'can_display': False}, {'can_process': False}], ids=['display', 'process'])
def test_s22_r1_c3_a_denied_policy_beside_a_damaged_capture_time(stack, tmp_path, change):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    capture = m2.recent.read_window(detection, OPERATOR)['observations'][0]['observation_id']
    [kept] = rows(m2.db, 'SELECT captured_at::text AS v FROM recent_x_observations WHERE id=%s', (capture,))
    m2.recent.set_policy({**POLICY, **change}, OPERATOR, expected_version=1)
    # The recent owner wrote the capture; the test writes a time that Python cannot hold.
    execute(m2.db, "UPDATE recent_x_observations SET captured_at='9999-12-31T23:59:59-05:00' WHERE id=%s", (capture,))
    data = m2.investigation(saved)
    assert (data['explanation_state'], data['explanation']) == ('withheld', None) and stored_flag(m2) is True
    m2.recent.set_policy(POLICY, OPERATOR, expected_version=2)
    execute(m2.db, 'UPDATE recent_x_observations SET captured_at=%s::timestamptz WHERE id=%s', (kept['v'], capture))
    assert m2.investigation(saved)['explanation_state'] == 'withheld'
