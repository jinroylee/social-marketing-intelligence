"""S28 AC2, AC10 to AC12 and AC15: configuration, inputs, readiness, facets, the proposal form, schedules and the no-network guards."""

from dataclasses import replace
import json
import tomllib
import uuid

import pytest

from a1_support import loopback
from s27_legacy import saved
from s27_support import query, result, step, work
from s28_support import CREDENTIAL, ROUTE, URL, VERSION, Detail, broad
from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.bright_data import BrightDataTransport
from smi_review import ReviewApp
from smi_review.configuration import ConfigurationError, PilotConfig, readiness
from smi_review.proposal_views import supplied_form
from smi_tasks import AcquisitionTasks, SupplementationPolicy
from smi_tasks.contracts import execution_configuration_digest
from smi_tasks.schedules import ScheduledDiscovery
from test_keyword_discovery import approved_task, proposal
from test_live_schedules import Clock, config, live_schedule
from test_source_capabilities_api import PROVIDER, bind_costs, composed, get
from test_supplementation import boundary, configured, target
from test_tasks import HUMAN, WORKER

PROFILE_ROUTE = 'brightdata-tiktok-profile'
NICKNAME = {'field': 'nickname'}
# Calculated with the code of the ticket base 8cacd7d4 from the recorded base scope without its two optional keys.
BASE_DIGEST_WITHOUT_POLICY = 'bdf7966f0e56c5f491e73721fec15acf47d5ba35742e60261e2d4108b82e3008'
METRICS = {'field': 'profile_metrics', 'route': ROUTE, 'version': VERSION}
HISTORY = {**METRICS, 'field': 'post_history'}
NO_ROUTE = {'field': 'profile_metrics', 'version': VERSION}
OFF = {'installed': True, 'configuration': 'not_configured', 'missing_prerequisites': [], 'manifest_check': 'not_applicable',
       'permission': 'unrecorded', 'access': 'not_applicable', 'activation': 'not_applicable'}


