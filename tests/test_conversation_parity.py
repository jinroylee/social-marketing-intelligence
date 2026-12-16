"""S15 AC15 parity: each item of the retired question form and answer page has a K1 place or a drop decision (E53, E54).

The retired pages rendered ``KnowledgeAssistant.read`` and ``AssistantEnrichment.context``. Each test takes the facts from
the same owner reads and finds each one in the K1 (CR3, CR4) and A1 (AR3) data, and each view item in the EN and KO
catalogs and the client module that shows it. Before the retirement commit, each test also rendered the retired view and
found each item there (see the commit "parity of the retired question form and answer page"); the views are removed now.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from conversation_support import MARKETER, Journey, select_kinds
from test_conversation_display import _show

pytestmark = pytest.mark.clock_sensitive

CLIENT = Path(__file__).resolve().parents[1] / 'src' / 'smi_review' / 'static' / 'client'
CATALOGS = (CLIENT / 'catalogs.mjs').read_text()
VIEWS = (CLIENT / 'workspace.mjs').read_text() + (CLIENT / 'conversations.mjs').read_text() + (CLIENT / 'composer.mjs').read_text()

# E53: each item of the retired form: (retired text, K1 place, catalog keys, client marker) or the drop decision.
FORM = {
    'title': ('Ask current knowledge', 'CR1 rail and CC1', ('conversation.rail.title', 'conversation.new.title'), 'data-new-conversation'),
    'intro': ('Ask a free-form question with no enrichment approval', 'composer', ('conversation.composer.hint', 'conversation.answer.basisNote'), 'data-composer-hint'),
    'error alert': ('role="alert"', 'K1 error reason', ('conversation.reason.invalid_conversation_input', 'conversation.reason.conversation_not_found'), 'data-conversation-reason'),
    'request ID preservation': ('name="request_id"', 'CC2 request_id of the composer command', ('conversation.command.retrySame',), 'data-retry-same'),
    '4,000-byte label': ('at most 4,000 UTF-8 bytes', 'composer and CC2 input', ('conversation.composer.label', 'conversation.composer.tooLong'), 'MAX_TEXT_BYTES'),
    'include_synthetic': ('name="include_synthetic"', 'CC1 include_synthetic', ('conversation.new.synthetic',), 'include_synthetic'),
    'submit button': ('Ask and preserve answer', 'composer send', ('conversation.composer.send',), 'data-composer-send'),
}
DROPPED = {
    # S15 §Scope: the scope comes from the question; a literal filter is not a conversation control.
    'literal text filter': 'name="text"',
    # The owner bounds stay in the answer record (input support count and truncation, CR3); the form note has no K1 place.
    'budget note': 'The default budget is 5,000 combined metadata and candidate inspections',
}


def keys_in_both_locales(*keys: str) -> None:
    for key in keys:
        assert CATALOGS.count(f"'{key}':") == 2, key


def test_e53_each_item_of_the_retired_question_form_has_a_k1_place_or_a_drop_decision():
    for item, (text, place, keys, marker) in FORM.items():
        assert text and place
        keys_in_both_locales(*keys)
        if marker is not None:
            assert marker in VIEWS, item
    assert all(DROPPED.values())
    assert set(FORM) | set(DROPPED) == {'title', 'intro', 'error alert', 'request ID preservation', '4,000-byte label', 'literal text filter',
                                         'include_synthetic', 'budget note', 'submit button'}


def migrated(journey):
    journey.app.campaigns.migrate()
    journey.app.tasks.migrate()
    journey.app.enrichment.migrate()
    return journey


def owner_read(journey, answer_id):
    """The owner read that the retired answer page rendered."""
    return journey.assistant.read(answer_id, MARKETER)


def test_e54_each_fact_of_the_retired_answer_page_is_in_the_k1_reads(stack):
    journey = migrated(Journey(stack))
    journey.publish('account-1', 'Aster skincare')
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Aster skincare reviews', 0)
    owner = owner_read(journey, answer_id)
    answer = journey.api.get(f'/answers/{answer_id}')[1]['data']
    sources = journey.api.get(f'/conversation-turns/{turn_id}')[1]['data']
    assert sources['answer']['answer_id'] == answer_id
    facts = {
        'question': (owner['question'], answer['question'], sources['input']),
        'requester': (owner['requested_by']['actor_id'], answer['requested_by']['actor_id']),
        'status and reason': ((owner['status'], owner['reason']), (answer['status'], answer['reason'])),
        'missing information': (owner['missing_information'], answer['missing_information']),
        'limits': (owner['limits'], answer['limits']),
        'input support IDs': (owner['input_support_ids'], answer['input_support_ids']),
        'cost link': (owner['operation_id'], answer['operation_id']),
        'query detail': (owner['knowledge_query']['result_id'], answer['query_result_id']),
    }
    for item, (expected, *found) in facts.items():
        assert all(value == expected for value in found), item
    assert owner['recorded_at'] == answer['recorded_at'] and owner['operation_id']
    for key in ('model', 'model_version', 'method_version', 'schema_version', 'scope_digest', 'scope_compiler'):
        assert answer[key] == owner['configuration'][key], key
    assert [f['support_id'] for f in answer['findings']] == [f['support_id'] for f in owner['findings']] != []
    for kept, retired in zip(answer['findings'], owner['findings'], strict=True):
        for key in ('kind', 'value', 'observation_id', 'captured_at', 'source_as_of', 'freshness'):
            assert kept[key] == retired[key], key
        assert kept.get('label') == retired_label(retired) == 'display_name'
    # The views of each item: the basis note, the no-authority footer, the cost and query links, the finding list.
    keys_in_both_locales('conversation.answer.basisNote', 'conversation.answer.noAuthority', 'conversation.link.costs', 'conversation.link.query',
                         'conversation.answer.findings', 'conversation.field.requested_by', 'conversation.field.recorded_at',
                         'conversation.field.missing_information', 'conversation.field.limits', 'conversation.field.input_support_ids',
                         'conversation.field.question', 'conversation.field.status', 'conversation.field.reason', 'conversation.field.model_version')
    for marker in ('data-basis-note', 'data-no-authority', 'data-answer-costs', 'data-answer-query', 'data-answer-findings'):
        assert marker in VIEWS, marker
    # "Ask another question" and "Usage": the composer of the same conversation and the cost page of the operation.
    keys_in_both_locales('conversation.composer.label', 'conversation.link.costs')


def retired_label(finding) -> str:
    """The finding title of the retired answer page: the assertion field, the interpretation predicate or the metric definition."""
    detail = finding['detail']
    return detail.get('field') or detail.get('predicate') or detail.get('definition')


def test_e54_each_finding_has_the_label_of_the_owner_read_in_both_answer_views(stack, tmp_path):
    """P1: one observation with four metrics, observed fields and a caption interpretation; the number alone does not name a finding."""
    from smi_ingestion.evidence_sets import SnapshotImporter
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications, KnowledgeStore
    from test_evidence_sets import DATASET, MANIFEST, POLICY
    from test_knowledge import CATALOG, CATALOG_ID
    from test_publications import HUMAN, WORKER
    db, evidence, _, _ = stack
    journey = migrated(Journey(stack))
    knowledge = KnowledgeStore(db)
    knowledge.migrate()
    imported = SnapshotImporter(evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    knowledge.register_catalog(CATALOG, HUMAN)
    claim = knowledge.read(knowledge.prepare(DATASET, CATALOG_ID, WORKER)['run_id'], HUMAN)['interpretations'][0]
    support = tuple(r for r in IngestedEvidence(db).select_run(imported['run_id'], HUMAN) if r.observation_id == claim['observation_id'])
    publications = KnowledgePublications(db)
    publications.migrate()
    publications.publish(support, WORKER, request_id='labels', interpretation_ids=(claim['id'],))
    select_kinds(journey.model, {'assertion': 3, 'metric': 4, 'interpretation': 1})
    turn_id, answer_id = journey.answered(journey.conversation(), claim['span']['text'], 0)
    owner = owner_read(journey, answer_id)
    expected = {finding['support_id']: retired_label(finding) for finding in owner['findings']}
    assert {finding['observation_id'] for finding in owner['findings']} == {claim['observation_id']}
    # Literals of the frozen dataset, so the owner read itself is checked too.
    assert {expected[f['support_id']] for f in owner['findings'] if f['kind'] == 'metric'} == {
        'tiktok.web.views.v1', 'tiktok.web.likes.v1', 'tiktok.web.comments.v1', 'tiktok.web.shares.v1'}
    assert expected[claim['id']] == claim['predicate'] and len(expected) == 8
    sources = journey.api.get(f'/conversation-turns/{turn_id}')[1]
    answer = journey.api.get(f'/answers/{answer_id}')[1]
    assert sources['content_state'] == answer['content_state'] == 'governed'
    for findings in (sources['data']['answer']['findings'], answer['data']['findings']):
        assert {finding['support_id']: finding.get('label') for finding in findings} == expected
    # The display text of each single finding, in the inline sources (CR3) and the standalone answer (CR4).
    order = [finding['support_id'] for finding in answer['data']['findings']]
    report = _show(tmp_path, {
        'sources': [{**sources['data'], 'answer': {**sources['data']['answer'], 'findings': [finding]}} for finding in sources['data']['answer']['findings']],
        'answer': [{**answer['data'], 'findings': [finding]} for finding in answer['data']['findings']]})
    for locale, caption in (('en', 'Finding name'), ('ko', '발견 사항 이름')):
        for root in ('sources', 'answer'):
            texts = [item['text'] for item in report[locale]['shown'][root]]
            assert len(texts) == len(order) == 8
            for support_id, text in zip(order, texts, strict=True):
                assert f'{caption}: {expected[support_id]}' in text, (locale, root, expected[support_id])
    # The label is a governed value: after a withdrawal no K1 body has it.
    evidence.revoke(claim['observation_id'])
    for path in (f'/conversation-turns/{turn_id}', f'/answers/{answer_id}'):
        status, body = journey.api.get(path)
        assert status == 200 and body['content_state'] == 'source_free' and 'tiktok.web.views.v1' not in str(body), path


def test_e54_two_fields_with_one_value_have_different_labels(stack):
    """P1 control: two assertions of one account with the same text are two named findings, and a long name is cut as a source text."""
    from datetime import UTC, datetime

    from smi_ingestion.canonical import CanonicalWriter
    from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications
    from test_publications import HUMAN, WORKER, ingest_account
    journey = migrated(Journey(stack))
    db = journey.db
    run, observation = ingest_account(stack, native_id='account-1', captured_at=datetime(2026, 10, 1, tzinfo=UTC))
    key = ExternalKey('test', 'public', 'account', 'account-1')
    long = 'n' * 2_001
    CanonicalWriter(db).apply(observation.id, NormalizedBatch((key,), tuple(
        FieldCandidate(key, name, 'observed', 'Aster', f'$.f{index}') for index, name in enumerate(('display_name', 'brand_claim', long))), ()),
        'assistant-fixture:v1')
    publications = KnowledgePublications(db)
    publications.migrate()
    publications.publish(IngestedEvidence(db).select_run(run, HUMAN), WORKER, request_id='account-1')
    select_kinds(journey.model, {'assertion': 3})
    turn_id, answer_id = journey.answered(journey.conversation(), 'Aster', 0)
    for findings in (journey.sources(turn_id)[1]['data']['answer']['findings'], journey.api.get(f'/answers/{answer_id}')[1]['data']['findings']):
        assert {finding['value'] for finding in findings} == {'Aster'}
        assert sorted(finding.get('label') or '' for finding in findings) == ['brand_claim', 'display_name', long[:2_000]]
        assert [finding['truncated_fields'] for finding in findings if 'truncated_fields' in finding] == [['label']]


def test_e54_state_notes_gap_link_and_journeys_are_in_the_k1_and_a1_reads(stack, tmp_path):
    from test_keyword_discovery import discovery_setup
    from test_research_commands import enrich
    tasks, _, _ = discovery_setup(stack, tmp_path)
    journey = Journey(stack, offline_route=tasks.route)
    journey.app.enrichment.migrate()
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Which sunscreen reviews are known?', 0)
    owner = owner_read(journey, answer_id)
    assert owner['status'] == 'empty' and owner['limitation'] == 'missing_information'
    gap = journey.api.get(f'/answers/{answer_id}/enrichments')[1]['data']
    assert gap['gap'] == journey.app.enrichment.context(answer_id, MARKETER, include_synthetic=False)['gap'] == 'missing_published_information'
    assert gap['journeys'] == []
    receipt = enrich(journey.api, answer_id, synthetic=None)[1]['receipt']
    listed = journey.api.get(f'/answers/{answer_id}/enrichments')[1]['data']['journeys']
    assert [item['journey_id'] for item in listed] == [item['journey_id'] for item in journey.app.enrichment.context(
        answer_id, MARKETER, include_synthetic=False)['journeys']] == [receipt['journey_id']]
    data = journey.api.get(f'/conversation-turns/{turn_id}')[1]['data']
    assert (data['answer']['status'], data['answer']['limitation'], data['answer']['missing_information']) == (
        owner['status'], owner['limitation'], owner['missing_information'])
    keys_in_both_locales('conversation.link.enrichment', 'conversation.link.journey', 'conversation.research.title',
                         'conversation.turnState.preparing', 'conversation.turnState.interrupted', 'conversation.withheld.answer_source_withdrawn')
    # The withheld note and the in-progress note: CR3 `withheld_reason` and the turn states (rows E64, E57 and E69 prove the data).
