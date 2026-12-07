"""S10 boundary protection, locale preference command, bootstrap precedence and restart through real loopback HTTP."""

from __future__ import annotations

import json
import select
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest

from smi_review import ReviewApp
from smi_review.preferences import LocalePreferences
from test_campaigns import campaigns as campaigns_fixture, comparison
from test_client_foundation import exchange
from test_review import request, running
from test_workspace_inspector import big_candidate, candidate_with_support, set_policy, sql

campaigns = campaigns_fixture
ROOT = Path(__file__).parents[1]


@pytest.fixture
def served(campaigns):
    store = campaigns[0]
    LocalePreferences(store.db).migrate()
    created, view = comparison(campaigns)
    app = ReviewApp(store.db)
    with running(app) as url:
        yield app, url, store, created, view


def save(app, url, locale, expected_head, request_id=None, *, headers=None, document=None):
    body = document or {'request_id': request_id or str(uuid.uuid4()), 'expected_head': expected_head, 'payload': {'locale': locale}}
    status, _, raw = exchange(url, 'POST', '/api/v1/preferences/locale', body, headers={'X-CSRF-Token': app.csrf, **(headers or {})})
    return status, json.loads(raw)


def rows(db):
    return sql(db, 'SELECT workspace_id,actor_id,version,locale,request_id FROM review_locale_preferences ORDER BY actor_id,version')


def test_locale_command_saves_appends_and_returns_receipt(served):
    app, url, store, _, _ = served
    request_id = str(uuid.uuid4())
    status, body = save(app, url, 'ko', None, request_id)
    assert status == 200 and body['kind'] == 'command' and body['content_state'] == 'source_free' and body['request_id'] == request_id
    assert body['receipt'] == {'status': 'saved', 'locale': 'ko', 'version': 1} and body['data'] == {'locale': 'ko', 'version': 1}
    status, body = save(app, url, 'ko', None, request_id)
    assert status == 200 and body['receipt'] == {'status': 'duplicate', 'locale': 'ko', 'version': 1}
    status, body = save(app, url, 'en', None, request_id)
    assert status == 409 and body['error']['code'] == 'conflict' and body['error']['retry_kind'] == 'new-human-request'
    assert save(app, url, 'en', 1)[1]['receipt']['version'] == 2
    assert save(app, url, 'ko', None, request_id)[1]['receipt'] == {'status': 'duplicate', 'locale': 'ko', 'version': 1}
    assert len(rows(store.db)) == 2


def test_stale_head_conflicts_and_rows_stay(served):
    app, url, store, _, _ = served
    assert save(app, url, 'ko', None)[0] == 200
    before = rows(store.db)
    status, body = save(app, url, 'en', None)
    assert status == 409 and rows(store.db) == before
    assert save(app, url, 'en', 5)[0] == 409 and rows(store.db) == before


@pytest.mark.parametrize('payload', [{'locale': 'fr'}, {'locale': 'KO'}, {'locale': 'ko-KR'}, {'locale': ''}, {'locale': 1},
                                     {'locale': 'ko', 'x': 1}, {}])
def test_invalid_locale_values_are_refused(served, payload):
    app, url, store, _, _ = served
    status, body = save(app, url, None, None, document={'request_id': str(uuid.uuid4()), 'expected_head': None, 'payload': payload})
    assert status == 400 and body['error']['code'] == 'invalid_request' and rows(store.db) == []


@pytest.mark.parametrize('document', [
    {'expected_head': None, 'payload': {'locale': 'ko'}},
    {'request_id': 'x', 'expected_head': None, 'payload': {'locale': 'ko'}},
    {'request_id': str(uuid.uuid4()), 'payload': {'locale': 'ko'}},
    {'request_id': str(uuid.uuid4()), 'expected_head': True, 'payload': {'locale': 'ko'}},
    {'request_id': str(uuid.uuid4()), 'expected_head': 0, 'payload': {'locale': 'ko'}},
    {'request_id': str(uuid.uuid4()), 'target': 'x', 'expected_head': None, 'payload': {'locale': 'ko'}},
    {'request_id': str(uuid.uuid4()), 'expected_head': None, 'payload': {'locale': 'ko', 'actor_id': 'other'}},
    {'request_id': str(uuid.uuid4()), 'expected_head': None, 'payload': {'locale': 'ko'}, 'workspace_id': 'other'}])
def test_malformed_and_forged_command_bodies_are_refused(served, document):
    app, url, store, _, _ = served
    status, body = save(app, url, None, None, document=document)
    assert status == 400 and rows(store.db) == []


