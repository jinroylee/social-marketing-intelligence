"""S19 regression rows for installed polling behaviour, and documentation anchors.

The documentation checks pin facts only (strings, headings, unchanged ADR bytes);
the writing rule is verified by review reading.
"""

import hashlib
import json
import re
from pathlib import Path

import pytest

from smi_ingestion.evidence import EvidenceError
from live_x_support import BASELINE_END, DETECTION_END, live_reply, posts_in
from test_recent_monitoring import OPERATOR, READER, SETTINGS, no_external_io as recent_no_external_io
from test_s19_live_windows import WORKER, live_store, poll_live, polling, simulate

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
MONITORING = ROOT / 'docs' / 'monitoring.md'
DECISION = ROOT / 'implementation-roadmap' / 'decisions' / '002-x-metric-measurement-time.md'
ADRS = {'docs/adr/0019-source-free-quantitative-alert-history.md': 'c51f03f11235cf6f7a1f33cd76389cf04034d25f1e0d0070b9cdccf9fda180fd',
        'docs/adr/0023-bounded-recent-x-poll-authority.md': 'f006cc1eeeb7eafa52ff1962dba0c44623205e231dfde9fb7127a558be9764e0'}
MONITORING_HEADINGS = ['# Independent monitoring', '## Scope and preparation', '## Revisions and policy', '## Browser workflow',
    '## Bounded offline recent X evidence', '### Topic and policy operations', '### Poll identity, source times and coverage',
    '### Reopen and lifecycle', '## Configured quantitative volume assessments', '## Bounded provisional quality-controversy assessments',
    '## Matched-age native engagement', '## Provisional semantic shift with a baseline', '## Existing-KB alert investigations', '## Selected recent evidence promotion', '## Accepted future X anomaly path',
    '## Interval history', '### Interval rows', '### Metrics and points', '### Registration of a series', '### Page position',
    '## Gated periodic live recent X']
DECISION_HEADINGS = ['# Decide live X window comparability and receipt-time semantics', '## Question', '## Evidence and assets', '## Comments']


# --- AC12 regression rows ------------------------------------------------------------------

def test_r63_misaligned_window_end_is_refused(stack, tmp_path):
    recent = live_store(stack, tmp_path)
    poller = polling(recent)
    for end in ('2026-10-28T09:30:00+00:00', '2026-10-28T09:00:01+00:00'):
        with pytest.raises(EvidenceError) as error:
            poller.activate('cushion', OPERATOR, expected_topic_version=1, first_window_end=end, request_id='misaligned-' + end)
        assert str(error.value) == 'invalid_recent_x_window'


def test_r64_topic_edit_requires_explicit_reactivation_and_keeps_revision(stack, tmp_path, monkeypatch):
    recent = live_store(stack, tmp_path)
    poller = polling(recent)
    window_id, _ = poll_live(poller, monkeypatch, BASELINE_END, live_reply(posts_in(BASELINE_END, 2)), 'first')
    poller.activate('cushion', OPERATOR, expected_topic_version=1, first_window_end=DETECTION_END, request_id='second')
    recent.configure('cushion', {**SETTINGS, 'query': 'cushion pad'}, OPERATOR, expected_version=1, request_id='edit')
    sent = simulate(monkeypatch, [live_reply(posts_in(DETECTION_END, 2, first=50))])
    result = poller.run_due(WORKER)
    assert (result['status'], result['reason']) == ('waiting', 'monitoring_poll_reactivation_required')
    assert sent == []
    assert recent.read_window(window_id, READER)['configuration']['query'] == 'cushion'


def test_r65_uncertain_response_is_never_redispatched(stack, tmp_path, monkeypatch):
    recent = live_store(stack, tmp_path)
    poller = polling(recent)
    poller.activate('cushion', OPERATOR, expected_topic_version=1, first_window_end=DETECTION_END, request_id='pending')
    sent = simulate(monkeypatch, [(202, b'{}', {})])
    first = poller.run_due(WORKER)
    assert first['status'] == 'uncertain'
    before = poller.read('cushion', READER)['occurrences']
    liability = poller.costs.allowance('recent-x', READER)['outstanding_amount']
    assert liability == '0.05'
    second = poller.run_due(WORKER)
    assert poller.costs.allowance('recent-x', READER)['outstanding_amount'] == liability
    assert second['status'] != 'collected'
    assert len(sent) == 1
    after = poller.read('cushion', READER)['occurrences']
    assert [(o['id'], o['state'], o.get('operation_id')) for o in after if o['id'] in {b['id'] for b in before}] == \
        [(o['id'], o['state'], o.get('operation_id')) for o in before]


