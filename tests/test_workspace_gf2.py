"""S10 GF2: unhashable or wrong stored values are documented unreadable items, never errors."""

from __future__ import annotations


import pytest
from psycopg import sql as psql

from test_campaigns import campaigns as campaigns_fixture
from test_workspace_inspector import candidate_with_support, get, sql, workspace as workspace_fixture

campaigns = campaigns_fixture
workspace = workspace_fixture


def inspect(app, candidate_id):
    return get(app, f'/evidence/candidates/{candidate_id}')[1]


# --- GF2 unhashable stored body values --------------------------------------------------------------------------

BODY_DAMAGE = [("'{judgments,0,state}'", '[]'), ("'{judgments,0,state}'", '{}'), ("'{judgments,0,state}'", '["satisfied"]'),
               ("'{judgments,0,state}'", '{"satisfied": true}'), ("'{judgments,0,criterion_id}'", '["product-fit"]'),
               ("'{judgments,0,criterion_id}'", '{}'), ("'{judgments,0,label}'", '[]'), ("'{judgments,0,label}'", '{"a": 1}'),
               ("'{judgments,0,unknown_handling}'", '["acknowledge"]'), ("'{judgments,0,unknown_handling}'", '{}'),
               ("'{judgments,0,review_status}'", '[]'), ("'{judgments,0,review_status}'", '{}'),
               ("'{judgments,0,required}'", '[]'), ("'{judgments,0,required}'", '{}'),
               ("'{judgments,0,support_ids}'", '[[]]'), ("'{judgments,0,support_ids}'", '[{}]'), ("'{judgments,0,support_ids}'", '{}'),
               ("'{judgments,0}'", '[]'), ("'{unknowns}'", '[[]]'), ("'{unknowns}'", '[{}]'), ("'{judgments}'", '{}')]


@pytest.mark.parametrize('path,value', BODY_DAMAGE)
def test_unhashable_or_wrong_body_values_are_unreadable(workspace, path, value):
    app, store, _, view = workspace
    candidate_id, observations = candidate_with_support(store, view)
    sql(store.db, psql.SQL('UPDATE comparison_candidates SET body=jsonb_set(body,{},%s::jsonb) WHERE id=%s').format(psql.SQL(path)),
        (value, candidate_id))
    status, body = get(app, f'/evidence/candidates/{candidate_id}')
    assert status == 200 and body['content_state'] == 'governed'
    data = body['data']
    assert data['body_state'] == 'unreadable' and data['derived']['judgments'] is None and data['derived']['unknowns'] is None
    assert [m['observation_id'] for m in data['members']] == observations


@pytest.mark.parametrize('value', ['[]', '{}', '["x"]'])
def test_unhashable_brief_and_index_values_are_unreadable(workspace, value):
    app, store, created, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    for path in ("'{criteria,0,kind}'", "'{criteria,0,operator}'", "'{criteria,0,unknown_handling}'", "'{criteria,0,id}'"):
        sql(store.db, psql.SQL('UPDATE campaign_briefs SET document=jsonb_set(document,{},%s::jsonb) WHERE campaign_id=%s').format(psql.SQL(path)),
            (value, created['campaign_id']))
        assert inspect(app, candidate_id)['data']['human']['unreadable'] == 'campaign_brief_unreadable'
    sql(store.db, "UPDATE campaign_briefs SET document=jsonb_set(document,'{objective}',%s::jsonb) WHERE campaign_id=%s",
        (value, created['campaign_id']))
    status, body = get(app, '/campaigns')
    assert status == 200 and body['data']['campaigns'][0]['unreadable'] == 'campaign_brief_unreadable'
    assert get(app, f"/campaigns/{created['campaign_id']}")[1]['data']['briefs'][0]['unreadable'] == 'campaign_brief_unreadable'


@pytest.mark.parametrize('value', ['[]', '{}', '{"platform": []}'])
def test_unhashable_account_key_and_origin_are_unreadable_identity(workspace, value):
    app, store, _, view = workspace
    candidate_id, _ = candidate_with_support(store, view)
    sql(store.db, 'UPDATE comparison_candidates SET account_key=%s::jsonb WHERE id=%s', (value, candidate_id))
    assert inspect(app, candidate_id)['data']['selection']['unreadable'] == 'candidate_identity_unreadable'
