"""S16 AC10 display: the client code maps hold the owner sets, and real D1 bodies show as text (rows E40, E41, E67).

Each `DISCOVERY_*_TEXT` map of ``catalogs.mjs`` must hold exactly the codes that its owner can write: a Python constant
where one exists, else an ``ast`` read of the writer (E40: the refusal codes of a scheduled occurrence; the S11 facet values
and missing prerequisites). The D1 bodies come from the real reads and commands of ``ReviewApp`` on PostgreSQL; the bundled
client display function shows each one in EN and KO (``tests/client/discovery-display-values.mjs``). The keys of each client
stub of ``tests/client/discovery-values.mjs`` must equal the keys of the real body (C8.6, IMPLEM-022).
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
import uuid
from dataclasses import asdict, replace
from pathlib import Path

import pytest

import smi_costs.codes as cost_codes
from smi_ingestion.adapters import capabilities, selection
from smi_review import ReviewApp
from smi_review.schedule_reads import D1_REASONS, RECEIPT_STATUSES
from smi_runtime import codes as runtime_codes
from smi_tasks.discovery import DiscoveryPolicy, SelectionPolicy
from smi_tasks.supplementation.policy import SupplementationPolicy
from smi_tasks.schedules import NO_OCCURRENCE_REASONS
from smi_tasks.schedules.allowance import ScheduledPostAllowance
from decisions_support import Api
from test_live_schedules import live_schedule
from test_schedules import Clock, config, scheduled
from test_source_capabilities_api import PROVIDER, composed
from test_tasks import HUMAN

pytestmark = pytest.mark.clock_sensitive

ROOT = Path(__file__).parents[1]
SRC = ROOT / 'src'
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'


def _report(tmp_path: Path, values: dict, zone: str = 'Asia/Seoul') -> dict:
    path = tmp_path / f'values-{uuid.uuid4()}.json'
    path.write_text(json.dumps({'zone': zone, 'values': values}), encoding='utf-8')
    process = subprocess.run([NODE, str(ROOT / 'tests/client/discovery-display-values.mjs'), str(path)], capture_output=True, text=True,
                             timeout=120, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))


def _tree(relative: str) -> ast.Module:
    return ast.parse((SRC / relative).read_text(encoding='utf-8'))


def _functions(*relatives: str) -> dict[str, list[ast.FunctionDef]]:
    table: dict[str, list[ast.FunctionDef]] = {}
    for relative in relatives:
        for node in ast.walk(_tree(relative)):
            if isinstance(node, ast.FunctionDef):
                table.setdefault(node.name, []).append(node)
    return table


def _called(function: ast.FunctionDef) -> set[str]:
    names = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Call):
            target = node.func
            names.add(target.attr if isinstance(target, ast.Attribute) else target.id if isinstance(target, ast.Name) else '')
    return names


def _refusals(function: ast.AST, unresolved: set[str]) -> set[str]:
    """The literal first argument of each ``EvidenceError(...)`` in ``function``; another argument goes to ``unresolved``."""
    found = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'EvidenceError' and node.args:
            argument = node.args[0]
            if isinstance(argument, ast.Constant) and isinstance(argument.value, str):
                found.add(argument.value)
            else:
                unresolved.add(ast.unparse(argument))
    return found


def _resolve(unresolved: set[str], table: dict[str, set[str]]) -> set[str]:
    """Resolve each non-literal argument through ``table``, or through ``cost_codes.NAME``; any other argument fails the test."""
    resolved = set()
    for text in unresolved:
        match = re.fullmatch(r'cost_codes\.([A-Z_]+)', text)
        if match:
            resolved.add(getattr(cost_codes, match.group(1)))
        else:
            assert text in table, f'an unresolved argument {text}: add it to the table of this test'
            resolved |= table[text]
    return resolved


def occurrence_refusals() -> set[str]:
    """E40: every refusal code of a scheduled occurrence.

    The functions reached (by name) from ``submit_scheduled``, ``scheduled_live_authority`` and ``require_occurrence`` in
    ``smi_tasks.store``, ``smi_tasks.contracts`` (the route snapshot, ``EnrichmentProposal.validate``) and ``smi_tasks.schedules``,
    and every function of ``smi_costs.admission``.
    """
    table = _functions('smi_tasks/store.py', 'smi_tasks/contracts.py', 'smi_tasks/schedules/__init__.py')
    unresolved: set[str] = set()
    found: set[str] = set()
    seen: set[str] = set()
    todo = ['submit_scheduled', 'scheduled_live_authority', 'require_occurrence']
    while todo:
        name = todo.pop()
        if name in seen or name not in table:
            continue
        seen.add(name)
        for function in table[name]:
            found |= _refusals(function, unresolved)
            todo.extend(_called(function))
    assert {'submit_scheduled', 'require_occurrence', 'snapshot', 'validate', '_scheduled_route', 'discovery_configuration'} <= seen
    found |= _refusals(_tree('smi_costs/admission.py'), unresolved)
    failure_reasons = {cost_codes.SYNTHETIC_SERVICE_BOUND_VIOLATED, cost_codes.PROVIDER_SERVICE_BOUND_OR_METER_VIOLATED}
    return found | _resolve(unresolved, {'self.failure_reason': failure_reasons})


def _strings(node: ast.AST) -> set[str]:
    """The string constants of a value expression: a constant, the branches of a conditional, a list of constants."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    if isinstance(node, ast.IfExp):
        return _strings(node.body) | _strings(node.orelse)
    if isinstance(node, (ast.List, ast.Tuple)):
        return set().union(*(_strings(item) for item in node.elts)) if node.elts else set()
    return set()


