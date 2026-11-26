"""S10 GF4 (S10-GATE-C1): the observed state is the stored value unchanged."""

from __future__ import annotations


import pytest

from test_campaigns import campaigns as campaigns_fixture
from test_workspace_inspector import big_candidate, get, sql, workspace as workspace_fixture

campaigns = campaigns_fixture
workspace = workspace_fixture


def inspect(app, candidate_id):
    return get(app, f'/evidence/candidates/{candidate_id}')[1]


# --- GF4 stored observed state ----------------------------------------------------------------------------------

@pytest.mark.parametrize('state', ['not_returned', 'unavailable', 'removed'])
def test_observed_state_is_the_stored_value_unchanged(stack, workspace, state):
    app, store, created, _ = workspace
    candidate_id, observations = big_candidate(stack, store, created, 1)
    sql(store.db, "UPDATE field_assertions SET state=%s,value=NULL WHERE field='handle' AND derivation_id IN "
                  '(SELECT id FROM derivations WHERE observation_id=%s)', (state, observations[0]))
    item = inspect(app, candidate_id)['data']['observed'][0]
    assert item['state'] == state and item['value'] is None
