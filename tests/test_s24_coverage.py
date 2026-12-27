"""S24 coverage pass: the rows and the gate checks that no earlier S24 test file proves.

- E145: the policy expires during the call with the process clock 1 s before and 1 s after the database clock (real PostgreSQL).
- E32 through `assess`: blank, emoji-only and empty post texts (real PostgreSQL).
- E114: the live pair L gives the decrease sentence with `Supplied X sample` (real PostgreSQL).
- E154: no module of `src/smi_monitoring/semantic/shift/` reads the system time, and the package has no per-file ignore (no database).
- Gate lesson 1: each name that the contract places exists exactly so in its home module (no database).

A test that changes a stored row with SQL names the producer of that row in a comment. Expected values are literals of the contract.
"""

import ast
import dataclasses
import inspect
import json
import tomllib
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from s24_support import D, G_BASELINE, G_DETECTION, Shift, seed_assessments
from smi_costs import UsageAccounting
from smi_ingestion.evidence import EvidenceError
from smi_monitoring.semantic.shift import LIVE_PAGE
from support.clock import Clock
from test_recent_monitoring import OPERATOR, POLICY, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
PACKAGE = ROOT / 'src/smi_monitoring/semantic/shift'
METHOD_LIMITATIONS = ['language_and_usefulness_not_human_validated', 'not_complete_market_coverage', 'provisional_automated_interpretation',
                      'semantic_entailment_not_verified', 'source_claims_not_independent_verification']


@pytest.fixture
def env(stack, tmp_path):
    return Shift(stack, tmp_path)


def cost_state(costs, result):
    return costs.read(result['operation_id'], OPERATOR)['admission']['state']


# --- E145 -------------------------------------------------------------------------------------

@pytest.mark.parametrize('offset', [-1, 1], ids=['1s-before', '1s-after'])
def test_e145_the_policy_expires_during_the_call_with_the_process_clock_beside_the_database_clock(env, verification_clock, offset):
    b, w = env.fixture_g()
    # The producer of the captures is `RecentMonitoring.poll`; the test moves their retention end after the clock values of this test.
    env.sql("UPDATE recent_x_observations SET retain_until='2999-01-01T00:00:00Z'")
    database = env.rows('SELECT now() AS now')[0]['now']
    # The process clocks (the recent owner clock, which the shift owner uses, and the shared clock of the other owners) start
    # `offset` seconds beside the database clock. The policy expires 1 s after the owner clock.
    env.recent.clock = Clock(database + timedelta(seconds=offset))
    verification_clock.at = database + timedelta(seconds=offset)
    expires = env.recent.clock() + timedelta(seconds=1)
    env.recent.set_policy({**POLICY, 'expires_at': expires.isoformat()}, OPERATOR, expected_version=1)
    owner, costs, model = env.owner()

    def later():
        env.recent.clock.at += timedelta(seconds=2)
    model.output, model.on_call = env.output(), later
    result = owner.assess(w, b, OPERATOR, request_id='r1')
    assert (result['status'], result['reason'], result['outcome']) == ('stale', 'semantic_input_support_changed', 'not_assessable')
    assert result['judgments'] == [] and result['alert_id'] is None and result['notification_id'] is None
    assert len(model.calls) == 1 and cost_state(costs, result) == 'settled'
    assert env.table_rows() == {'monitoring_semantic_shift_assessments': 1, 'monitoring_semantic_shift_requests': 1,
                                'monitoring_semantic_shift_alerts': 0}
    assert env.stored(result['assessment_id'])['judgments'] == []


# --- E32 through the owner ----------------------------------------------------------------------

BLANK, EMOJI, EMPTY = '   ', '🙂🙂', ''


def blank_texts(env):
    """Fixture G; the texts of the W captures of natives 108, 109 and 110 become a blank, an emoji-only and an empty text.

    Returns `(B, W, ids)` with the observation ID of each changed capture by its new text.
    """
    b, w = env.fixture_g()
    members = {row['native_id']: row['observation_id'] for row in env.members(w)}
    assert len(members) == 10
    ids = {BLANK: members['108'], EMOJI: members['109'], EMPTY: members['110']}
    for value, identity in ids.items():
        # The producer of the capture is `RecentMonitoring.poll`; the recent owner keeps only texts that hold the query, so the test
        # writes the three texts of row E32 after the poll.
        env.sql("UPDATE recent_x_observations SET body=jsonb_set(body,'{text}',to_jsonb(%s::text)) WHERE id=%s", value, identity)
    return b, w, ids