def readiness_states() -> set[str]:
    """The S02 row ``state`` values of ``readiness`` (the ``configuration`` facet of an S02 route)."""
    states = set()
    for node in ast.walk(_tree('smi_review/configuration/readiness.py')):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values, strict=True):
                if isinstance(key, ast.Constant) and key.value == 'state' and isinstance(value, ast.IfExp):
                    states |= _strings(value)
    return states


def facet_values() -> dict[str, set[str]]:
    """The value set of each S11 facet: the literals of ``source_facets`` (the default dict and each ``result.update``)."""
    (function,) = _functions('smi_review/configuration/sources.py')['source_facets']
    values: dict[str, set[str]] = {}
    for node in ast.walk(function):
        pairs = []
        if isinstance(node, ast.Dict):
            pairs = [(key.value, value) for key, value in zip(node.keys, node.values, strict=True) if isinstance(key, ast.Constant)]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'update':
            pairs = [(keyword.arg, keyword.value) for keyword in node.keywords]
        for key, value in pairs:
            values.setdefault(key, set()).update(_strings(value))
    values['configuration'] |= readiness_states()
    return values


def missing_prerequisites() -> set[str]:
    """Every code that ``readiness`` puts in an S02 row ``missing_prerequisites`` (the S11 facet of the same name).

    The literal appends and the literal values of ``database_reason`` and ``catalog_reason``; the code of each unresolved
    secret (``ConfigurationError`` of ``credentials.secret_errors``, shown as ``code:name``); the blocked reason of the cost
    allowance (the ``cost_codes`` names of ``UsageAccounting._allowance``, which ``allowance`` calls). Any other non-literal append fails the test.
    """
    (function,) = _functions('smi_review/configuration/readiness.py')['readiness']
    codes, unresolved = set(), set()
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ('append', 'extend') \
                and isinstance(node.func.value, ast.Name) and node.func.value.id == 'missing':
            literal = _strings(node.args[0])
            codes |= literal
            if not literal:
                unresolved.add(ast.unparse(node.args[0]))
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ('database_reason', 'catalog_reason') for t in node.targets):
            codes |= _strings(node.value)
        if isinstance(node, ast.For) and isinstance(node.target, ast.Tuple) and isinstance(node.iter, ast.Tuple):
            codes |= {item.elts[1].value for item in node.iter.elts if isinstance(item, ast.Tuple)}
    (secrets,) = _functions('smi_review/configuration/credentials.py')['secret_errors']
    secret_codes = {node.args[0].value for node in ast.walk(secrets) if isinstance(node, ast.Call)
                    and getattr(node.func, 'id', None) == 'ConfigurationError'}
    (allowance,) = _functions('smi_costs/ledger.py')['allowance_figures']
    blocked = {getattr(cost_codes, node.attr) for statement in ast.walk(allowance) if isinstance(statement, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'reason' for t in statement.targets)
               for node in ast.walk(statement.value) if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
               and node.value.id == 'cost_codes'}
    # `database_reason`, `catalog_reason` and the loop `reason` take only the literals collected above.
    table = {'str(errors[reference])': secret_codes, 'database_reason': set(), '[catalog_reason] if catalog_reason else []': set(), 'reason': set(),
             "allowance['blocked_reason']": blocked}
    assert unresolved <= set(table), unresolved - set(table)
    return codes | secret_codes | blocked


