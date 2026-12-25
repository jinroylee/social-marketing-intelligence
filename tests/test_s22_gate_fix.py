"""S22 gate fix 1 (decision S22-GF3, AC4 and S22-G8): lost support of one KB member wins over a damaged stored policy of
another member of the same pinned result.

The real owners make the alert, the investigation and the two KB accounts. The test writes two stored source policies:
the revoked flag of one account (no public operation of the ingestion owner changes it alone, as in E105) and a value
that the policy decoder refuses for the other account. Each reader of the saved investigation must find the revoked
member as lost support, give `withheld` and store the flag.
"""

import pytest

from s22_support import READER, execute, kb_account, rows, volume_case
from test_recent_monitoring import no_external_io as recent_no_external_io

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