def coded(env, ids, special):
    """Return a `Model.output` that codes each post by the plan and each changed capture by `special[text]` (a judgment without its ID)."""
    plain = env.output()
    by_id = {identity: special[value] for value, identity in ids.items()}

    def output(posts):
        items = plain([post for post in posts if post['observation_id'] not in by_id])['judgments']
        items += [{'observation_id': post['observation_id'], **by_id[post['observation_id']]} for post in posts if post['observation_id'] in by_id]
        return {'judgments': items}
    return output


UNRESOLVED = {'code': 'unresolved', 'language': 'undetermined', 'start': None, 'end': None, 'quote': None}


def test_e32_blank_emoji_only_and_empty_texts_coded_unresolved_pass_through_assess(env):
    b, w, ids = blank_texts(env)
    # Three unresolved posts of ten are 30 percent; the definition allows 30.
    owner, costs, model = env.owner(definition=replace(D, maximum_unresolved_percent=30))
    model.output = coded(env, ids, dict.fromkeys(ids, UNRESOLVED))
    result = owner.assess(w, b, OPERATOR, request_id='r1')
    observations = json.loads(model.calls[0]['input'][0]['content'][0]['text'])['observations']
    assert len(observations) == 20
    assert {item['observation_id']: item['text'] for item in observations if item['observation_id'] in ids.values()} == {
        identity: value for value, identity in ids.items()}
    assert (result['status'], result['reason']) == ('succeeded', None)
    assert result['validation']['checks'] == {'bounds': 'passed', 'membership': 'passed', 'coverage': 'passed', 'spans': 'passed', 'baseline': 'passed'}
    assert len(model.calls) == 1 and cost_state(costs, result) == 'settled'
    assert len(result['judgments']) == 20
    changed = [item for item in result['judgments'] if item['observation_id'] in ids.values()]
    assert len(changed) == 3
    assert {(item['code'], item['language'], item['start'], item['end'], item['excerpt']) for item in changed} == {('unresolved', 'undetermined', None, None, None)}
    assert result['coding']['detection'] == {'negative': 5, 'positive': 2, 'neutral': 0, 'ambiguous': 0, 'unresolved': 3, 'resolved': 7, 'coded': 10,
                                             'negative_share': 71.43, 'languages': {'ko': 7, 'ja': 0, 'en': 0, 'other': 0, 'undetermined': 3}}
    # Three `undetermined` posts of ten in W against none of ten in B differ by 30 points (> 10): the pair is not assessable, and the
    # coded window keeps its summary. The unresolved limit (30 <= 30) is not exceeded.
    assert result['limitations'] == sorted([*METHOD_LIMITATIONS, 'language_mix_incomparable'])
    assert (result['outcome'], result['comparison']['state'], result['comparison']['change_points'], result['comparison']['direction']) == (
        'not_assessable', 'not_assessable', None, None)
    assert result['alert_id'] is None


@pytest.mark.parametrize('span', [(0, 0, ''), (0, 1, ''), (None, None, None)], ids=['empty-span', 'span-past-the-end', 'no-span'])
def test_e32_a_negative_code_on_the_empty_text_is_coding_span_invalid_through_assess(env, span):
    b, w, ids = blank_texts(env)
    owner, costs, model = env.owner()
    start, end, quote = span
    special = {BLANK: UNRESOLVED, EMOJI: UNRESOLVED, EMPTY: {'code': 'negative', 'language': 'ko', 'start': start, 'end': end, 'quote': quote}}
    model.output = coded(env, ids, special)
    result = owner.assess(w, b, OPERATOR, request_id='r1')
    assert (result['status'], result['reason'], result['outcome']) == ('invalid', 'model_output_invalid_or_unsupported', 'not_assessable')
    assert result['limitations'] == sorted([*METHOD_LIMITATIONS, 'coding_span_invalid'])
    assert result['validation']['checks'] == {'bounds': 'passed', 'membership': 'passed', 'coverage': 'passed', 'spans': 'failed', 'baseline': 'passed'}
    assert result['judgments'] == [] and result['alert_id'] is None and env.stored(result['assessment_id'])['judgments'] == []
    assert len(model.calls) == 1 and result['usage']['input_tokens'] == 100 and cost_state(costs, result) == 'settled'


