"""S19 round-1 proof tests (R1-C4 rows R69 and R33; R1-C3 row R92) on the current code.

Real PostgreSQL, simulated HTTPS and simulated model I/O only. W02 is accepted (S20):
the review application constructs live-page owners; the other owners in this file
are trusted test construction.
"""

import json
from pathlib import Path

import pytest

from smi_ingestion.evidence import EvidenceError
from live_x_support import posts_in, save_live_window
from test_recent_monitoring import OPERATOR, READER, no_external_io as recent_no_external_io
from test_s19_live_semantic import LIVE as LIVE_CONTROVERSY, V1 as V1_CONTROVERSY, THRESHOLD as CONTROVERSY, positions, semantic, window
from test_s19_live_volume import LIVE as LIVE_VOLUME, Slots, alerts, assess, live_pair, review_app
from test_s19_live_windows import live_store

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
NEW_SENTENCE = ('The live-page versions exist in the owners and are selectable only by a trusted constructor argument; '
                'no product composition, configuration, CLI or HTTP path selects them, and product enablement waits for an '
                'accepted W02. Installed v1 behavior is unchanged.')
OLD_SENTENCE = 'The live-page versions are registered only when W02 is accepted; installed v1 behavior is unchanged.'
ROADMAP = ('implementation-roadmap/source/plan_source.json', 'implementation-roadmap/plan.json',
           'implementation-roadmap/specs/19-monitoring-depth-and-timing.md')


def semantic_rows(recent):
    with recent.db.connect() as connection:
        return (connection.execute('SELECT count(*) AS n FROM monitoring_semantic_assessments').fetchone()['n'],
                connection.execute('SELECT count(*) AS n FROM monitoring_semantic_requests').fetchone()['n'])


# --- R69: semantic form field and query parameter ----------------------------------------------------

def test_r69_semantic_form_and_query_method_version_are_rejected(stack, tmp_path):
    import uuid
    from decisions_support import served
    recent = live_store(stack, tmp_path)
    window_id = window(recent, 4, saturated=True)
    owner, _, model = semantic(recent)
    app = review_app(stack, recent, monitoring_operator=True, monitoring_controversy_threshold=CONTROVERSY,
                     model_route=owner.model_route, model_transport=model, model_credential=owner.model_credential)
    assert app.semantic_alerts.method_version == LIVE_CONTROVERSY
    with served(app) as client:
        action = '/monitoring/assessments/controversy'
        command = {'request_id': str(uuid.UUID(int=1)), 'payload': {'window_id': window_id}}
        for value in (LIVE_CONTROVERSY, V1_CONTROVERSY):
            status, refused = client.post(action, {**command, 'payload': {**command['payload'], 'method_version': value}})
            assert status == 400 and refused['error']['reason'] == 'invalid_monitoring_request'
            assert semantic_rows(recent) == (0, 0)
        status, _ = client.post(action + '?method_version=' + V1_CONTROVERSY, {**command, 'request_id': str(uuid.UUID(int=2))})
        assert status == 400 and semantic_rows(recent) == (0, 0)
    history = owner.history(READER)
    assert all(record['method']['version'] == LIVE_CONTROVERSY for record in history)
    assert V1_CONTROVERSY not in json.dumps(history)
    assert model.calls == []


# --- R33: volume and semantic consumers over live-page alerts -------------------------------------------

def investigations(recent):
    from smi_monitoring.context import AlertInvestigations
    owner = AlertInvestigations(recent)
    owner.migrate()
    return owner


def test_r33_volume_consumers_show_collection_saturated(stack, tmp_path):
    from smi_review.quality.store import OperationalReviews
    recent, slots = live_store(stack, tmp_path), Slots()
    lower = assess(alerts(recent, LIVE_VOLUME), *reversed(live_pair(recent, slots, 2, 10, d_saturated=True)), 'r33-volume')
    assert lower['limitations'] == ['collection_saturated'] and lower['alert_id']
    owner = investigations(recent)
    saved = owner.investigate('quantitative', lower['alert_id'], READER, request_id='r33-volume-investigation')
    projection = saved['recent_evidence']
    assert projection['limitations'] == ['collection_saturated']
    assert projection['method']['version'] == LIVE_VOLUME
    assert projection['comparison']['detection_count_bound'] == 'lower_bound'
    assert projection['windows']['detection']['collection_saturated'] is True
    assert owner.read(saved['investigation_id'], READER)['recent_evidence']['limitations'] == ['collection_saturated']
    # The operational packet tool has no quantitative-alert kind; it refuses one instead of dropping limitations.
    review_app(stack, recent)
    reviews = OperationalReviews(stack[0], recent=recent)
    reviews.migrate()
    for kind in ('quantitative_alert', 'volume_alert', 'alert'):
        with pytest.raises(EvidenceError) as error:
            reviews.export(kind, lower['alert_id'], OPERATOR, request_id='r33-volume-packet-' + kind)
        assert str(error.value) == 'invalid_operational_review_kind'


def test_r33_semantic_investigation_shows_collection_saturated(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    owner, _, model = semantic(recent, LIVE_CONTROVERSY)
    model.output = positions(2, 2)
    result = owner.detect(window(recent, 4, saturated=True), OPERATOR, request_id='r33-semantic')
    assert result['outcome'] == 'possible_controversy' and result['alert_id']
    model.on_call = lambda: pytest.fail('Investigation called the detection model')
    saved = investigations(recent).investigate('semantic', result['alert_id'], READER, request_id='r33-semantic-investigation')
    projection = saved['recent_evidence']
    assert 'collection_saturated' in projection['limitations']
    assert projection['method']['version'] == LIVE_CONTROVERSY
    assert projection['window']['collection_saturated'] is True
    assert len(model.calls) == 1


def test_r33_live_volume_unsaturated_investigation_lists_no_saturation(stack, tmp_path):
    recent, slots = live_store(stack, tmp_path), Slots()
    exact = assess(alerts(recent, LIVE_VOLUME), *reversed(live_pair(recent, slots, 2, 5)), 'r33-exact')
    projection = investigations(recent).investigate('quantitative', exact['alert_id'], READER, request_id='r33-exact')['recent_evidence']
    assert projection['limitations'] == [] and projection['comparison']['detection_count_bound'] == 'exact'


# --- R92: roadmap interface sentence -------------------------------------------------------------------

def test_r92_roadmap_states_the_trusted_constructor_selection():
    for path in ROADMAP:
        text = (ROOT / path).read_text()
        assert OLD_SENTENCE not in text and 'registered only when W02' not in text, path
        assert text.count(NEW_SENTENCE) == 1, path
    for path in ROADMAP[1:]:
        assert 'Live-page method versions are enabled only under an accepted W02.' in (ROOT / path).read_text(), path
    source = json.loads((ROOT / ROADMAP[0]).read_text())
    rendered = json.loads((ROOT / ROADMAP[1]).read_text())
    assert NEW_SENTENCE in json.dumps(source, ensure_ascii=False) and NEW_SENTENCE in json.dumps(rendered, ensure_ascii=False)


def test_r92_builder_still_saves_a_live_window_for_later_specs(stack, tmp_path):
    from smi_monitoring.recent import live_page_sample
    recent = live_store(stack, tmp_path)
    window_id = save_live_window(recent, OPERATOR, '2026-10-28T10:00:00+00:00', posts_in('2026-10-28T10:00:00+00:00', 1))
    assert live_page_sample(recent.read_window(window_id, READER)) == 'complete_sample'