@pytest.fixture
def detail(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Detail(stack, tmp_path, monkeypatch, *replies, **options)


def pilot(stack, tmp_path, monkeypatch, policy, limits=None):
    """A composed pilot with both Bright Data routes in provider mode and one operator policy."""
    (tmp_path / 'live-manifest.json').write_text('{}')
    offline = {'manifest': 'live-manifest.json', **({'supplementation': policy} if policy else {}), **({'limits': limits} if limits else {})}
    return composed(stack, tmp_path, monkeypatch, routes={'brightdata_keyword': PROVIDER, 'brightdata_profile': PROVIDER}, offline=offline)


def row(holder):
    return holder.readiness()['routes']['brightdata_profile']


def facets(holder):
    status, body = get(holder.app, '/api/v1/source-capabilities')
    assert status == 200
    found = {route['route_id']: route['readiness'] for route in body['data']['routes']}
    return found[PROFILE_ROUTE], found[ROUTE]


# --- AC2: the values that can set the policy ---

def configured_policy(tmp_path, text):
    (tmp_path / 'm.json').write_text('{}')
    return PilotConfig.from_document(tomllib.loads('version = 1\n[offline]\nmanifest = "m.json"\n[offline.supplementation]\n' + text),
                                     base=tmp_path).offline_route.supplementation


@pytest.mark.parametrize(('text', 'expected'), [
    ('field = "profile_metrics"\nversion = "supplementary-detail-v1"\nroute = "brightdata-tiktok-detail"', (VERSION, 'profile_metrics', ROUTE)),
    ('field = "post_history"\nversion = "supplementary-detail-v1"\nroute = "brightdata-tiktok-detail"', (VERSION, 'post_history', ROUTE)),
    ('field = "nickname"\nversion = "supplementary-detail-v1"', (VERSION, 'nickname', PROFILE_ROUTE)),
    ('field = "profile_metrics"\nversion = "supplementary-detail-v1"', (VERSION, 'profile_metrics', PROFILE_ROUTE)),
    ('', ('missing-nickname-v1', 'nickname', PROFILE_ROUTE))])
def test_e196_e198_the_configuration_accepts_the_three_kinds(tmp_path, text, expected):
    policy = configured_policy(tmp_path, text)
    assert (policy.version, policy.field, policy.route) == expected


@pytest.mark.parametrize('text', ['field = "profile_metrics"', 'field = "post_history"\nversion = "missing-nickname-v1"', 'field = "caption"',
                                  'field = "Profile_Metrics"\nversion = "supplementary-detail-v1"', 'field = ["post_history"]', 'num_of_posts = 3',
                                  'field = "post_history"\nversion = "supplementary-detail-v2"'])
def test_e6_e7_the_configuration_refuses_another_value(tmp_path, text):
    with pytest.raises(ConfigurationError, match='offline.supplementation'):
        configured_policy(tmp_path, text)


def form_values(url, page):
    from test_review import form
    return {**form(page, '/proposals'), 'purpose': ['Fill counts'], 'intent': ['fill'], 'subject_ids': ['product:sunscreen'],
            'search_queries': ['sunscreen review'], 'published_from': ['2026-10-01T00:00:00Z'], 'published_before': ['2026-10-10T00:00:00Z'],
            'profile_url': [URL], 'profile_native_id': ['9876']}


def test_e10_e202_no_form_value_sets_the_kind(detail):
    from test_review import request, running
    owner = detail()
    app = ReviewApp(owner.db, actor_id=HUMAN.actor_id, offline_route=owner.tasks.route, live_discovery_enabled=True)
    with running(app) as url:
        supplied = form_values(url, request(url, path='/proposals/new')[2])
        for key in ('field', 'route', 'num_of_posts', 'version', 'supplementation_policy'):
            assert request(url, 'POST', '/proposals', {**supplied, key: ['post_history']})[0] == 422
        assert query(owner, 'SELECT count(*) AS n FROM enrichment_proposals') == [{'n': 0}]
        status, headers, _ = request(url, 'POST', '/proposals', supplied)
        assert status == 303
        shown = loopback(url).get(headers['Location'])[1]['data']
    assert (shown['supplementation_policy']['field'], shown['supplementation_policy']['route'], shown['supplementation_policy']['version']) == (
        'profile_metrics', ROUTE, VERSION)
    assert 'earlier_unknown' not in json.dumps(shown)


def test_e202_no_tool_argument_and_no_payload_key_sets_the_kind(stack, tmp_path):
    from test_agent_tools import plain_answer, propose, tools
    from test_assistant_enrichment import journey_setup
    journey, _, answer, _, model = journey_setup(stack, tmp_path)
    app = ReviewApp(journey.tasks.db, actor_id=HUMAN.actor_id, offline_route=journey.tasks.route, model_route=journey.assistant.model_route,
                    model_transport=model, model_credential='synthetic')
    before = query(journey.tasks, 'SELECT count(*) AS n FROM enrichment_proposals')
    action = f'/answers/{answer["answer_id"]}/enrichments'
    payload = {'include_synthetic': True, 'intent': 'expansion', 'subject_ids': ['product:sunscreen'], 'search_query': 'sunscreen review',
               'published_from': '2026-10-01T00:00:00Z', 'published_before': '2026-10-10T00:00:00Z'}
    from test_review import running
    with running(app) as url:
        status, body = loopback(url).post(action, {'request_id': str(uuid.uuid4()), 'payload': {**payload, 'supplementation_policy': METRICS}})
        assert (status, body['error']['code']) == (400, 'invalid_request')
    found = plain_answer(app)
    for key in ('field', 'route', 'version'):
        refusal = propose(tools(app), app, found['answer_id'], request_id=str(uuid.uuid4()), **{key: 'post_history'})
        assert refusal['structuredContent']['error']['code'] == 'invalid_tool_arguments'
    assert query(journey.tasks, 'SELECT count(*) AS n FROM enrichment_proposals') == before


# --- AC12: the proposal form ---

SENTENCES = {
    'nickname': 'Optional nickname supplementation: approve one exact profile URL and stable native ID. The discovered identity must corroborate '
                'this target. Profile support retains its own namespace; account equivalence remains unestablished.',
    'profile_metrics': 'Optional profile counts: approve one exact profile URL and stable native ID. The plan requests one profile record with the '
                       'follower, following, like and video counts. The returned identity must corroborate this target. Account equivalence remains '
                       'unestablished.',
    'post_history': 'Optional post history: approve one exact profile URL and stable native ID. The plan requests the posts of this profile. The '
                    'record bound is <n>. The posts can be outside the publication window, and the list is not a complete history. The returned '
                    'identity must corroborate this target. Account equivalence remains unestablished.',
    'none': 'The configured limits leave no record for a detail request. The plan makes no detail request.',
    'pair': 'The configured detail kind and route are not an installed pair. The plan makes no detail request.'}


@pytest.mark.parametrize(('policy', 'records', 'sentence'), [
    ({}, 10, SENTENCES['nickname']), (METRICS, 10, SENTENCES['profile_metrics']), (HISTORY, 4, SENTENCES['post_history'].replace('<n>', '3')),
    (HISTORY, 10, SENTENCES['post_history'].replace('<n>', '9')), (HISTORY, 11, SENTENCES['post_history'].replace('<n>', '10')),
    (HISTORY, 100, SENTENCES['post_history'].replace('<n>', '10')), (HISTORY, 1, SENTENCES['none']), (METRICS, 1, SENTENCES['none']),
    (NO_ROUTE, 10, SENTENCES['pair']), ({**HISTORY, 'route': 'tiktok-web'}, 10, SENTENCES['pair']), ({'version': 'x'}, 1, SENTENCES['nickname'])])
def test_e125_e198_the_form_has_one_sentence_for_the_policy(detail, policy, records, sentence):
    owner = form_owner(detail, policy, records)
    page = supplied_form('csrf', owner.tasks.route, live_enabled=True)
    assert [text for text in {*SENTENCES.values(), sentence} if f'<p>{text}</p>' in page] == [sentence]
    assert page.count('name="profile_url"') == page.count('name="profile_native_id"') == 1


def form_owner(detail, policy, records):
    values = {'version': 'missing-nickname-v1', 'route': PROFILE_ROUTE, 'field': 'nickname', **policy}
    return detail(kind=values.pop('field'), limits={'max_requests': 10, 'max_pages': 10, 'max_records': records}, bind=False, **values)


def test_e125_no_policy_shows_no_target_input(detail):
    owner = detail()
    owner.configure(None)
    page = supplied_form('csrf', owner.tasks.route, live_enabled=True)
    assert 'profile_url' not in page and not [text for text in SENTENCES.values() if text in page]


# --- AC15: readiness and the facets ---

def test_e151_the_row_checks_the_binding_of_the_configured_route(stack, tmp_path, monkeypatch):
    costs = bind_costs(stack[0], ceiling='20')
    costs.configure_route(PROFILE_ROUTE, 'live-oct', HUMAN, max_units='1')
    holder = pilot(stack, tmp_path, monkeypatch, METRICS)
    assert row(holder)['missing_prerequisites'] == ['cost_route_binding_missing']
    costs.configure_route(ROUTE, 'live-oct', HUMAN, max_units='10')
    assert (row(holder)['missing_prerequisites'], row(holder)['state']) == ([], 'local_prerequisites_satisfied')
    assert (row(holder)['live_acceptance'], facets(holder)[1]['configuration']) == ('unverified', 'local_prerequisites_satisfied')


@pytest.mark.parametrize(('policy', 'limits', 'available', 'exhausted'), [
    (METRICS, None, '5', False), (METRICS, None, '1', False), (METRICS, None, '0', True), (HISTORY, {'max_records': 4}, '3', False),
    (HISTORY, {'max_records': 4}, '2', True), (HISTORY, {'max_records': 100}, '9', True), (HISTORY, {'max_records': 100}, '10', False)])
def test_e193_the_allowance_is_compared_with_the_planned_bound(stack, tmp_path, monkeypatch, policy, limits, available, exhausted):
    costs = bind_costs(stack[0], ceiling=available)
    costs.configure_route(ROUTE, 'live-oct', HUMAN, max_units='10')
    assert ('cost_allowance_exhausted' in row(pilot(stack, tmp_path, monkeypatch, policy, limits))['missing_prerequisites']) == exhausted


@pytest.mark.parametrize('policy', [None, NICKNAME, NO_ROUTE])
def test_e152_e153_e198_another_policy_keeps_the_nickname_route(stack, tmp_path, monkeypatch, policy):
    costs = bind_costs(stack[0])
    holder = pilot(stack, tmp_path, monkeypatch, policy)
    assert row(holder)['missing_prerequisites'] == ['cost_route_binding_missing']
    costs.configure_route(PROFILE_ROUTE, 'live-oct', HUMAN, max_units='1')
    nickname, detail = facets(holder)
    assert row(holder)['missing_prerequisites'] == [] and detail == OFF
    assert nickname == {'installed': True, 'configuration': 'local_prerequisites_satisfied', 'missing_prerequisites': [],
                        'manifest_check': 'not_applicable', 'permission': 'recorded', 'access': 'unknown', 'activation': 'activated'}


@pytest.mark.parametrize('policy', [METRICS, HISTORY])
def test_e152_e153_the_facets_follow_the_configured_policy(stack, tmp_path, monkeypatch, policy):
    bind_costs(stack[0]).configure_route(ROUTE, 'live-oct', HUMAN, max_units='10')
    holder = pilot(stack, tmp_path, monkeypatch, policy)
    nickname, detail = facets(holder)
    assert nickname == OFF and set(detail) == set(OFF)
    assert (detail['configuration'], detail['permission'], detail['access']) == ('local_prerequisites_satisfied', 'recorded', 'unknown')
    assert set(holder.readiness()['routes']) == {'model', 'x_recent', 'brightdata_keyword', 'brightdata_profile', 'email'}
    assert row(holder)['live_acceptance'] == 'unverified'


def test_e152_a_disabled_route_has_no_new_code(tmp_path):
    from pathlib import Path
    found = readiness(PilotConfig.from_document({'version': 1, 'local': {'evidence_dir': '/nonexistent/e'}, 'offline': {
        'manifest': 'm.json', 'supplementation': METRICS}}, base=Path('/nonexistent')), environ={})
    assert found['routes']['brightdata_profile'] == {'mode': 'simulated', 'enabled': False, 'installed': True, 'state': 'disabled',
                                                     'missing_prerequisites': [], 'live_acceptance': 'not_applicable'}


def test_e116_the_capability_reads_have_the_new_entry(stack, tmp_path, monkeypatch):
    app = composed(stack, tmp_path, monkeypatch).app
    status, body = get(app, '/api/v1/source-capabilities')
    assert status == 200 and [route['route_id'] for route in body['data']['routes']] == [
        'fixture-json', 'fixture-html', 'snapshot-json', 'offline-keyword-json', 'brightdata-tiktok-keyword', 'brightdata-tiktok', PROFILE_ROUTE, ROUTE,
        'tiktok-oembed', 'tiktok-web', 'x-recent-search', 'monitoring-x']
    status, body = get(app, '/api/v1/source-capabilities/' + ROUTE)
    found = body['data']
    assert status == 200 and {key: found[key] for key in capabilities.entry(ROUTE).document()} == json.loads(json.dumps(capabilities.entry(ROUTE).document()))
    assert (found['metrics'][0], found['limits']['max_records'], found['task_integration'], found['readiness']) == (
        'brightdata.collect_count.v1', 10, 'task_supplementation', OFF)


def test_e198_a_policy_without_its_route_runs_no_detail_request(detail):
    owner = detail(broad(), route=PROFILE_ROUTE)
    task_id = owner.submit()
    shown = loopback_proposal(owner)
    assert (shown['field'], shown['route']) == ('profile_metrics', PROFILE_ROUTE)
    done = owner.work(task_id)
    assert result(done, 2) == ('stopped', 'capability_unavailable', 'capability_unavailable') and len(owner.calls) == 1


def loopback_proposal(owner):
    from test_review import running
    proposal_id = query(owner, 'SELECT id FROM enrichment_proposals')[0]['id']
    with running(ReviewApp(owner.db, actor_id=HUMAN.actor_id, offline_route=owner.tasks.route, live_discovery_enabled=True)) as url:
        return loopback(url).get(f'/proposals/{proposal_id}')[1]['data']['supplementation_policy']


# --- AC3 and AC10: schedules and tasks with no target ---

def with_policy(tasks, policy):
    return AcquisitionTasks(tasks.db, route=replace(tasks.route, supplementation=SupplementationPolicy(**policy)), authority=tasks.authority,
                            live_discovery_enabled=True)


@pytest.mark.parametrize(('first', 'second', 'reason'), [
    (NICKNAME, METRICS, 'live_schedule_route_configuration_changed'), (METRICS, HISTORY, 'live_schedule_route_configuration_changed'),
    (METRICS, METRICS, None), (NICKNAME, NICKNAME, None)])
def test_e199_a_changed_policy_stops_an_active_schedule(stack, tmp_path, first, second, reason):
    _, tasks, _ = live_schedule(stack, tmp_path)
    ScheduledDiscovery(with_policy(tasks, first), clock=Clock()).configure(config(), HUMAN, expected_version=0, live=True)
    changed = with_policy(tasks, second)
    owner = ScheduledDiscovery(changed, clock=Clock())
    app = ReviewApp(tasks.db, actor_id=HUMAN.actor_id, offline_route=changed.route, schedule_operator=True, live_discovery_enabled=True)
    from test_discovery_api import Api, ok
    state = ok(Api(app), '/schedules')[0]['live_authority']['state']
    assert (state == 'out_of_date') == (reason is not None)
    occurrence, = owner.tick(WORKER)['created_occurrences']
    assert occurrence['reason'] == reason and (occurrence['task_id'] is None) == (reason is not None)
    if reason:
        owner.configure(config(keywords=[{'key': 'new', 'query': 'review', 'subject_ids': ['product:sunscreen']}]), HUMAN, expected_version=1, live=True)
        assert owner.tick(WORKER)['created_occurrences'][0]['task_id'] is not None


@pytest.mark.parametrize('policy', [METRICS, HISTORY])
def test_e16_a_scheduled_task_has_no_approved_target(stack, tmp_path, monkeypatch, policy):
    from test_live_discovery import live_costs, post
    _, tasks, evidence = live_schedule(stack, tmp_path)
    tasks = with_policy(tasks, policy)
    live_costs(tasks)
    owner = ScheduledDiscovery(tasks, clock=Clock())
    owner.configure(config(), HUMAN, expected_version=0, live=True)
    task_id = owner.tick(WORKER)['created_occurrences'][0]['task_id']
    calls = boundary(monkeypatch, [(200, [post()])])
    done = work(tasks, evidence, task_id)
    assert result(done, 2) == ('stopped', 'profile_target_not_approved', 'policy_denied')
    assert (step(done, 2)['field'], step(done, 2)['route'], len(calls), done['outcome']) == (policy['field'], ROUTE, 1, 'usable_update')


def test_e17_an_offline_task_pins_the_policy_and_has_no_detail_step(stack, tmp_path):
    from test_keyword_discovery import discovery_setup, record
    tasks, evidence, _ = discovery_setup(stack, tmp_path, [record('selected')])
    tasks = AcquisitionTasks(tasks.db, route=replace(tasks.route, supplementation=SupplementationPolicy(**METRICS)), authority=tasks.authority)
    done = work(tasks, evidence, approved_task(tasks))
    assert [item['number'] for item in done['plan']['steps']] == [1]
    assert (done['plan']['value_policy']['field'], done['plan']['value_policy']['version']) == ('profile_metrics', VERSION)


def test_e196_a_stored_nickname_scope_with_another_version_runs(detail):
    from test_supplementation import profile
    owner = detail(broad(), (200, [profile()]))
    owner.configure('nickname', version='x')
    done = owner.run()
    assert result(done, 2) == ('completed', 'field_observed', None) and owner.body(1)['custom_output_fields'] == 'id|account_id|url|nickname'


@pytest.mark.parametrize('policy', [SupplementationPolicy(), None], ids=['nickname', 'no policy'])
def test_e9_the_scope_and_the_digest_of_the_other_policies_are_those_of_the_base(stack, tmp_path, policy):
    recorded = saved('digests')
    tasks, _, _ = configured(stack, tmp_path)
    tasks = AcquisitionTasks(tasks.db, route=replace(tasks.route, supplementation=policy), authority=tasks.authority, live_discovery_enabled=True)
    asked = proposal(profile_supplement=target()) if policy else proposal()
    view = tasks.read_proposal(tasks.save_proposal(asked, WORKER, request_id='digest')['proposal_id'], HUMAN)
    scope = {key: value for key, value in view['scope'].items() if key != 'execution_digest'}
    # The base wrote the nickname scope of the fixture. A scope with no policy is that scope without its two optional keys.
    absent = set() if policy else {'profile_supplement', 'supplementation_policy'}
    expected = {key: value for key, value in recorded['scope'].items() if key not in absent}
    assert (scope, view['limits']) == (expected, recorded['limits'])
    digest = execution_configuration_digest(scope, view['limits'], '/fixed/manifest.json')
    assert digest == execution_configuration_digest(expected, recorded['limits'], '/fixed/manifest.json')
    assert digest == (recorded['execution_digest'] if policy else BASE_DIGEST_WITHOUT_POLICY)


# --- AC4: the guards of the other test files ---

@pytest.mark.parametrize('guard', ['s22_support', 'test_alert_investigations'])
def test_e201_the_no_network_guards_stop_the_detail_transport(monkeypatch, guard):
    from s22_support import forbidden_ports
    from test_alert_investigations import forbidden_transports
    opened = (forbidden_ports.__wrapped__(monkeypatch) if guard == 's22_support'
              else forbidden_transports._get_wrapped_function()(None, monkeypatch))
    counts = next(opened)
    with pytest.raises(AssertionError, match='^acquisition .* is forbidden'):
        BrightDataTransport().fetch_detail('profile_metrics', URL, 1, CREDENTIAL, 1000)
    assert counts == {'external': 0, 'model': 0, 'acquisition': 1}
    with pytest.raises(AssertionError):
        next(opened)
