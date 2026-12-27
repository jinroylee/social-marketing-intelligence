"""S22 rows of AC1-AC7 and AC9 that need more than one owner: failures before commit, saved form rows, the process
clock, the matching rule of the query owner, the result limit and inherited denial (E02, E08, E50-E54, E57, E99, E101,
E103, E104, E149)."""

import uuid
from datetime import timedelta

import psycopg
import pytest

from s22_support import OPERATOR, READER, kb_account, promotion_case, rows, tables, volume_case
from smi_knowledge import KnowledgePublications, KnowledgeQueries, QueryScope
from test_recent_monitoring import POLICY, no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive
no_external_io = recent_no_external_io


def ic1(alert):
    return f'/alerts/volume/{alert["alert_id"]}/investigations'


def ic2(window_id):
    return f'/windows/{window_id}/promotions'


def test_e02_the_members_are_those_of_the_installed_query_owner(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e02-a', native_id='cushionette')
    kb_account(stack, 'e02-b', native_id='cushion')
    saved = m2.investigate('volume', alert['alert_id'])
    installed = m2.investigations.investigate('quantitative', alert['alert_id'], READER, request_id='e02-installed')
    members = [member['observation_id'] for member in m2.investigation(saved['investigation_id'])['knowledge']['members']]
    assert sorted(members) == sorted(member['observation_id'] for member in installed['knowledge_context']['members'])
    assert len(members) == 2


def test_e08_twenty_five_matches_give_twenty_members_and_the_limit_flag(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    for index in range(25):
        kb_account(stack, f'e08-{index}', native_id=f'cushion-{index:02d}')
    knowledge = m2.investigation(m2.investigate('volume', alert['alert_id'])['investigation_id'])['knowledge']
    assert knowledge['member_count'] == 20 and len(knowledge['members']) == 20
    assert knowledge['coverage']['result_limit_reached'] is True


def test_e149_one_cjk_character_is_a_gap_with_its_diagnostic(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    # The topic owner wrote the frozen wording; the test writes the one-character wording of E149 into the alert method.
    rows(m2.db, "UPDATE monitoring_topic_revisions SET document=jsonb_set(document,'{query}','\"신\"') RETURNING 1")
    kb_account(stack, 'e149', native_id='신작')
    data = m2.investigation(m2.investigate('volume', alert['alert_id'])['investigation_id'])
    assert data['knowledge']['member_count'] == 0 and data['gaps'] == ['existing_kb_context_missing']
    assert data['knowledge']['coverage']['diagnostics'] == ['insufficient_single_character_cjk']
    assert data['knowledge']['unknowns'].count('insufficient_single_character_cjk') == 1


def test_e50_two_reads_change_no_row(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e50')
    saved = m2.investigate('volume', alert['alert_id'])
    before = tables(m2.db)
    first, second = m2.investigation(saved['investigation_id']), m2.investigation(saved['investigation_id'])
    assert first == second and first['explanation_state'] == 'shown' and tables(m2.db) == before


def test_e51_refusals_change_no_owner_table(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    request = str(uuid.uuid4())
    m2.investigate('volume', alert['alert_id'], request_id=request)
    refusals = [(ic1(alert), {'include_synthetic': 1}, None), (ic1(alert), {'include_synthetic': True}, request),
                (ic2(detection), {'observation_ids': [str(uuid.uuid4()) for _ in range(21)]}, None), (ic2(detection), {'observation_ids': []}, None),
                (ic2(str(uuid.uuid4())), {'observation_ids': [str(uuid.uuid4())]}, None),
                (f'/alerts/volume/{uuid.uuid4()}/investigations', {'include_synthetic': False}, None)]
    before = tables(m2.db)
    for path, payload, request_id in refusals:
        status, body = m2.post(path, payload, request_id=request_id)
        assert status in (400, 404, 409) and 'error' in body
    assert tables(m2.db) == before


def test_e52_a_failure_after_the_kb_result_and_the_exact_resend(stack, tmp_path, monkeypatch):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e52')
    original = KnowledgeQueries.search

    def failing(self, *args, **kwargs):
        result = original(self, *args, **kwargs)
        assert result['result_id']
        raise psycopg.OperationalError('the connection closed before commit')
    monkeypatch.setattr(KnowledgeQueries, 'search', failing)
    request = str(uuid.uuid4())
    status, body = m2.post(ic1(alert), {'include_synthetic': False}, request_id=request)
    assert (status, body['error']['retry_kind']) == (503, 'unknown-external-response')
    assert rows(m2.db, 'SELECT count(*) AS n FROM monitoring_alert_investigations')[0]['n'] == 0
    assert rows(m2.db, 'SELECT count(*) AS n FROM knowledge_query_results')[0]['n'] == 0
    monkeypatch.setattr(KnowledgeQueries, 'search', original)
    assert m2.investigate('volume', alert['alert_id'], request_id=request)['status'] == 'recorded'


def test_e53_a_failure_after_the_second_of_three_publications_and_the_exact_resend(stack, tmp_path, monkeypatch):
    from support.clock import BASE
    now = BASE.replace(minute=0, second=0, microsecond=0)
    record = {'capture_id': 'c', 'native_id': '11', 'text': 'A cushion', 'published_at': (now - timedelta(minutes=90)).isoformat(),
              'captured_at': (now - timedelta(hours=1)).isoformat(), 'metric_measured_at': (now - timedelta(hours=1)).isoformat(), 'metrics': {}}
    m2, window = promotion_case(stack, tmp_path, records=[{**record, 'native_id': str(11 + n), 'capture_id': f'c{n}'} for n in range(3)])
    ids = [row['observation_id'] for row in window['observations']]
    original, calls = KnowledgePublications.publish, []

    def failing(self, *args, **kwargs):
        calls.append(1)
        if len(calls) == 3:
            raise psycopg.OperationalError('the connection closed before commit')
        return original(self, *args, **kwargs)
    monkeypatch.setattr(KnowledgePublications, 'publish', failing)
    request = str(uuid.uuid4())
    status, body = m2.post(ic2(window['window_id']), {'observation_ids': ids}, request_id=request)
    assert (status, body['error']['retry_kind']) == (503, 'unknown-external-response') and len(calls) == 3
    assert rows(m2.db, 'SELECT count(*) AS n FROM monitoring_promotions')[0]['n'] == 0
    assert rows(m2.db, 'SELECT count(*) AS n FROM knowledge_publications')[0]['n'] == 0
    monkeypatch.setattr(KnowledgePublications, 'publish', original)
    saved = m2.promote(window['window_id'], ids, request_id=request)
    assert saved['status'] == 'recorded'
    assert [item['state'] for item in m2.data('/promotions/' + saved['promotion_id'])['items']] == ['published'] * 3


def test_e54_rows_of_the_english_forms(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    investigation = m2.investigations.investigate('quantitative', alert['alert_id'], READER, request_id='browser-context')
    promotion = m2.promotions.promote(detection, (str(uuid.uuid4()),), OPERATOR, request_id='browser-context')
    assert [row['investigation_id'] for row in m2.data(ic1(alert))['investigations']] == [investigation['investigation_id']]
    assert m2.data('/alert-investigations/' + investigation['investigation_id'])['investigation_id'] == investigation['investigation_id']
    assert [row['promotion_id'] for row in m2.data(ic2(detection))['promotions']] == [promotion['promotion_id']]
    assert m2.data('/promotions/' + promotion['promotion_id'])['promotion_id'] == promotion['promotion_id']
    for _ in range(3):
        assert m2.investigate('volume', alert['alert_id'])['status'] == 'recorded'
    assert m2.promote(detection, [str(uuid.uuid4())])['status'] == 'recorded'


@pytest.mark.parametrize('offset', [timedelta(milliseconds=-10), timedelta(seconds=-1), timedelta(seconds=1)])
def test_e57_a_process_clock_near_the_database_clock(stack, tmp_path, offset):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e57')
    saved = m2.investigate('volume', alert['alert_id'])
    clock = m2.recent.clock
    m2.recent.clock = lambda: clock() + offset
    for path in (ic1(alert), '/alert-investigations/' + saved['investigation_id'], ic2(detection)):
        envelope = m2.get(path)
        assert envelope['content_state'] == 'governed' and 'reason' not in envelope['data'], path


# --- AC7: inherited denial (the readers run with no call of the promotion owner before them) ---

CHANGES = {'withdrawal': None, 'revoked': {'revoked': True}, 'retention': {'can_retain': False}, 'policy_end': {'expires_at': '2020-01-01T00:00:00+00:00'}}


@pytest.mark.parametrize('change', list(CHANGES))
def test_e99_each_reader_denies_the_copy(stack, tmp_path, change):
    m2, window = promotion_case(stack, tmp_path)
    ids = [row['observation_id'] for row in window['observations']]
    saved = m2.promote(window['window_id'], ids)
    publications = [item['publication_id'] for item in m2.data('/promotions/' + saved['promotion_id'])['items']]
    queries = KnowledgeQueries(m2.db)
    pinned = queries.search(QueryScope(text='cushion'), READER, request_id='e99-before', include_synthetic=True)
    assert len(pinned['members']) == 2
    if CHANGES[change] is None:
        m2.recent.withdraw(window['observations'][0]['native_id'], OPERATOR)
        m2.recent.withdraw(window['observations'][1]['native_id'], OPERATOR)
    else:
        m2.recent.set_policy({**POLICY, **CHANGES[change]}, OPERATOR, expected_version=1)
    for publication in publications:
        member = KnowledgePublications(m2.db).read(publication, READER, include_synthetic=True)['members'][0]
        assert member['availability'] == 'unavailable' and 'assertions' not in member
    assert queries.search(QueryScope(text='cushion'), READER, request_id='e99-after', include_synthetic=True)['members'] == []
    assert {member['availability'] for member in queries.read(pinned['result_id'], READER, include_synthetic=True)['members']} == {'unavailable'}


@pytest.mark.parametrize('change, purged', [({'can_process': False}, False), ({'revoked': True}, True)])
def test_e101_a_permission_that_returns(stack, tmp_path, change, purged):
    m2, window = promotion_case(stack, tmp_path)
    capture = window['observations'][0]['observation_id']
    first = m2.data('/promotions/' + m2.promote(window['window_id'], [capture])['promotion_id'])['items'][0]
    m2.recent.set_policy({**POLICY, **change}, OPERATOR, expected_version=1)
    m2.recent.set_policy(POLICY, OPERATOR, expected_version=2)
    member = KnowledgePublications(m2.db).read(first['publication_id'], READER, include_synthetic=True)['members'][0]
    assert (member['availability'] == 'unavailable') is purged
    again = m2.promote(window['window_id'], [capture])
    item = m2.data('/promotions/' + again['promotion_id'])['items'][0]
    assert item['state'] == ('publication_unavailable' if purged else 'publication_reused') and item['publication_id'] == first['publication_id']


def test_e103_unknown_times_stay_null(stack, tmp_path):
    from support.clock import BASE
    now = BASE.replace(minute=0, second=0, microsecond=0)
    record = {'capture_id': 'unknown', 'native_id': '99', 'text': 'cushion with missing fields', 'published_at': (now - timedelta(minutes=30)).isoformat(),
              'captured_at': None, 'metric_measured_at': None, 'metrics': {}}
    m2, window = promotion_case(stack, tmp_path, records=[record])
    saved = m2.promote(window['window_id'], [window['observations'][0]['observation_id']])
    publication = m2.data('/promotions/' + saved['promotion_id'])['items'][0]['publication_id']
    member = KnowledgePublications(m2.db).read(publication, READER, include_synthetic=True)['members'][0]
    assert member['captured_at'] is None and member['source_as_of'] is None and member['coverage']['metric_measured_at'] is None
    assert member['ingested_at'] is not None


def test_e104_a_synthetic_copy_needs_the_synthetic_read(stack, tmp_path):
    from smi_ingestion.evidence import EvidenceError
    m2, window = promotion_case(stack, tmp_path)
    saved = m2.promote(window['window_id'], [window['observations'][0]['observation_id']])
    publication = m2.data('/promotions/' + saved['promotion_id'])['items'][0]['publication_id']
    with pytest.raises(EvidenceError, match='synthetic_evidence_excluded'):
        KnowledgePublications(m2.db).read(publication, READER)
    assert KnowledgePublications(m2.db).read(publication, READER, include_synthetic=True)['members'][0]['synthetic'] is True
