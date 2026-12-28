"""S22 AC15 over HTTP: the five retired monitoring pages serve the shell, and the three form routes are removed.

Rows E109–E113, E141–E144 (the server half) and E154. The client half of E109, E112, E143 and E144 (the view of each address,
the not-found text and the synthetic read) is in ``tests/client/investigation-screen.test.mjs`` and
``tests/client/investigation-parity.test.mjs``.
"""

import importlib.util
import re
import shutil
import subprocess
import uuid
from pathlib import Path

import pytest

from decisions_support import served
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import M1, digest, live_topic
from s22_support import tables
from smi_monitoring.alerts import VolumeThreshold
from smi_review import views
from test_recent_monitoring import OPERATOR, no_external_io as recent_no_external_io
from test_review import request
from test_s19_live_volume import review_app

no_external_io = recent_no_external_io
ROOT = Path(__file__).resolve().parents[1]
MISSING = '00000000-0000-4000-8000-000000000009'
REMOVED = ('context_views', 'recent_views', 'alert_views', 'semantic_views')
ADDRESSES = ('windows', 'alerts', 'semantic-alerts', 'alert-investigations', 'promotions')
MALFORMED = ('NOT-A-UUID', 'x', 'a%2Fb', '%20', '0' * 37)


@pytest.fixture
def retired(stack, tmp_path):
    """One record for each retired address over real owners: `(recent, app, client, ids)`.

    `ids` has the window, the volume alert, the controversy alert, the investigation and the promotion of one saturated live page.
    """
    recent = live_topic(stack, tmp_path)
    app = review_app(stack, recent, monitoring_operator=True, monitoring_threshold=VolumeThreshold(1, 3, 3))
    m1 = M1(recent)
    baseline = save_live_window(recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2, first=1000))
    detection = save_live_window(recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=2000), pagination_remaining=True)
    volume, controversy = m1.assess(detection, baseline), m1.judge(detection)
    investigation = app.alert_investigations.investigate('quantitative', volume['alert_id'], OPERATOR, request_id='s22-retired')
    # A selection that is not in the window saves its promotion row (S22 AC6).
    promotion = app.promotions.promote(detection, (str(uuid.uuid4()),), OPERATOR, request_id='s22-retired')
    ids = {'windows': detection, 'alerts': volume['alert_id'], 'semantic-alerts': controversy['alert_id'],
           'alert-investigations': investigation['investigation_id'], 'promotions': promotion['promotion_id'],
           'assessment': volume['assessment_id']}
    with served(app) as client:
        yield recent, app, client, ids


def shell(app) -> str:
    """The monitoring shell of `app`: the one page of each M1 and M2 address, with no source value."""
    return views.page('Market monitoring', views.monitoring_shell(app.runtime_interval_seconds, app.revalidation_interval_seconds),
                      app.actor.actor_id, app.actor.workspace_id, translated=True)


def state(recent):
    """The rows of each monitoring, promotion, investigation and knowledge table."""
    return digest(recent.db), tables(recent.db)


def assert_shell(client, app, path):
    status, _, page = request(client.url, path=path)
    assert status == 200, path
    assert page == shell(app), path
    assert page.count('<section data-monitoring ') == 1 and 'cushion sample' not in page and '<form' not in page, path


def test_e109_each_retired_address_serves_the_shell_for_a_known_an_unknown_and_a_malformed_id(retired):
    recent, app, client, ids = retired
    before = state(recent)
    for address in ADDRESSES:
        for identifier in (ids[address], MISSING, *MALFORMED):
            assert_shell(client, app, f'/monitoring/{address}/{identifier}')
    assert state(recent) == before


def test_e110_a_second_segment_an_empty_id_and_the_bare_addresses_are_404(retired):
    recent, _, client, ids = retired
    before = state(recent)
    for address in ADDRESSES:
        for path in (f'/monitoring/{address}/{ids[address]}/x', f'/monitoring/{address}/', f'/monitoring/{address}'):
            assert request(client.url, path=path)[0] == 404, path
    assert state(recent) == before


def forms(ids, token):
    """The three retired form routes with the fields of their old forms."""
    return {f'/monitoring/windows/{ids["windows"]}/promote': {'csrf': token, 'request_id': 'old', 'selected': [MISSING]},
            f'/monitoring/alerts/{ids["alerts"]}/investigations': {'csrf': token, 'request_id': 'old', 'include_synthetic': 'yes'},
            f'/monitoring/semantic-alerts/{ids["semantic-alerts"]}/investigations': {'csrf': token, 'request_id': 'old'}}


def test_e111_the_three_form_routes_with_a_valid_token_and_the_old_fields_are_404_and_write_no_row(retired):
    recent, app, client, ids = retired
    before = state(recent)
    for path, fields in forms(ids, app.csrf).items():
        status, headers, page = request(client.url, 'POST', path, fields)
        assert status == 404 and 'Location' not in headers, path
        assert 'record_not_found' in page, path
    assert state(recent) == before


