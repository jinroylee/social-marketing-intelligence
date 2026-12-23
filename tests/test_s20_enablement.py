"""S20 AC9 and AC17: the product method versions and the recorded W02 acceptance (rows E48, E49, E50, E105, E115)."""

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
RECORD = '.scratch/pilot-roadmap/answers/OWNER-2026-12-02-W02-acceptance.md'
DECISION = 'implementation-roadmap/decisions/002-x-metric-measurement-time.md'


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


def test_e115_the_owner_record_names_the_owner_the_date_the_decision_the_scope_and_the_three_rules():
    text = read(RECORD)
    for fact in ('Decided by: the product owner.', 'Date: 2026-12-02.', 'Decision: D8', VOLUME, CONTROVERSY, 'S23 and S24',
                 '1. The receipt time of a live page is only an upper bound', '2. A page with no next token is a complete sample',
                 '3. A saturated window supports only a lower-bound crossing claim.'):
        assert text.count(fact) >= 1, fact
    decision = read(DECISION)
    assert re.search(r'^Status: resolved\. The product owner accepted the three rules on 2026-12-02 \(decision D8\)\.', decision, re.M)
    assert decision.count('OWNER-2026-12-02-W02-acceptance.md') == 2 and VOLUME in decision and CONTROVERSY in decision


def test_ac17_each_adr_ends_with_the_paragraph_of_the_decision_file():
    decision = read(DECISION)
    paragraphs = [line[2:] for line in decision.splitlines() if line.startswith('> Amendment (W02): ')]
    assert len(paragraphs) == 2
    for path, paragraph in zip(('docs/adr/0019-source-free-quantitative-alert-history.md', 'docs/adr/0023-bounded-recent-x-poll-authority.md'), paragraphs, strict=True):
        assert read(path).endswith('\n\n' + paragraph + '\n'), path


def test_e48_e49_e50_no_document_states_that_the_live_page_versions_wait():
    monitoring = read('docs/monitoring.md')
    [accepted] = [line[2:] for line in read(DECISION).splitlines() if line.startswith('> Decision W02 is accepted.')]
    assert monitoring.count(accepted) == 3
    assert 'The method is `distinct-post-volume-live-page-v1`.' in monitoring
    assert '`bounded-quality-controversy-live-page-v1` in the product; `bounded-quality-controversy-v1` when the argument is omitted' in read('docs/costs.md')
    for module, version in (('alerts', VOLUME), ('semantic', CONTROVERSY)):
        assert f'pass `PRODUCT_METHOD_VERSION` (`{version}`)' in read(f'src/smi_monitoring/{module}/AGENTS.md').replace('passes', 'pass')
    trace = ('implementation-roadmap/source/plan_source.json', 'implementation-roadmap/traceability.json', 'implementation-roadmap/traceability.md')
    for path in trace:
        assert read(path).count('The product uses it from S20, under the W02 acceptance of 2026-12-02.') == 2, path
    stale = re.compile(r'W02 is open|not enabled while|not enabled in the product|until W02|open decisions W01')
    # Spec 19 is a generated plan text that the build does not change (row E50).
    kept = {'implementation-roadmap/specs/19-monitoring-depth-and-timing.md', 'implementation-roadmap/plan.json', 'implementation-roadmap/source/plan_source.json'}
    paths = [path for root in ('docs', 'src', 'implementation-roadmap') for path in (ROOT / root).rglob('*') if path.suffix in {'.md', '.py', '.json'}]
    found = {str(path.relative_to(ROOT)) for path in paths if stale.search(path.read_text(encoding='utf-8'))}
    assert len(paths) > 100 and found <= kept
