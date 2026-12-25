"""S30 shell addresses (AC1) and the learning destination (AC2), through the real application and the loopback server."""

from __future__ import annotations

import html
import json
import re
import uuid
from pathlib import Path

import pytest

from s30_support import P1, build, plan_body, reviews
from test_client_foundation import exchange
from test_review import running

ROOT = Path(__file__).parents[1]
NAVIGATION = ROOT / 'src/smi_review/static/client/navigation.json'


@pytest.fixture
def case(stack):
    return build(stack)


def mount(page: str) -> dict[str, str]:
    """The attributes of the ``[data-learning]`` mount point of one page."""
    found = re.search(r'<section data-learning ([^>]*)>', page)
    assert found, page[-2000:]
    return {name: html.unescape(value) for name, value in re.findall(r'([a-z-]+)="([^"]*)"', found[1])}


def test_e01_e05_shell_addresses(case):
    for path, view, attribute, value in ((f'/campaigns/{case["campaign_id"]}/planning', 'campaign', 'data-campaign-id', case['campaign_id']),
                                         ('/learning', 'index', None, None), (f'/learning/packets/{case["shortlist_id"]}', 'packet', 'data-packet-id',
                                                                              case['shortlist_id'])):
        status, page = case['p1'].page(path)
        attributes = mount(page)
        assert status == 200 and '<title>Measurement and learning · Social Marketing Intelligence</title>' in page
        assert attributes['data-learning-view'] == view and attributes['data-revalidation-interval-seconds'] == '15'
        if attribute:
            assert attributes[attribute] == value
        assert 'legacy-content' not in page


def test_e02_uuid_spellings_become_canonical(case):
    campaign = uuid.UUID(case['campaign_id'])
    for spelling in (str(campaign).upper(), '{' + str(campaign) + '}', campaign.hex, campaign.urn):
        status, page = case['p1'].page(f'/campaigns/{spelling}/planning')
        assert status == 200 and mount(page)['data-campaign-id'] == case['campaign_id']


def test_e03_e190_malformed_segments_stay_escaped(case):
    for segment in ('not-a-uuid', '%22%3E%3Cscript%3E', 'x' * 7000, '%61' + case['campaign_id'][1:]):
        status, page = case['p1'].page(f'/campaigns/{segment}/planning')
        assert status == 200 and mount(page)['data-campaign-id'] == segment and '<script>' not in page.split('<main', 1)[1]


def test_e04_unknown_campaign_gets_the_shell(case):
    unknown = str(uuid.uuid4())
    status, page = case['p1'].page(f'/campaigns/{unknown}/planning')
    assert status == 200 and mount(page)['data-campaign-id'] == unknown


def test_e06_e190_other_paths_keep_the_404_page(case):
    for path in (f'/campaigns/{case["campaign_id"]}/planning/', '/learning/', '/learning/packets', '/learning/packets/', '/learning/x'):
        status, page = case['p1'].page(path)
        assert status == 404 and 'data-learning' not in page, path
    status, page = case['p1'].page(f'/campaigns/{case["campaign_id"]}/planning?x=1')
    assert status == 200 and mount(page)['data-learning-view'] == 'campaign'


def test_e06_head_is_501_and_locale_applies_to_one_page(case):
    with running(case['p1'].app) as url:
        for path in ('/learning', f'/campaigns/{case["campaign_id"]}/planning', f'/learning/packets/{case["shortlist_id"]}'):
            assert exchange(url, 'HEAD', path)[0] == 501
        status, _, raw = exchange(url, 'GET', '/learning?locale=ko')
        assert status == 200 and 'lang="ko"' in raw.decode()
        status, _, raw = exchange(url, 'GET', '/learning')
        assert status == 200 and 'lang="en"' in raw.decode()


def test_e07_shell_holds_no_plan_note_or_packet_value(case):
    plan = plan_body(case['brief_id'], case['shortlist_id'], objective='Unique plan objective S30')
    case['p1'].post(f'/learning/campaigns/{case["campaign_id"]}/plans', plan)
    packet = reviews(case['stack']).export('recommendation', case['shortlist_id'], case['p1'].app.actor, request_id='cli')
    for path in (f'/campaigns/{case["campaign_id"]}/planning', '/learning', f'/learning/packets/{packet["packet_id"]}'):
        page = case['p1'].page(path)[1]
        assert 'Unique plan objective S30' not in page and 'Aster cushion review' not in page
        assert page.count(packet['packet_id']) <= 1


def test_e125_legacy_planning_posts_are_retired(case):
    from s30_support import counts
    for kind in ('plans', 'notes'):
        form = {'csrf': [case['p1'].app.csrf], 'request_id': [str(uuid.uuid4())], 'expected_version': ['0'], 'brief_id': [case['brief_id']],
                'shortlist_id': [case['shortlist_id']], 'objective': ['x'], 'outcome_definition': ['y'], 'gaps': ['z'], 'text': ['note']}
        for spelling in (case['campaign_id'], case['campaign_id'].upper()):
            status, _ = case['p1'].page(f'/campaigns/{spelling}/{kind}', 'POST', form)
            assert status == 404
    assert sum(counts(case['db']).values()) == 0


def test_e09_e189_learning_destination():
    destinations = json.loads(NAVIGATION.read_text())['destinations']
    learning = next(d for d in destinations if d['id'] == 'learning')
    assert learning == {'id': 'learning', 'href': '/learning', 'label_key': 'nav.learning', 'fallback': 'Measurement & learning',
                        'group': 'operations', 'prefixes': ['/learning'], 'help_key': 'shell.learningHelp'}
    assert len(destinations) == 13


def test_e10_e189_navigation_markup(stack):
    p1 = P1(stack[0])
    page = p1.page('/learning')[1]
    assert '<a href="/learning" data-destination="learning" data-i18n="nav.learning" data-i18n-title="shell.learningHelp" ' \
           'title="Open a campaign to review measurement and learning.">Measurement &amp; learning</a>' in page
    assert '<a href="/" data-destination="campaigns" data-i18n="nav.campaigns">Campaigns</a>' in page
