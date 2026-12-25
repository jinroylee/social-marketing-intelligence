"""S30 sign-off: the checks of the retired planning page that the edits of three older tests made weaker (S30-Q6).

Each test sends real requests to a real loopback server and renders the real screen module from the real bodies. The old tests
are ``test_independent_investigation_and_campaign_planning_http_paths`` and ``test_note_error_page_does_not_echo_withdrawn_source_text``
of ``tests/test_monitoring_planning.py`` and ``test_ac15_inbox_planning_and_task_pages_link_to_the_new_screens`` of
``tests/test_decisions_retirement.py``.
"""

from __future__ import annotations

import json

import pytest

from s30_support import build, note_body, plan_body, render, revoke
from decisions_support import HttpApi
from test_campaigns import BRIEF
from test_review import running

SENTINEL = 'HTTP_SOURCE_COPY_SENTINEL'


@pytest.fixture
def case(stack):
    built = build(stack)
    with running(built['p1'].app) as url:
        yield {**built, 'http': HttpApi(built['p1'].app, url)}


def bodies(case) -> dict:
    """The four real answers that the campaign view reads."""
    root = f'/learning/campaigns/{case["campaign_id"]}'
    found = {path: case['http'].get(path) for path in (root, root + '/plans', root + '/notes', f'/learning/packets?campaign={case["campaign_id"]}')}
    assert all(status == 200 for status, _ in found.values())
    return {path: body for path, (_, body) in found.items()}


def screen(case, routes=None, actions=None) -> dict:
    return render('campaign', case['campaign_id'], {**bodies(case), **(routes or {})}, actions=actions)


def whole(page: dict) -> str:
    """Each text, control value and attribute of the rendered page, as the old tests read the whole HTML."""
    assert page['text'] and page['fields'] and page['attributes']
    return json.dumps([page['text'], page['fields'], page['attributes']], ensure_ascii=False)


def test_the_forms_of_the_screen_save_with_their_default_values_on_the_real_server(case):
    root = f'/learning/campaigns/{case["campaign_id"]}'
    page = screen(case, actions=[{'edit': 'plan.outcome_definition', 'value': 'Matched orders'}, {'click': 'plan.submit'},
                                 {'edit': 'note.text', 'value': 'HUMAN_HTTP_NOTE'}, {'click': 'note.submit'}])
    assert [route for route, _ in page['commands']] == [root + '/plans', root + '/notes']
    for (route, command), done in zip(page['commands'], ('proposed', 'recorded'), strict=True):
        status, answer = case['http'].post(route, command)
        assert status == 200 and answer['receipt']['status'] == done, answer
    [plan] = case['http'].get(root + '/plans')[1]['data']['plans']
    assert (plan['brief_id'], plan['shortlist_id']) == (case['brief_id'], case['shortlist_id'])
    assert plan['document']['outcome_definition'] == 'Matched orders' and plan['document']['objective'] == BRIEF.objective
    assert plan['document']['gaps'] == ['Outcome data access is unverified.', 'No commercial baseline supplied.']
    assert {'HUMAN_HTTP_NOTE', 'Outcome access: not verified · No measured results'} <= set(screen(case)['text'])


def test_no_text_value_or_attribute_of_the_screen_echoes_a_withdrawn_note_and_the_reviewer_stays(case):
    route = f'/learning/campaigns/{case["campaign_id"]}/notes'
    assert case['http'].post(route, note_body(case['shortlist_id'], SENTINEL))[0] == 200
    assert SENTINEL in whole(screen(case))
    for observation in case['observations'].values():
        revoke(case['db'], observation.id, revoked=True)
    status, refused = case['http'].post(route, note_body(case['shortlist_id'], SENTINEL, head=1))
    assert (status, refused['error']['reason']) == (409, 'decision_note_support_unavailable') and SENTINEL not in json.dumps(refused)
    page = screen(case, {'POST ' + route: refused}, [{'edit': 'note.text', 'value': SENTINEL}, {'click': 'note.submit'}])
    assert len(page['commands']) == 1 and SENTINEL not in whole(page)
    assert page['text'].count('local-marketer') == 1 and 'Note 1 · human supplied' in page['text']


def test_no_text_value_or_attribute_of_the_screen_holds_a_retired_address(case):
    root, campaign = f'/learning/campaigns/{case["campaign_id"]}', case['campaign_id']
    assert case['http'].post(root + '/plans', plan_body(case['brief_id'], case['shortlist_id']))[0] == 200
    assert case['http'].post(root + '/notes', note_body(case['shortlist_id']))[0] == 200
    page = screen(case)
    values = [value for _, value in page['attributes']] + page['text']
    assert f'/?campaign={campaign}' in values and values.count(f'/?view=shortlist&campaign={campaign}&shortlist={case["shortlist_id"]}') >= 2
    retired = ('/regenerate', '/shortlists/', f'/campaigns/{campaign}/plans', f'/campaigns/{campaign}/notes')
    assert not [value for value in values if value == f'/campaigns/{campaign}' or any(part in value for part in retired)]
