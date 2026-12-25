"""S30 AC20, rows E126 and E197: the server half of the parity items P47, P63, P71 and P73 of the retired planning page.

The base side is the committed record of ``tests/fixtures/s30`` (``make_legacy.py`` wrote it through the base branches of
``ReviewApp``). The P1 side is the real application over real rows. ``tests/client/learning-parity.test.mjs`` proves the client
half of each item; its ``SERVER_ITEMS`` must name exactly the items of this file.
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path

import pytest

from s30_support import build, counts

ROOT = Path(__file__).parents[1]
FIXTURES = ROOT / 'tests' / 'fixtures' / 's30'
SERVER_ITEMS = ('P47', 'P63', 'P71', 'P73')


def legacy(state: str) -> str:
    return (FIXTURES / f'legacy-{state}.html').read_text(encoding='utf-8')


def statuses() -> dict[str, int]:
    return json.loads((FIXTURES / 'legacy-statuses.json').read_text(encoding='utf-8'))


@pytest.fixture
def case(stack):
    return build(stack)


def campaign_mount(page: str) -> str:
    return re.search(r'<section data-learning [^>]*data-campaign-id="([^"]*)"', page)[1]


def test_server_items_are_the_items_that_the_node_parity_test_leaves_to_this_file():
    source = (ROOT / 'tests' / 'client' / 'learning-parity.test.mjs').read_text(encoding='utf-8')
    named = re.search(r"SERVER_ITEMS = Object\.freeze\(\[([^\]]*)\]\)", source)[1]
    assert tuple(re.findall(r"'(P\d\d)'", named)) == SERVER_ITEMS


def test_p47_the_shell_keeps_the_document_title_and_drops_the_legacy_english_wrapper(case):
    base = legacy('one-shortlist')
    assert '<title>Measurement and learning · Social Marketing Intelligence</title>' in base
    assert 'data-i18n="shell.legacyNote"' in base and '<div class="legacy-content" lang="en">' in base
    status, page = case['p1'].page(f'/campaigns/{case["campaign_id"]}/planning')
    assert status == 200 and '<title>Measurement and learning · Social Marketing Intelligence</title>' in page
    assert 'shell.legacyNote' not in page and 'legacy-content' not in page


def test_p63_an_unknown_or_malformed_campaign_gets_the_200_shell_and_no_lookup(case, monkeypatch):
    assert statuses()['unknown-campaign'] == 404 and statuses()['malformed-campaign'] == 404
    assert 'Action needs attention' in legacy('unknown-campaign') and 'This record or reference was not found.' in legacy('unknown-campaign')
    app = case['p1'].app

    def refuse(*args, **kwargs):
        raise AssertionError('the shell looked up a campaign')
    monkeypatch.setattr(app.campaigns, 'read_campaign', refuse)
    monkeypatch.setattr(app.planning, 'context', refuse)
    unknown = str(uuid.uuid4())
    for segment, shown in ((unknown, unknown), ('not-a-campaign', 'not-a-campaign')):
        status, page = case['p1'].page(f'/campaigns/{segment}/planning')
        assert status == 200 and campaign_mount(page) == shown
        assert 'Action needs attention' not in page


def test_p71_legacy_spellings_of_the_campaign_segment_reach_the_canonical_campaign(case):
    campaign = uuid.UUID(case['campaign_id'])
    for spelling in (str(campaign).upper(), '{' + str(campaign) + '}', campaign.hex, campaign.urn):
        status, page = case['p1'].page(f'/campaigns/{spelling}/planning')
        assert status == 200 and campaign_mount(page) == case['campaign_id'], spelling


def test_p73_a_legacy_form_post_to_any_spelling_is_retired(case):
    base = legacy('one-shortlist')
    assert 'method="post" action="/campaigns/' in base and '/plans"' in base and '/notes"' in base
    campaign = uuid.UUID(case['campaign_id'])
    form = {'csrf': [case['p1'].app.csrf], 'request_id': [str(uuid.uuid4())], 'expected_version': ['0'], 'brief_id': [case['brief_id']],
            'shortlist_id': [case['shortlist_id']], 'objective': ['x'], 'outcome_definition': ['y'], 'gaps': ['z'], 'text': ['note']}
    for kind in ('plans', 'notes'):
        for spelling in (str(campaign).upper(), '{' + str(campaign) + '}', campaign.hex, campaign.urn):
            status, page = case['p1'].page(f'/campaigns/{spelling}/{kind}', 'POST', form)
            assert status == 404, (kind, spelling)
            assert 'Measurement and learning' not in page
    assert sum(counts(case['db']).values()) == 0