def test_command_needs_csrf_and_same_origin(served):
    app, url, store, _, _ = served
    body = json.dumps({'request_id': str(uuid.uuid4()), 'expected_head': None, 'payload': {'locale': 'ko'}}).encode()
    for headers, status in (({}, 403), ({'X-CSRF-Token': 'wrong'}, 403), ({'X-CSRF-Token': app.csrf, 'Origin': 'https://evil.test'}, 403),
                            ({'X-CSRF-Token': app.csrf, 'Origin': 'null'}, 403)):
        actual, _, raw = exchange(url, 'POST', '/api/v1/preferences/locale', raw=body, headers=headers)
        assert actual == status
        if 'X-CSRF-Token' not in headers or headers.get('X-CSRF-Token') == 'wrong':
            assert json.loads(raw)['error']['code'] == 'csrf_required'
    assert rows(store.db) == []


def test_every_s10_route_rejects_foreign_host_and_identity_queries(served, monkeypatch):
    app, url, store, created, view = served
    candidate_id, _ = candidate_with_support(store, view)
    monkeypatch.setattr(type(app.workspace), 'campaigns', lambda *a, **k: pytest.fail('handler'))
    paths = ['/api/v1/campaigns', f"/api/v1/campaigns/{created['campaign_id']}", f'/api/v1/evidence/candidates/{candidate_id}']
    for path in paths:
        status, _, _ = exchange(url, path=path, headers={'Host': 'evil.test'})
        assert status == 403
        for key in ('actor', 'actor_id', 'workspace', 'workspace_id', 'capabilities', 'correlation_id'):
            assert exchange(url, path=f'{path}?{key}=x')[0] == 400
    status, _, _ = exchange(url, 'POST', '/api/v1/preferences/locale', {'request_id': str(uuid.uuid4()), 'expected_head': None,
                                                                        'payload': {'locale': 'ko'}}, headers={'Host': 'evil.test', 'X-CSRF-Token': app.csrf})
    assert status == 403 and rows(store.db) == []


def test_responses_keep_transport_protections(served):
    app, url, store, created, view = served
    candidate_id, _ = candidate_with_support(store, view)
    for path in ('/api/v1/campaigns', f"/api/v1/campaigns/{created['campaign_id']}", f'/api/v1/evidence/candidates/{candidate_id}', '/'):
        status, headers, _ = exchange(url, path=path)
        assert status == 200 and headers['Cache-Control'] == 'no-store' and headers['Referrer-Policy'] == 'same-origin'
        assert "default-src 'none'" in headers['Content-Security-Policy'] and "connect-src 'self'" in headers['Content-Security-Policy']


def test_bootstrap_precedence_url_stored_invalid_and_missing(served):
    app, url, store, _, _ = served
    assert save(app, url, 'ko', None)[0] == 200
    data = json.loads(exchange(url)[2])['data']
    assert data['locale'] == 'ko' and data['locale_preference'] == {'locale': 'ko', 'version': 1}
    assert json.loads(exchange(url, path='/api/v1/bootstrap?locale=en')[2])['data']['locale'] == 'en'
    assert json.loads(exchange(url)[2])['data']['locale'] == 'ko' and len(rows(store.db)) == 1
    assert exchange(url, path='/api/v1/bootstrap?locale=fr')[0] == 400
    for value in ('fr', None):
        sql(store.db, 'UPDATE review_locale_preferences SET locale=%s', (value,))
        data = json.loads(exchange(url)[2])['data']
        assert data['locale'] == 'en' and data['locale_preference'] == {'locale': None, 'version': 1}
    other = ReviewApp(store.db, 'other-marketer')
    with running(other) as other_url:
        data = json.loads(exchange(other_url)[2])['data']
        assert data['locale'] == 'en' and data['locale_preference'] == {'locale': None, 'version': None}
    assert [r['actor_id'] for r in rows(store.db)] == ['local-marketer']


def test_bootstrap_falls_back_to_english_without_the_table(campaigns):
    app = ReviewApp(campaigns[0].db)
    assert sql(campaigns[0].db, "SELECT to_regclass('review_locale_preferences') AS t")[0]['t'] is None
    body = json.loads(app.api.handle('GET', '/api/v1/bootstrap').body)
    assert body['data']['locale'] == 'en' and body['data']['locale_preference'] is None
    assert app.api.handle('GET', '/api/v1/bootstrap?locale=ko').status == 200
    assert sql(campaigns[0].db, "SELECT to_regclass('review_locale_preferences') AS t")[0]['t'] is None