def owner_sets() -> dict[str, set[str]]:
    """The owner set of each discovery map, by catalog prefix (the map name in DISCOVERY_MAP_PREFIXES)."""
    facets = facet_values()
    return {
        'discovery.reason.': set(D1_REASONS),
        'discovery.receipt.': set(RECEIPT_STATUSES),
        'discovery.mode.': {'live', 'offline'},
        'discovery.authority.': {'current', 'out_of_date', 'not_live', 'unreadable'},
        'discovery.noOccurrence.': set(NO_OCCURRENCE_REASONS),
        'discovery.occurrenceStatus.': set(re.search(r"status IN \(([^)]*)\)", (SRC / 'smi_tasks/schedules/schema.sql').read_text())
                                           .group(1).replace("'", '').split(',')),
        'discovery.occurrenceReason.': occurrence_refusals(),
        'discovery.disposition.': set(ScheduledPostAllowance.dispositions),
        'discovery.enforcement.': {'atomic_unique_new_posts'},
        'discovery.cadence.': {'daily-local-v1'},
        'discovery.catchUp.': {'current_day_only'},
        'discovery.instanceState.': {runtime_codes.RUNNING, runtime_codes.STALE, runtime_codes.STOPPED},
        'discovery.component.': set(runtime_codes.COMPONENTS),
        'discovery.componentState.': set(runtime_codes.COMPONENT_STATES) | {runtime_codes.UNRECOGNIZED},
        'discovery.runtimeReason.': set(runtime_codes.STORED_REASONS),
        'discovery.configuration.': facets['configuration'],
        'discovery.permission.': facets['permission'],
        'discovery.access.': facets['access'],
        'discovery.activationFacet.': facets['activation'],
        'discovery.manifestCheck.': facets['manifest_check'],
        'discovery.prerequisite.': missing_prerequisites(),
        'discovery.operation.': set(capabilities.OPERATIONS),
        'discovery.taskIntegration.': set(capabilities.TASK_INTEGRATIONS),
        'discovery.selection.': set(selection._CLOSED.values()),
        'discovery.trend.': {selection.TREND_UNKNOWN},
        # S16-R3-C6, S28: `SupplementationPolicy.validate` accepts the kinds `nickname`, `profile_metrics` and `post_history`; the
        # supplementation owner serves only the two detail routes (`smi_tasks/plans/`), and any other route name reads as an unavailable capability.
        'discovery.supplementationField.': {'nickname', 'profile_metrics', 'post_history'},
        'discovery.supplementationRoute.': {'brightdata-tiktok-profile', 'brightdata-tiktok-detail'},
    }


def test_e40_occurrence_refusal_codes_are_read_from_every_writer():
    codes = occurrence_refusals()
    assert {'live_schedule_route_configuration_changed', 'live_discovery_disabled', 'offline_task_route_unconfigured',
            'invalid_selection_policy', 'cost_admission_conflict', 'synthetic_service_bound_violated'} <= codes
    assert len(codes) >= 25


