"""The addresses of the inbox screen N1 on the real server, and the rows that keep the owners (S29 AC16, AC20, AC22).

E58, E134, E154, E155, E156, E163, E164, E167, E168, E217 and E218.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import uuid
from email import message_from_bytes
from pathlib import Path

import pytest

import smi_notifications
import smi_runtime
from s29_support import (CHANNEL, NOTIFICATION_TABLES, OWNER_KINDS, RUNTIME, activate, build_case, finished_task, inbox_app, notifications, one_alert_of_each_kind, open_inbox,
                         owner_results, registered, rows, sql, task_app)
from smi_notifications import SimulatedTransport
from smi_review import views
from test_cli import _cli
from test_h5_static_tools import append, copy_sources, lint_imports
from test_review import request, running
from test_s29_configuration import composed, document

ROOT = Path(__file__).parents[1]
FIXTURES = ROOT / 'tests/fixtures/s29'
UNKNOWN = '00000000-0000-4000-8000-000000000029'


@pytest.fixture
def each_kind(stack, tmp_path):
    """A running application with one event of each of the five kinds."""
    finished_task(stack, tmp_path)
    app = inbox_app(one_alert_of_each_kind(stack, tmp_path)[1])
    with running(app) as url:
        yield app, url


def test_e58_e218_the_links_of_each_kind_open_in_the_application(each_kind):
    _, url = each_kind
    listed = open_inbox(url)
    assert {item['owner_kind'] for item in listed.items} == set(OWNER_KINDS)
    for item in listed.items:
        assert item['href'] in listed.hrefs and '/inbox/' + item['event_id'] in listed.hrefs
        opened = open_inbox(url, '/inbox/' + item['event_id'])
        assert opened.status == 200 and opened.items == [item]
        status, _, shell = request(url, path=item['href'])
        assert status == 200
        if item['owner_kind'] == 'task_completion':
            assert 'data-tasks' in shell and item['href'] == '/tasks/' + item['subject_id']
        else:
            # The task and monitoring shells have no ID: their modules read the address (S13 AC11, S20 AC11, S22 AC15).
            assert 'data-monitoring' in shell and item['href'].startswith('/monitoring/')
            assert item['subject_id'] not in shell and uuid.UUID(item['href'].rsplit('/', 1)[1])


def test_e134_e217_the_shell_of_each_address(each_kind, monkeypatch):
    app, url = each_kind
    task = next(item for item in open_inbox(url).items if item['owner_kind'] == 'task_completion')
    event = task['event_id']
    for owner in (app.inbox, app.alerts, app.semantic_alerts, app.engagement_alerts, app.semantic_shift):
        for name in ('list', 'read', 'notifications', 'event_page', 'event_item', 'event_refs'):
            if hasattr(type(owner), name):
                monkeypatch.setattr(type(owner), name, lambda *args, **options: pytest.fail('the shell makes an owner read'))
    titles = {'/inbox': 'Completion inbox', '/inbox?x=1': 'Completion inbox', f'/inbox/{event}': 'Task completion'}
    for path in ('/inbox', '/inbox?x=1&cursor=%00'):
        status, headers, shell = request(url, path=path)
        assert status == 200 and '<section data-inbox data-inbox-view="list"></section>' in shell
        assert f'<title>{titles["/inbox"]} · Social Marketing Intelligence</title>' in shell
        assert 'legacy-content' not in shell and 'data-workspace-detail' in shell
    identity = uuid.UUID(event)
    for form in (event, event.upper(), '{' + event + '}', identity.hex, f'{event}?x=1'):
        status, _, shell = request(url, path='/inbox/' + form)
        assert status == 200 and f'<section data-inbox data-inbox-view="event" data-event-id="{event}"></section>' in shell, form
        assert '<title>Task completion · Social Marketing Intelligence</title>' in shell
    for segment in ('not-a-uuid', '%3Cscript%3E', UNKNOWN, 'a"b'.replace('"', '%22'), "x'y"):
        status, _, shell = request(url, path='/inbox/' + segment)
        [shown] = re.findall(r'data-event-id="([^"]*)"', shell)
        assert status == 200 and shown == segment.replace("'", '&#x27;') and '<script>' not in shell
    assert request(url, path='/inbox/')[0] == 404
    assert views.inbox_mount('/inbox/<script>') == ('Task completion', 'event', '<script>')
    assert '&lt;script&gt;' in views.inbox_shell('event', '<script>') and '<script>' not in views.inbox_shell('event', '<script>')


def test_e217_the_screen_of_each_form(each_kind):
    _, url = each_kind
    event = next(item for item in open_inbox(url).items if item['owner_kind'] == 'task_completion')['event_id']
    canonical = open_inbox(url, '/inbox/' + event)
    for form in (event.upper(), '{' + event + '}', uuid.UUID(event).hex):
        assert open_inbox(url, '/inbox/' + form).page['text'] == canonical.page['text']
    for form in (UNKNOWN, 'not-a-uuid', '%3Cscript%3E'):
        opened = open_inbox(url, '/inbox/' + form)
        assert opened.status == 200 and 'This inbox event was not found.' in opened.lines and opened.hrefs == ['/inbox']


def test_e154_the_old_views_are_gone():
    old = 'inbox' + '_views'  # in two parts, so that a search of the tests finds the fixture script only
    def names(folder: str) -> set[str]:
        found = subprocess.run([shutil.which('git') or 'git', 'grep', '--untracked', '-l', old, '--', folder], cwd=ROOT, capture_output=True, text=True, check=False)
        return set(found.stdout.split())
    assert not (ROOT / f'src/smi_review/{old}.py').exists() and names('src') == set()
    assert names('tests') == {'tests/fixtures/s29/make_legacy.py'}


def test_e155_the_other_methods_answer_as_the_base(stack, tmp_path, monkeypatch):
    app = build_case('empty', stack, tmp_path, monkeypatch).app
    base = json.loads((FIXTURES / 'legacy-statuses.json').read_text(encoding='utf-8'))
    # The shell answers 200 for each segment (AC16); each other answer stays.
    expected = {**base, 'GET /inbox/<id>': 200, 'not-found': 200, 'malformed': 200}
    before = table_counts(stack[0])
    with running(app) as url:
        found = {'not-found': request(url, path='/inbox/' + UNKNOWN)[0], 'malformed': request(url, path='/inbox/not-a-completion')[0]}
        for name in base:
            if ' ' in name:
                method, path = name.split(' ')
                form = {'csrf': [app.csrf]} if method == 'POST' else None
                found[name] = request(url, method, path.replace('<id>', UNKNOWN), form, headers={'Origin': url})[0]
    assert found == expected and table_counts(stack[0]) == before


def table_counts(db) -> dict[str, int]:
    names = [row['name'] for row in rows(db, "SELECT table_name AS name FROM information_schema.tables WHERE table_schema=current_schema() ORDER BY 1")]
    return {name: rows(db, f'SELECT count(*) AS n FROM "{name}"')[0]['n'] for name in names}  # noqa: S608 - names of the catalog


def test_e156_each_installed_inbox_link_opens_the_shell(each_kind):
    app, url = each_kind
    event = app.inbox.list(app.actor)[0]['event_id']
    addresses = set()
    client = ROOT / 'src/smi_review/static/client'
    for path in sorted(client.glob('*.mjs')):
        if not path.name.startswith('inbox') and path.name != 'entry.mjs':  # `entry.mjs` names the addresses in a comment only
            addresses |= {(path.name, link) for link in re.findall(r"""['"`](/inbox[^'"`]*)['"`]""", path.read_text(encoding='utf-8'))}
    assert {name for name, _ in addresses} == {'monitoring.mjs', 'research.mjs', 'tasks.mjs'}
    links = {re.sub(r'\$\{[^}]*\}', event, link) for _, link in addresses}
    links |= {item['href'] for item in json.loads((client / 'navigation.json').read_text(encoding='utf-8'))['destinations'] if item['href'].startswith('/inbox')}
    links |= set(re.findall(r'href="(/inbox[^"]*)"', views.page('x', '', 'actor')))
    assert links == {'/inbox', '/inbox/' + event}
    for link in links:
        opened = open_inbox(url, link)
        assert opened.status == 200 and event in [item['event_id'] for item in opened.items]


def commands(db, root, event: str) -> dict[str, dict]:
    found = {}
    for name, arguments in {'list-inbox': ('list-inbox',), 'inspect-completion': ('inspect-completion', event), 'reconcile-completions': ('reconcile-completions',),
                            'inspect-unknown': ('inspect-completion', UNKNOWN)}.items():
        process = _cli(db, root, *arguments)
        found[name] = {'code': process.returncode, 'stdout': process.stdout, 'stderr': process.stderr}
    return found


def test_e163_the_three_commands_give_the_output_of_the_base(stack, tmp_path, monkeypatch):
    case = build_case('task-usable', stack, tmp_path, monkeypatch)
    app = inbox_app(case.app)
    registered(app)
    [event] = app.inbox.list(app.actor)
    text = case.stable(json.dumps(commands(app.inbox.db, stack[1].root, event['event_id'])))
    text = re.sub(r'(support_digest\\": \\")[0-9a-f]{64}', r'\1<64 hex characters>', text)
    assert json.loads(text) == json.loads((FIXTURES / 'base-owner-results.json').read_text(encoding='utf-8'))['commands']


@pytest.mark.parametrize('tables', ['installed', 'dropped'])
def test_e164_the_owners_do_not_need_the_notification_tables(stack, tmp_path, monkeypatch, tables):
    db = stack[0]
    smi_notifications.migrate(db)
    if tables == 'dropped':
        sql(db, f'DROP TABLE {",".join(NOTIFICATION_TABLES)} CASCADE')  # noqa: S608 - fixed table names
    case = build_case('each-kind', stack, tmp_path, monkeypatch)
    base = json.loads((FIXTURES / 'base-owner-results.json').read_text(encoding='utf-8'))
    assert owner_results(case) == base['each-kind']


def test_e167_the_composed_pilot_in_the_simulated_mode(stack, tmp_path, monkeypatch):
    """One activation, one finished task, one turn of the runtime, and the link of the captured message."""
    db, messages = stack[0], []
    send = SimulatedTransport.send
    monkeypatch.setattr(SimulatedTransport, 'send', lambda self, message, **options: messages.append(message.content) or send(self, message, **options))
    smi_notifications.migrate(db)
    smi_runtime.migrate(db)
    built = composed(document(route={'mode': 'simulated', 'enabled': True, 'fixture': 'any.json'}, runtime=True), db, {})
    activate(notifications(db, settings=built.app.notifications.channel))
    finished_task(stack, tmp_path)
    task_app(db)
    with built.runtime() as runtime:
        turn = runtime.tick(RUNTIME)['components']['notifications']
    assert (turn['state'], turn['attempted'], turn['failed']) == ('healthy', 1, 0), turn
    [message] = messages
    text = message_from_bytes(message).get_payload(decode=True).decode()
    [link] = re.findall(re.escape(CHANNEL['link_base']) + r'(/inbox/[0-9a-f-]{36})', text)
    with running(built.app) as url:
        opened = open_inbox(url, link)
    [item] = opened.items
    assert (item['attention']['state'], item['email']['state'], item['email']['simulated']) == ('unread', 'accepted', True)
    for line in ('Unread', 'Email accepted by the mail server', 'An accepted email is not proof of receipt.', 'This delivery was simulated. No real email was sent.',
                 'The channel is in the simulated mode. No real email is sent.', 'The runtime configuration has the email sender.'):
        assert line in opened.page['text'], line


def test_e168_the_import_contract_refuses_a_product_import(tmp_path):
    copy = tmp_path / 'copy'
    copy_sources(ROOT, copy)
    passed = lint_imports(copy)
    assert passed.returncode == 0 and 'Contracts: 12 kept, 0 broken.' in passed.stdout
    append(copy, 'smi_notifications/codes.py', 'import smi_tasks  # noqa')
    broken = lint_imports(copy)
    assert broken.returncode != 0 and 'I12' in broken.stdout and 'Contracts: 11 kept, 1 broken.' in broken.stdout
