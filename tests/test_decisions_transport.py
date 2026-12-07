"""S12 AC3 and row E41 at the loopback server: each transport refusal of an S12 command or read
(foreign Host or Origin 403, missing CSRF 403, body length 413, media type 415, unreadable body 400)
has ``error.reason`` (null), writes no row, and an S10 route keeps its error object without ``reason``."""

from __future__ import annotations

import json

from decisions_support import body, build_f12, make_app, served, snapshot, start
from test_client_foundation import exchange

ERROR_KEYS = {'code', 'phase', 'retry_kind', 'next_action'}


def refusals(url: str, path: str, document: dict) -> list[tuple[int, dict]]:
    """One request per transport refusal on ``path``; each returns ``(status, error)``."""
    raw = json.dumps(document).encode()
    host = url.removeprefix('http://')
    requests = [
        ('POST', {'Origin': 'http://evil.example'}, raw),
        ('POST', {'Origin': url, 'Sec-Fetch-Site': 'cross-site'}, raw),
        ('POST', {'Host': 'evil.example:80'}, raw),
        ('POST', {}, raw),
        ('POST', {'Content-Type': 'application/x-www-form-urlencoded'}, raw),
        ('POST', {'Content-Length': '1048577'}, b'x'),
        ('POST', {'Content-Length': 'nine'}, raw),
    ]
    results = []
    for method, headers, payload in requests:
        status, _, response = exchange(url, method, '/api/v1' + path, raw=payload, headers=headers)
        results.append((status, json.loads(response)['error']))
    status, _, response = exchange(url, 'GET', '/api/v1' + path, headers={'Host': f'localhost:1{host.rsplit(":", 1)[1]}'})
    results.append((status, json.loads(response)['error']))
    return results


def test_e41_transport_refusals_of_an_s12_command_have_reason_null_and_write_nothing(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    with served(app) as client:
        campaign = start(client, fixture.brief())
        before = snapshot(fixture.db)
        results = refusals(client.url, '/campaigns', body(payload={'brief': fixture.brief()}))
        status, missing = client.post('/campaigns', body(payload={'brief': fixture.brief()}), csrf=False)
        reads = refusals(client.url, f"/briefs/{campaign['brief_id']}", {})
    assert [s for s, _ in results] == [403, 403, 403, 403, 415, 413, 400, 403]
    assert status == 403 and missing['error']['code'] == 'csrf_required' and missing['error']['reason'] is None
    for _, error in results[:-1]:
        assert set(error) == ERROR_KEYS | {'reason'} and error['reason'] is None, error
    assert set(results[-1][1]) == ERROR_KEYS, 'GET /campaigns is the S10 index route: its Host refusal has no reason'
    assert reads[-1][0] == 403 and reads[-1][1]['reason'] is None and set(reads[-1][1]) == ERROR_KEYS | {'reason'}
    assert snapshot(fixture.db) == before


def test_e41_transport_refusals_of_an_s10_route_keep_the_s10_error_object(stack, tmp_path):
    fixture = build_f12(stack, tmp_path)
    app = make_app(fixture)
    with served(app) as client:
        campaign = start(client, fixture.brief())
        s10 = refusals(client.url, f"/campaigns/{campaign['campaign_id']}", {})
        locale = refusals(client.url, '/preferences/locale', {'request_id': 'x'})
    assert [s for s, _ in s10] == [403, 403, 403, 403, 415, 413, 400, 403]
    assert s10 and all(set(error) == ERROR_KEYS for _, error in s10)
    assert locale and all(set(error) == ERROR_KEYS for _, error in locale)
