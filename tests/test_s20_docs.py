"""S20 AC17: the documents state the installed M1 behavior, and their commands run (rows E32, E46, E47, E51, E52, E54, E65, E95, E106)."""

import ast
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import UTC, timedelta
from pathlib import Path
from typing import Any

import pytest

from smi_ingestion.cli import main as ingest_main
from smi_monitoring.recent import RecentMonitoring
from smi_monitoring.recent.rules import MAX_POLICIES, MAX_TOPIC_REVISIONS, MAX_TOPICS
from smi_review.api.contracts import MAX_BYTES
from smi_review.configuration import ConfigurationError, PilotConfig
from smi_review.monitoring_reads import M1_REASONS, MonitoringReads, _limited
from smi_review.server import main as review_main
from live_x_support import BASELINE_END, DETECTION_END, posts_in, save_live_window
from s20_support import M1, TABLES, digest, live_topic
from test_pilot_configuration import write_config
from test_recent_monitoring import OPERATOR, POLICY, SETTINGS, no_external_io as recent_no_external_io
from test_review import request

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
GUIDE, REVIEW = 'docs/user-guide.md', 'docs/local-review.md'
M1_HEADING = '## Monitoring workspace and the M1 screen'
READS = {'MR1': 'GET /api/v1/monitoring/topics', 'MR2': 'GET /api/v1/monitoring/topics/{topic_key}', 'MR3': 'GET /api/v1/monitoring/topics/{topic_key}/windows',
         'MR4': 'GET /api/v1/monitoring/topics/{topic_key}/captures', 'MR5': 'GET /api/v1/monitoring/windows/{window_id}',
         'MR6': 'GET /api/v1/monitoring/captures/{observation_id}', 'MR7': 'GET /api/v1/monitoring/assessments',
         'MR8': 'GET /api/v1/monitoring/assessments/{method}/{assessment_id}', 'MR9': 'GET /api/v1/monitoring/snapshots'}
COMMANDS = {'MC1': 'POST /api/v1/monitoring/topics/{topic_key}/revisions', 'MC2': 'POST /api/v1/monitoring/topics/{topic_key}/activation',
            'MC3': 'POST /api/v1/monitoring/topics/{topic_key}/pause', 'MC4': 'POST /api/v1/monitoring/topics/{topic_key}/collections',
            'MC5': 'POST /api/v1/monitoring/assessments/volume', 'MC6': 'POST /api/v1/monitoring/assessments/controversy',
            'MC7': 'POST /api/v1/monitoring/assessments/engagement', 'MC8': 'POST /api/v1/monitoring/assessments/semantic_shift'}
RETIRED = ('POST /monitoring/topics', 'POST /monitoring/topics/{key}', 'POST /monitoring/topics/{key}/poll', 'POST /monitoring/assessments',
           'POST /monitoring/semantic-assessments')


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def section(path, heading):
    """The text of one level-2 section."""
    found = re.search(rf'^{re.escape(heading)}\n(.*?)(?=^## |\Z)', read(path), re.M | re.S)
    assert found, (path, heading)
    return found[1]


def subsection(heading):
    return section(REVIEW, M1_HEADING).split(f'### {heading}\n', 1)[1].split('\n### ', 1)[0]


def table_routes(text):
    """The route code spans of the first column of each table row."""
    return [span for line in text.splitlines() if line.startswith('| `') for span in re.findall(r'`([^`]+)`', line.split(' | ', 1)[0])]


# --- E46, E47, E52, E54 ----------------------------------------------------------------------

