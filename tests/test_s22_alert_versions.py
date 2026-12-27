"""S22 rows of the alert method versions (C2.9): a live-page alert with a saturated detection window, a version 1
alert and a live-page alert through one server, and a promoted capture of an alert window as a KB member of a later
investigation of the same alert (E11, E12, E13).

The real owners make every window, alert, investigation, promotion and copy. Expected values are literals or come from
the stored row that the alert owner wrote.
"""

from datetime import timedelta

import pytest

from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import M1, live_topic
from s22_support import M2, OPERATOR, kb_account, rows
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from support.clock import BASE, Clock
from test_recent_monitoring import configured, no_external_io as recent_no_external_io
from test_s19_live_volume import offline_window

no_external_io = recent_no_external_io
# The rows that mix the bound Python clock with PostgreSQL now() are not in the shifted subset: a shift of
# SMI_TEST_CLOCK_SHIFT_DAYS moves only the Python clock, so their governed reads see two clocks that disagree.
VOLUME_LIVE, CONTROVERSY_LIVE = 'distinct-post-volume-live-page-v1', 'bounded-quality-controversy-live-page-v1'
VOLUME_V1, CONTROVERSY_V1 = 'distinct-post-volume-v1', 'bounded-quality-controversy-v1'
# The source-free keys of a KB member whose support is lost (AC4).
SOURCE_FREE = ('observation_id', 'publication_id', 'derivation_id', 'availability', 'support_status', 'freshness', 'unknowns', 'unknown_count')
STORED = {method: f"SELECT outcome, method->>'version' AS version FROM {table} WHERE id=%s"  # noqa: S608 - two fixed table names
          for method, table in (('volume', 'monitoring_volume_assessments'), ('controversy', 'monitoring_semantic_assessments'))}


def stored(db, method, assessment_id):
    """The outcome and the method version that the alert owner stored for one assessment."""
    [row] = rows(db, STORED[method], (assessment_id,))
    return row['outcome'], row['version']


def investigated(m2, method, alert_id, **options):
    """IC1, then IR1 and IR2 of the new investigation; return `(receipt, IR1 data, IR2 data)`."""
    receipt = m2.investigate(method, alert_id, **options)
    synthetic = 'true' if options.get('synthetic') else None
    return receipt, m2.data(f'/alerts/{method}/{alert_id}/investigations'), m2.investigation(receipt['investigation_id'], synthetic)


def mr8(m2, method, assessment_id):
    return m2.data(f'/assessments/{method}/{assessment_id}')


# --- E11: a live-page alert of a saturated detection window ----------------------------------------------------------