def test_e41_each_discovery_code_map_holds_exactly_its_owner_set(tmp_path):
    maps = _report(tmp_path, {})['maps']
    expected = owner_sets()
    assert set(maps) == set(expected) | {'discovery.field.'}
    for prefix, codes in expected.items():
        assert codes, prefix
        assert set(maps[prefix]) == codes, (prefix, set(maps[prefix]) ^ codes)
    assert maps['discovery.reason.'] == list(D1_REASONS)
    facets = facet_values()
    assert facets['configuration'] >= {'not_configurable', 'configured', 'not_configured', 'disabled', 'uninstalled', 'blocked',
                                       'local_prerequisites_satisfied'}
    assert missing_prerequisites() >= {'missing_secret', 'invalid_secret', 'cost_scope_paused', 'credential_reference_required'}


def rid() -> str:
    return str(uuid.uuid4())


def command(client: Api, path: str, payload, head=None, request_id=None) -> dict:
    status, body = client.post(path, {'request_id': request_id or rid(), 'payload': payload,
                                      **({} if head is None else {'expected_head': head})})
    assert status == 200, body['error']
    return body['data']


def read(client: Api, path: str) -> dict:
    status, body = client.get(path)
    assert status == 200, body['error']
    return body['data']


def offline_bodies(stack, tmp_path, monkeypatch) -> dict:
    """Real DR1, DR2, DR3, capability and receipt bodies of an offline schedule with an acknowledged task."""
    from runtime_support import RUNTIME
    from test_runtime_maintenance import Lifecycle
    clock = Clock('2026-10-04T01:00:00+00:00')
    _, tasks, _, _ = scheduled(stack, tmp_path, clock=clock)
    client = Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True, schedule_clock=clock))
    request_id = rid()
    receipts = [command(client, '/schedules/configuration', config(), 0, request_id),
                command(client, '/schedules/configuration', config(), 0, request_id),
                command(client, '/schedules/tick', {}), command(client, '/schedules/tick', {})]
    schedule = read(client, '/schedules')
    assert schedule['occurrences'][0]['task']['status'] == 'queued'
    life = Lifecycle(stack, tmp_path, knowledge=False)
    with life.runtime() as runtime:
        runtime.tick(RUNTIME)
    health = read(Api(ReviewApp(life.db)), '/runtime/health')
    assert health['instances'] and health['maintenance'] is not None
    response = composed(stack, tmp_path, monkeypatch, routes={'brightdata_keyword': PROVIDER}).app.api.handle('GET', '/api/v1/source-capabilities')
    assert response.status == 200
    capability = json.loads(response.body)['data']
    return {'schedule': schedule, 'configuration': read(client, '/schedules/configurations/1'), 'health': health,
            'capabilities': capability, 'receipts': receipts}


def live_bodies(stack, tmp_path) -> dict:
    """Real DR1 and DR2 bodies of a live schedule, and the activation receipts."""
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    client = Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=tasks.route, schedule_operator=True, schedule_clock=Clock('2026-10-04T02:00:00+00:00'),
                           live_discovery_enabled=True))
    version = read(client, '/schedules')['version']
    receipts = [command(client, '/schedules/configuration', config(), version),
                command(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, version + 1)]
    schedule = read(client, '/schedules')
    configuration = read(client, f'/schedules/configurations/{version + 2}')
    receipts.append(command(client, '/schedules/activation', {'mode': 'offline', 'confirmed': True}, version + 2))
    assert schedule['mode'] == 'live' and schedule['current']['route_authority']['route'] == 'brightdata-tiktok-keyword'
    return {'schedule': schedule, 'configuration': configuration, 'receipts': receipts}