def test_e46_the_route_tables_list_the_reads_the_commands_the_shells_and_the_kept_pages():
    assert table_routes(subsection('M1 reads')) == list(READS.values())
    assert table_routes(subsection('M1 commands')) == list(COMMANDS.values())
    for name, route in {**READS, **COMMANDS}.items():
        assert f'| `{route}` ({name}) |' in section(REVIEW, M1_HEADING), name
    assert table_routes(subsection('M1 screen')) == [
        'GET /monitoring/topics', 'GET /monitoring/topics/{key}', 'GET /monitoring/observations/{id}', 'GET /monitoring/assessments',
        'GET /monitoring/semantic-assessments', 'GET /monitoring/assessments/{id}', 'GET /monitoring/semantic-assessments/{id}',
        'GET /monitoring/engagement-assessments', 'GET /monitoring/engagement-assessments/{id}',
        'GET /monitoring/semantic-shift-assessments', 'GET /monitoring/semantic-shift-assessments/{id}']
    # S22 AC15 and AC16: the window, alert, alert investigation and promotion pages are retired; three English pages stay.
    assert table_routes(subsection('Monitoring pages that stay in English')) == ['/investigations', '/investigations/{id}', '/insights/{id}']
    assert re.findall(r'`(POST [^`]+)`', subsection('Monitoring routes retired by S20')) == list(RETIRED)
    others = [route for route in table_routes(read(REVIEW).replace(section(REVIEW, M1_HEADING), '')) if route in RETIRED]
    assert others == []


def test_e47_an_activation_in_m1_is_a_record_of_the_operator_and_opens_no_gate():
    review, rules = read(REVIEW), read('src/smi_review/AGENTS.md')
    for phrase in ('MC2 records an activation by the named operator. The activation gives no permission to spend and does not start a collection.',
                   'The runtime gates of `routes.x_recent`, the credential, the cost scope and the worker stay separate.',
                   'It opens no runtime gate, gives no credential and no spending authority, and starts no worker.'):
        assert review.count(phrase) == 1, phrase
    assert 'MC2 records an activation by the named monitoring operator' in rules and 'no route opens a gate or runs the worker' in rules
    for old in ('only trusted Python activation', 'grant periodic source execution', 'Browser forms retain offline collection',
                'Activation, deactivation and periodic worker invocation are trusted Python operations'):
        assert old not in review + rules, old


def test_ac17_each_changed_document_names_its_part_of_m1():
    for path, phrases in {
            'docs/architecture.md': ['smi_review.monitoring_reads', 'MR1 to MR9', 'MC1 to MC6'],
            'docs/roadmap.md': ['The M1 screen (S20) configures, activates, pauses and shows topics.'],
            'docs/development.md': ['`src/smi_monitoring/alerts/codes.py`', '`src/smi_monitoring/semantic/codes.py`'],
            GUIDE: ['**Save topic revision**', '**Assess volume**', '**Activate periodic collection**', '**Pause periodic collection**'],
            'src/smi_review/static/client/AGENTS.md': ['monitoring-form.mjs', 'monitoring-display.mjs', '`monitoring_window`', '`monitoring_alert`'],
            'src/smi_monitoring/recent/AGENTS.md': ['RecentSnapshot', 'expected_version', 'StateUnreadable'],
            'src/smi_monitoring/polling/AGENTS.md': ['require_runnable', 'activation_id', 'IntervalAttempted'],
            'src/smi_monitoring/alerts/AGENTS.md': ['detect_with_disposition', 'VOLUME_CODES'],
            'src/smi_monitoring/semantic/AGENTS.md': ['detect_with_disposition', 'CONTROVERSY_CODES']}.items():
        for phrase in phrases:
            assert phrase in read(path), (path, phrase)
    for path in ('src/smi_review', 'src/smi_review/static/client', *(f'src/smi_monitoring/{name}' for name in ('recent', 'polling', 'alerts', 'semantic'))):
        link = ROOT / path / 'CLAUDE.md'
        assert link.is_symlink() and str(link.readlink()) == 'AGENTS.md', path


def test_ac17_the_m1_checklist_is_not_run_and_each_step_names_one_existing_node_test():
    text = section('docs/client-review-checklist.md', '## S20 monitoring workspace (M1)')
    assert text.strip().startswith('State: not run.') and 'They are not a build gate' in text
    steps = re.findall(r'^(\d+)\. (.+)$', text, re.M)
    assert [int(number) for number, _ in steps] == list(range(1, 11))
    names = re.findall(r"^test\('([^']+)'", read('tests/client/monitoring.test.mjs'), re.M)
    for number, step in steps:
        proof = re.search(r'Expected: .+ Proof: `([^`]+)`\.$', step)
        assert proof and sum(name.startswith(proof[1]) for name in names) == 1, number


