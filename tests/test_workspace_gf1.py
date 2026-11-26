"""S10 GF1 (S10-GATE-P1, P1b): each owner checked time, frontier and expiry list is checked before composition."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from smi_campaigns import reads
from smi_ingestion.evidence_sets import EvidenceSetReader
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeQueries
from test_workspace_current import current
from test_campaigns import campaigns as campaigns_fixture
from test_workspace_inspector import big_candidate, candidate_with_support, get, sql, workspace as workspace_fixture

campaigns = campaigns_fixture
workspace = workspace_fixture


def inspect(app, candidate_id):
    return get(app, f'/evidence/candidates/{candidate_id}')[1]


def breaking(kind):
    """Return a function that damages one owner result in the named way."""
    def damage(result):
        result = dict(result)
        checked = result.get('checked_at')
        if kind == 'checked_missing':
            result.pop('checked_at', None)
        elif kind == 'checked_naive':
            result['checked_at'] = checked.replace(tzinfo=None)
        elif kind == 'checked_not_time':
            result['checked_at'] = checked.isoformat()
        elif kind == 'frontier_empty':
            result['frontier'] = ''
        elif kind == 'frontier_missing':
            result.pop('frontier', None)
        elif kind == 'expiries_missing':
            result.pop('expiries', None)
        elif kind == 'expiry_past':
            result['expiries'] = [*result.get('expiries', []), checked - timedelta(seconds=1)]
        elif kind == 'expiry_at_checked':
            result['expiries'] = [*result.get('expiries', []), checked]
        elif kind == 'expiry_naive':
            result['expiries'] = [*result.get('expiries', []), (checked + timedelta(seconds=5)).replace(tzinfo=None)]
        elif kind == 'expiry_not_time':
            result['expiries'] = [*result.get('expiries', []), (checked + timedelta(seconds=5)).isoformat()]
        return result
    return damage


BREAKAGES = ('checked_missing', 'checked_naive', 'checked_not_time', 'frontier_empty', 'frontier_missing', 'expiries_missing',
             'expiry_past', 'expiry_at_checked', 'expiry_naive', 'expiry_not_time')


def patch(monkeypatch, owner, damage):
    if owner == 'campaigns':
        original = reads.campaign_validity
        monkeypatch.setattr(reads, 'campaign_validity', lambda *a, **k: damage(original(*a, **k)))
        return
    cls, name = {'ingestion_frozen': (EvidenceSetReader, 'validity'), 'ingestion_current': (IngestedEvidence, 'validity'),
                 'knowledge': (KnowledgeQueries, 'validity')}[owner]
    original = getattr(cls, name)
    monkeypatch.setattr(cls, name, lambda *a, **k: damage(original(*a, **k)))


def assert_withheld_unavailable(body, candidate_id):
    assert body['content_state'] == 'withheld' and body['frontier'] is None and body['display_valid_until'] is None
    assert body['data'] == {'selection': {'kind': 'comparison_candidate', 'candidate_id': candidate_id}, 'reason': 'unavailable'}


@pytest.mark.parametrize('kind', BREAKAGES)
@pytest.mark.parametrize('owner', ['campaigns', 'ingestion_frozen', 'knowledge'])
def test_each_frozen_owner_value_is_checked_before_composition(workspace, monkeypatch, owner, kind):
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    assert inspect(app, candidate_id)['content_state'] == 'governed'
    patch(monkeypatch, owner, breaking(kind))
    assert_withheld_unavailable(inspect(app, candidate_id), candidate_id)


@pytest.mark.parametrize('kind', BREAKAGES)
@pytest.mark.parametrize('owner', ['campaigns', 'ingestion_current'])
def test_each_current_knowledge_owner_value_is_checked_before_composition(stack, monkeypatch, owner, kind):
    app, _, _, _, candidate_id, _ = current(stack)
    assert inspect(app, candidate_id)['content_state'] == 'governed'
    patch(monkeypatch, owner, breaking(kind))
    assert_withheld_unavailable(inspect(app, candidate_id), candidate_id)


def test_envelope_uses_the_earliest_owner_checked_time(workspace, monkeypatch):
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    seen = {}
    original = KnowledgeQueries.validity

    def earlier(*args, **kwargs):
        result = original(*args, **kwargs)
        seen['checked'] = result['checked_at'] - timedelta(seconds=10)
        return {**result, 'checked_at': seen['checked']}
    monkeypatch.setattr(KnowledgeQueries, 'validity', earlier)
    body = inspect(app, candidate_id)
    assert body['content_state'] == 'governed'
    assert datetime.fromisoformat(body['checked_at']) == seen['checked']
    assert datetime.fromisoformat(body['display_valid_until']) == seen['checked'] + timedelta(seconds=30)


def test_expiry_lists_of_all_owners_are_joined(stack, workspace, monkeypatch):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 2)
    now = sql(store.db, 'SELECT now() AS now')[0]['now']
    sql(store.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{expires_at}',to_jsonb(%s::text)) WHERE id=%s",
        ((now + timedelta(seconds=20)).isoformat(), observations[0]))
    original = reads.campaign_validity
    owner_expiry = {}

    def with_expiry(*args, **kwargs):
        result = original(*args, **kwargs)
        owner_expiry['at'] = result['checked_at'] + timedelta(seconds=12)
        return {**result, 'expiries': [owner_expiry['at']]}
    body = inspect(app, candidate_id)
    assert datetime.fromisoformat(body['display_valid_until']) == now + timedelta(seconds=20)
    monkeypatch.setattr(reads, 'campaign_validity', with_expiry)
    body = inspect(app, candidate_id)
    assert datetime.fromisoformat(body['display_valid_until']) == owner_expiry['at']


def test_ingestion_owner_returns_only_nominated_display_expiries(stack, workspace):
    app, store, created, _ = workspace
    _, observations = big_candidate(stack, store, created, 2)
    now = sql(store.db, 'SELECT now() AS now')[0]['now']
    for observation_id, seconds in zip(observations, (20, 5), strict=True):
        sql(store.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{expires_at}',to_jsonb(%s::text)) WHERE id=%s",
            ((now + timedelta(seconds=seconds)).isoformat(), observation_id))
    dataset = sql(store.db, 'SELECT dataset_id FROM evidence_set_members WHERE observation_id=%s', (observations[0],))[0]['dataset_id']
    reader = EvidenceSetReader(store.db)
    everything = reader.validity(dataset, observations, app.actor)
    nominated = reader.validity(dataset, observations, app.actor, display_ids=[observations[0]])
    assert len(everything['expiries']) == 2 and nominated['expiries'] == [now + timedelta(seconds=20)]
    assert nominated['frontier'] == everything['frontier']


UNCONVERTIBLE = {
    'checked_max_minus_five': lambda r: {**r, 'checked_at': datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone(-timedelta(hours=5)))},
    'expiry_min_plus_five': lambda r: {**r, 'expiries': [*r['expiries'], datetime(1, 1, 1, tzinfo=timezone(timedelta(hours=5)))]},
    'checked_plus_max_age_overflows': lambda r: {**r, 'checked_at': datetime(9999, 12, 31, 23, 58, tzinfo=timezone.utc)},
}


@pytest.mark.parametrize('kind', list(UNCONVERTIBLE))
@pytest.mark.parametrize('owner', ['campaigns', 'knowledge'])
def test_unconvertible_owner_time_is_withheld(workspace, monkeypatch, owner, kind):
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    patch(monkeypatch, owner, UNCONVERTIBLE[kind])
    response = app.api.handle('GET', f'/api/v1/evidence/candidates/{candidate_id}')
    assert response.status == 200
    assert_withheld_unavailable(json.loads(response.body), candidate_id)