def _check_shown(report: dict, roots: set[str]) -> None:
    for locale in ('en', 'ko'):
        texts = report[locale]
        assert set(texts['shown']) == roots
        for root, shown in texts['shown'].items():
            for item in shown:
                where = f'{locale} {root}: {item["text"][:400]}'
                assert item['text'], where
                for bad in (texts['unreadable'], texts['unknown'], texts['unavailable'], '{', 'undefined', '[object'):
                    assert bad not in item['text'], (bad, where)


def test_e67_real_offline_bodies_show_as_text_in_en_and_ko(stack, tmp_path, monkeypatch):
    bodies = offline_bodies(stack, tmp_path, monkeypatch)
    values = {'schedule': [bodies['schedule']], 'configuration': [bodies['configuration']], 'health': [bodies['health']],
              'capability': bodies['capabilities']['routes'], 'receipt': bodies['receipts']}
    report = _report(tmp_path, values)
    _check_shown(report, set(values))
    en = report['en']['shown']
    assert {'saved', 'duplicate', 'acknowledged'} <= {code for item in en['receipt'] for code in item['codes']}
    assert 'already_created_today' in en['receipt'][3]['codes']
    schedule = en['schedule'][0]
    assert {'daily-local-v1', 'current_day_only', 'offline', 'not_live', 'submitted', 'queued', 'atomic_unique_new_posts', 'new_posts'} \
        <= set(schedule['codes'])
    assert 'sunscreen review' in schedule['text'] and '(Asia/Seoul)' in schedule['text']
    assert {'running', 'stopped', 'stale'} & set(en['health'][0]['codes'])
    keyword = next(item for item in en['capability'] if 'keyword_discovery' in item['codes'] and 'recorded' in item['codes'])
    assert {'unknown', 'activated'} <= set(keyword['codes'])


def test_e67_real_live_bodies_show_as_text_in_en_and_ko(stack, tmp_path):
    bodies = live_bodies(stack, tmp_path)
    values = {'schedule': [bodies['schedule']], 'configuration': [bodies['configuration']], 'receipt': bodies['receipts']}
    report = _report(tmp_path, values)
    _check_shown(report, set(values))
    en = report['en']['shown']
    assert {'live', 'current', 'brightdata-tiktok-keyword'} <= set(en['schedule'][0]['codes'])
    assert [item['codes'][0] for item in en['receipt']] == ['saved', 'activated', 'deactivated']


def test_e67_every_client_stub_has_the_keys_of_the_real_body(stack, tmp_path, monkeypatch):
    offline = offline_bodies(stack, tmp_path, monkeypatch)
    live = live_bodies(stack, tmp_path)
    stubs = _report(tmp_path, {})['stubs']
    schedule, instance = live['schedule'], offline['health']['instances'][0]
    occurrence = offline['schedule']['occurrences'][0]
    real = {'schedule': schedule, 'current': schedule['current'], 'route_authority': schedule['current']['route_authority'],
            'allowance': offline['schedule']['allowance'], 'occurrence': occurrence, 'occurrence_task': occurrence['task'],
            'summary': schedule['configurations'][0], 'route_basis': schedule['route_basis'], 'configuration': live['configuration'],
            'health': offline['health'], 'instance': instance, 'component': instance['components']['maintenance'],
            'maintenance': offline['health']['maintenance'], 'capabilities': offline['capabilities'],
            'route': offline['capabilities']['routes'][0], 'readiness': offline['capabilities']['routes'][0]['readiness'],
            'receipt': offline['receipts'][0]}
    for name, value in real.items():
        assert stubs[name] == sorted(value), name


def _key_tree(value):
    return {key: _key_tree(item) if isinstance(item, dict) else None for key, item in value.items()}


def _missing(produced: dict, schema: dict, path: str = '') -> list[str]:
    """Each key path of ``produced`` that the display schema lacks."""
    out = []
    for key, sub in produced.items():
        if key not in schema:
            out.append(path + key)
        elif sub is not None:
            out += _missing(sub, schema[key] or {}, f'{path}{key}.')
    return out