def test_e52_each_number_in_the_changed_docs_equals_the_code():
    text = section(REVIEW, M1_HEADING)
    stub: Any = object()
    routes = MonitoringReads(stub, stub, stub, stub, stub, lambda: OPERATOR, monitoring_operator=False).routes()
    assert f'serves the {len(routes)} routes below' in text and len(routes) == 17
    assert f'`M1_REASONS` ({len(M1_REASONS)} codes)' in text and len(M1_REASONS) == 55
    listed = re.findall(r'`([a-z_0-9]+)`', '\n'.join(line for line in subsection('M1 reasons').splitlines() if line.startswith('- ')))
    kinds = {'not_found', 'conflict', 'invalid_request', 'configuration_required', 'expected_head', 'current_head'}
    assert [code for code in listed if code not in kinds] == list(M1_REASONS)
    assert (MAX_TOPICS, MAX_POLICIES, MAX_TOPIC_REVISIONS) == (50, 50, 100)
    for phrase in (f'At most {MAX_TOPICS} topics', f'At most {MAX_POLICIES} source policies', f'the revisions (at most {MAX_TOPIC_REVISIONS})', 'the newest 100 activations',
                   'the newest 100 attempts', 'The newest 50 snapshot investigations', f'{MAX_BYTES:,} bytes'):
        assert phrase in text, phrase
    installed = {name.lower() for path in (ROOT / 'src').rglob('*.sql')
                 for name in re.findall(r'CREATE TABLE(?: IF NOT EXISTS)?\s+(\w+)', path.read_text(encoding='utf-8'), re.I)}
    assert len(installed) == 107 and f'all {len(installed)} installed tables' in read('docs/data-model.md')


# --- Review round 1 (S20-R1) -----------------------------------------------------------------

def test_user_guide_states_m1_pages_not_retired_pages():
    guide = read(GUIDE)
    for retired in ('Topic pages show the latest 100 windows', 'timeline default is 50', 'timeline pages', 'Window, detail and timeline'):
        assert retired not in guide, retired
    [paragraph] = [text for text in guide.split('\n\n') if 'The window list and the capture list' in text]
    for phrase in ('one page of 25 by default', '1–100', '**Next**', '**First page**', '`next_cursor`', 'separately'):
        assert phrase in paragraph, phrase
    assert _limited({}, 100) == 25


def test_composition_interface_named_as_snapshot():
    alerts, semantic, recent = (read(f'src/smi_monitoring/{name}/AGENTS.md') for name in ('alerts', 'semantic', 'recent'))
    monitoring = read('docs/monitoring.md')
    for text in (alerts, semantic):
        assert 'RecentMonitoring.snapshot(connection)' in text and 'read_window_in_transaction' not in text
    assert '`read_window_in_transaction` stays for `../promotion/`' in recent and 'alert and semantic owners compose `snapshot(connection)`' in recent
    [interface] = [text for text in monitoring.split('\n\n') if 'local composition interface' in text]
    assert interface.startswith('`RecentMonitoring.snapshot(connection)`') and '`read_window_in_transaction` stays for the promotion owner' in interface
    # The code agrees: only the promotion owner calls the older read.
    callers = [path.relative_to(ROOT / 'src').as_posix() for path in (ROOT / 'src').rglob('*.py') if 'recent.read_window_in_transaction(' in path.read_text(encoding='utf-8')]
    assert callers == ['smi_monitoring/promotion/store.py']


def test_user_guide_names_the_navigation_label():
    [label] = re.findall(r"'nav\.monitoring': '([A-Za-z ]+)'", read('src/smi_review/static/client/catalogs.mjs'))
    assert label == 'Market monitoring'
    for path in (GUIDE, REVIEW):
        text = read(path)
        assert f'**{label}**' in text and '**Recent X**' not in text, path


