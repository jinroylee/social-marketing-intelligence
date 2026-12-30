"""S20 AC9 and AC17: the product method versions and the accepted decision about live windows (rows E48, E49, E50, E105)."""

import re
from pathlib import Path

from smi_monitoring import MonitoringStore, alerts, semantic
from smi_monitoring.alerts import QuantitativeAlerts, VolumeThreshold
from smi_monitoring.context import AlertInvestigations
from smi_monitoring.semantic import SemanticAlerts
from smi_review.quality.store import OperationalReviews
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import live_topic
from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_s19_live_volume import review_app

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
VOLUME, CONTROVERSY = 'distinct-post-volume-live-page-v1', 'bounded-quality-controversy-live-page-v1'
VOLUME_1, CONTROVERSY_1 = 'distinct-post-volume-v1', 'bounded-quality-controversy-v1'
DECISION = 'docs/adr/0031-live-window-receipt-time.md'
ACCEPTED = ('Decision W02 is accepted. The review application and the local runtime construct the volume and controversy owners with '
            f'`{VOLUME}` and `{CONTROVERSY}`.')


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def owned(value, kinds):
    """The method versions of each owner of `kinds` that `value` holds, one or two attributes deep."""
    found = []
    for item in vars(value).values():
        inside = vars(item).values() if hasattr(item, '__dict__') and type(item).__module__.startswith('smi_') else ()
        found.extend(inner.method_version for inner in (item, *inside) if isinstance(inner, kinds))
    return found


def test_e105_the_review_application_has_the_live_page_versions_and_an_omitted_argument_is_version_1(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    app = review_app(stack, recent)
    assert (app.alerts.method_version, app.semantic_alerts.method_version) == (VOLUME, CONTROVERSY)
    assert (alerts.PRODUCT_METHOD_VERSION, semantic.PRODUCT_METHOD_VERSION) == (VOLUME, CONTROVERSY)
    assert (QuantitativeAlerts(recent).method_version, SemanticAlerts(recent).method_version) == (VOLUME_1, CONTROVERSY_1)
    kinds = (QuantitativeAlerts, SemanticAlerts)
    others = [owned(AlertInvestigations(recent), kinds), owned(app.monitoring, kinds), owned(MonitoringStore(recent.db), kinds), owned(OperationalReviews(recent.db), kinds)]
    assert set(sum(others, [])) <= {VOLUME_1, CONTROVERSY_1} and len(sum(others, [])) >= 2


def test_ac9_an_assessment_of_version_1_keeps_its_record_and_the_product_adds_its_own(stack, tmp_path):
    recent = live_topic(stack, tmp_path)
    threshold = VolumeThreshold(1, 3, 3)
    old = QuantitativeAlerts(recent, threshold=threshold, clock=recent.clock)
    app = review_app(stack, recent, monitoring_operator=True, monitoring_threshold=threshold)
    old.migrate()
    baseline = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 8, first=100))
    before = old.detect(detection, baseline, OPERATOR, request_id='version-1')
    assert (before['method']['version'], before['outcome'], before['limitations']) == (VOLUME_1, 'not_assessable', ['collection_incomplete'])
    after = app.alerts.detect(detection, baseline, OPERATOR, request_id='product')
    assert (after['method']['version'], after['outcome'], after['limitations']) == (VOLUME, 'significant_change', [])
    kept = app.alerts.read_assessment(before['assessment_id'], READER)
    for name in ('method', 'outcome', 'limitations', 'alert_id', 'notification_id'):
        assert kept[name] == before[name], name


def test_ac17_each_amended_adr_links_the_decision_about_live_windows():
    decision = read(DECISION)
    for path, version in (('docs/adr/0019-source-free-quantitative-alert-history.md', VOLUME), ('docs/adr/0023-bounded-recent-x-poll-authority.md', None)):
        amendment = read(path).rstrip('\n').split('\n\n')[-1]
        assert amendment.startswith('Amendment ([live windows](0031-live-window-receipt-time.md)): '), path
        assert version is None or f'`{version}`' in amendment, path
        assert f'({Path(path).name})' in decision, path


def test_e48_e49_e50_no_document_states_that_the_live_page_versions_wait():
    monitoring = read('docs/monitoring.md')
    assert monitoring.count(ACCEPTED) == 3
    assert 'The method is `distinct-post-volume-live-page-v1`.' in monitoring
    assert '`bounded-quality-controversy-live-page-v1` in the product; `bounded-quality-controversy-v1` when the argument is omitted' in read('docs/costs.md')
    for module, version in (('alerts', VOLUME), ('semantic', CONTROVERSY)):
        assert f'pass `PRODUCT_METHOD_VERSION` (`{version}`)' in read(f'src/smi_monitoring/{module}/AGENTS.md').replace('passes', 'pass')
    stale = re.compile(r'W02 is open|not enabled while|not enabled in the product|until W02|open decisions W01')
    paths = [path for root in ('docs', 'src') for path in (ROOT / root).rglob('*') if path.suffix in {'.md', '.py', '.json'}]
    assert len(paths) > 100
    assert [str(path.relative_to(ROOT)) for path in paths if stale.search(path.read_text(encoding='utf-8'))] == []