@pytest.mark.clock_sensitive
@pytest.mark.parametrize('saturated', [True, False], ids=['saturated', 'exact'])
def test_e11_a_live_page_volume_alert_of_a_saturated_window(stack, tmp_path, saturated):
    m1 = M1(live_topic(stack, tmp_path))
    baseline = save_live_window(m1.recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    detection = save_live_window(m1.recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=saturated)
    alert = m1.assess(detection, baseline)
    m2 = M2(m1.recent, volume=m1.volume, controversy=m1.controversy)
    kb_account(stack, 'e11')
    receipt, ir1, ir2 = investigated(m2, 'volume', alert['alert_id'])
    assert (receipt['status'], receipt['method'], receipt['alert_id']) == ('recorded', 'volume', alert['alert_id'])
    assert stored(m2.db, 'volume', alert['assessment_id']) == ('significant_change', VOLUME_LIVE)
    for summary in (ir1['alert'], ir2['alert']):
        assert (summary['outcome'], summary['assessment_id'], summary['detection_window_id'], summary['baseline_window_id']) == (
            'significant_change', alert['assessment_id'], detection, baseline)
    assert ir2['explanation_state'] == 'shown' and ir2['explanation']['alert_outcome'] == 'significant_change'
    assessment = mr8(m2, 'volume', ir2['alert']['assessment_id'])
    bound = 'lower_bound' if saturated else 'exact'
    assert assessment['comparison'] == {'baseline_posts': 2, 'detection_posts': 10, 'increase_posts': 8, 'ratio': 5.0, 'count_bound': bound}
    assert assessment['result_statement']['evidence']['code'] == ('counts_lower_bound' if saturated else 'counts_exact')
    assert assessment['limitations'] == (['collection_saturated'] if saturated else [])


@pytest.mark.clock_sensitive
def test_e11_a_live_page_controversy_alert_of_the_saturated_window(stack, tmp_path):
    m1 = M1(live_topic(stack, tmp_path))
    window = save_live_window(m1.recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100), pagination_remaining=True)
    alert = m1.judge(window)
    calls = len(m1.model.calls)
    m2 = M2(m1.recent, volume=m1.volume, controversy=m1.controversy)
    receipt, ir1, ir2 = investigated(m2, 'controversy', alert['alert_id'])
    assert (receipt['status'], receipt['method']) == ('recorded', 'controversy')
    assert stored(m2.db, 'controversy', alert['assessment_id']) == ('possible_controversy', CONTROVERSY_LIVE)
    assert ir1['alert']['outcome'] == ir2['alert']['outcome'] == 'possible_controversy'
    assert ir2['alert']['detection_window_id'] == window and ir2['alert']['baseline_window_id'] is None
    assessment = mr8(m2, 'controversy', ir2['alert']['assessment_id'])
    assert assessment['position_counts'] == {'quality_concern': 2, 'quality_counterposition': 2, 'unresolved': 6, 'count_bound': 'lower_bound'}
    assert assessment['result_statement']['evidence']['code'] == 'counts_lower_bound'
    assert len(m1.model.calls) == calls


# --- E12: a version 1 alert and a live-page alert through one server ---------------------------------------------------

@pytest.mark.clock_sensitive
def test_e12_version_1_and_live_page_alerts_through_one_server(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    v1, live = M1(recent, version='1'), M1(recent)
    offline = (offline_window(recent, tmp_path, '2026-10-28T07:00:00Z', 2, 1), offline_window(recent, tmp_path, '2026-10-28T09:00:00Z', 8, 100))
    saturated = (save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2, first=1000)),
                 save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=2000), pagination_remaining=True))
    alerts = {('volume', VOLUME_V1): v1.assess(offline[1], offline[0]), ('volume', VOLUME_LIVE): live.assess(saturated[1], saturated[0]),
              ('controversy', CONTROVERSY_V1): v1.judge(offline[1]), ('controversy', CONTROVERSY_LIVE): live.judge(saturated[1])}
    # One server: the product owners of M1 are the live-page owners (W02); the context owner reads each alert by its stored version.
    m2 = M2(recent, volume=live.volume, controversy=live.controversy)
    expected = {('volume', VOLUME_V1): ('significant_change', {'baseline_posts': 2, 'detection_posts': 8, 'increase_posts': 6, 'ratio': 4.0, 'count_bound': 'exact'}),
                ('volume', VOLUME_LIVE): ('significant_change', {'baseline_posts': 2, 'detection_posts': 10, 'increase_posts': 8, 'ratio': 5.0, 'count_bound': 'lower_bound'}),
                ('controversy', CONTROVERSY_V1): ('possible_controversy', 'exact'), ('controversy', CONTROVERSY_LIVE): ('possible_controversy', 'lower_bound')}
    assert len(alerts) == len(expected) == 4
    for (method, version), alert in alerts.items():
        outcome, counts = expected[method, version]
        assert stored(m2.db, method, alert['assessment_id']) == (outcome, version)
        receipt, ir1, ir2 = investigated(m2, method, alert['alert_id'])
        assert receipt['status'] == 'recorded', version
        assert ir1['alert']['outcome'] == ir2['alert']['outcome'] == outcome and ir2['alert']['assessment_id'] == alert['assessment_id']
        assert ir2['explanation_state'] == 'shown' and ir2['explanation']['alert_outcome'] == outcome
        assessment = mr8(m2, method, ir2['alert']['assessment_id'])
        assert assessment['method_document']['version'] == version
        if method == 'volume':
            assert assessment['comparison'] == counts
        else:
            assert assessment['position_counts']['count_bound'] == counts


