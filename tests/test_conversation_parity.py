"""S15 AC15 parity: each item of the retired question form and answer page has a K1 place or a drop decision (E53, E54).

The retired pages rendered ``KnowledgeAssistant.read`` and ``AssistantEnrichment.context``. Each test takes the facts from
the same owner reads and finds each one in the K1 (CR3, CR4) and A1 (AR3) data, and each view item in the EN and KO
catalogs and the client module that shows it. Before the retirement commit, each test also rendered the retired view and
found each item there (``RETIRED``); the retirement commit removes that part with the views.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from conversation_support import MARKETER, Journey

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
    from smi_review import answer_views
    retired = answer_views.question_form('csrf-token', {'request_id': 'r', 'question': 'q'}, 'invalid_question')
    for item, (text, place, keys, marker) in FORM.items():
        assert text in retired, item
        assert place
        keys_in_both_locales(*keys)
        if marker is not None:
            assert marker in VIEWS, item
    for item, text in DROPPED.items():
        assert text in retired, item
    assert set(FORM) | set(DROPPED) == {'title', 'intro', 'error alert', 'request ID preservation', '4,000-byte label', 'literal text filter',
                                         'include_synthetic', 'budget note', 'submit button'}


def migrated(journey):
    journey.app.campaigns.migrate()
    journey.app.tasks.migrate()
    journey.app.enrichment.migrate()
    return journey


def retired_page(journey, answer_id):
    from smi_review import answer_views, enrichment_views
    owner = journey.assistant.read(answer_id, MARKETER)
    context = journey.app.enrichment.context(answer_id, MARKETER, include_synthetic=False)
    return owner, answer_views.detail(owner) + enrichment_views.answer_actions(context)


def test_e54_each_fact_of_the_retired_answer_page_is_in_the_k1_reads(stack):
    journey = migrated(Journey(stack))
    journey.publish('account-1', 'Aster skincare')
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Aster skincare reviews', 0)
    owner, page = retired_page(journey, answer_id)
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
    assert owner['question'] in page and f"/costs/{owner['operation_id']}" in page
    assert owner['recorded_at'] in page and answer['recorded_at']
    for key in ('model', 'model_version', 'method_version', 'schema_version', 'scope_digest', 'scope_compiler'):
        assert answer[key] == owner['configuration'][key], key
    assert [f['support_id'] for f in answer['findings']] == [f['support_id'] for f in owner['findings']] != []
    for kept, retired in zip(answer['findings'], owner['findings'], strict=True):
        for key in ('kind', 'value', 'observation_id', 'captured_at', 'source_as_of', 'freshness'):
            assert kept[key] == retired[key], key
        assert retired['support_id'] in page and retired['observation_id'] in page
    # The views of each item: the basis note, the no-authority footer, the cost and query links, the finding list.
    keys_in_both_locales('conversation.answer.basisNote', 'conversation.answer.noAuthority', 'conversation.link.costs', 'conversation.link.query',
                         'conversation.answer.findings', 'conversation.field.requested_by', 'conversation.field.recorded_at',
                         'conversation.field.missing_information', 'conversation.field.limits', 'conversation.field.input_support_ids',
                         'conversation.field.question', 'conversation.field.status', 'conversation.field.reason', 'conversation.field.model_version')
    for marker in ('data-basis-note', 'data-no-authority', 'data-answer-costs', 'data-answer-query', 'data-answer-findings'):
        assert marker in VIEWS, marker
    for text in ('Answer basis: bounded extractive findings', 'No external search, tools, acquisition approval or task submission',
                 'Exact model input support IDs', 'Usage', 'Ask another question'):
        assert text in page, text
    # "Ask another question" and "Usage": the composer of the same conversation and the cost page of the operation.
    keys_in_both_locales('conversation.composer.label', 'conversation.link.costs')


def test_e54_state_notes_gap_link_and_journeys_are_in_the_k1_and_a1_reads(stack, tmp_path):
    from test_keyword_discovery import discovery_setup
    from test_research_commands import enrich
    tasks, _, _ = discovery_setup(stack, tmp_path)
    journey = Journey(stack, offline_route=tasks.route)
    journey.app.enrichment.migrate()
    conversation_id = journey.conversation()
    turn_id, answer_id = journey.answered(conversation_id, 'Which sunscreen reviews are known?', 0)
    owner, page = retired_page(journey, answer_id)
    assert owner['status'] == 'empty' and 'Propose bounded enrichment' in page and 'Required information is missing' in page
    gap = journey.api.get(f'/answers/{answer_id}/enrichments')[1]['data']
    assert gap['gap'] == journey.app.enrichment.context(answer_id, MARKETER, include_synthetic=False)['gap'] == 'missing_published_information'
    assert gap['journeys'] == []
    receipt = enrich(journey.api, answer_id, synthetic=None)[1]['receipt']
    owner, page = retired_page(journey, answer_id)
    listed = journey.api.get(f'/answers/{answer_id}/enrichments')[1]['data']['journeys']
    assert [item['journey_id'] for item in listed] == [receipt['journey_id']] and f"/assistant-enrichments/{receipt['journey_id']}" in page
    data = journey.api.get(f'/conversation-turns/{turn_id}')[1]['data']
    assert (data['answer']['status'], data['answer']['limitation'], data['answer']['missing_information']) == (
        owner['status'], owner['limitation'], owner['missing_information'])
    keys_in_both_locales('conversation.link.enrichment', 'conversation.link.journey', 'conversation.research.title',
                         'conversation.turnState.preparing', 'conversation.turnState.interrupted', 'conversation.withheld.answer_source_withdrawn')
    # The withheld note and the in-progress note: CR3 `withheld_reason` and the turn states (rows E64, E57 and E69 prove the data).