def test_e141_the_shared_request_checks_come_before_the_404(retired, stack):
    recent, app, client, ids = retired
    earlier = review_app(stack, recent, monitoring_operator=True).csrf  # the token of the server before a restart
    assert earlier != app.csrf
    before = state(recent)
    for path, fields in forms(ids, app.csrf).items():
        refused = ({key: value for key, value in fields.items() if key != 'csrf'}, {**fields, 'csrf': earlier},
                   {**fields, 'request_id': ['old', 'again']}, {**fields, 'csrf': [app.csrf, app.csrf]})
        for changed in refused:
            status, _, page = request(client.url, 'POST', path, changed)
            assert (status, 'invalid_form' in page) == (422, True), (path, changed)
        assert request(client.url, 'POST', path, fields)[0] == 404, path
    assert state(recent) == before


def test_e142_other_methods_on_the_form_routes_and_the_five_addresses(retired):
    recent, app, client, ids = retired
    before = state(recent)
    for path in forms(ids, app.csrf):
        assert request(client.url, path=path)[0] == 404, path
        assert request(client.url, 'HEAD', path)[0] == 501, path
    for address in ADDRESSES:
        path = f'/monitoring/{address}/{ids[address]}'
        assert request(client.url, 'POST', path, {'csrf': app.csrf, 'request_id': 'old'})[0] == 404, path
        for method in ('HEAD', 'PUT', 'DELETE'):
            assert request(client.url, method, path, headers={'Origin': client.url})[0] == 501, (method, path)
    assert state(recent) == before


def test_e112_the_inbox_links_of_both_methods_open_the_shell(retired):
    _, app, client, ids = retired
    from s29_support import open_inbox
    inbox = open_inbox(client.url)
    assert inbox.status == 200
    links = {f'/monitoring/alerts/{ids["alerts"]}', f'/monitoring/semantic-alerts/{ids["semantic-alerts"]}'}
    assert links <= {item['href'] for item in inbox.items} and links <= set(inbox.hrefs)
    for path in links:
        assert_shell(client, app, path)


def test_e143_an_address_with_the_id_of_the_other_method_serves_the_shell_and_the_m2_routes_refuse_it(retired):
    recent, app, client, ids = retired
    before = state(recent)
    for path in (f'/monitoring/alerts/{ids["semantic-alerts"]}', f'/monitoring/semantic-alerts/{ids["alerts"]}', f'/monitoring/alerts/{ids["assessment"]}'):
        status, headers, _ = request(client.url, path=path)
        assert 'Location' not in headers, path
        assert_shell(client, app, path)
    expected = {'volume': 'monitoring_alert_not_found', 'controversy': 'monitoring_semantic_alert_not_found'}
    for method, alert_id in (('volume', ids['semantic-alerts']), ('controversy', ids['alerts']), ('volume', ids['assessment'])):
        path = f'/monitoring/alerts/{method}/{alert_id}/investigations'
        status, body = client.get(path)
        assert (status, body['error']['reason']) == (404, expected[method]), path
        status, body = client.post(path, {'request_id': str(uuid.uuid4()), 'payload': {'include_synthetic': False}})
        assert (status, body['error']['reason']) == (404, expected[method]), path
    assert state(recent) == before


def test_e144_each_include_synthetic_form_serves_the_shell(retired):
    _, app, client, ids = retired
    record = f'/monitoring/alert-investigations/{ids["alert-investigations"]}'
    for query in ('?include_synthetic=yes', '?include_synthetic=true', '?include_synthetic=1', '?include_synthetic=',
                  '?include_synthetic=yes&include_synthetic=yes'):
        assert_shell(client, app, record + query)
    for address in ('windows', 'alerts', 'semantic-alerts', 'promotions'):
        assert_shell(client, app, f'/monitoring/{address}/{ids[address]}?include_synthetic=yes')


def test_e113_the_four_view_modules_are_removed_and_nothing_imports_them():
    for name in REMOVED:
        assert not (ROOT / 'src' / 'smi_review' / f'{name}.py').exists(), name
        assert importlib.util.find_spec(f'smi_review.{name}') is None, name
    found = []
    for top in ('src', 'tests', 'tools'):
        for path in sorted((ROOT / top).rglob('*')):
            if path.suffix not in {'.py', '.mjs'} or not path.is_file():
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
            found.extend(f'{path.relative_to(ROOT)}: {name}' for name in REMOVED
                         if re.search(rf'^\s*(?:from|import)\b[^\n]*\b{name}\b', text, re.M) or re.search(rf'\b{name}\.(?!py\b)\w', text))
    assert found == []


def git(*arguments):
    return subprocess.run([shutil.which('git') or 'git', *arguments], cwd=ROOT, capture_output=True, text=True)


def test_e154_the_parity_tests_are_in_the_history_before_the_removal_of_the_pages():
    assert not (ROOT / 'src' / 'smi_review' / 'context_views.py').exists(), 'the pages are not removed'
    # The checks and CI run in a full clone (checks.yml uses fetch-depth 0), so both commits are in the history.
    assert git('rev-parse', '--git-dir').returncode == 0
    added = git('log', '--diff-filter=A', '--format=%H', '--', 'tests/client/investigation-parity.test.mjs').stdout.split()
    removed = git('log', '--diff-filter=D', '--format=%H', '--', 'src/smi_review/context_views.py').stdout.split()
    assert added and removed, 'the history holds the commit that adds the parity tests and the commit that removes the pages'
    parity, removal = added[-1], removed[0]
    assert parity != removal
    assert git('merge-base', '--is-ancestor', parity, removal).returncode == 0
    assert git('cat-file', '-e', f'{parity}:src/smi_review/context_views.py').returncode == 0