# --- E114: the live pair L under the live-page version -------------------------------------------

def test_e114_the_live_pair_gives_the_decrease_sentence_with_supplied_x_sample(env):
    b = env.live('06:00', G_DETECTION, first=1)
    w = env.live('07:00', G_BASELINE, first=101)
    owner, _, model = env.owner(version=LIVE_PAGE)
    model.output = env.output()
    result = owner.assess(w, b, OPERATOR, request_id='live')
    assert (result['status'], result['outcome'], result['comparison']['change_points'], result['comparison']['direction']) == (
        'succeeded', 'possible_semantic_shift', -37.5, 'decrease')
    notices = owner.notifications(OPERATOR)
    assert len(notices) == 1
    assert (notices[0]['message'], notices[0]['direction'], notices[0]['kind']) == (
        'Supplied X sample: provisional coded negative share decreased from 62.5% (5/8 posts) to 25% (2/8 posts). '
        'Not verified public opinion. Market coverage is unknown.', 'decrease', 'semantic_shift')
    assert notices[0]['href'] == '/monitoring/semantic-shift-alerts/' + result['alert_id']


# --- E132: a claim that stays in progress counts for the limit of 5,000 assessments -----------------

def test_e132_a_claim_in_progress_counts_for_the_assessment_limit(env, monkeypatch):
    b, w = env.fixture_g()
    owner, _, model = env.owner()
    model.output = env.output()

    def interrupted(*arguments, **options):
        raise KeyboardInterrupt
    monkeypatch.setattr(UsageAccounting, 'begin_operation', interrupted)
    with pytest.raises(KeyboardInterrupt):
        owner.assess(w, b, OPERATOR, request_id='r1')
    monkeypatch.undo()
    rows = env.rows('SELECT status FROM monitoring_semantic_shift_assessments')
    assert [row['status'] for row in rows] == ['in_progress']
    # The producer of the copied row is `SemanticShift.assess` (the claim in progress); 4,998 copies make 4,999 rows.
    seed_assessments(env.db, 4998)
    with env.db.connect() as connection:
        assert owner.accepts_assessment(env.recent.snapshot(connection)) is True
    seed_assessments(env.db, 1)
    assert env.rows("SELECT count(*) AS n FROM monitoring_semantic_shift_assessments WHERE status='in_progress'")[0]['n'] == 5000
    with env.db.connect() as connection:
        assert owner.accepts_assessment(env.recent.snapshot(connection)) is False
    b2, w2 = env.fixture_g(ends=('09:00', '10:00'))
    before = env.table_rows()
    with pytest.raises(EvidenceError) as raised:
        owner.assess(w2, b2, OPERATOR, request_id='r2')
    assert raised.value.code == 'monitoring_semantic_assessment_limit'
    assert env.table_rows() == before and len(model.calls) == 0


# --- E87: the installed controversy tests stay as they were at the base of S24 ---------------------------------------

# The two changes of S29 in `tests/test_semantic_alerts.py` (S29 T6, S29-D6): each pair is (current text, base text).
S29_SEMANTIC_ALERTS_CHANGES = (
    ('''        # S29 AC20: the inbox address serves the shell; NR1 and the N1 render hold the facts of the retired sentence.
        from s29_support import open_inbox
        inbox = open_inbox(client.url)
        assert 'Semantic X alert' in inbox.lines and 'provisional automated signal' in inbox.lines
        assert 'cushion quality' not in inbox.everything
''',
     '''        _, _, page = request(client.url, path='/inbox')
        assert 'Semantic X alert' in page and 'Provisional automated' in page
        assert 'cushion quality' not in page
'''),
    ('''        inbox = open_inbox(client.url)
        assert inbox.items[0]['availability']['current_support'] == 'unavailable' and 'Current support unavailable; no current claim' in inbox.page['text']
        assert inbox.status == 200 and 'quality_concern' not in inbox.everything
''',
     '''        status, _, page = request(client.url, path='/inbox')
        assert status == 200 and 'unavailable' in page.lower() and 'quality_concern' not in page
'''))


