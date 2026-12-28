"""The channel configuration, its readiness and its composition (S29 AC4, AC5, AC15): E27 to E36, E130, E132, E133, E172, E185 to E192."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

import smi_notifications
from s29_support import CHANNEL, CREDENTIAL, RUNTIME, activate, notifications
from smi_notifications import SimulatedTransport
from smi_notifications.contracts import delivery_key, message_id
from smi_review import server
from smi_review.configuration import ConfigurationError, PilotConfig, compose, readiness

FIXTURES = Path(__file__).parent / 'fixtures' / 's29'
ENV = {'PILOT_EMAIL': CREDENTIAL}
ROUTE = {'mode': 'provider', 'enabled': True, 'credential_env': 'PILOT_EMAIL', 'operation_authorized': True}
RUNTIME_TABLE = {'automation_id': 'local-runtime', 'components': ['notifications'], 'restart_policy': 'on-failure', 'max_backoff_seconds': 600,
                 'tick': {'max_tasks': 1, 'max_polls': 1, 'max_concurrency': 1, 'max_seconds': 60}}


def document(*, route: dict | None = ROUTE, runtime: bool = False, without: str | None = None, **changes) -> dict:
    email = {key: value for key, value in {**CHANNEL, **changes}.items() if key != without}
    return {'version': 1, 'notifications': {'email': email}, **({'routes': {'email': route}} if route is not None else {}),
            **({'runtime': RUNTIME_TABLE} if runtime else {})}


def load(value: dict) -> PilotConfig:
    return PilotConfig.from_document(value, base=Path('/s29'))


def refused(value: dict) -> ConfigurationError:
    with pytest.raises(ConfigurationError) as caught:
        load(value)
    return caught.value


@pytest.mark.parametrize('key', CHANNEL)
def test_e27_each_key_is_required(key):
    error = refused(document(without=key))
    assert (error.code, error.prerequisite) == ('invalid_notification_configuration', f'notifications.email.{key}')


@pytest.mark.parametrize(('notification_table', 'code', 'place'), [
    ({'email': {**CHANNEL, 'bcc': 'x@example.invalid'}}, 'unknown_key', 'notifications.email'), ({'slack': {}}, 'unknown_key', 'notifications'),
    ({'email': 'a@example.invalid'}, 'invalid_table', 'notifications.email'), (5, 'invalid_table', 'notifications'), ([], 'invalid_table', 'notifications'),
    ({'email': {}}, 'invalid_notification_configuration', 'notifications.email.sender')])
def test_e28_e192_the_form_of_the_tables(notification_table, code, place):
    error = refused({'version': 1, 'notifications': notification_table})
    assert (error.code, error.prerequisite) == (code, place) and not any(word in str(error) for word in ('bcc', 'slack', 'example.invalid'))


# 254 characters: the longest local part and three labels inside their limits.
LONG = 'a' * 64 + '@' + 'b' * 63 + '.' + 'c' * 63 + '.' + 'd' * 61
BAD_ADDRESSES = ['a@b@example.invalid', 'A <a@example.invalid>', 'a@example.invalid,b@example.invalid', 'a@example.invalid\r\nBcc: x@example.invalid',
                 'é@example.invalid', '', LONG + 'd', 'a' * 65 + '@example.invalid',
                 'a@example.invalid.', 'a@[127.0.0.1]', 'a@localhost', 'a..b@x.invalid', '.a@x.invalid', 'a.@x.invalid', '"a b"@x.invalid', 'a@-x.invalid', 'a@x-.invalid',
                 'a@' + 'b' * 64 + '.invalid', 'a@é.invalid', '@x.invalid', 'a', ' a@x.invalid', 'a@x.invalid\n', 'a@x..invalid', 7, None, ['a@x.invalid']]


@pytest.mark.parametrize('key', ['sender', 'recipient'])
@pytest.mark.parametrize('value', BAD_ADDRESSES, ids=range(len(BAD_ADDRESSES)))
def test_e29_e190_an_address_of_another_form(key, value):
    error = refused(document(**{key: value}))
    assert (error.code, error.prerequisite) == ('invalid_notification_configuration', f'notifications.email.{key}')
    assert not value or not isinstance(value, str) or value.strip() not in str(error) or value == 'a'


@pytest.mark.parametrize('value', ['A@EXAMPLE.INVALID', 'a+b@x.invalid', "a!#$%&'*+/=?^_`{|}~-@x.invalid", 'a@' + 'b' * 63 + '.invalid', 'a' * 64 + '@x.invalid', 'a@1.2', LONG])
def test_e191_an_address_at_its_limits(value):
    assert (len(LONG), len(LONG + 'd')) == (254, 255)
    assert load(document(sender=value, recipient=value)).notification_channel['recipient'] == value


def test_e191_the_case_of_a_domain_does_not_change_the_identity():
    first, second = (delivery_key('local', 'volume', 'x', address) for address in ('A@EXAMPLE.INVALID', 'A@example.invalid'))
    assert first == second and message_id(first, 'A@EXAMPLE.INVALID').endswith('@example.invalid>')


BAD_LINKS = ['http://192.0.2.1:8000', 'http://127.0.0.1', 'https://u:p@review.example.invalid', 'https://review.example.invalid/x', 'https://review.example.invalid?x=1',
             'https://review.example.invalid#x', 'javascript:alert(1)', '//review.example.invalid', 'https://review.example.invalid/',
             'https://review.example.invalid@evil.example.invalid', 'HTTPS://Review.Example.Invalid', 'https://Review.example.invalid', 'https://review.example.invalid:0',
             'https://review.example.invalid:65536', 'https://review.example.invalid:08443', 'https://review.example.invalid:', 'http://127.0.0.1:0', 'http://127.0.0.2:8000',
             'http://0.0.0.0:8000', 'http://LOCALHOST:8000', 'http://localhost.:8000', 'http://localhost', 'http://[::1]', 'http://review.example.invalid:80',
             'https://review example.invalid', 'https://review.example.invalid\\x', 'https://review.example.invalid%2fx', 'https://review.example.invalid\0',
             'https://review.example.invalid\n', 'https://[2001:DB8::1]', 'https://[2001:db8:0:0:0:0:0:1]', 'https://[fe80::1%25en0]', 'https://[1.2.3.4]', 'https://2001:db8::1',
             'https://' + '.'.join(['a' * 60] * 4), 'https://', '', 7, None]


@pytest.mark.parametrize('value', BAD_LINKS, ids=range(len(BAD_LINKS)))
def test_e30_e188_a_link_base_of_another_form(value):
    error = refused(document(link_base=value))
    assert (error.code, error.prerequisite) == ('invalid_notification_configuration', 'notifications.email.link_base')


@pytest.mark.parametrize('value', ['http://127.0.0.1:8000', 'http://localhost:8000', 'http://[::1]:8000', 'https://review.example.invalid', 'https://review.example.invalid:8443',
                                   'https://[2001:db8::1]', 'https://[2001:db8::1]:8443', 'https://192.0.2.1:8443', 'https://review:1', 'https://localhost:65535'])
def test_e31_e189_a_link_base_that_is_accepted(value):
    from datetime import UTC, datetime
    from smi_notifications.template import MessageFacts, render
    channel = load(document(link_base=value)).notification_channel
    moment = datetime(2026, 10, 28, tzinfo=UTC)
    import email
    text = email.message_from_bytes(render('source-free-outcome-v1', channel, MessageFacts('volume', 'alert_created', 'the-id', moment, moment, '<x@y>'))).get_payload(decode=True)
    assert f' {value}/inbox/the-id\r\n'.encode() in text


@pytest.mark.parametrize(('key', 'low', 'high'), [('port', 1, 65535), ('timeout_seconds', 1, 300), ('max_attempts', 1, 10), ('retry_base_seconds', 1, 86400),
                                                  ('retry_max_seconds', 60, 604800), ('max_reissues', 0, 10), ('batch_size', 1, 100), ('retention_days', 1, 3650)])
def test_e32_e33_the_bound_of_each_integer(key, low, high):
    more = {'retry_max_seconds': 604800} if key == 'retry_base_seconds' else {}
    for value in (low, high):
        assert load(document(**{**more, key: value})).notification_channel[key] == value
    for value in (low - 1, high + 1, True, 1.0, str(low), None, 10**4999):
        error = refused(document(**{**more, key: value}))
        assert (error.code, error.prerequisite) == ('invalid_bound', f'notifications.email.{key}'), type(value)


def test_e32_an_integer_of_5000_digits_in_the_file(tmp_path):
    path = tmp_path / 'pilot.toml'
    path.write_text('version = 1\n[notifications.email]\nport = ' + '9' * 5000 + '\n')
    with pytest.raises(ConfigurationError) as caught:
        PilotConfig.load(path)
    assert caught.value.code == 'configuration_unreadable'


@pytest.mark.parametrize(('key', 'values'), [('language', ['fr', 'EN', '', 7, []]), ('security', ['none', 'ssl', 'STARTTLS', None]),
                                             ('host', ['', 'mail.example.invalid.', 'smtp://mail', '[::1]', 'a b', '-a', 'a' * 64, '.'.join(['a' * 63] * 4), 'é', 'fe80::1%en0', 'mail:25', 7]),
                                             ('username', ['', ' a', 'a ', 'a\x7f', 'é', 'a\n', 'a' * 255, 7])])
def test_a_text_or_a_choice_that_breaks_its_rule(key, values):
    for value in values:
        error = refused(document(**{key: value}))
        assert (error.code, error.prerequisite) == ('invalid_notification_configuration', f'notifications.email.{key}'), value


def test_accepted_hosts_and_user_names():
    for host in ('mail', 'mail.example.invalid', '192.0.2.1', '2001:db8::1', '::1', 'A-1.example.invalid'):
        assert load(document(host=host)).notification_channel['host'] == host
    for username in ('a b', 'a', '~' * 254):
        assert load(document(username=username)).notification_channel['username'] == username


def test_the_first_failure_in_the_key_order_is_given():
    assert refused(document(recipient='x', port=0, language='fr')).prerequisite == 'notifications.email.recipient'
    assert refused(document(retention_days=0, retry_base_seconds=0)).prerequisite == 'notifications.email.retry_base_seconds'
    assert refused(document(without='retention_days', port=0)).prerequisite == 'notifications.email.port'


def test_e34_a_file_without_the_new_keys_keeps_its_digest_and_readiness(stack):
    from fixtures.s29.make_legacy import DOCUMENTS
    recorded = json.loads((FIXTURES / 'base-configuration.json').read_text())
    assert set(recorded) == set(DOCUMENTS) and len(recorded) > 1
    for name, value in DOCUMENTS.items():
        config = PilotConfig.from_document(value, base=Path('/s29'))
        rows = readiness(config, environ={'PILOT_EMAIL': 'fake-credential'}, database=stack[0])
        rows['routes'].pop('email')
        assert {'digest': config.digest, 'readiness': rows} == recorded[name]
        for extra in ({'notifications': {}}, {'review': {**value.get('review', {}), 'notification_operator': False}}):
            assert load({**value, **extra}).digest == config.digest
        assert load({**value, 'review': {**value.get('review', {}), 'notification_operator': True}}).digest != config.digest


def test_each_value_of_the_channel_joins_the_digest():
    other = {'sender': 'b@example.invalid', 'recipient': 'b@example.invalid', 'link_base': 'https://b.invalid', 'language': 'ko', 'host': 'b', 'security': 'implicit_tls', 'username': 'b'}
    digests = {load(document(**{key: other.get(key, CHANNEL[key] + 1 if key not in other else None)})).digest for key in CHANNEL}
    assert len(digests | {load(document()).digest, load(document(route={'mode': 'simulated'})).digest}) == 17


def test_e35_e36_the_operator_setting_and_its_flag(tmp_path, monkeypatch):
    path = tmp_path / 'pilot.toml'

    found = []

    def composed_with(config, **_options):
        found.append(config.notification_operator)
        raise KeyboardInterrupt  # the installed entry point stops before it opens a port
    monkeypatch.setattr(server, 'compose', composed_with)

    def parsed(*flags):
        assert server.main(['--config', str(path), *flags]) == 0
        return found.pop()
    for value in (True, False):
        path.write_text(f'version = 1\n[review]\nnotification_operator = {str(value).lower()}\n')
        assert (parsed(), parsed('--notification-operator'), parsed('--no-notification-operator')) == (value, True, False)
    error = refused({'version': 1, 'review': {'notification_operator': 'yes'}})
    assert (error.code, error.prerequisite) == ('invalid_boolean', 'review.notification_operator')


@pytest.mark.parametrize(('route', 'table', 'environ', 'expected'), [
    (None, False, {}, []), ({'enabled': False}, True, {}, []), ({'enabled': True}, False, {}, ['email_configuration_required']), ({'enabled': True}, True, {}, []),
    ({**ROUTE, 'credential_env': None}, True, {}, ['credential_reference_required']), (ROUTE, True, {}, ['missing_secret:PILOT_EMAIL']),
    (ROUTE, True, {'PILOT_EMAIL': 'a b'}, ['invalid_secret:PILOT_EMAIL']), ({**ROUTE, 'operation_authorized': False}, True, ENV, ['operation_authorization_required']),
    ({**ROUTE, 'scope_id': 'mail'}, True, ENV, ['email_cost_accounting_uninstalled']), (ROUTE, True, ENV, []), ({**ROUTE, 'source_use_authorized': True}, True, ENV, []),
    ({'mode': 'provider', 'enabled': True, 'scope_id': 'mail'}, False, {}, ['credential_reference_required', 'email_configuration_required', 'email_cost_accounting_uninstalled',
                                                                       'operation_authorization_required'])])
def test_e130_the_prerequisites_of_the_email_route(route, table, environ, expected, stack):
    value = document(route=route)
    if not table:
        del value['notifications']
    row = readiness(load(value), environ=environ, database=stack[0])['routes']['email']
    enabled = bool(route and route['enabled'])
    provider = bool(route and route.get('mode') == 'provider')
    assert row == {'mode': 'provider' if provider else 'simulated', 'enabled': enabled, 'installed': True, 'missing_prerequisites': expected,
                   'state': 'disabled' if not enabled else 'blocked' if expected else 'local_prerequisites_satisfied',
                   'live_acceptance': 'unverified' if provider else 'not_applicable'}


@pytest.mark.parametrize(('value', 'code'), [(None, 'missing_secret'), ('', 'missing_secret'), ('   ', 'invalid_secret'), ('a\r\nb', 'invalid_secret'), ('a\0b', 'invalid_secret'),
                                             ('é', 'invalid_secret'), ('x' * 5000, 'invalid_secret')])
def test_e185_an_unusable_credential_stops_the_start(value, code):
    with pytest.raises(ConfigurationError) as caught:
        compose(load(document()), environ={} if value is None else {'PILOT_EMAIL': value})
    assert (caught.value.code, caught.value.prerequisite) == (code, 'PILOT_EMAIL') and (not value or value not in str(caught.value))


def composed(value: dict, db, environ=ENV):
    """The composition of a document over the test schema; `compose` opens no connection."""
    return compose(load({**value, 'database': {'schema': db.schema}}), environ=environ, dsn=db.dsn)


def leaves(value, depth=4, seen=None):
    """Each text that the attributes of an object reach."""
    seen = set() if seen is None else seen
    if id(value) in seen or depth < 0:
        return
    seen.add(id(value))
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in [*value.keys(), *value.values()]:
            yield from leaves(item, depth, seen)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for item in value:
            yield from leaves(item, depth, seen)
    elif hasattr(value, '__dict__') and type(value).__module__.startswith('smi_'):
        for item in vars(value).values():
            yield from leaves(item, depth - 1, seen)


def test_e132_the_application_never_gets_the_credential(stack):
    built = composed(document(runtime=True), stack[0])
    texts = list(leaves(built.app, 6))
    assert CHANNEL['recipient'] in texts and CREDENTIAL not in texts and built.app.notifications.channel.credential_available is True
    assert CREDENTIAL in list(leaves(built, 6))  # the control: the walk reaches the environment of the composition
    for text in (repr(built.config), str(built.config), repr(built.app.notifications.channel), repr(built)):
        assert not any(secret in text for secret in (CREDENTIAL, CHANNEL['sender'], CHANNEL['recipient'], CHANNEL['host'], CHANNEL['username']))


CAUSES = {'route': ({**ROUTE, 'enabled': False}, 'channel_route_disabled', None), 'authority': ({**ROUTE, 'operation_authorized': False}, 'channel_operation_unauthorized', 'operation_authorization_required'),
          'credential': ({**ROUTE, 'credential_env': None}, 'channel_credential_missing', 'credential_reference_required'),
          'cost': ({**ROUTE, 'scope_id': 'mail'}, 'channel_cost_accounting_uninstalled', 'email_cost_accounting_uninstalled')}


@pytest.mark.parametrize('cause', CAUSES)
def test_e133_one_cause_in_the_run_the_channel_read_and_the_readiness(cause, stack):
    db = stack[0]
    smi_notifications.migrate(db)
    route, reason, prerequisite = CAUSES[cause]
    complete = composed(document(), db)
    activate(notifications(db, settings=complete.app.notifications.channel))
    built = composed(document(route=route, runtime=True), db)
    result = built.runtime().notifications.run_due(RUNTIME, deadline=1e9, now=lambda: 0.0)
    status = built.app.notifications.channel_status()
    row = built.readiness()['routes']['email']
    assert (result['reason'], status['state'], status['reason']) == (reason, 'blocked', reason)
    assert row['missing_prerequisites'] == ([prerequisite] if prerequisite else []) and (row['state'] == 'disabled') == (prerequisite is None)


@pytest.mark.parametrize(('value', 'state', 'reason'), [
    ({'version': 1, 'notifications': {}}, 'not_configured', None), (document(route=None), 'not_activated', 'channel_route_disabled'),
    (document(route={'mode': 'simulated', 'enabled': True, 'fixture': 'any.json'}), 'not_activated', None)])
def test_e192_the_channel_of_each_form(value, state, reason, stack):
    smi_notifications.migrate(stack[0])
    status = composed(value, stack[0], {}).app.notifications.channel_status()
    assert (status['state'], status['reason']) == (state, reason)


def test_e192_an_active_channel_with_no_route_is_blocked(stack):
    db = stack[0]
    smi_notifications.migrate(db)
    # Without a route the mode is `simulated`; an activation in the other mode is `configuration_changed` first (AC5).
    activate(notifications(db, settings=composed(document(route={'mode': 'simulated', 'enabled': True}), db, {}).app.notifications.channel))
    status = composed(document(route=None), db, {}).app.notifications.channel_status()
    assert (status['state'], status['reason']) == ('blocked', 'channel_route_disabled')


def test_e100_the_runtime_gets_the_owner_only_with_its_component(stack):
    db = stack[0]
    runtime = composed(document(runtime=True, batch_size=7), db).runtime()
    assert runtime.notifications is not None and runtime.notification_limit == 7
    without = document(runtime=True)
    without['runtime'] = {**RUNTIME_TABLE, 'components': ['tasks']}
    assert composed(without, db).runtime().notifications is None
    assert composed({'version': 1, 'runtime': RUNTIME_TABLE}, db, {}).runtime().notification_limit == 25


def test_the_composition_gives_no_tls_context(stack, monkeypatch):
    from smi_notifications import delivery
    made = []
    monkeypatch.setattr(delivery, 'SmtpTransport', lambda *args, **options: made.append((args, options)) or SimulatedTransport())
    db = stack[0]
    smi_notifications.migrate(db)
    built = composed(document(runtime=True), db)
    owner = built.app.notifications
    activate(notifications(db, settings=owner.channel))
    from s29_support import ScriptedPort, database_now, reference
    from datetime import timedelta
    port = ScriptedPort(reference(database_now(db) + timedelta(seconds=1)))
    notifications(db, ports={'task_completion': port}, settings=owner.channel).sync(RUNTIME, limit=5)
    assert built.runtime().notifications.run_due(RUNTIME, deadline=1e9, now=lambda: 0.0)['accepted'] == 1 and made == [((), {})]


def test_the_environment_of_the_test_holds_no_email_credential():
    assert 'PILOT_EMAIL' not in os.environ
