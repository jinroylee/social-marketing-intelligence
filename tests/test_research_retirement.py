"""S14 AC14 retirement: the A1 shell answers the four A1 addresses and the retired form routes are 404 with no row.

The rows use the loopback server (Host, Origin and CSRF checks included).
"""

from __future__ import annotations

import re

import pytest

from a1_support import loopback
from decisions_support import snapshot
from smi_tasks import CompletionInbox
from test_keyword_discovery import proposal
from test_research_commands import approve, enrich, saved_journey, submit
from test_review import request, running
from test_tasks import HUMAN, WORKER

pytestmark = pytest.mark.clock_sensitive

MOUNT = re.compile(r'<section data-research data-research-view="([a-z-]+)"([^>]*)>')


def mount(page: str):
    found = MOUNT.search(page)
    assert found, page[-400:]
    return found[1], dict(re.findall(r'(data-[a-z-]+)="([^"]*)"', found[2]))


def test_e14_retirement_shell_answers_each_a1_address_also_for_an_unknown_or_malformed_id(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    before = snapshot(journey.tasks.db)
    expected = [
        ('/proposals', ('proposals', {})),
        (f"/proposals/{receipt['proposal_id']}", ('proposal', {'data-proposal-id': receipt['proposal_id']})),
        ('/proposals/not-a-uuid', ('proposal', {'data-proposal-id': 'not-a-uuid'})),
        (f"/knowledge/answers/{answer['answer_id']}/enrichment/new?include_synthetic=yes",
         ('enrichment-new', {'data-answer-id': answer['answer_id'], 'data-include-synthetic': 'true'})),
        (f"/knowledge/answers/{answer['answer_id']}/enrichment/new", ('enrichment-new', {'data-answer-id': answer['answer_id']})),
        (f"/assistant-enrichments/{receipt['journey_id']}", ('journey', {'data-journey-id': receipt['journey_id']})),
        ('/assistant-enrichments/00000000-0000-4000-8000-000000000000', ('journey', {'data-journey-id': '00000000-0000-4000-8000-000000000000'})),
    ]
    with running(app) as url:
        for path, view in expected:
            status, _, page = request(url, path=path)
            assert status == 200 and mount(page) == view, path
            assert 'sunscreen review' not in page and 'data-workspace-detail' in page and '/static/client/entry.mjs' in page
        status, _, page = request(url, path='/proposals/new')
        assert status == 200 and 'action="/proposals"' in page
        assert request(url, path='/static/client/research.mjs')[0] == 200
    assert snapshot(journey.tasks.db) == before


def test_e14_retired_form_posts_are_404_and_write_no_row(stack, tmp_path):
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    proposal_id = journey.tasks.save_proposal(proposal(), WORKER, request_id='supplied')['proposal_id']
    digest = journey.tasks.read_proposal(proposal_id, HUMAN)['scope_digest']
    with running(app) as url:
        csrf = loopback(url).app.csrf
        before = snapshot(journey.tasks.db)
        retired = [
            (f'/proposals/{proposal_id}/approve', {'csrf': csrf, 'request_id': 'retired', 'scope_digest': digest, 'reviewed': 'yes'}),
            (f"/knowledge/answers/{answer['answer_id']}/enrichments", {'csrf': csrf, 'request_id': 'retired', 'intent': 'fill',
                                                                    'subject_ids': 'product:sunscreen', 'search_query': 'sunscreen review',
                                                                    'published_from': '2026-10-01T00:00:00Z',
                                                                    'published_before': '2026-10-10T00:00:00Z', 'include_synthetic': 'yes'}),
            (f"/assistant-enrichments/{receipt['journey_id']}/approve", {'csrf': csrf, 'request_id': 'retired', 'scope_digest': receipt['scope_digest'],
                                                                        'reviewed': 'yes', 'include_synthetic': 'yes'}),
        ]
        for path, fields in retired:
            assert request(url, 'POST', path, fields)[0] == 404, path
        assert snapshot(journey.tasks.db) == before
        # POST /proposals stays and redirects to the A1 address of the saved proposal.
        status, headers, _ = request(url, 'POST', '/proposals', {'csrf': csrf, 'request_id': 'kept', 'purpose': 'Find sunscreen evidence',
                                                                 'intent': 'expansion', 'subject_ids': 'product:sunscreen',
                                                                 'search_queries': 'sunscreen review', 'published_from': '2026-10-01T00:00:00Z',
                                                                 'published_before': '2026-10-10T00:00:00Z'})
        assert status == 303 and re.fullmatch(r'/proposals/[0-9a-f-]{36}', headers['Location'])
        assert mount(request(url, path=headers['Location'])[2])[0] == 'proposal'


def test_e48_task_reads_keep_the_proposal_approval_and_the_t1_proposal_link_opens_the_a1_shell(stack, tmp_path):
    """E48: TR2 ``proposal_approval`` and the completion read of the task owner are unchanged; ``/proposals/{id}`` is the A1 shell."""
    journey, _, answer, app, api = saved_journey(stack, tmp_path)
    receipt = enrich(api, answer['answer_id'])[1]['receipt']
    proposal_id, digest = receipt['proposal_id'], receipt['scope_digest']
    approval = approve(api, proposal_id, digest)[1]['receipt']
    task_id = submit(api, proposal_id, digest, approval['approval_id'])[1]['receipt']['task_id']
    status = api.get(f'/tasks/{task_id}')
    assert status[0] == 200
    linked = status[1]['data']['proposal_approval']
    assert (linked['proposal_id'], linked['approval_id'], linked['scope_digest']) == (proposal_id, approval['approval_id'], digest)
    assert linked == journey.tasks.read(task_id, HUMAN)['proposal_approval']
    assert CompletionInbox(journey.tasks.db, journey.tasks.workspace_id).read_task(task_id, HUMAN) is None  # queued: no completion yet
    with running(app) as url:
        status_code, _, page = request(url, path=f'/proposals/{linked["proposal_id"]}')
    assert status_code == 200 and mount(page) == ('proposal', {'data-proposal-id': proposal_id})