def test_local_review_states_the_mc4_fixture_mapping():
    reasons = subsection('M1 reasons')
    mapping = ('The listed codes map first. MC4 maps `recent_x_route_unavailable`, `invalid_recent_x_source_time` and each code that the offline file read raises '
               'to 503 `recent_x_fixture_unavailable`.')
    assert mapping in reasons and reasons.index(mapping) < reasons.index('another code that starts with `invalid_`')


def test_no_test_module_says_that_w02_is_open():
    stale = [path.name for path in sorted((ROOT / 'tests').glob('test_*.py'))
             if 'W02 is open' in ' '.join((ast.get_docstring(ast.parse(path.read_text(encoding='utf-8'))) or '').split())]
    assert stale == []


def test_local_review_does_not_claim_a_count_for_mr4():
    text = section(REVIEW, M1_HEADING)
    assert 'Each list with a limit gives its count' not in text
    [counts] = [line for line in text.splitlines() if 'MR4 gives no count' in line]
    for phrase in ('MR3 `window_count`', 'MR5 `member_count`', 'MR7 `assessment_count`', 'MR3, MR4, MR5 and MR7 give `next_cursor`'):
        assert phrase in counts, phrase


def test_e54_no_changed_section_makes_a_claim_without_its_bound():
    text = section(REVIEW, M1_HEADING) + section(REVIEW, '## Periodic recent-X collection status')
    for claim in ('never dispatches twice', 'every window', 'all assessments', 'every assessment', 'all windows', 'all attempts', 'every attempt'):
        assert claim not in text, claim
    for bounded in ('It shows at most the newest 100 attempts; the saved identity of an older attempt still stops a second dispatch of its topic and end.',
                    'The same topic and window end always give the same saved window.', 'the newest 100 source-free attempt states and receipts',
                    'MC6 makes at most one model call for one window, method and configuration.'):
        assert bounded in text, bounded


# --- E51, E32 --------------------------------------------------------------------------------

def bash_lines(text):
    return [line for block in re.findall(r'```bash\n(.*?)```', text, re.S) for line in block.strip().splitlines()]


def product_arguments(line, program):
    """The arguments of one documented `uv run --locked PROGRAM ...` line."""
    words = shlex.split(line)
    assert words[:4] == ['uv', 'run', '--locked', program], line
    return words[4:]