def test_e87_the_installed_controversy_tests_have_no_change_since_the_base():
    import shutil
    import subprocess
    base = 'b552ca93'
    files = ['tests/test_s19_live_semantic.py']
    assert all((ROOT / name).is_file() for name in files)
    found = subprocess.run([shutil.which('git') or 'git', 'diff', '--name-only', base, '--', *files], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert found == ''
    # S29-D6: this file stays pinned. Only the two S29 replacements of the inbox lines may differ.
    text = (ROOT / 'tests/test_semantic_alerts.py').read_text(encoding='utf-8')
    for changed, base_text in S29_SEMANTIC_ALERTS_CHANGES:
        assert text.count(changed) == 1, changed
        text = text.replace(changed, base_text)
    assert text == subprocess.run([shutil.which('git') or 'git', 'show', f'{base}:tests/test_semantic_alerts.py'], cwd=ROOT, capture_output=True, text=True,
                                  check=True).stdout


# --- E154 -------------------------------------------------------------------------------------

# The modules of the package that the contract names (Definitions, "Shift owner"); a new module must join this list and the scan.
MODULES = ('__init__.py', 'codes.py', 'method.py', 'store.py', 'validator.py')
TIME_MODULES = {'time', 'datetime', 'calendar'}
TIME_CALLS = {'now', 'utcnow', 'today', 'time', 'time_ns', 'monotonic', 'monotonic_ns', 'perf_counter', 'perf_counter_ns',
              'process_time', 'localtime', 'gmtime', 'ctime', 'asctime', 'strftime', 'fromtimestamp', 'utcfromtimestamp'}


def system_time_reads(path: Path) -> list[str]:
    """Return each import of a time module and each call of a system-time function in one source file."""
    found = []
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Import):
            found += [alias.name for alias in node.names if alias.name.split('.')[0] in {'time', 'calendar'}]
        elif isinstance(node, ast.ImportFrom) and (node.module or '').split('.')[0] in TIME_MODULES:
            found += [f'{node.module}.{alias.name}' for alias in node.names if alias.name in TIME_CALLS or node.module in {'time', 'calendar'}]
        elif isinstance(node, ast.Call):
            function = node.func
            name = function.attr if isinstance(function, ast.Attribute) else function.id if isinstance(function, ast.Name) else None
            if name in TIME_CALLS:
                found.append(f'call {name} at line {node.lineno}')
    return found


def test_e154_the_package_holds_exactly_the_named_files():
    assert sorted(path.name for path in PACKAGE.glob('*.py')) == sorted(MODULES)
    assert len(list(PACKAGE.glob('*.py'))) == 5
    assert sorted(path.name for path in PACKAGE.iterdir() if path.is_file()) == sorted([*MODULES, 'schema.sql', 'AGENTS.md', 'CLAUDE.md'])


@pytest.mark.parametrize('module', MODULES)
def test_e154_no_module_of_the_shift_package_reads_the_system_time(module):
    assert system_time_reads(PACKAGE / module) == []


def test_e154_the_scan_finds_a_read_of_the_system_time(tmp_path):
    # Positive control of the scan: each form of a read is found.
    probe = tmp_path / 'probe.py'
    probe.write_text('import time\nfrom datetime import datetime\nfrom time import monotonic\na = datetime.now()\nb = time.time()\nc = monotonic()\n')
    found = system_time_reads(probe)
    assert len(found) == 5
    assert found == ['time', 'time.monotonic', 'call now at line 4', 'call time at line 5', 'call monotonic at line 6']


def test_e154_the_package_has_no_per_file_ignore_and_no_clock_binding():
    ignores = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['tool']['ruff']['lint']['per-file-ignores']
    assert [path for path in ignores if 'semantic/shift' in path] == []
    assert 'smi_monitoring.semantic.shift' not in (ROOT / 'tests/conftest.py').read_text(encoding='utf-8')


# --- Gate lesson 1: each name that the contract places exists exactly so ------------------------------