def test_reads_and_bootstrap_write_nothing(served):
    app, url, store, created, view = served
    def state():
        return sql(store.db, 'SELECT (SELECT count(*) FROM campaigns) AS c, (SELECT sum(xmin::text::bigint) FROM campaigns) AS x, '
                             '(SELECT sum(xmin::text::bigint) FROM comparison_candidates) AS k, (SELECT count(*) FROM review_locale_preferences) AS p')[0]
    before = state()
    for path in ('/api/v1/campaigns', f"/api/v1/campaigns/{created['campaign_id']}", '/api/v1/bootstrap', '/'):
        assert exchange(url, path=path)[0] == 200
    assert state() == before


def test_home_is_the_new_index_and_legacy_routes_stay(served):
    app, url, store, created, view = served
    status, _, html = request(url)
    assert status == 200 and 'data-workspace-index' in html and 'Create a brief' in html and 'href="/?view=new-brief"' in html
    assert 'Loaded evidence' not in html and 'jp-kbeauty' not in html and 'Your campaigns' not in html
    for path in (f"/campaigns/{created['campaign_id']}", f"/comparisons/{view['comparison_id']}", '/campaigns/new'):
        assert request(url, path=path)[0] == 404
    assert request(url, path=f"/campaigns/{created['campaign_id']}/dataset-comparison")[0] == 200
    index = json.loads(exchange(url, path='/api/v1/campaigns')[2])['data']
    assert 'jp-kbeauty' not in json.dumps(index) and set(index) == {'campaigns', 'next_cursor', 'inputs'}


def test_restart_reopens_the_same_index_detail_inspector_and_locale(served):
    app, url, store, created, view = served
    candidate_id, _ = candidate_with_support(store, view)
    assert save(app, url, 'ko', None)[0] == 200
    paths = ['/api/v1/campaigns', f"/api/v1/campaigns/{created['campaign_id']}", f'/api/v1/evidence/candidates/{candidate_id}']
    before = [json.loads(exchange(url, path=path)[2])['data'] for path in paths]
    restarted = ReviewApp(store.db)
    with running(restarted) as again:
        after = [json.loads(exchange(again, path=path)[2])['data'] for path in paths]
        assert json.loads(exchange(again)[2])['data']['locale'] == 'ko'
    assert after == before


def test_real_modules_show_and_then_remove_revoked_support(stack, served):
    app, url, store, created, view = served
    candidate_id, observations = big_candidate(stack, store, created, 3)
    process = subprocess.Popen([shutil.which('node'), str(ROOT / 'tests/client/workspace-http.mjs'), url, created['campaign_id'], candidate_id,
                                observations[0]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        ready, _, _ = select.select([process.stdout], [], [], 30)
        line = process.stdout.readline().strip() if ready else ''
        assert line == 'READY', line + process.stderr.read() if process.poll() is not None else line
        set_policy(store.db, observations[0], "jsonb_set(policy,'{can_display}','false')")
        process.stdin.write('REVOKED\n'); process.stdin.flush()
        stdout, stderr = process.communicate(timeout=30)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
    assert process.returncode == 0, stdout + stderr
    assert stdout.strip() == 'Workspace modules, real reads and revocation on revalidation passed.' and stderr == ''


def _english_ancestors(html, marker):
    """Return the lang="en" ancestors (below <html>, whose lang the shell sets to the active locale) of the first element with ``marker``."""
    from html.parser import HTMLParser

    void = {'meta', 'link', 'br', 'img', 'input', 'hr'}

    class Finder(HTMLParser):
        def __init__(self):
            super().__init__()
            self.stack, self.found = [], None

        def handle_starttag(self, tag, attrs):
            attributes = dict(attrs)
            if self.found is None and (marker in attributes or marker in attributes.values()):
                self.found = [a for t, a in self.stack[1:] if a.get('lang') == 'en']
            if tag not in void:
                self.stack.append((tag, attributes))

        def handle_endtag(self, tag):
            while self.stack and self.stack.pop()[0] != tag:
                pass

    finder = Finder()
    finder.feed(html)
    assert finder.found is not None, marker
    return finder.found


def test_root_index_is_not_marked_english(served):
    _, url, _, created, _ = served
    status, _, html = request(url, path='/')
    assert status == 200
    for marker in ('campaigns.eyebrow', 'campaigns.title', 'campaigns.create', 'data-workspace-index', 'data-workspace-detail'):
        assert _english_ancestors(html, marker) == [], marker
    assert 'shell.legacyNote' not in html
    status, _, legacy = request(url, path=f"/campaigns/{created['campaign_id']}/dataset-comparison")
    assert status == 200 and 'class="legacy-content" lang="en"' in legacy and 'data-i18n="shell.legacyNote"' in legacy
