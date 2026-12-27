"""S12 AC15 retirement (rows E61 and the 404 list): the legacy campaign forms are gone, the frozen-dataset
form has its own page and opens its result in the comparison screen, and the kept pages link to the
new screen URLs."""

from __future__ import annotations

import uuid
from urllib.parse import parse_qs, urlsplit

import pytest

from decisions_support import build_f12, completed_offer, make_app, served, snapshot
from smi_campaigns.planning import DecisionNote
from smi_review import ReviewApp
from test_campaigns import campaigns as campaigns_fixture, comparison, save
from test_evidence_sets import DATASET
from test_review import form, request, running

campaigns = campaigns_fixture
RETIRED_GET = ('/campaigns/new', '/campaigns/{campaign}', '/campaigns/{campaign}/edit', '/comparisons/{comparison}',
               '/shortlists/{shortlist}', '/inbox/{event}/regenerate')
RETIRED_POST = ('/campaigns', '/campaigns/{campaign}/briefs', '/campaigns/{campaign}/interpretations',
                '/campaigns/{campaign}/current-comparisons', '/campaigns/{campaign}/recommendations',
                '/campaigns/{campaign}/ranked-recommendations', '/comparisons/{comparison}/shortlists', '/inbox/{event}/regenerate')


@pytest.fixture
def frozen(campaigns):
    store = campaigns[0]
    created, view = comparison(campaigns)
    saved = save(store, view)
    app = ReviewApp(store.db, 'named-reviewer')
    ids = {'campaign': created['campaign_id'], 'comparison': view['comparison_id'], 'shortlist': saved['shortlist_id'],
           'event': str(uuid.uuid4())}
    with running(app) as url:
        yield app, url, ids


def test_ac15_each_retired_route_returns_404_and_writes_nothing(frozen):
    app, url, ids = frozen
    before = snapshot(app.campaigns.db)
    assert len(RETIRED_GET) + len(RETIRED_POST) == 14
    for path in RETIRED_GET:
        status, _, html = request(url, path=path.format(**ids))
        assert status == 404 and 'record_not_found' in html, path
    for path in RETIRED_POST:
        status, _, html = request(url, 'POST', path.format(**ids), {'csrf': [app.csrf], 'request_id': [str(uuid.uuid4())]})
        assert status == 404 and 'record_not_found' in html, path
    assert snapshot(app.campaigns.db) == before
    # The kept pages and reads of the same records stay available.
    for path in ('/campaigns/{campaign}/planning', '/campaigns/{campaign}/dataset-comparison', '/campaigns/{campaign}/tasks/new',
                 '/api/v1/campaigns/{campaign}', '/api/v1/comparisons/{comparison}', '/api/v1/shortlists/{shortlist}', '/inbox'):
        assert request(url, path=path.format(**ids))[0] == 200, path


def test_e61_dataset_comparison_page_posts_the_frozen_comparison_and_opens_the_comparison_screen(frozen):
    app, url, ids = frozen
    campaign_id = ids['campaign']
    status, _, html = request(url, path=f'/campaigns/{campaign_id}/dataset-comparison')
    action = f'/campaigns/{campaign_id}/comparisons'
    fields = form(html, action)
    assert status == 200 and fields['dataset_id'] == [DATASET] and fields['interpretation_id'] == ['']
    assert set(fields) == {'csrf', 'request_id', 'brief_id', 'dataset_id', 'interpretation_id'}
    assert f'href="/?campaign={campaign_id}"' in html
    status, headers, _ = request(url, 'POST', action, fields)
    comparisons = app.campaigns.read_campaign(campaign_id, app.actor)['comparisons']
    assert status == 303 and len(comparisons) == 2 and comparisons[-1]['id'] != ids['comparison']
    assert headers['Location'] == f"/?campaign={campaign_id}&view=comparison&comparison={comparisons[-1]['id']}"
    assert parse_qs(urlsplit(headers['Location']).query) == {'campaign': [campaign_id], 'view': ['comparison'],
                                                              'comparison': [comparisons[-1]['id']]}
    assert request(url, path=f'/api/v1/comparisons/{comparisons[-1]["id"]}')[0] == 200
    assert request(url, path=f'/campaigns/{campaign_id}')[0] == 404
    assert request(url, path=f'/campaigns/{uuid.uuid4()}/dataset-comparison')[0] == 404


