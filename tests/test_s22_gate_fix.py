"""S22 gate fix 1 (decision S22-GF3, AC4 and S22-G8): lost support of one KB member wins over a damaged stored policy of
another member of the same pinned result.

The real owners make the alert, the investigation and the two KB accounts. The test writes two stored source policies:
the revoked flag of one account (no public operation of the ingestion owner changes it alone, as in E105) and a value
that the policy decoder refuses for the other account. Each reader of the saved investigation must find the revoked
member as lost support, give `withheld` and store the flag.
"""

import pytest

from s22_support import READER, execute, kb_account, kb_post, rows, volume_case
from smi_knowledge import KnowledgeQueries, QueryScope
from test_recent_monitoring import no_external_io as recent_no_external_io
from test_s22_lost_support import supersede, withdraw_claim

no_external_io = recent_no_external_io

DAMAGED_POLICIES = ['true', '9' * 5000, '{"a":1}']


def stored_flag(m2):
    return rows(m2.db, 'SELECT explanation_withheld FROM monitoring_alert_investigations')[0]['explanation_withheld']


def revoked_beside_damage(stack, tmp_path, stored):
    """A saved investigation of two KB accounts; one account is revoked and the other has the damaged stored policy."""
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    _, revoked = kb_account(stack, 'gf1-revoked')
    _, damaged = kb_account(stack, 'gf1-damaged', native_id='cushion-damaged')
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    before = m2.investigation(saved)
    assert before['explanation_state'] == 'shown' and before['knowledge']['member_count'] == 2
    assert stored_flag(m2) is False
    execute(m2.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{revoked}','true') WHERE id=%s", (revoked.id,))
    assert execute(m2.db, 'UPDATE source_observations SET policy=%s::jsonb WHERE id=%s', (stored, damaged.id)) == 1
    return m2, alert, saved


@pytest.mark.parametrize('stored', DAMAGED_POLICIES, ids=['true', 'long-number', 'object'])
def test_gf1_ir2_lost_member_beside_a_damaged_member_policy_gives_withheld(stack, tmp_path, stored):
    m2, alert, saved = revoked_beside_damage(stack, tmp_path, stored)
    data = m2.investigation(saved)
    assert (data['explanation_state'], data['explanation']) == ('withheld', None)
    assert stored_flag(m2) is True
    # IR1 shows the stored flag of the row.
    [row] = m2.data(f'/alerts/volume/{alert["alert_id"]}/investigations')['investigations']
    assert row['explanation_state'] == 'withheld'


@pytest.mark.parametrize('stored', DAMAGED_POLICIES, ids=['true', 'long-number', 'object'])
def test_gf1_installed_read_lost_member_beside_a_damaged_member_policy_withholds(stack, tmp_path, stored):
    m2, alert, saved = revoked_beside_damage(stack, tmp_path, stored)
    result = m2.investigations.read(saved, READER)
    assert (result['explanation_withheld'], result['explanation']) == (True, None)
    assert stored_flag(m2) is True
    assert m2.investigation(saved)['explanation_state'] == 'withheld'


@pytest.mark.parametrize('stored', DAMAGED_POLICIES, ids=['true', 'long-number', 'object'])
def test_gf1_damage_alone_in_one_member_policy_stays_unreadable(stack, tmp_path, stored):
    """The control: the same damage beside a member that keeps its support gives `unreadable` and stores no flag."""
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'gf1-kept')
    _, damaged = kb_account(stack, 'gf1-damaged', native_id='cushion-damaged')
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    execute(m2.db, 'UPDATE source_observations SET policy=%s::jsonb WHERE id=%s', (stored, damaged.id))
    data = m2.investigation(saved)
    assert (data['explanation_state'], data['explanation']) == ('unreadable', None)
    assert stored_flag(m2) is False


def revoke(m2, stack, post, account):
    execute(m2.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{revoked}','true') WHERE id=%s", (account.id,))


def deny_display(m2, stack, post, account):
    execute(m2.db, "UPDATE source_observations SET policy=jsonb_set(policy,'{can_display}','false') WHERE id=%s", (account.id,))


LOSSES = {'revoked': revoke, 'display_denied': deny_display, 'superseded': supersede, 'withdrawn_claim': withdraw_claim}


@pytest.mark.parametrize('loss', list(LOSSES))
def test_gf1_each_kind_of_lost_support_wins_over_a_damaged_member_policy(stack, tmp_path, loss):
    """S22-GF4: a readable member that is revoked, denied, superseded or has a claim that is not supported is lost support."""
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    post = kb_post(stack, 'gf1-post', 'cushion Orbelle Lumen Serum routine')
    _, account = kb_account(stack, 'gf1-account')
    _, damaged = kb_account(stack, 'gf1-damaged', native_id='cushion-damaged')
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    before = m2.investigation(saved)
    assert before['explanation_state'] == 'shown' and before['knowledge']['member_count'] == 3
    LOSSES[loss](m2, stack, post, account)
    execute(m2.db, 'UPDATE source_observations SET policy=%s::jsonb WHERE id=%s', ('{"a":1}', damaged.id))
    data = m2.investigation(saved)
    assert (data['explanation_state'], data['explanation']) == ('withheld', None)
    assert stored_flag(m2) is True


def test_gf1_member_support_checks_each_member_alone(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    post = kb_post(stack, 'gf1-post', 'cushion Orbelle Lumen Serum routine')
    _, revoked = kb_account(stack, 'gf1-revoked')
    _, damaged = kb_account(stack, 'gf1-damaged', native_id='cushion-damaged')
    result = KnowledgeQueries(m2.db).search(QueryScope(text='cushion', limit=20), READER, request_id='gf1-members')['result_id']
    queries = KnowledgeQueries(m2.db)
    kept = {'readable': True, 'can_process': True, 'can_display': True, 'can_retain': True, 'current': True, 'claims_supported': True}
    assert queries.member_support(result, READER) == {post['observation_id']: kept, revoked.id: kept, damaged.id: kept}
    revoke(m2, stack, post, revoked)
    execute(m2.db, 'UPDATE source_observations SET policy=%s::jsonb WHERE id=%s', ('true', damaged.id))
    support = queries.member_support(result, READER)
    assert support[post['observation_id']] == kept
    assert support[revoked.id] == {**kept, 'can_process': False, 'can_display': False, 'can_retain': False}
    assert support[damaged.id] == {**kept, 'readable': False, 'can_process': False, 'can_display': False, 'can_retain': False}
    # The installed reads stop at the damaged member.
    with pytest.raises(TypeError):
        queries.statuses(result, READER)