def test_s16_r3_c6_every_key_of_a_recorded_live_route_authority_shows_as_a_labelled_field(stack, tmp_path):
    from test_source_selection_live import POLICY
    owner, tasks, _ = live_schedule(stack, tmp_path)
    owner.migrate()
    # Every optional policy of the route: supplementation (the documented `[offline.supplementation]`), discovery and selection.
    route = replace(tasks.route, supplementation=SupplementationPolicy(), discovery_policy=DiscoveryPolicy(max_capture_age_seconds=3600),
                    selection=SelectionPolicy(**POLICY))
    with pytest.raises(Exception, match='invalid_supplementation_policy'):
        SupplementationPolicy(field='caption').validate()
    client = Api(ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=route, schedule_operator=True,
                           schedule_clock=Clock('2026-10-04T02:00:00+00:00'), live_discovery_enabled=True))
    command(client, '/schedules/configuration', config(), 0)
    assert command(client, '/schedules/activation', {'mode': 'live', 'confirmed': True}, 1)['status'] == 'activated'
    schedule, configuration = read(client, '/schedules'), read(client, '/schedules/configurations/2')
    authority = configuration['route_authority']
    produced = route.discovery_authority()
    assert sorted(authority) == sorted(produced) == ['capability', 'discovery_context', 'discovery_policy', 'limits', 'manifest_hash',
                                                     'manifest_path', 'route', 'route_version', 'selection_policy', 'supplementation_policy']
    assert schedule['current']['route_authority'] == authority
    assert authority['supplementation_policy'] == asdict(SupplementationPolicy())
    assert authority['discovery_policy'] == {'max_capture_age_seconds': 3600, 'processing_revision': 'canonical-v1'}

    report = _report(tmp_path, {'schedule': [schedule], 'configuration': [configuration]})
    for name in ('route_authority', 'current_route_authority'):
        schema = report['schema'][name]
        assert _missing(_key_tree(produced), schema) == [], name
        assert set(schema['supplementation_policy']) == set(asdict(SupplementationPolicy())), name
        assert set(schema['discovery_policy']) == set(asdict(DiscoveryPolicy(max_capture_age_seconds=1))), name
    # The selection policy has the label and a code text that start with the unknown text, so the check finds the unknown text only
    # as a whole value: after ": " and before ";", ")" or the end.
    for locale in ('en', 'ko'):
        for root in ('schedule', 'configuration'):
            shown = report[locale]['shown'][root][0]['text']
            assert not re.search(': ' + re.escape(report[locale]['unknown']) + r'(?=;|\)|$)', shown), (locale, root)
            for bad in (report[locale]['unreadable'], report[locale]['unavailable'], '{', 'undefined', '[object'):
                assert bad not in shown, (locale, root, bad)
    texts = {
        'en': ['Supplementation policy: (Configuration version: missing-nickname-v1; Field: Display name of the account; '
               'Route: Bright Data profile read for a missing display name; Maximum capture age (seconds): 86400; '
               'Expected information value: 1; Minimum information value: 1)',
               'Discovery policy: (Maximum capture age (seconds): 3600; Processing revision: canonical-v1)'],
        'ko': ['보충 정책: (설정 버전: missing-nickname-v1; 필드: 계정 표시 이름; 경로: 누락된 표시 이름을 위한 Bright Data 프로필 읽기; '
               '최대 수집 경과 시간(초): 86400; 예상 정보 가치: 1; 최소 정보 가치: 1)',
               '발견 정책: (최대 수집 경과 시간(초): 3600; 처리 개정판: canonical-v1)'],
    }
    for locale, expected in texts.items():
        for root in ('schedule', 'configuration'):
            item = report[locale]['shown'][root][0]
            for text in expected:
                assert text in item['text'], (locale, root, text, item['text'][-1500:])
            assert {'nickname', 'brightdata-tiktok-profile'} <= set(item['codes']), (locale, root)
            assert 'brightdata-tiktok-profile' not in item['text'] and not re.search(r'(?<![-\w])nickname(?![-\w])', item['text'])
