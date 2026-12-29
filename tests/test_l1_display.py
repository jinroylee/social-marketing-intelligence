"""L1 AC7: the display name of an account is not a user name on the conversation screen and on the graph screen (E42).

The values come from the real reads. The bundled display functions show them (``conversation-display-values.mjs`` and ``graph-display-values.mjs``).
"""

import json

import pytest

from conversation_support import Journey, select_kinds
from l1_support import Keyword, published, reply
from smi_knowledge.graph import GraphScope, KnowledgeGraph
from test_conversation_display import _show as show_conversation
from test_graph_display import _show as show_graph
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

MISSING = {'en': 'Not supplied by the source: Account display name', 'ko': '출처가 제공하지 않음: 계정 표시 이름'}
OLD = {'en': 'Account username', 'ko': '계정 사용자 이름'}


def test_e42_the_missing_display_name_has_its_text_on_the_two_screens(stack, tmp_path, monkeypatch):
    owner = Keyword(stack, tmp_path, monkeypatch, reply(profile_username=None))
    assert published(owner, owner.run())['handle'][:2] == ('observed', 'example')
    journey = Journey(stack)
    select_kinds(journey.model, {'assertion': 8})
    turn_id, _ = journey.answered(journey.conversation(), 'sunscreen review', 0)
    sources = journey.sources(turn_id)[1]['data']
    assert 'profile_username' in sources['answer']['missing_information']
    assert ('handle', 'example') in [(finding['label'], finding['value']) for finding in sources['answer']['findings']]
    graph = KnowledgeGraph(owner.db)
    graph.migrate()
    found = graph.search(GraphScope(kinds=('account', 'content')), HUMAN, request_id='l1')
    nodes = json.loads(json.dumps(graph.page(found['search_id'], HUMAN)['nodes'], default=str))
    assert any('profile_username' in node['unknowns'] for node in nodes)
    account = [node for node in nodes if node['identity']['kind'] == 'account']
    assert [(item['field'], item['state'], item['value']) for item in account[0]['attributes'] if item['field'] == 'handle'] == [
        ('handle', 'observed', 'example')] and len(account) == 1
    conversation, screen = show_conversation(tmp_path, {'sources': [sources]}), show_graph(tmp_path, {'entity': nodes})
    for locale, text in MISSING.items():
        assert text in conversation[locale]['shown']['sources'][0]['text']
        assert any(text in item['text'] for item in screen[locale]['entity'])
        assert OLD[locale] not in conversation[locale]['shown']['sources'][0]['text']
