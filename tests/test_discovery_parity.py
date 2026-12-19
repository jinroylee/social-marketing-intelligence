"""S16 AC13 parity (rows E61-E63): each item of the retired `/schedules` page has its D1 place with real D1 answers.

The oracle is the five fixtures `tests/fixtures/s16/legacy-schedules-<state>.html` that
`tests/fixtures/s16/generate_legacy_schedules.py` makes with `schedule_views.settings` at `5967f3cb`. For each fixture the test
finds the parity map items that the page holds, builds the same state through the real D1 routes on PostgreSQL, runs the real
client module on those answers (`tests/client/discovery-parity.mjs`) and asserts the D1 place of each item in EN and KO.
P01 (the page title), P28 (the HTTP status) and P31 (the redirect of the tick) come from the retired handlers, not from the
page body; the test proves their D1 places with the real answers.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

from smi_review import ReviewApp
from smi_tasks import AcquisitionTasks
from smi_tasks.schedules import ScheduledDiscovery
from decisions_support import Api
from test_live_schedules import live_schedule
from test_schedules import Clock, config, scheduled
from test_tasks import HUMAN, WORKER

ROOT = Path(__file__).parents[1]
FIXTURES = ROOT / 'tests/fixtures/s16'
NODE = shutil.which('node') or 'node'
READS = ('/schedules', '/runtime/health', '/source-capabilities')
LEGACY = {
    'P02': lambda html: '<h1>' in html,
    'P03': lambda html: 'Recorded live activation.' in html,
    'P04': lambda html: 'Live activation is disabled.' in html,
    'P05': lambda html: 'independent of monitoring topics' in html,
    'P06': lambda html: 'initially 50 total across at most 10 registered keywords' in html,
    'P07': lambda html: 'Daily local-time cadence' in html,
    'P08': lambda html: 'role="alert"' in html,
    'P09': lambda html: 'Shared daily new-post allowance' in html,
    'P10': lambda html: 'Remaining:' in html,
    'P11': lambda html: 'independent of requests, record caps and costs' in html,
    'P12': lambda html: 'allowance_version' in html,
    'P13': lambda html: 'IANA accounting timezone' in html,
    'P14': lambda html: 'Execution mode' in html,
    'P15': lambda html: 'A live save records this exact operator route' in html,
    'P16': lambda html: 'Keywords JSON' in html,
    'P17': lambda html: 'Registered keywords' in html,
    'P18': lambda html: 'Save successor configuration' in html,
    'P19': lambda html: 'Acknowledge due tasks' in html,
    'P20': lambda html: 'A trusted configured operator role is required' in html,
    'P21': lambda html: 'Configuration version:' in html,
    'P22': lambda html: ' · configuration ' in html,
    'P23': lambda html: 'Configuration history' in html,
    'P24': lambda html: 'Configuration version: 0' in html and 'Shared daily new-post allowance' not in html,
    'P25': lambda html: ' · configuration ' not in html,
    'P26': lambda html: 'Configuration version: 0' in html and 'Acknowledge due tasks' not in html,
    'P27': lambda html: 'role="alert"' in html and 'name="expected_version" value="0"' in html and 'value="07:15"' in html,
    'P29': lambda html: 'value="UTC"' in html and 'value="09:00"' in html and 'value="7"' in html and 'value="50"' in html,
    'P30': lambda html: 'name="csrf"' in html and 'name="expected_version"' in html,
}
# The items that each fixture holds; the detectors above must find exactly these.
HOLDS = {
    'unconfigured': {'P02', 'P04', 'P05', 'P06', 'P07', 'P13', 'P14', 'P15', 'P16', 'P17', 'P18', 'P21', 'P23', 'P24', 'P25', 'P26',
                     'P29', 'P30'},
    'offline': {'P02', 'P04', 'P05', 'P06', 'P07', 'P09', 'P10', 'P11', 'P12', 'P13', 'P14', 'P15', 'P16', 'P17', 'P18', 'P19', 'P21',
                'P22', 'P23', 'P30'},
    'live': {'P02', 'P03', 'P05', 'P06', 'P07', 'P09', 'P10', 'P11', 'P12', 'P13', 'P14', 'P15', 'P16', 'P17', 'P18', 'P19', 'P21',
             'P23', 'P25', 'P30'},
    'no-operator': {'P02', 'P04', 'P05', 'P06', 'P07', 'P09', 'P10', 'P11', 'P12', 'P20', 'P21', 'P22', 'P23'},
    'conflict': {'P02', 'P04', 'P05', 'P06', 'P07', 'P08', 'P09', 'P10', 'P11', 'P12', 'P13', 'P14', 'P15', 'P16', 'P17', 'P18', 'P19',
                 'P21', 'P23', 'P25', 'P27', 'P30'},
}
KEYS = ['nav.discovery', 'discovery.title', 'discovery.mode.live', 'discovery.mode.offline', 'discovery.mode.none',
        'discovery.activation.liveNote', 'discovery.activation.offlineNote', 'discovery.activation.recordNote',
        'discovery.activation.activate', 'discovery.activation.recordedMode', 'discovery.form.liveBlocksSave', 'discovery.activation.deactivate', 'discovery.activation.confirm',
        'discovery.settings.independentNote', 'discovery.settings.dayBoundary', 'discovery.settings.timezoneFixed',
        'discovery.allowance.defaultNote', 'discovery.allowance.notThroughput', 'discovery.allowance.atomicNote',
        'discovery.allowance.fewerRecords', 'discovery.allowance.independent', 'discovery.allowance.title', 'discovery.allowance.unconfigured',
        'discovery.cadence.daily-local-v1', 'discovery.catchUp.current_day_only', 'discovery.tick.note', 'discovery.tick.action',
        'discovery.tick.unconfigured', 'discovery.reason.schedule_configuration_conflict', 'discovery.error.generic',
        'discovery.field.accountingDay', 'discovery.field.accountingTimezone', 'discovery.field.limit', 'discovery.field.used',
        'discovery.field.remaining', 'discovery.field.dayStart', 'discovery.field.dayEnd', 'discovery.field.allowanceVersion',
        'discovery.field.enforcement', 'discovery.field.counts', 'discovery.enforcement.atomic_unique_new_posts',
        'discovery.disposition.new_posts', 'discovery.disposition.limit_excluded_posts', 'discovery.form.timezone', 'discovery.form.dailyAt',
        'discovery.form.lookbackDays', 'discovery.form.dailyAllowance', 'discovery.form.keywordsHelp', 'discovery.form.keepKey',
        'discovery.form.emptyPauses', 'discovery.form.keywords', 'discovery.form.key', 'discovery.form.query', 'discovery.form.subjectIds',
        'discovery.form.addKeyword', 'discovery.form.removeKeyword', 'discovery.form.save', 'discovery.form.loadCurrent',
        'discovery.form.keepMine', 'discovery.form.conflict', 'discovery.operatorRequired', 'discovery.field.version',
        'discovery.field.lastTick', 'discovery.value.none', 'discovery.occurrence.accountingDay', 'discovery.occurrence.keywordKey',
        'discovery.occurrence.configurationVersion', 'discovery.occurrence.openTask', 'discovery.occurrence.outcomePending',
        'discovery.occurrence.inspectLineage', 'discovery.occurrenceStatus.submitted', 'discovery.occurrenceStatus.refused',
        'discovery.occurrenceReason.offline_task_route_unconfigured', 'task.lifecycle.queued', 'discovery.history.title',
        'discovery.occurrence.empty', 'discovery.receipt.acknowledged', 'discovery.noOccurrence.already_created_today',
        'discovery.field.status', 'discovery.field.reason', 'discovery.field.mode', 'discovery.field.digest', 'discovery.field.operatorId',
        'discovery.field.recordedAt']


def rid() -> str:
    return str(uuid.uuid4())


def answer(client: Api, path: str) -> list:
    status, body = client.get(path)
    return [status, body]


def post(client: Api, path: str, payload, head=None) -> list:
    status, body = client.post(path, {'request_id': rid(), 'payload': payload, **({} if head is None else {'expected_head': head})})
    return [status, body]


def reads(client: Api) -> dict:
    return {path: [answer(client, path)] for path in READS}


def screen(tmp_path: Path, recorded: dict, commands=(), steps=()) -> dict:
    path = tmp_path / f'parity-{uuid.uuid4()}.json'
    path.write_text(json.dumps({'reads': recorded, 'commands': list(commands), 'steps': list(steps), 'keys': KEYS}), encoding='utf-8')
    process = subprocess.run([NODE, str(ROOT / 'tests/client/discovery-parity.mjs'), str(path)], capture_output=True, text=True,
                             timeout=120, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))


def operator_app(tasks, clock, **options) -> Api:
    return Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_clock=clock,
                         **{'schedule_operator': True, **options}))


class Screen:
    """The report of one locale: element texts, attributes and the catalog texts of KEYS."""

    def __init__(self, report: dict):
        self.elements, self.calls, self.sent, self.catalog = report['elements'], report['calls'], report['sent'], report['catalog']

    def t(self, key: str, **params) -> str:
        text = self.catalog[key]
        assert text, key
        for name, value in params.items():
            text = text.replace('{' + name + '}', str(value))
        return text

    def shows(self, key: str, **params) -> bool:
        return any(element['text'] == self.t(key, **params) for element in self.elements)

    def find(self, attribute: str, value: str | None = None) -> list[dict]:
        return [element for element in self.elements
                if attribute in element['attributes'] and (value is None or element['attributes'][attribute] == value)]

    def field(self, path: str) -> str:
        found = self.find('data-discovery-field', path)
        assert found, path
        return found[0]['text']

    def action(self, name: str) -> dict | None:
        found = self.find('data-action', name)
        return found[0] if found else None


def check(item: str, view: Screen, body: dict) -> None:
    """Assert the D1 place of one parity item on the screen `view` that shows the DR1 data `body`."""
    data = body['data']
    allowance = data['allowance']
    if item == 'P01':
        assert view.shows('discovery.title') and view.t('nav.discovery')
    elif item == 'P02':
        mode = {'live': 'discovery.mode.live', 'offline': 'discovery.mode.offline', None: 'discovery.mode.none'}[data['mode']]
        assert view.shows('discovery.title') and view.find('data-discovery-mode')[0]['text'] == view.t(mode)
    elif item == 'P03':
        assert view.find('data-discovery-activation-note', 'live')[0]['text'] == view.t('discovery.activation.liveNote')
    elif item == 'P04':
        assert view.find('data-discovery-activation-note', 'offline')[0]['text'] == view.t('discovery.activation.offlineNote')
    elif item == 'P05':
        assert view.shows('discovery.settings.independentNote')
    elif item == 'P06':
        assert view.shows('discovery.allowance.defaultNote', allowance=data['defaults']['daily_allowance'], limit=data['keyword_limit'])
        assert all(view.shows(key) for key in ('discovery.allowance.notThroughput', 'discovery.allowance.atomicNote',
                                               'discovery.allowance.fewerRecords'))
    elif item == 'P07':
        assert view.find('data-discovery-value', 'cadence')[0]['text'] == view.t('discovery.cadence.daily-local-v1')
        assert view.find('data-discovery-value', 'catch_up')[0]['text'] == view.t('discovery.catchUp.current_day_only')
        assert all(view.shows(key) for key in ('discovery.settings.dayBoundary', 'discovery.settings.timezoneFixed', 'discovery.tick.note'))
    elif item in {'P08', 'P27'}:
        assert view.find('data-discovery-conflict-reason')[0]['text'] == view.t('discovery.reason.schedule_configuration_conflict')
        assert view.action('loadCurrent')['text'] == view.t('discovery.form.loadCurrent')
        assert view.action('keepMine')['text'] == view.t('discovery.form.keepMine')
        if item == 'P27':
            kept = {element['attributes']['data-field']: element['value'] for element in view.find('data-field') if 'value' in element}
            assert (kept['daily_at'], kept['lookback_days'], kept['daily_allowance']) == ('07:15', '12', '60')
    elif item == 'P09':
        assert view.shows('discovery.allowance.title')
    elif item == 'P10':
        for name, key in (('accounting_day', 'accountingDay'), ('accounting_timezone', 'accountingTimezone'), ('limit', 'limit'),
                          ('used', 'used'), ('remaining', 'remaining')):
            assert view.field(f'allowance.{name}') == f"{view.t('discovery.field.' + key)}: {allowance[name]}"
    elif item == 'P11':
        assert view.shows('discovery.allowance.fewerRecords') and view.shows('discovery.allowance.independent')
    elif item == 'P12':
        for name, key in (('day_start', 'dayStart'), ('day_end', 'dayEnd'), ('allowance_version', 'allowanceVersion')):
            assert view.field(f'allowance.{name}').startswith(view.t('discovery.field.' + key) + ': ')
        assert view.field('allowance.enforcement').endswith(': ' + view.t('discovery.enforcement.atomic_unique_new_posts'))
        counts = view.field('allowance.counts')
        assert view.t('discovery.disposition.new_posts') in counts and '{' not in counts
    elif item == 'P13':
        for key in ('timezone', 'dailyAt', 'lookbackDays', 'dailyAllowance'):
            assert view.shows('discovery.form.' + key)
        zones = [element['text'] for element in view.elements if element['tag'] == 'option']
        assert zones == data['accounting_timezones']
    elif item == 'P14':
        # The mode is not part of the save (S16-Q1); DC2 is offered only when DR1 allows `change_activation` (version 1 or later).
        if 'change_activation' in body['allowed_actions']:
            name = 'deactivate' if data['mode'] == 'live' else 'activate'
            assert view.action(name)['text'] == view.t(f'discovery.activation.{name}') and view.shows('discovery.activation.confirm')
        else:
            assert data['version'] == 0 and view.action('activate') is None and view.action('deactivate') is None
            assert view.field('mode') == f"{view.t('discovery.activation.recordedMode')}: {view.t('discovery.mode.none')}"
    elif item == 'P15':
        assert view.shows('discovery.activation.recordNote')
    elif item == 'P16':
        assert all(view.shows(key) for key in ('discovery.form.keywordsHelp', 'discovery.form.keepKey', 'discovery.form.emptyPauses'))
    elif item == 'P17':
        assert view.shows('discovery.form.keywords') and view.action('addKeyword')['text'] == view.t('discovery.form.addKeyword')
        rows = len(view.find('data-keyword-row'))
        assert rows == len((data['current'] or {'document': data['defaults']})['document']['keywords'])
        assert len(view.find('data-action', 'removeKeyword')) == rows
        if rows:
            assert all(view.shows(key) for key in ('discovery.form.key', 'discovery.form.query', 'discovery.form.subjectIds'))
            assert view.action('removeKeyword')['text'] == view.t('discovery.form.removeKeyword')
    elif item == 'P18':
        # A live schedule refuses a save (E16, `schedule_live_activation_active`): D1 shows the live block instead of the button.
        if 'configure_schedule' in body['allowed_actions']:
            assert view.action('save')['text'] == view.t('discovery.form.save')
        else:
            assert data['mode'] == 'live' and view.action('save') is None
            assert view.find('data-discovery-live-blocks-save')[0]['text'] == view.t('discovery.form.liveBlocksSave')
    elif item == 'P19':
        assert view.action('tick')['text'] == view.t('discovery.tick.action')
    elif item == 'P20':
        assert view.find('data-discovery-operator-required')[0]['text'] == view.t('discovery.operatorRequired')
        assert all(view.action(name) is None for name in ('save', 'tick', 'activate', 'deactivate'))
    elif item == 'P21':
        assert view.field('version') == f"{view.t('discovery.field.version')}: {data['version']}"
        assert view.field('last_tick_at').startswith(view.t('discovery.field.lastTick') + ': ')
        if data['last_tick_at'] is None:
            assert view.field('last_tick_at').endswith(': ' + view.t('discovery.value.none'))
    elif item == 'P22':
        statuses = [element['text'] for element in view.find('data-discovery-value', 'occurrence.status')]
        assert statuses == [view.t(f"discovery.occurrenceStatus.{occurrence['status']}") for occurrence in data['occurrences']]
        assert view.t('discovery.occurrenceReason.offline_task_route_unconfigured') in \
            [element['text'] for element in view.find('data-discovery-value', 'occurrence.reason')]
        for label in ('accountingDay', 'keywordKey', 'configurationVersion'):
            assert any(element['text'].startswith(view.t('discovery.occurrence.' + label) + ': ')
                       for element in view.find('data-discovery-field'))
        for task in (occurrence['task'] for occurrence in data['occurrences'] if occurrence['task']):
            link = view.find('data-occurrence-task', task['task_id'])[0]
            assert link['attributes']['href'] == f"/tasks/{task['task_id']}" and link['text'] == view.t('discovery.occurrence.openTask')
            assert view.find('data-discovery-value', 'occurrence.task_status')[0]['text'] == view.t('task.lifecycle.queued')
            assert view.find('data-discovery-field', 'occurrence.task_outcome')[0]['text'] == view.t('discovery.occurrence.outcomePending')
            assert view.action('inspectLineage')['text'] == view.t('discovery.occurrence.inspectLineage')
        assert len(view.find('data-occurrence-task')) == sum(1 for occurrence in data['occurrences'] if occurrence['task'])
    elif item == 'P23':
        assert view.shows('discovery.history.title')
        versions = [element['text'] for element in view.find('data-discovery-value', 'configuration.version')]
        assert versions == [str(summary['version']) for summary in data['configurations']]
        assert '{' not in ''.join(element['text'] for element in view.find('data-configuration'))
    elif item == 'P24':
        assert view.shows('discovery.allowance.unconfigured')
        assert view.shows('discovery.allowance.defaultNote', allowance=data['defaults']['daily_allowance'], limit=data['keyword_limit'])
    elif item == 'P25':
        assert data['occurrences'] == [] and view.shows('discovery.occurrence.empty')
    elif item == 'P26':
        assert view.action('tick') is None and view.shows('discovery.tick.unconfigured')
    elif item == 'P29':
        values = {element['attributes']['data-field']: element['value'] for element in view.find('data-field') if 'value' in element}
        defaults = data['defaults']
        assert [values[name] for name in ('timezone', 'daily_at', 'lookback_days', 'daily_allowance')] == \
            [defaults['timezone'], defaults['daily_at'], str(defaults['lookback_days']), str(defaults['daily_allowance'])]
    elif item == 'P30':
        assert view.sent and all(sent['csrf'] == 'csrf-token' for sent in view.sent)
        assert all(isinstance(sent['body'].get('expected_head'), int) for sent in view.sent if sent['path'] != '/schedules/tick')
    else:
        raise AssertionError(f'no check for {item}')


def _assert_items(name: str, report: dict, body: dict, elsewhere: frozenset[str] = frozenset()) -> None:
    """Assert the D1 place of each item that the fixture holds, except the items that the caller checks on another run."""
    html = (FIXTURES / f'legacy-schedules-{name}.html').read_text(encoding='utf-8')
    held = {item for item, holds in LEGACY.items() if holds(html)}
    assert held == HOLDS[name]
    for locale in ('en', 'ko'):
        view = Screen(report[locale])
        for item in sorted(held - elsewhere):
            try:
                check(item, view, body)
            except (AssertionError, IndexError, KeyError, TypeError) as error:
                raise AssertionError(f'{name} {locale} {item}') from error


def test_e61_unconfigured_page_items_have_their_d1_places(stack, tmp_path):
    clock = Clock('2026-10-04T01:00:00+00:00')
    _, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    client = operator_app(tasks, clock)
    recorded = reads(client)
    body = recorded['/schedules'][0][1]
    report = screen(tmp_path, recorded)
    _assert_items('unconfigured', report, body, frozenset({'P30'}))
    # P30 needs a sent command: the first save answers the real receipt, then the screen reads DR1 once.
    saved = post(client, '/schedules/configuration', body['data']['defaults'], 0)
    assert saved[0] == 200 and saved[1]['data']['status'] == 'saved'
    recorded['/schedules'].append(answer(client, '/schedules'))
    sends = screen(tmp_path, recorded, [saved], [{'type': 'click', 'selector': '[data-action="save"]'}])
    for locale in ('en', 'ko'):
        check('P01', Screen(report[locale]), body)
        check('P30', Screen(sends[locale]), body)
        assert Screen(sends[locale]).sent[0]['body']['expected_head'] == 0


def test_e61_e63_offline_page_items_and_the_tick_have_their_d1_places(stack, tmp_path):
    clock = Clock('2026-10-04T01:00:00+00:00')
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    unavailable = ScheduledDiscovery(AcquisitionTasks(tasks.db, authority=owner.tasks.authority), clock=clock)
    unavailable.configure(config(), HUMAN, expected_version=0)
    assert unavailable.tick(WORKER)['created_occurrences'][0]['status'] == 'refused'
    client = operator_app(tasks, clock)
    assert post(client, '/schedules/configuration', config(daily_allowance=60), 1)[0] == 200
    clock.at = datetime.fromisoformat('2026-10-05T01:00:00+00:00')
    assert post(client, '/schedules/tick', {})[1]['data']['created_occurrence_ids']
    recorded = reads(client)
    body = recorded['/schedules'][0][1]
    assert [occurrence['status'] for occurrence in body['data']['occurrences']] == ['submitted', 'refused']
    assert len(body['data']['configurations']) == 2 and body['data']['allowance'] is not None
    # P19 and P31: the retired POST tick answered 303 to /schedules; DC3 answers its receipt, then the screen reads DR1 once.
    tick = post(client, '/schedules/tick', {})
    assert tick[0] == 200 and tick[1]['data']['status'] == 'acknowledged'
    recorded['/schedules'].append(answer(client, '/schedules'))
    report = screen(tmp_path, recorded, [tick], [{'type': 'click', 'selector': '[data-action="tick"]'}])
    _assert_items('offline', report, body)
    for locale in ('en', 'ko'):
        view = Screen(report[locale])
        assert [sent['path'] for sent in view.sent] == ['/schedules/tick'] and view.sent[0]['body']['payload'] == {}
        assert view.calls.count('/schedules') == 2
        assert view.find('data-discovery-result', 'acknowledged')[0]['text'] == view.t('discovery.receipt.acknowledged')
        assert view.find('data-discovery-no-occurrence')[0]['text'] == view.t('discovery.noOccurrence.already_created_today')


def test_e61_live_page_items_have_their_d1_places(stack, tmp_path):
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    client = operator_app(tasks, Clock('2026-10-04T02:00:00+00:00'), live_discovery_enabled=True)
    version = answer(client, '/schedules')[1]['data']['version']
    assert post(client, '/schedules/configuration', config(), version)[0] == 200
    assert post(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, version + 1)[0] == 200
    recorded = reads(client)
    body = recorded['/schedules'][0][1]
    assert body['data']['mode'] == 'live'
    _assert_items('live', screen(tmp_path, recorded), body, frozenset({'P30'}))
    # P30 needs a sent command: the confirmed deactivation answers the real DC2 receipt.
    deactivated = post(client, '/schedules/activation', {'mode': 'offline', 'confirmed': True}, version + 2)
    assert deactivated[0] == 200 and deactivated[1]['data']['status'] == 'deactivated'
    recorded['/schedules'].append(answer(client, '/schedules'))
    sends = screen(tmp_path, recorded, [deactivated],
                   [{'type': 'confirm'}, {'type': 'click', 'selector': '[data-action="deactivate"]'}])
    for locale in ('en', 'ko'):
        check('P30', Screen(sends[locale]), body)
        sent = Screen(sends[locale]).sent[0]
        assert sent['path'] == '/schedules/activation' and sent['body']['expected_head'] == version + 2
        assert sent['body']['payload'] == {'mode': 'offline', 'confirmed': True}


def test_e61_e63_page_without_the_operator_role_has_its_d1_places(stack, tmp_path):
    clock = Clock('2026-10-04T01:00:00+00:00')
    owner, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    unavailable = ScheduledDiscovery(AcquisitionTasks(tasks.db, authority=owner.tasks.authority), clock=clock)
    unavailable.configure(config(), HUMAN, expected_version=0)
    unavailable.tick(WORKER)
    client = operator_app(tasks, clock, schedule_operator=False)
    # E63: without the role the retired tick answered 422; DC3 answers 503 with the reason of D1_REASONS.
    status, refused = post(client, '/schedules/tick', {})
    assert (status, refused['error']['reason']) == (503, 'schedule_tick_authority_required')
    recorded = reads(client)
    body = recorded['/schedules'][0][1]
    assert body['allowed_actions'] == [] and body['data']['schedule_operator'] is False
    _assert_items('no-operator', screen(tmp_path, recorded), body)


def test_e61_e62_refused_save_page_items_have_their_d1_places(stack, tmp_path):
    clock = Clock('2026-10-04T01:00:00+00:00')
    _, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    client = operator_app(tasks, clock)
    assert post(client, '/schedules/configuration', config(), 0)[0] == 200
    first = answer(client, '/schedules')
    # Another tab saves version 2; the save of this screen at version 1 is refused (the retired page answered 409, P28).
    assert post(client, '/schedules/configuration', config(daily_allowance=70), 1)[0] == 200
    refused = post(client, '/schedules/configuration', config(daily_at='07:15', lookback_days=12, daily_allowance=60), 1)
    assert refused[0] == 409 and refused[1]['error']['reason'] == 'schedule_configuration_conflict'
    assert refused[1]['error']['current_head'] == 2
    recorded = {**reads(client), '/schedules': [first, answer(client, '/schedules')]}
    steps = [{'type': 'type', 'selector': f'[data-field="{name}"]', 'value': value}
             for name, value in (('daily_at', '07:15'), ('lookback_days', '12'), ('daily_allowance', '60'))]
    report = screen(tmp_path, recorded, [refused], [*steps, {'type': 'click', 'selector': '[data-action="save"]'}])
    _assert_items('conflict', report, first[1])
    for locale in ('en', 'ko'):
        view = Screen(report[locale])
        assert view.find('data-discovery-conflict', 'save')[0]['text'] == view.t('discovery.form.conflict', version=2)
        # P14: the mode is not part of the save; P30: the head is in the body and the CSRF token in the header.
        sent = view.sent[0]
        assert sent['path'] == '/schedules/configuration' and sent['body']['expected_head'] == 1
        assert set(sent['body']['payload']) == {'timezone', 'daily_at', 'lookback_days', 'daily_allowance', 'keywords'}