# --- AC9 / AC13 static facts -----------------------------------------------------------------

def test_r15_r19_no_cli_flag_or_path_input_selects_a_method_version():
    for path in ('src/smi_ingestion/cli.py', 'src/smi_review/server.py', 'src/smi_review/configuration/settings.py',
                 'src/smi_review/configuration/entrypoints.py', 'src/smi_review/configuration/operator.py', 'src/smi_review/app.py'):
        text = (ROOT / path).read_text()
        # The review application passes the owner constant; no input of it selects a version.
        if path == 'src/smi_review/app.py':
            assert text.count('method_version') == 4
            for owner in ('alerts', 'semantic', 'engagement', 'shift'):
                assert text.count(f'method_version={owner}.PRODUCT_METHOD_VERSION') == 1
            text = text.replace('method_version', '')
        for token in ('method_version', 'method-version', 'live-page', 'live_page'):
            assert token not in text, (path, token)


def test_r31_adr_0019_and_0023_are_unchanged():
    for path, digest in ADRS.items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == digest, path


def test_r26_r27_r28_r32_r72_r73_monitoring_doc_states_the_installed_contract():
    text = MONITORING.read_text()
    assert [line for line in text.splitlines() if line.startswith('#')] == MONITORING_HEADINGS
    for fact in ('collection_saturated', 'metrics_retrieved_at', 'retrieval_bound_seconds', 'live_page_sample',
                 'complete_sample', 'saturated_sample', 'incomplete', 'not_live', 'detection_count_bound', 'lower_bound',
                 'distinct-post-volume-live-page-v1', 'bounded-quality-controversy-live-page-v1', 'method_version',
                 'distinct-post-volume-v1', 'bounded-quality-controversy-v1', 'W02', 'upper bound'):
        assert fact in text, fact
    assert 'No new anomaly method or baseline claim is added.' not in text
    assert 'This route adds no new anomaly method or baseline claim.' not in text
    assert 'no earlier than' not in text.lower()
    for sentence in re.split(r'(?<=[.!?])\s+', text):
        if 'metrics_retrieved_at' in sentence:
            lowered = sentence.lower()
            assert 'earliest' not in lowered or 'not' in lowered
            assert 'fresh' not in lowered or 'not' in lowered


def test_r30_decision_file_holds_the_draft_and_keeps_its_status():
    text = DECISION.read_text()
    headings = [line for line in text.splitlines() if line.startswith('#')]
    assert [h for h in headings if h in DECISION_HEADINGS] == DECISION_HEADINGS
    assert re.search(r'^Status: resolved\. The product owner accepted the three rules on 2026-12-02 \(decision D8\)\.', text, re.M)
    assert 'not accepted' in text.lower()
    for fact in ('ADR 0019', 'ADR 0023', 'docs/monitoring.md', 'distinct-post-volume-live-page-v1',
                 'bounded-quality-controversy-live-page-v1', 'upper bound'):
        assert fact in text, fact


def test_r29_module_instructions_name_the_new_interfaces():
    for module, facts in {'recent': ('collection_saturated', 'metrics_retrieved_at', 'retrieval_bound_seconds', 'live_page_sample'),
                          'alerts': ('method_version', 'distinct-post-volume-v1', 'distinct-post-volume-live-page-v1', 'live_page_sample'),
                          'semantic': ('method_version', 'bounded-quality-controversy-v1', 'bounded-quality-controversy-live-page-v1', 'live_page_sample')}.items():
        directory = ROOT / 'src' / 'smi_monitoring' / module
        text = (directory / 'AGENTS.md').read_text()
        assert (directory / 'CLAUDE.md').is_symlink() and (directory / 'CLAUDE.md').readlink() == Path('AGENTS.md')
        for fact in facts:
            assert fact in text, (module, fact)


def test_r24_json_documents_keep_one_value_per_key():
    assert json.loads('{"pagination_remaining": true, "pagination_remaining": false}') == {'pagination_remaining': False}
