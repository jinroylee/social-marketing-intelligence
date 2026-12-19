"""S16 AC13 retirement (rows E60, E71): `GET /schedules` serves the D1 shell; the form POSTs are 404 and write no row.

The parity tests of `tests/test_discovery_parity.py` pass first (E71). The rows use the loopback server (Host, Origin and CSRF
checks included).
"""

from __future__ import annotations

import importlib.util
import json
import re
import uuid
from pathlib import Path

import pytest

from smi_review import ReviewApp
from smi_review.configuration import PilotConfig, compose
from a1_support import loopback
from decisions_support import snapshot
from test_review import request, running
from test_schedules import Clock, config, scheduled
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

MOUNT = re.compile(r'<section data-discovery([^>]*)>')
CLIENT = Path(__file__).resolve().parents[1] / 'src' / 'smi_review' / 'static' / 'client'


def mount(page: str) -> dict[str, str]:
    found = MOUNT.search(page)
    assert found, page[-400:]
    return dict(re.findall(r'(data-[a-z-]+)="([^"]*)"', found[1]))


def operator_app(stack, tmp_path, **options):
    """A schedule operator app and its database."""
    _, tasks, _, _ = scheduled(stack, tmp_path, clock=Clock('2026-10-04T01:00:00+00:00'))
    return ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True,
                     schedule_clock=Clock('2026-10-04T01:00:00+00:00'), **options), tasks.db


def test_e60_get_schedules_serves_the_d1_shell_with_the_interval_attributes_and_writes_nothing(stack, tmp_path):
    app, db = operator_app(stack, tmp_path, runtime_interval_seconds=7, revalidation_interval_seconds=5, display_max_age_seconds=30)
    with running(app) as url:
        before = snapshot(db)
        for path in ('/schedules', '/schedules?locale=ko'):
            status, _, page = request(url, path=path)
            assert status == 200, path
            assert mount(page) == {'data-runtime-interval-seconds': '7', 'data-revalidation-interval-seconds': '5'}
            assert 'legacy-content' not in page and '/static/client/entry.mjs' in page and 'data-workspace-detail' in page
            assert 'name="csrf"' not in page and 'Save successor configuration' not in page
        for asset in ('discovery.mjs', 'schedule-form.mjs'):
            assert request(url, path=f'/static/client/{asset}')[0] == 200, asset
        assert snapshot(db) == before


def test_e60_the_shell_is_the_same_without_the_operator_role_and_uses_the_default_intervals(stack, tmp_path):
    app = ReviewApp(stack[0])
    with running(app) as url:
        status, _, page = request(url, path='/schedules')
    assert status == 200 and mount(page) == {'data-runtime-interval-seconds': '60', 'data-revalidation-interval-seconds': '15'}


@pytest.mark.parametrize('path, fields', [
    ('/schedules', {'expected_version': '0', 'timezone': 'Asia/Seoul', 'daily_at': '09:00', 'lookback_days': '7',
                    'daily_allowance': '50', 'execution_mode': 'offline', 'keywords': json.dumps(config()['keywords'])}),
    ('/schedules/tick', {}),
])
def test_e60_the_retired_form_posts_are_404_and_write_no_row(stack, tmp_path, path, fields):
    app, db = operator_app(stack, tmp_path)
    with running(app) as url:
        if path == '/schedules/tick':
            saved = loopback(url).post('/schedules/configuration', {'request_id': str(uuid.uuid4()), 'payload': config(), 'expected_head': 0})
            assert saved[0] == 200
        before = snapshot(db)
        status, _, _ = request(url, 'POST', path, {'csrf': app.csrf, **fields})
        assert status == 404
        assert snapshot(db) == before


def test_e60_the_composed_shell_shows_the_configured_runtime_interval(stack):
    composed = PilotConfig.from_document({'version': 1}).override({'defaults': {'runtime_interval_seconds': 9},
                                                                  'review': {'revalidation_interval_seconds': 6}})
    app = compose(composed, dsn=stack[0].dsn).app
    response = app.handle('GET', '/schedules')
    assert response.status == 200
    assert mount(response.body.decode()) == {'data-runtime-interval-seconds': '9', 'data-revalidation-interval-seconds': '6'}


def test_e60_the_retired_view_is_removed_and_the_navigation_keeps_the_discovery_address():
    from smi_review.http import BUNDLED_ASSETS
    assert importlib.util.find_spec('smi_review.schedule_views') is None
    assert {'/static/client/discovery.mjs', '/static/client/schedule-form.mjs'} <= set(BUNDLED_ASSETS)
    destinations = {item['id']: item for item in json.loads((CLIENT / 'navigation.json').read_text())['destinations']}
    assert destinations['discovery']['href'] == '/schedules'
