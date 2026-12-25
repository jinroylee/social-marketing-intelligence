"""Write the base planning page fixtures of S30 AC20 from real owner rows (run before the removal of ``planning_views.py``).

Run it with the test database wrapper:
``uv run --locked pytest -q tests/fixtures/s30/make_legacy.py``. pytest collects this file only when the command names it.

It renders ``GET /campaigns/{id}/planning`` and the refused form POSTs through the real ``ReviewApp``. The S30 shell route is
turned off for the run (``views.learning_mount`` gives None), so the app uses the base branches of ``cb89eb7a``: ``_planning_page``,
``planning_views.planning_page`` and the error page. The script first checks that ``planning_views.py`` is the file of the base.
The plans and the notes are written through the base form POSTs; the other rows come from the real producers only.

It writes ``legacy-<state>.html`` for the eight states of the parity map, ``legacy-statuses.json`` (the base status of each
state), ``legacy-errors.json`` (the base error text of each refusal code that the parity map names, from ``views.error_message``
of the base) and ``MANIFEST.sha256``. After the removal of ``planning_views.py`` the script cannot render the pages again; the
committed files are the record.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import subprocess
import uuid
from dataclasses import replace
from pathlib import Path

from smi_ingestion.contracts import ExternalKey
from smi_review import views

from s30_support import HUMAN, P1, curate, publish_posts, recommend, revoke, reviews
from test_campaigns import BRIEF
from test_current_comparisons import current_campaign
from test_review import form

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
BASE = 'cb89eb7a'
ERROR_CODES = ('measurement_plan_version_conflict', 'decision_note_version_conflict', 'decision_note_support_unavailable',
               'planning_reference_mismatch', 'brief_version_conflict', 'measurement_plan_requires_gaps',
               'invalid_measurement_plan.objective', 'campaign_not_found', 'shortlist_not_found', 'invalid_form', 'database_unavailable')


def blob(revision: str, path: str) -> str:
    return subprocess.run([shutil.which('git') or 'git', 'rev-parse', f'{revision}:{path}'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def error_text(code: str) -> str:
    """The visible message of the base error notice of ``code``."""
    return html.unescape(re.search(r'<p>(.*?)</p>', views.error_message(code)).group(1))


def test_make_legacy_fixtures(stack, monkeypatch):
    assert blob(BASE, 'src/smi_review/planning_views.py') == blob('HEAD', 'src/smi_review/planning_views.py')
    monkeypatch.setattr(views, 'learning_mount', lambda path: None)
    store, campaign = current_campaign(stack)
    reviews(stack)
    app = P1(stack[0]).app
    campaign_id = campaign['campaign_id']
    planning = f'/campaigns/{campaign_id}/planning'
    pages: dict[str, tuple[int, bytes]] = {}

    def page(name: str, path: str = planning, method: str = 'GET', fields: dict | None = None) -> str:
        response = app.handle(method, path, fields)
        pages[name] = (response.status, response.body)
        return response.body.decode()

    def post(kind: str, changes: dict) -> int:
        fields = form(page('scratch'), f'/campaigns/{campaign_id}/{kind}')
        pages.pop('scratch')
        fields.update({key: [value] for key, value in changes.items()})
        return app.handle('POST', f'/campaigns/{campaign_id}/{kind}', fields).status

    observations = {name: publish_posts(stack, name, captions)
                    for name, captions in {'first': ('Aster cushion review', '쿠션 리필만 샀어요'), 'second': ('ケースだけ買い替えた',)}.items()}
    page('no-shortlist')
    shortlist_id = recommend(store, campaign)
    page('one-shortlist')
    refused = form(pages['one-shortlist'][1].decode(), f'/campaigns/{campaign_id}/plans')
    refused.update(expected_version=['1'], objective=['Typed objective'], outcome_definition=['Typed outcome'], product_ids=[' aprilskin-hero-cushion ,  typed-product '],
                   gaps=['Typed gap one\nTyped gap two'], currency=['  JPY  '])
    page('refused-plan', f'/campaigns/{campaign_id}/plans', 'POST', refused)
    assert post('plans', {'outcome_definition': 'Saved orders in the period', 'currency': 'JPY',
                          'product_ids': 'aprilskin-hero-cushion'}) == 303
    assert post('plans', {'objective': 'Second objective', 'outcome_definition': 'Saved orders in the period', 'baseline': ''}) == 303
    curated = curate(store, shortlist_id)
    assert post('notes', {'shortlist_id': shortlist_id, 'text': 'Aster는 좋음'}) == 303
    assert post('notes', {'shortlist_id': curated, 'text': 'not verified sales lift'}) == 303
    kept = {d['observation_id'] for d in store.shortlist_support(curated, HUMAN)['dependencies']}
    withdrawn = next(o for o in observations.values() if o.id not in kept)
    revoke(stack[0], withdrawn.id, can_display=False)
    page('history')
    note = form(pages['history'][1].decode(), f'/campaigns/{campaign_id}/notes')
    note.update(shortlist_id=[shortlist_id], text=['SOURCE_DEPENDENT_TYPED_TEXT'])
    page('refused-note', f'/campaigns/{campaign_id}/notes', 'POST', note)
    revised = replace(BRIEF, platforms=('test',), known_accounts=(ExternalKey('test', 'public', 'account', 'seed-only'),),
                      objective='A revised objective')
    assert store.revise_brief(campaign_id, revised, HUMAN, expected_version=1, request_id='revise')['brief_id'] != campaign['brief_id']
    page('older-brief')
    page('unknown-campaign', f'/campaigns/{uuid.uuid4()}/planning')
    page('malformed-campaign', '/campaigns/not-a-campaign/planning')
    assert 'SOURCE_DEPENDENT_TYPED_TEXT' not in pages['refused-note'][1].decode()
    assert 'Note text unavailable' in pages['history'][1].decode() and 'not verified sales lift' in pages['history'][1].decode()
    written = {f'legacy-{name}.html': body for name, (_, body) in pages.items()}
    statuses = {name: status for name, (status, _) in pages.items()}
    written['legacy-statuses.json'] = (json.dumps(statuses, indent=1, sort_keys=True) + '\n').encode()
    written['legacy-errors.json'] = (json.dumps({code: error_text(code) for code in ERROR_CODES}, indent=1, sort_keys=True,
                                                ensure_ascii=False) + '\n').encode()
    for name, body in written.items():
        (HERE / name).write_bytes(body)
    manifest = ''.join(f'{hashlib.sha256(body).hexdigest()}  {name}\n' for name, body in sorted(written.items()))
    (HERE / 'MANIFEST.sha256').write_text(manifest, encoding='utf-8')
