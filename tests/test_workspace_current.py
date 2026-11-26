"""S10 inspector over a current-knowledge comparison: governed read, frontier owners, withdrawal and synthetic results."""

from __future__ import annotations

import json

from smi_review import ReviewApp
from smi_review.preferences import LocalePreferences
from test_current_comparisons import current_campaign, prepare
from test_knowledge_queries import publish_account
from test_workspace_inspector import get, set_policy, sql


def current(stack):
    store, campaign = current_campaign(stack)
    LocalePreferences(store.db).migrate()
    _, observation = publish_account(stack, 'current-publication')
    view = prepare(store, campaign)
    candidate = next(c for c in view['candidates'] if c['origin'] != 'marketer_known')
    return ReviewApp(store.db), store, campaign, view, candidate['candidate_id'], observation.id


def test_current_knowledge_candidate_is_governed_with_source_owner_frontier(stack):
    app, store, campaign, view, candidate_id, observation_id = current(stack)
    status, body = get(app, f'/evidence/candidates/{candidate_id}')
    assert status == 200 and body['content_state'] == 'governed'
    assert set(body['frontier']) == {'campaigns', 'ingestion'}
    data = body['data']
    assert [m['observation_id'] for m in data['members']] == [observation_id]
    assert data['selection']['comparison_id'] == view['comparison_id'] and data['availability'] == 'available'
    detail = get(app, f"/campaigns/{campaign['campaign_id']}")[1]['data']
    assert detail['comparisons'][0]['source_mode'] == 'current_knowledge'
    assert candidate_id in [c['candidate_id'] for c in detail['comparisons'][0]['candidates']]


def test_current_knowledge_withdrawal_and_synthetic_result(stack):
    app, store, campaign, view, candidate_id, observation_id = current(stack)
    set_policy(store.db, observation_id, "jsonb_set(policy,'{can_display}','false')")
    body = get(app, f'/evidence/candidates/{candidate_id}')[1]
    assert body['content_state'] == 'withheld' and body['data']['reason'] == 'restricted'
    assert body['data']['members'][0]['reason'] == 'source_policy_denied'
    set_policy(store.db, observation_id, "jsonb_set(policy,'{can_display}','true')")
    sql(store.db, 'UPDATE knowledge_query_results SET synthetic=TRUE')
    body = get(app, f'/evidence/candidates/{candidate_id}')[1]
    assert body['data'] == {'selection': {'kind': 'comparison_candidate', 'candidate_id': candidate_id}, 'reason': 'restricted',
                            'exclusion': 'synthetic_evidence_excluded'}
    assert 'account' not in json.dumps(body['data'])
