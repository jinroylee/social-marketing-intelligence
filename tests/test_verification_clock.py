"""Observable eligibility boundaries under both normal and shifted fixture time."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from smi_costs import CostScope, SyntheticOperationAdapter, SyntheticResult, UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_knowledge import KnowledgeQueries, QueryScope
from smi_monitoring.recent import RecentMonitoring
from support.clock import BASE, Clock
from test_assistant import configured, publish
from test_publications import HUMAN, WORKER


pytestmark = pytest.mark.clock_sensitive


def test_relative_clock_values_binding_and_restoration(monkeypatch):
    clock, other = Clock(), Clock()
    module = SimpleNamespace(datetime=datetime)
    assert clock.days_ago(1) == BASE - timedelta(days=1)
    assert clock.within_retention(24) == BASE - timedelta(hours=12)
    with monkeypatch.context() as binding:
        clock.bind(binding, module)
        assert module.datetime.now(timezone.utc) == BASE
        assert isinstance(BASE, module.datetime)
        assert module.datetime.fromisoformat(BASE.isoformat()) == BASE
        assert module.datetime(2026, 1, 1, tzinfo=timezone.utc).year == 2026
        assert module.datetime.now() == BASE.astimezone().replace(tzinfo=None)
        clock.advance(days=1)
        assert module.datetime.now(timezone.utc) == BASE + timedelta(days=1)
        assert other() == BASE
    assert module.datetime is datetime
    with pytest.raises(ValueError, match='requires a timezone'):
        Clock(datetime(2026, 1, 1))


@pytest.mark.parametrize('age_days,expected', [(1, 'fresh'), (31, 'stale'), (None, 'unknown')])
def test_public_query_and_assistant_keep_source_capture_freshness(stack, verification_clock, age_days, expected):
    captured = verification_clock.days_ago(age_days) if age_days is not None else None
    publish(stack, captured_at=captured)
    queries = KnowledgeQueries(stack[0])
    scope = QueryScope(limit=20, max_age_seconds=30 * 86400)
    query = queries.search(scope, HUMAN, request_id='capture-age')
    member = query['members'][0]
    assert member['freshness']['state'] == expected
    assert member['captured_at'] == (captured.isoformat() if captured else None)
    if expected == 'unknown':
        assert member['freshness']['reason'] == 'capture_time_unknown'
    assistant, _, model = configured(stack[0])
    answer = assistant.ask('What is known?', HUMAN, request_id='capture-age', scope=scope)
    assert answer['status'] == 'succeeded'
    assert answer['findings'][0]['freshness']['state'] == expected
    assert ('stale_source_capture' in answer['limits']) is (expected == 'stale')
    assert len(model.calls) == 1
    if expected == 'fresh':
        verification_clock.advance(days=30)
        assert queries.read(query['result_id'], HUMAN)['members'][0]['freshness']['state'] == 'stale'
        assert 'stale_source_capture' in assistant.read(answer['answer_id'], HUMAN)['limits']
        assert len(model.calls) == 1


def test_accounting_admission_crosses_start_and_end_without_extra_external_calls(stack, verification_clock):
    costs = UsageAccounting(stack[0])
    costs.migrate()
    start = verification_clock() + timedelta(hours=1)
    end = verification_clock() + timedelta(hours=2)
    costs.configure_scope(CostScope('boundary', 'synthetic-local', 'fixture', 'metered', 'USD',
        start.isoformat(), end.isoformat(), unit='request', unit_rate='1', rate_version='v1'), HUMAN)
    costs.configure_ceiling('boundary', HUMAN, amount='10', currency='USD', period_start=start.isoformat(), period_end=end.isoformat())
    calls = []

    def external(bound):
        calls.append(bound)
        return SyntheticResult('returned', '1')

    adapter = SyntheticOperationAdapter(costs, 'boundary', max_units='1')
    before = adapter.execute(WORKER, request_id='before', method='fixture-v1', call=external)
    assert before['status'] == 'refused' and before['reason'] == 'cost_accounting_period_inactive'
    assert calls == []
    verification_clock.advance(hours=1)
    active = adapter.execute(WORKER, request_id='active', method='fixture-v1', call=external)
    assert active['status'] == 'executed' and active['value'] == 'returned'
    assert calls == ['1']
    verification_clock.advance(hours=1)
    after = adapter.execute(WORKER, request_id='after', method='fixture-v1', call=external)
    assert after['status'] == 'refused' and after['reason'] == 'cost_accounting_period_inactive'
    assert calls == ['1']


def test_live_window_crosses_rolling_seven_day_boundary_without_another_request(stack, tmp_path, monkeypatch, verification_clock):
    from test_live_recent import boundary, enabled, response, setup_polling, WORKER as POLLER
    from test_recent_monitoring import OPERATOR

    verification_clock.at = verification_clock().replace(minute=0, second=0, microsecond=0)
    end = verification_clock() - timedelta(days=7) + timedelta(hours=2)
    item = {**response()['data'][0], 'created_at': (end - timedelta(minutes=90)).isoformat()}
    sent = boundary(monkeypatch, [(200, response(data=[item]))])
    _, poller, _ = setup_polling(stack, tmp_path, config=enabled(), clock=verification_clock, window_end=end.isoformat())
    result = poller.run_due(POLLER)
    assert result['status'] == 'collected' and len(sent) == 1
    poller.deactivate('cushion', OPERATOR)
    verification_clock.advance(seconds=1)
    with pytest.raises(EvidenceError, match='live_x_recent_time_limit'):
        poller.activate('cushion', OPERATOR, expected_topic_version=1, first_window_end=end.isoformat(), request_id='past-boundary')
    assert len(sent) == 1


def test_ingestion_later_clock_purges_support_despite_earlier_parent_clock(stack, tmp_path, verification_clock):
    from smi_knowledge import KnowledgePublications
    from test_monitoring_promotion import prepared, OPERATOR, POLICY, READER

    recent, promotion, window = prepared(stack, tmp_path)
    selected = window['observations'][0]['observation_id']
    result = promotion.promote(window['window_id'], (selected,), OPERATOR, request_id='conservative-clock')
    publication_id = result['items'][0]['publication_id']
    assert KnowledgePublications(stack[0]).read(publication_id, READER, include_synthetic=True)['members'][0]['availability'] == 'available'
    parent_instant = recent.clock()
    verification_clock.advance(hours=25)
    assert recent.clock() == parent_instant
    recent.set_policy(POLICY, OPERATOR, expected_version=1)
    verification_clock.at = parent_instant
    assert KnowledgePublications(stack[0]).read(publication_id, READER, include_synthetic=True)['members'][0]['availability'] == 'unavailable'
    assert KnowledgeQueries(stack[0]).search(QueryScope(), READER, request_id='no-recovery', include_synthetic=True)['members'] == []


@pytest.mark.unbound_clock
def test_unbound_default_clock_and_public_query_follow_real_utc(stack):
    before = datetime.now(timezone.utc)
    observed = RecentMonitoring(stack[0]).clock()
    after = datetime.now(timezone.utc)
    assert before <= observed <= after
    publish(stack, captured_at=before - timedelta(hours=1))
    query = KnowledgeQueries(stack[0]).search(QueryScope(max_age_seconds=86400), HUMAN, request_id='real-default-clock')
    freshness = query['members'][0]['freshness']
    assert freshness['state'] == 'fresh'
    assert 3600 <= freshness['age_seconds'] <= 3600 + int((datetime.now(timezone.utc) - before).total_seconds())
