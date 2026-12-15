"""S15 AC15 retirement: the conversation shell answers the question and answer addresses; the form POST is 404 with no row (E56).

The rows use the loopback server (Host, Origin and CSRF checks included).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import re

import pytest

from a1_support import loopback
from conversation_support import Journey
from decisions_support import snapshot
from test_review import request, running

pytestmark = pytest.mark.clock_sensitive

MOUNT = re.compile(r'<section data-conversations data-conversations-view="([a-z-]+)"([^>]*)>')
CLIENT = Path(__file__).resolve().parents[1] / 'src' / 'smi_review' / 'static' / 'client'


def mount(page: str):
    found = MOUNT.search(page)
    assert found, page[-400:]
    return found[1], dict(re.findall(r'(data-[a-z-]+)="([^"]*)"', found[2]))


def test_e56_the_shell_answers_each_conversation_address_also_for_an_unknown_or_malformed_id(stack):
    journey = Journey(stack)
    journey.publish()
    conversation_id = journey.conversation()
    _, answer_id = journey.answered(conversation_id, 'Aster skincare', 0)
    legacy = journey.assistant.ask('Aster skincare legacy', journey.app.actor, request_id='e56-legacy')['answer_id']
    before = snapshot(journey.db)
    expected = [
        ('/knowledge/questions', ('questions', {})),
        (f'/knowledge/conversations/{conversation_id}', ('conversation', {'data-conversation-id': conversation_id})),
        ('/knowledge/conversations/not-a-uuid', ('conversation', {'data-conversation-id': 'not-a-uuid'})),
        (f'/knowledge/answers/{answer_id}', ('answer', {'data-answer-id': answer_id})),
        (f'/knowledge/answers/{legacy}?include_synthetic=yes', ('answer', {'data-answer-id': legacy, 'data-include-synthetic': 'true'})),
        ('/knowledge/answers/00000000-0000-4000-8000-000000000000', ('answer', {'data-answer-id': '00000000-0000-4000-8000-000000000000'})),
    ]
    with running(journey.app) as url:
        for path, view in expected:
            status, _, page = request(url, path=path)
            assert status == 200 and mount(page) == view, path
            assert 'legacy-content' not in page and 'Aster skincare' not in page and '/static/client/entry.mjs' in page, path
            assert 'data-workspace-detail' in page and 'data-evidence-inspector' in page
        for asset in ('conversations.mjs', 'composer.mjs'):
            assert request(url, path=f'/static/client/{asset}')[0] == 200, asset
        # The research addresses keep the S14 shell.
        status, _, page = request(url, path=f'/knowledge/answers/{answer_id}/enrichment/new')
        assert status == 200 and 'data-research-view="enrichment-new"' in page and 'data-conversations' not in page
    assert snapshot(journey.db) == before


def test_e56_the_retired_question_post_is_404_and_writes_no_row(stack):
    journey = Journey(stack)
    journey.publish()
    with running(journey.app) as url:
        csrf = loopback(url).app.csrf
        before = snapshot(journey.db)
        calls = len(journey.model.calls)
        status, _, _ = request(url, 'POST', '/knowledge/questions', {'csrf': csrf, 'request_id': 'retired', 'question': 'Aster skincare',
                                                                      'text': '', 'include_synthetic': ''})
        assert status == 404
        assert snapshot(journey.db) == before and len(journey.model.calls) == calls


def test_e56_the_retired_views_are_removed_and_the_navigation_covers_the_conversations():
    from smi_review.http import BUNDLED_ASSETS
    assert importlib.util.find_spec('smi_review.answer_views') is None
    assert importlib.util.find_spec('smi_review.enrichment_views') is None
    assert {'/static/client/conversations.mjs', '/static/client/composer.mjs'} <= set(BUNDLED_ASSETS)
    destinations = {item['id']: item for item in json.loads((CLIENT / 'navigation.json').read_text())['destinations']}
    assert destinations['assistant']['href'] == '/knowledge/questions'
    assert destinations['assistant']['prefixes'] == ['/knowledge/questions', '/knowledge/conversations', '/knowledge/answers']
