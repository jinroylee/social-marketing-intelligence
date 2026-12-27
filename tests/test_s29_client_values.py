"""S29 AC16, AC18: the recorded client values hold the shape of real N1 responses (E165, E166).

`tests/client/inbox-values.mjs` holds one recorded response of each NR1-NR3 read, of each receipt and of the refusals that the
screen handles. This test makes the same responses from real PostgreSQL rows, written by the real producers, and compares each key,
each list shape and each JSON type. Values that change by run (UUIDs, times, correlation IDs, frontiers) have one type, so only
the type is compared. A difference writes the new recording to the temporary folder.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from pathlib import Path

import psycopg
import pytest

from s29_support import (OWNER_KINDS, Api, ChannelSettings, ScriptedTransport, build_case, channel, command, delivery, disable, inbox_app, migrate_pages, move_frontier,
                         notifications, one_alert_of_each_kind, registered, results, run_due, task_app, withdraw_captures, withdraw_publications)

ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'
HEADER = '''/** One recorded real response of each N1 read and command and of the refusals that the screen handles (S29 AC16, E165).
 *
 * `tests/test_s29_client_values.py` made these envelopes from real PostgreSQL rows that the real producers wrote. It makes them again
 * in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
'''
UNKNOWN = '00000000-0000-4000-8000-000000000029'
CHANNEL = '/notifications/channel'


def record(stack, tmp_path, monkeypatch) -> dict:
    """The named envelopes of one inbox over real owners: a campaign completion and one alert of each method."""
    out: dict = {}
    db = stack[0]

    def keep(name, reply, status=200):
        got, out[name] = reply
        assert got == status, (name, out[name].get('error'))
        return out[name]
    migrate_pages(db)
    keep('inboxEmpty', Api(inbox_app(task_app(db))).get('/inbox'))
    build_case('campaign-offer', stack, tmp_path, monkeypatch)
    app = inbox_app(one_alert_of_each_kind(stack, tmp_path)[1])
    api = Api(app)
    keep('channelNotConfigured', Api(inbox_app(app, settings=ChannelSettings(), operator=False, sender=False)).get(CHANNEL))
    keep('channelNotActivated', api.get(CHANNEL))
    keep('inboxUnregistered', api.get('/inbox'))
    digest = app.notifications.channel.configuration_digest
    keep('activated', command(app, CHANNEL, {'action': 'activate', 'configuration_digest': digest, 'expected_version': 0}))
    keep('versionConflict', command(app, CHANNEL, {'action': 'activate', 'configuration_digest': digest, 'expected_version': 0}), 409)
    move_frontier(db)
    registered(app)
    run_due(delivery(db, ScriptedTransport(*results('acceptance_unknown', 'connection_failed', 'recipient_refused', 'accepted', 'accepted'))))
    items = {item['owner_kind']: item for item in keep('inbox', api.get('/inbox'))['data']['items']}
    for kind in OWNER_KINDS:
        keep(f'event_{kind}', api.get(f"/inbox/{items[kind]['event_id']}"))
    keep('channelActive', api.get(CHANNEL))
    changed = channel(timeout_seconds=7)
    keep('channelChanged', Api(inbox_app(app, settings=changed)).get(CHANNEL))
    keep('channelBlocked', Api(inbox_app(app, settings=channel(enabled=False))).get(CHANNEL))
    task, body = items['task_completion'], {'request_id': str(uuid.uuid4()), 'payload': {'state': 'read'}}
    keep('markedRead', api.post(f"/inbox/{task['event_id']}/attention", body))
    keep('markedDuplicate', api.post(f"/inbox/{task['event_id']}/attention", body))
    [uncertain] = [item for item in items.values() if item['email']['state'] == 'uncertain']
    path = f"/notifications/deliveries/{uncertain['email']['delivery_id']}/reissue"
    keep('reissued', command(app, path, {}))
    keep('notReissuable', command(app, path, {}), 409)
    keep('eventReissued', api.get(f"/inbox/{uncertain['event_id']}"))
    withdraw_publications(stack, app)
    withdraw_captures(app.recent)
    keep('inboxWithdrawn', api.get('/inbox'))
    keep('eventWithdrawn', api.get(f"/inbox/{task['event_id']}"))
    disable(notifications(db), version=1)
    keep('channelDisabled', api.get(CHANNEL))
    keep('operatorRequired', command(inbox_app(app, operator=False), CHANNEL, {}), 503)
    keep('invalidPayload', command(app, CHANNEL, {}), 400)
    keep('eventNotFound', api.get(f'/inbox/{UNKNOWN}'), 404)
    keep('deliveryNotFound', command(app, f'/notifications/deliveries/{UNKNOWN}/reissue', {}), 404)

    def broken(*_args, **_options):
        raise psycopg.OperationalError('simulated outage')
    monkeypatch.setattr(app.alerts, 'event_refs', broken)
    keep('inboxOwnerUnavailable', api.get('/inbox'))
    monkeypatch.setattr('smi_notifications.Notifications.checked_at', broken)
    keep('unavailable', api.get('/inbox'), 503)
    return out


def shape(value):
    """The JSON shape of a value: the keys of an object, the shape of each list item one time, and the type of a leaf."""
    if isinstance(value, dict):
        return {name: shape(item) for name, item in sorted(value.items())}
    if isinstance(value, list):
        return sorted({json.dumps(shape(item), sort_keys=True) for item in value})
    return 'number' if type(value) in (int, float) else type(value).__name__


def recorded() -> dict:
    script = "import('./tests/client/inbox-values.mjs').then(m => process.stdout.write(JSON.stringify(m.RECORDED)))"
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


@pytest.fixture
def real(stack, tmp_path, monkeypatch):
    return record(stack, tmp_path, monkeypatch)


def test_e165_e166_the_recorded_values_have_the_real_shape(real, tmp_path):
    document = json.dumps(real, indent=1, ensure_ascii=False)
    (tmp_path / 'inbox-values.mjs').write_text(f'{HEADER}export const RECORDED = {document};\n', encoding='utf-8')
    stored = recorded()
    assert list(stored) == list(real), f'write the new recording from {tmp_path}'
    different = [name for name in real if shape(stored[name]) != shape(real[name])]
    assert different == [], f'write the new recording from {tmp_path}'
    for values in (stored, real):  # E166: the exact lengths of the lists that the client tests walk
        assert {name: len(values[name]['data']['items']) for name in ('inboxEmpty', 'inbox', 'inboxUnregistered', 'inboxWithdrawn', 'inboxOwnerUnavailable')} \
            == {'inboxEmpty': 0, 'inbox': 5, 'inboxUnregistered': 5, 'inboxWithdrawn': 5, 'inboxOwnerUnavailable': 4}
        assert len(values['channelActive']['data']['attention_needed']) == 2 and len(values['eventReissued']['data']['deliveries']) == 2
        assert {values[name]['error']['reason'] for name in values if 'error' in values[name]} == {
            'channel_version_changed', 'delivery_not_reissuable', 'notification_operator_required', 'invalid_notification_payload', 'inbox_event_not_found',
            'delivery_not_found', None}


def test_e165_the_shape_sees_a_removed_key_and_another_type():
    base = {'a': [{'b': 1}, {'b': 2}], 'c': None}
    assert shape(base) == shape({'a': [{'b': 7}], 'c': None})
    for changed in ({'a': [{'b': 1}]}, {'a': [{'b': '1'}], 'c': None}, {'a': {'b': 1}, 'c': None}, {'a': [{'b': True}], 'c': None}):
        assert shape(base) != shape(changed)
