"""S29 sign-off: the checks that the edited tests T5, T7, T8, T10, T13 and T15 no longer make in the same strength."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from s29_support import OWNER_KINDS, build_case, inbox_app, open_inbox
from test_review import running

ROOT = Path(__file__).resolve().parents[1]
BASE = 'c9907d36323108068d39dfd58f07e2c929d9ffd3'
ARCHITECTURE = 'docs/architecture.md'
LABELS = {'volume': 'X volume alert', 'controversy': 'Semantic X alert', 'engagement': 'X engagement alert', 'semantic_shift': 'Semantic shift X alert'}


@pytest.fixture
def listed(stack, tmp_path, monkeypatch):
    """The list N1 over one completed task and one alert of each of the four methods."""
    with running(inbox_app(build_case('each-kind', stack, tmp_path, monkeypatch).app)) as url:
        return open_inbox(url)


def test_t10_the_screen_shows_the_items_in_the_order_of_the_read(listed):
    """The old E94 and E88 read the order of the labels on the page; the edited tests read the order of NR1 only."""
    assert listed.status == 200 and {item['owner_kind'] for item in listed.items} == set(OWNER_KINDS)
    wanted = ['/inbox/' + item['event_id'] if item['owner_kind'] == 'task_completion' else item['href'] for item in listed.items]
    assert [item['links'][0][0] for item in listed.page['items']] == wanted


def test_t5_t7_t8_t10_each_alert_item_states_its_method_and_that_the_alert_was_created(listed):
    """Each old sentence said that a threshold was crossed or that a share changed; the edited tests read the values only."""
    alerts = {item['href']: item['owner_kind'] for item in listed.items if item['owner_kind'] != 'task_completion'}
    shown = {item['links'][0][0]: item for item in listed.page['items']}
    assert len(alerts) == 4
    for href, kind in alerts.items():
        assert shown[href]['links'][0][1].startswith(LABELS[kind] + ' ') and shown[href]['text'].count('Alert created') == 1, (kind, shown[href]['text'])


def test_t13_the_architecture_states_the_email_channel_in_place_of_its_absence():
    """The old check read a positive statement about email; the edited check reads only that this statement is gone."""
    text = (ROOT / ARCHITECTURE).read_text(encoding='utf-8')
    base = subprocess.run([shutil.which('git') or 'git', 'show', f'{BASE}:{ARCHITECTURE}'], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    new = 'The optional runtime component `notifications` sends source-free emails after a person activates the email channel.'
    assert (text.count(new), base.count(new)) == (1, 0)
    assert (text.count('Email transport stays uninstalled.'), base.count('Email transport stays uninstalled.')) == (0, 1)


# The 15 stored reasons of S29.
S29_REASONS = {
    'authentication_refused', 'channel_cost_accounting_uninstalled', 'channel_credential_missing', 'channel_operation_unauthorized',
    'channel_route_disabled', 'configuration_changed', 'delivery_busy', 'disabled', 'not_activated', 'not_configured', 'notification_event_conflict',
    'notification_reference_invalid', 'notification_storage_uninstalled', 'owner_unavailable', 'protocol_unsupported'}
# The digests and counts of `tests/test_s26_client_display.py` at the base commit.
BASE_SETS = {'stored': ('6efb90b9b41f283f1bf6031707833c908dc423cdd5fa9f496cc9260fbaae8eb7', 211),
             'discovery.runtimeReason.': ('68e58cace91a2da15b09bd317093eab836ac796910efbfba9aa5b9ac448679c7', 422),
             'monitoring.storedReason.': ('0198099c4508282abec785e425dd3a655d17878102589b58c1af560ddd00b418', 472)}


def test_t15_without_the_new_codes_the_three_sets_equal_the_base():
    """A new digest does not show which codes changed; only the 15 codes of S29 may be new, and no old code may leave."""
    from smi_runtime.codes import STORED_REASONS
    catalog = (ROOT / 'src/smi_review/static/client/catalogs.mjs').read_text(encoding='utf-8')
    values = {'stored': list(STORED_REASONS),
              **{prefix: re.findall(r"'(" + re.escape(prefix) + r"[a-z0-9_]+)':", catalog) for prefix in BASE_SETS if prefix != 'stored'}}
    for name, members in values.items():
        prefix = '' if name == 'stored' else name
        new = {prefix + code for code in S29_REASONS}
        assert new <= set(members), name
        old = sorted(member for member in members if member not in new)
        assert (hashlib.sha256(json.dumps(old).encode()).hexdigest(), len(old)) == BASE_SETS[name], name