# --- E13: a promoted capture of an alert window is a KB member of a later investigation --------------------------------

def promotable_alert(stack, tmp_path, kind):
    """A volume alert whose windows are promotable; return `(m2, alert, detection window ID)`.

    The recent clock is the verification clock, so each capture keeps its retention end for the KB readers
    (the S19 clock of the other alert fixtures ended it long before). `offline`: version 1 over offline windows
    (1 and 4 posts). `live`: the live-page version over live windows (2 and 10 posts, saturated).
    """
    now = BASE.replace(minute=0, second=0, microsecond=0)
    recent = configured(stack, tmp_path)
    recent.clock = Clock(now + timedelta(minutes=1))
    end, before = now.isoformat(), (now - timedelta(hours=2)).isoformat()
    threshold = VolumeThreshold(1, 3, 3)
    if kind == 'offline':
        baseline, detection = offline_window(recent, tmp_path, before, 1, 1), offline_window(recent, tmp_path, end, 4, 10)
        owner = QuantitativeAlerts(recent, threshold=threshold, clock=recent.clock)
    else:
        baseline = save_live_window(recent, OPERATOR, before, posts_in(before, 2, first=1000))
        detection = save_live_window(recent, OPERATOR, end, posts_in(end, 10, first=2000), pagination_remaining=True)
        owner = QuantitativeAlerts(recent, threshold=threshold, clock=recent.clock, method_version=VOLUME_LIVE)
    owner.migrate()
    alert = owner.detect(detection, baseline, OPERATOR, request_id='e13-' + kind)
    assert alert['outcome'] == 'significant_change' and alert['alert_id'] is not None
    return M2(recent, volume=owner), alert, detection


# provider: the acquisition route of the window, which the promotion owner gives to the copy as its provider.
COPY = {'offline': ('offline-x-json', True), 'live': ('x-recent-search', False)}


@pytest.mark.parametrize('kind', list(COPY))
def test_e13_a_promoted_capture_is_a_member_of_a_later_investigation(stack, tmp_path, kind):
    m2, alert, detection = promotable_alert(stack, tmp_path, kind)
    provider, synthetic = COPY[kind]
    flag = 'true' if synthetic else None
    earlier = m2.investigate('volume', alert['alert_id'], synthetic=synthetic)['investigation_id']
    assert m2.investigation(earlier, flag)['knowledge']['member_count'] == 0
    members = m2.data('/windows/' + detection)['members']
    capture = next(member for member in members if member['state'] == 'available' and isinstance(member['body'], dict))
    promotion = m2.promote(detection, [capture['observation_id']])
    [item] = m2.data('/promotions/' + promotion['promotion_id'])['items']
    assert (promotion['outcome'], item['state']) == ('published', 'published')
    later = m2.investigate('volume', alert['alert_id'], synthetic=synthetic)['investigation_id']
    data = m2.investigation(later, flag)
    assert data['explanation_state'] == 'shown' and data['knowledge']['member_count'] == 1
    [member] = data['knowledge']['members']
    assert (member['observation_id'], member['publication_id']) == (item['observation_id'], item['publication_id'])
    assert (member['provider'], member['synthetic']) == (provider, synthetic)
    assert member['source_reference'] == 'https://x.com/i/status/' + capture['native_id']
    pinned = data['knowledge']['support']
    assert pinned and {row['observation_id'] for row in pinned} == {item['observation_id']}
    m2.recent.withdraw(capture['native_id'], OPERATOR)
    withdrawn = m2.investigation(later, flag)
    assert (withdrawn['explanation_state'], withdrawn['explanation']) == ('withheld', None)
    [member] = withdrawn['knowledge']['members']
    assert tuple(member) == SOURCE_FREE and member['availability'] == 'unavailable' and member['observation_id'] == item['observation_id']
    assert withdrawn['knowledge']['support'] == pinned
    assert m2.investigation(earlier, flag)['knowledge']['member_count'] == 0