def test_gate1_the_versions_and_the_owner_sets_have_their_contract_names():
    from smi_monitoring.semantic import codes as semantic_codes
    from smi_monitoring.semantic.shift import codes
    assert (semantic_codes.SHIFT_METHOD_VERSION, semantic_codes.SHIFT_LIVE_PAGE_VERSION) == (
        'coded-negative-share-shift-v1', 'coded-negative-share-shift-live-page-v1')
    assert (codes.V1, codes.LIVE_PAGE) == ('coded-negative-share-shift-v1', 'coded-negative-share-shift-live-page-v1')
    assert codes.METHOD_VERSIONS == (codes.V1, codes.LIVE_PAGE) and codes.PRODUCT_METHOD_VERSION == codes.LIVE_PAGE
    names = ('SHIFT_OUTCOMES', 'VALIDATOR_CODES', 'RESULT_LIMITATIONS', 'METHOD_LIMITATIONS', 'SHIFT_LIMITATIONS', 'ATTITUDE_CODES', 'POST_LANGUAGES',
             'VALIDATION_CHECKS', 'CHECK_STATES', 'SHIFT_STATES', 'SHIFT_DIRECTIONS', 'WINDOW_ROLES', 'SHIFT_CODES')
    assert len([name for name in names if hasattr(codes, name)]) == 13
    assert sorted(codes.VALIDATION_CHECKS) == ['baseline', 'bounds', 'coverage', 'membership', 'spans']
    assert sorted(codes.SHIFT_STATES) == ['assessed', 'not_assessable', 'not_assessed', 'withheld']
    assert {'invalid_semantic_shift_definition', 'unsupported_semantic_shift_method_version', 'semantic_shift_definition_unconfigured'} <= set(codes.SHIFT_CODES)


def test_gate1_the_owner_and_validator_interfaces_have_their_contract_names():
    from smi_monitoring.semantic import shift
    from smi_monitoring.semantic.shift import SemanticShift, SemanticShiftDefinition, store, validator
    assert shift.validate_coding is validator.validate_coding and validator.VERSION == 'shift-output-validator-v1'
    assert list(inspect.signature(validator.validate_coding).parameters) == ['output', 'inputs']
    assert list(inspect.signature(validator.check_members).parameters) == ['judgments', 'inputs']
    assert [field.name for field in dataclasses.fields(SemanticShiftDefinition)] == [
        'minimum_resolved_posts', 'maximum_unresolved_percent', 'minimum_change_points', 'maximum_language_difference_points']
    parameters = inspect.signature(SemanticShift.__init__).parameters
    assert list(parameters) == ['self', 'recent', 'definition', 'model_route', 'model_transport', 'model_credential', 'clock', 'method_version']
    assert [parameters[name].default for name in ('definition', 'model_route', 'model_transport', 'model_credential', 'clock')] == [None] * 5
    assert all(parameters[name].kind is inspect.Parameter.KEYWORD_ONLY for name in list(parameters)[2:])
    signatures = {
        'assess': ['self', 'detection_window_id', 'baseline_window_id', 'actor', 'request_id'],
        'assess_with_disposition': ['self', 'detection_window_id', 'baseline_window_id', 'actor', 'request_id'],
        'accepts_assessment': ['self', 'moment'], 'assessment': ['self', 'moment', 'assessment_id'],
        'newest_for_windows': ['self', 'moment', 'window_ids'], 'points': ['self', 'moment', 'topic', 'window_ids'],
        'page': ['self', 'moment', 'topic', 'before', 'limit'], 'alert_assessment': ['self', 'connection', 'alert_id'],
        'read_alert': ['self', 'alert_id', 'actor', 'connection'], 'notifications': ['self', 'actor'], 'migrate': ['self']}
    assert {name: list(inspect.signature(getattr(SemanticShift, name)).parameters) for name in signatures} == signatures
    page = inspect.signature(SemanticShift.page).parameters
    assert (page['topic'].default, page['before'].default, page['limit'].default) == (None, None, 25)
    assert isinstance(inspect.getattr_static(SemanticShift, 'model_ready'), property)
    assert store.GENERATED_BY == {'actor_id': 'monitoring-shift-model', 'kind': 'automation'}
    assert store.OPERATION_PREFIX == 'semantic-shift:'


def test_gate1_the_review_names_have_their_contract_names():
    from smi_review import monitoring_reads
    from smi_review.app import ReviewApp
    from smi_review.configuration.settings import PilotConfig
    assert list(monitoring_reads.METHODS) == ['volume', 'controversy', 'engagement', 'semantic_shift']
    assert inspect.signature(monitoring_reads.MonitoringReads.__init__).parameters['semantic_shift'].default is None
    assert 'semantic_shift_definition_unconfigured' in monitoring_reads.CONFIGURATION_REASONS and len(monitoring_reads.M1_REASONS) == 55
    assert 'semantic_shift_definition' in {field.name for field in dataclasses.fields(PilotConfig)}
    assert inspect.signature(ReviewApp.__init__).parameters['monitoring_semantic_shift_definition'].default is None