def worktree_status():
    return subprocess.run([shutil.which('git') or 'git', 'status', '--porcelain'], cwd=ROOT, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def pilot(stack, tmp_path, monkeypatch):
    """`(config path, environment)` of one migrated schema with the installed clock, a stored policy and the topic `cushion`."""
    db = stack[0]
    recent = RecentMonitoring(db, operators=frozenset({'local-marketer'}))
    path = write_config(tmp_path, {'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema},
                                   'review': {'port': 0, 'monitoring_operator': True}})
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    assert ingest_main(['--config', str(path), 'migrate']) == 0
    human = type(OPERATOR)('local', 'local-marketer', 'human')
    recent.set_policy(POLICY, human, expected_version=0)
    recent.configure('cushion', SETTINGS, human, expected_version=0, request_id='guide-topic')
    return path, {**os.environ, 'SMI_DATABASE_URL': db.dsn, 'SMI_DATABASE_SCHEMA': db.schema, 'PILOT_TEST_DATABASE': db.dsn}


def serve(arguments, environment, paths):
    """Start the documented server in its own process and return `(status, body)` of each path."""
    process = subprocess.Popen([sys.executable, '-m', 'smi_review', *arguments], cwd=ROOT, env=environment, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
    try:
        assert process.stdout is not None
        address = re.search(r'http://127\.0\.0\.1:\d+', process.stdout.readline())
        assert address
        return [(status, body) for status, _, body in (request(address[0], path=path) for path in paths)]
    finally:
        process.terminate()
        process.communicate(timeout=10)


def test_e51_the_documented_m1_reads_run_as_written(pilot):
    path, environment = pilot
    lines = bash_lines(section(REVIEW, M1_HEADING))
    assert product_arguments(lines[0], 'smi-review') == ['--config', 'pilot.toml'] and len(lines) == 4
    targets = [shlex.split(line) for line in lines[1:]]
    assert all(words[:2] == ['curl', '-s'] and words[2].startswith('http://127.0.0.1:8765/api/v1/monitoring/') for words in targets)
    before = worktree_status()
    replies = serve(['--config', str(path)], environment, [words[2].removeprefix('http://127.0.0.1:8765') for words in targets])
    assert [status for status, _ in replies] == [200, 200, 200]
    topics, history, snapshots = (json.loads(body)['data'] for _, body in replies)
    assert len(topics['topics']) == 1 and [topic['topic_key'] for topic in topics['topics']] == ['cushion'] and topics['campaign_required'] is False
    assert (history['method'], history['assessment_count'], snapshots['investigation_count']) == ('volume', 0, 0)
    assert worktree_status() == before


@pytest.mark.parametrize('heading, offline, threshold', [
    ('## 16. Configure and poll recent X offline', True, None),
    ('## 17. Assess volume and provisional quality positions', False, {'minimum_baseline_posts': 1, 'minimum_increase_posts': 3, 'minimum_ratio': 3})])
def test_e51_the_two_documented_server_starts_give_the_stated_role(pilot, heading, offline, threshold):
    [line] = [line for line in bash_lines(section(GUIDE, heading)) if ' smi-review ' in line]
    before = worktree_status()
    [(status, body)] = serve([*product_arguments(line, 'smi-review'), '--port', '0'], pilot[1], ['/api/v1/monitoring/topics'])
    data = json.loads(body)['data']
    assert (status, data['monitoring_operator'], data['offline_route'], data['methods']['volume']['threshold']) == (200, True, offline, threshold)
    assert worktree_status() == before


def run_control(path, arguments, capsys):
    capsys.readouterr()
    code = ingest_main(['--config', str(path), *arguments])
    return code, json.loads(capsys.readouterr().out)


def test_e51_the_documented_controls_activate_run_and_deactivate(pilot, stack, capsys, verification_clock):
    path, _ = pilot
    lines = [line for line in bash_lines(section(GUIDE, '## 19. Configure separate periodic live X authority')) if '-x-' in line]
    activate, due, deactivate = [product_arguments(line, 'smi-ingest')[2:] for line in lines]
    assert (activate[0], due, deactivate[0]) == ('activate-x-topic', ['run-x-due', '--once'], 'deactivate-x-topic')
    # The documented instant is an example; the owner clock of the session needs the next cadence boundary.
    end = verification_clock().astimezone(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    activate[activate.index('--first-window-end') + 1] = end.isoformat()
    code, first = run_control(path, activate, capsys)
    assert (code, first['status']) == (0, 'activated')
    code, again = run_control(path, activate, capsys)
    assert (code, again['status']) == (0, 'duplicate')
    before = digest(stack[0])
    assert run_control(path, due, capsys)[0] == 0
    assert digest(stack[0])['monitoring_poll_occurrences'] == before['monitoring_poll_occurrences'] == []
    assert run_control(path, deactivate, capsys)[0] == 0
    [stored] = digest(stack[0])['monitoring_poll_activations']
    assert ',f,' in stored


def test_e32_the_abbreviated_activation_command_keeps_the_installed_refusal(pilot, stack, capsys):
    before = digest(stack[0])
    with pytest.raises(SystemExit) as stopped:
        ingest_main(['--config', str(pilot[0]), 'activate-x-topic', '--topic', 'cushion'])
    assert stopped.value.code == 2 and digest(stack[0]) == before
    assert before['monitoring_poll_activations'] == [] and len(before['monitoring_topics']) == 1


# --- E65, E95, E106 --------------------------------------------------------------------------

def test_e65_the_refusal_digest_reads_each_monitoring_table_and_sees_one_change(stack, tmp_path):
    m1 = M1(live_topic(stack, tmp_path))
    with m1.db.connect() as connection:
        rows = connection.execute("SELECT table_name AS name FROM information_schema.tables WHERE table_schema=current_schema() AND "
                                  "(table_name LIKE 'monitoring\\_%' OR table_name LIKE 'recent\\_x\\_%')").fetchall()
    # No M1 command writes the tables of the snapshot, alert investigation and promotion owners, the route cooldown or the withdrawals.
    others = {row['name'] for row in rows} - set(TABLES)
    assert others <= {'monitoring_investigations', 'monitoring_alert_investigations', 'monitoring_promotions', 'monitoring_promoted_captures',
                      'monitoring_source_cooldowns', 'monitoring_x_withdrawals'}, others
    before = digest(m1.db)
    assert len(before) == len(TABLES)
    m1.configure(head=1, query='toner')
    after = digest(m1.db)
    assert {name for name in after if after[name] != before[name]} == {'monitoring_topics', 'monitoring_topic_revisions'}


def test_e95_one_stored_boolean_decides_the_count_bound_and_the_sample_kind(stack, tmp_path):
    """The near-miss controls: two windows that differ in one stored value give the two different texts."""
    m1 = M1(live_topic(stack, tmp_path))
    baseline = save_live_window(m1.recent, OPERATOR, BASELINE_END, posts_in(BASELINE_END, 2))
    detection = save_live_window(m1.recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 10, first=100))
    exact = m1.data('/assessments/volume/' + m1.assess(detection, baseline)['assessment_id'])
    assert (exact['comparison']['count_bound'], exact['result_statement']['evidence']['code'], exact['windows']['detection']['sample_kind']) == (
        'exact', 'counts_exact', 'live_page_sample')
    with m1.db.connect() as connection:
        # The producer of both windows is `save_live_window`; the two changed values are made by the test.
        connection.execute("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{pagination_remaining}','true') WHERE id=%s", (detection,))
        connection.execute("UPDATE monitoring_windows SET acquisition=jsonb_set(acquisition,'{synthetic}','true') WHERE id=%s", (baseline,))
    assert m1.data('/windows/' + detection)['sample_class'] == 'saturated_sample'
    assert m1.data('/windows/' + baseline)['sample_kind'] == 'synthetic_sample'
    assert m1.data('/windows/' + detection)['sample_kind'] == 'live_page_sample'
    lower = m1.data('/assessments/controversy/' + m1.judge(detection)['assessment_id'])
    assert (lower['position_counts']['count_bound'], lower['result_statement']['evidence']['code']) == ('lower_bound', 'counts_lower_bound')


def test_e106_no_query_configuration_key_or_flag_selects_a_method_version(stack, tmp_path, capsys):
    m1 = M1(live_topic(stack, tmp_path))
    window = save_live_window(m1.recent, OPERATOR, DETECTION_END, posts_in(DETECTION_END, 3))
    volume = {'detection_window_id': window, 'baseline_window_id': None}
    for path, payload in (('/assessments/volume', volume), ('/assessments/controversy', {'window_id': window})):
        assert m1.refusal(path, {**payload, 'method_version': 'distinct-post-volume-v1'}) == (400, 'invalid_monitoring_request')
        assert m1.refusal(path + '?method_version=distinct-post-volume-v1', payload)[0] == 400
    for name in ('volume', 'controversy', 'method_version'):
        document = {'version': 1, 'monitoring': {name: {'method_version': 'distinct-post-volume-v1'} if name != 'method_version' else 'distinct-post-volume-v1'}}
        with pytest.raises(ConfigurationError):
            PilotConfig.load(write_config(tmp_path, document))
    with pytest.raises(SystemExit) as stopped:
        review_main(['--monitoring-method-version', 'distinct-post-volume-v1'])
    assert stopped.value.code == 2
    assert m1.assess(window)['outcome'] == 'not_assessable'