def test_e61_a_refused_frozen_comparison_reopens_the_dataset_form_with_the_error(frozen):
    app, url, ids = frozen
    action = f"/campaigns/{ids['campaign']}/comparisons"
    fields = form(request(url, path=f"/campaigns/{ids['campaign']}/dataset-comparison")[2], action)
    status, _, html = request(url, 'POST', action, {**fields, 'brief_id': [str(uuid.uuid4())]})
    assert status == 404 and 'campaign_brief_not_found' in html and f'action="{action}"' in html
    assert len(app.campaigns.read_campaign(ids['campaign'], app.actor)['comparisons']) == 1


def test_ac15_home_and_recovery_link_to_the_new_brief_screen(frozen):
    _, url, _ = frozen
    status, _, html = request(url)
    assert status == 200 and 'href="/?view=new-brief"' in html and '/campaigns/new' not in html
    assert '/static/review.js' not in html and request(url, path='/static/review.js')[0] == 404
    status, _, html = request(url, 'POST', '/proposals', {'csrf': ['x']}, headers={'Origin': 'http://evil.example'})
    assert status == 403 and f'href="{url}/?view=new-brief"' in html and '/campaigns/new' not in html


def test_ac15_inbox_planning_and_task_pages_link_to_the_new_screens(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    with served(app) as client:
        offer = completed_offer(app, fixture, client)
        campaign_id, event_id, shortlist_id = offer['campaign_id'], offer['event_id'], offer['shortlist_id']
        from s29_support import open_inbox
        detail = open_inbox(client.url, f'/inbox/{event_id}')
        assert detail.status == 200
        retired = f'/inbox/{event_id}/regenerate'
        assert request(client.url, path=retired)[0] == 404
        assert request(client.url, 'POST', retired, {'csrf': [app.csrf], 'request_id': [str(uuid.uuid4())]})[0] == 404
        app.planning.add_note(campaign_id, shortlist_id, DecisionNote('Keep for the spring plan'), app.actor, expected_version=0,
                              request_id=str(uuid.uuid4()))
        planning = request(client.url, path=f'/campaigns/{campaign_id}/planning')[2]
        from s30_support import render
        app.reviews.migrate()  # LR1 reads the packet counts of the quality owner, which this fixture does not migrate.
        reads = {path: client.get(path) for path in (f'/learning/campaigns/{campaign_id}', f'/learning/campaigns/{campaign_id}/plans',
                                                      f'/learning/campaigns/{campaign_id}/notes', f'/learning/packets?campaign={campaign_id}')}
        assert all(status == 200 for status, _ in reads.values())
        links = render('campaign', campaign_id, {path: envelope for path, (_, envelope) in reads.items()})['links']
        task_form = request(client.url, path=f'/campaigns/{campaign_id}/tasks/new')[2]
    assert f'/?view=offer&offer={event_id}' in detail.hrefs
    assert f'/?campaign={campaign_id}' in detail.hrefs
    assert f'/?view=shortlist&campaign={campaign_id}&shortlist={shortlist_id}' in detail.hrefs
    assert not any('/regenerate' in href or href.startswith('/shortlists/') or href == f'/campaigns/{campaign_id}' for href in detail.hrefs)
    assert [f'/?campaign={campaign_id}', '← Campaign and shortlist history'] in links
    assert f'/?view=shortlist&campaign={campaign_id}&shortlist={shortlist_id}' in [href for href, _ in links]
    assert not any('/regenerate' in href or href.startswith('/shortlists/') or href == f'/campaigns/{campaign_id}' for href, _ in links)
    assert f'href="/?campaign={campaign_id}"' in task_form
    for page in (detail.everything, planning, task_form):
        assert '/regenerate"' not in page and 'href="/shortlists/' not in page and f'href="/campaigns/{campaign_id}"' not in page
    owner = next(e for e in app.inbox.list(app.actor) if e['event_id'] == event_id)['campaign_discovery']
    assert owner['regeneration_href'] == f'/inbox/{event_id}/regenerate', 'the owner value stays unchanged'
