"""S21 AC17: the documents state the installed interval history, and the documented command runs (rows E103 to E109)."""

import json
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from decisions_support import served
from s21_support import h1, stub_point
from smi_monitoring.history import codes
from smi_monitoring.history.store import DEFAULT_LIMIT, MAX_LIMIT, MAX_SUPPORT_IDS, valid_point
from smi_monitoring.polling.store import INDEXING_DELAY
from smi_review.monitoring_reads import M1_REASONS
from test_recent_monitoring import no_external_io as recent_no_external_io
from test_s19_live_volume import review_app
from test_s20_docs import bash_lines, read, section

no_external_io = recent_no_external_io
ROOT = Path(__file__).parents[1]
REVIEW, MONITORING, GUIDE = 'docs/local-review.md', 'docs/monitoring.md', 'docs/user-guide.md'
HEADING, RULES = '## Monitoring interval history (MR10)', '## Interval history'
ROUTE = 'GET /api/v1/monitoring/topics/{topic_key}/history'
OWNERS = ('recent', 'polling', 'alerts', 'semantic')


def test_e103_local_review_has_its_own_section_and_the_installed_consumer_row():
    text = section(REVIEW, HEADING)
    assert f'`{ROUTE}` (MR10)' in text and '/history`' not in section(REVIEW, '## Monitoring workspace and the M1 screen')
    for key in ('`metric`', '`from`', '`to`', '`cursor`', '`limit`', '`invalid_monitoring_cursor`'):
        assert key in text, key
    [row] = [line for line in read(REVIEW).splitlines() if line.startswith('| S21 monitoring history |')]
    assert row.startswith('| S21 monitoring history | Installed in S21.')


def test_e104_monitoring_states_each_rule_code_metric_and_the_registration():
    text = section(MONITORING, RULES)
    table = set(re.findall(r'^\| `(\w+)` \|', text, re.M)) - {'status'}
    assert codes.HISTORY_STATUSES and table == codes.HISTORY_STATUSES
    for code in codes.HISTORY_REASONS | codes.POINT_REASONS | codes.COMPARISON_STATES | codes.UNITS:
        assert f'`{code}`' in text, code
    for phrase in (f'{INDEXING_DELAY.seconds} seconds', 'An attempt that blocks an activation stops each later end of that activation until a new activation.', '`disabled_at`',
                   '`window-distinct-posts-v1`', '`controversy-input-posts-v1`', '`register(method_key, version, read_points, unit=...)`', '`read_points(moment, topic, window_ids)`'):
        assert phrase in text, phrase
    assert 'timestamp receipt' not in read(MONITORING)


def test_the_frontier_states_the_limit_of_the_clock():
    """S21-R1-C3."""
    limit = 'the same clock value as the read of the cursor counts as covered'
    position = section(MONITORING, '### Page position')
    assert limit in position and 'known limit' in position


def test_local_review_states_the_failure_rules():
    """S21-R1-C6: FR1 to FR4 of AC13."""
    text = section(REVIEW, HEADING)
    assert 'A failed read while the lease is live removes nothing.' not in read(REVIEW)
    [removal] = [line for line in text.splitlines() if line.startswith('- **Removal.**')]
    [refusal] = [line for line in text.splitlines() if line.startswith('- **Refused read.**')]
    assert 'A read that fails without a 400 answer removes nothing while the lease is live.' in removal
    assert 'A 400 answer of the shown page ends it at once, also while the lease is live.' in refusal
    for rule in ('With a page position, the panel goes to the newest intervals one time and says so.', 'With another metric, it goes to `posts`.',
                 'With `posts` and no page position, it shows the failure state with a retry.'):
        assert rule in refusal, rule


def test_registration_point_has_no_method_version():
    """S21-R1-C7: the documented point of a series is the point that `valid_point` accepts."""
    text = section(MONITORING, '### Registration of a series')
    [listed] = re.findall(r'A registered point has exactly these keys: ([^.]+)\.', text)
    keys = set(re.findall(r'`(\w+)`', listed))
    assert keys == set(stub_point()) and len(keys) == 10 and 'method_version' not in keys
    assert 'It has no `method_version`: the history owner adds the registered version.' in text
    assert valid_point(stub_point(), 'percent') and not valid_point({**stub_point(), 'method_version': 'stub-v1'}, 'percent')
    assert 'without `method_version`' in read('src/smi_monitoring/history/AGENTS.md')


def test_client_agents_names_the_panel_marker():
    """S21-R1-C8: the two attributes of S21-GF6 and S21-GF6b that do not start with `data-history`."""
    [paragraph] = [line for line in read('src/smi_review/static/client/AGENTS.md').splitlines() if line.startswith('S21 adds the interval history panel')]
    [sentence] = re.findall(r'[^.]*starts with `data-history`[^.]*\.', paragraph)
    assert '`data-value`' in sentence and '`data-monitoring-panel`' in sentence and 'S21-GF6b' in sentence


def test_e105_the_data_model_shows_the_stop_time():
    text = read('docs/data-model.md')
    [table] = re.findall(r'^    monitoring_poll_activations \{\n(.*?)^    \}', text, re.M | re.S)
    columns = [line.split()[1] for line in table.splitlines()]
    schema = read('src/smi_monitoring/polling/schema.sql')
    [created] = re.findall(r'CREATE TABLE IF NOT EXISTS monitoring_poll_activations\s*\((.*?)^\);', schema, re.M | re.S)
    assert columns[-1] == 'disabled_at' and all(re.search(rf'\b{name}\b', created + schema) for name in columns)
    [row] = [line for line in text.splitlines() if line.startswith('| `monitoring_poll_activations` |')]
    [changes] = [line for line in text.splitlines() if 'Only the next interval, the fair-visit time' in line]
    assert '`disabled_at`' in row and '`disabled_at`' in changes and 'all 101 installed tables' in text


def test_e106_each_number_equals_its_constant():
    review, rules = section(REVIEW, HEADING), section(MONITORING, RULES)
    assert (MAX_LIMIT, DEFAULT_LIMIT, MAX_SUPPORT_IDS, len(M1_REASONS)) == (50, 12, 200, 53)
    sizes = [int(size) for size in re.findall(r'\d+', re.search(r'SIZES = .*?\[([^]]*)\]', read('src/smi_review/static/client/monitoring-history.mjs'))[1])]
    assert sizes == [6, 12, 24]
    for phrase in (f'1–{MAX_LIMIT}, default {DEFAULT_LIMIT}', f'{sizes[0]}, {sizes[1]} or {sizes[2]} intervals', f'`M1_REASONS` stays at {len(M1_REASONS)} codes'):
        assert phrase in review, phrase
    assert f'at most {MAX_SUPPORT_IDS} support IDs' in rules


def test_e107_no_document_calls_the_history_absent_or_a_target():
    listed = subprocess.run([shutil.which('git') or 'git', 'ls-files', '--', 'docs', 'src', '*.md'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    files = [path for path in listed if path.endswith(('.md', '.py', '.mjs')) and not path.startswith(('.scratch/', 'implementation-roadmap/'))]
    assert len(files) > 50
    old = re.compile(r'no metric history|metric history projection|(?:monitoring|interval) history (?:is|stays|remains) (?:a target|future|planned)', re.I)
    assert [path for path in files if (ROOT / path).is_file() and old.search((ROOT / path).read_text(encoding='utf-8'))] == []
    assert 'The interval history (S21) shows the retained windows of a topic as a chart and a table.' in read('docs/roadmap.md')


def test_e108_the_documented_read_runs_as_written(stack, tmp_path):
    history = h1(stack, tmp_path)
    [line] = bash_lines(section(REVIEW, HEADING))
    words = shlex.split(line)
    prefix = 'http://127.0.0.1:8765'
    assert words[:2] == ['curl', '-s'] and len(words) == 3 and words[2].startswith(prefix)
    with served(review_app(stack, history.recent)) as client:
        process = subprocess.run([shutil.which('curl') or 'curl', '-s', words[2].replace(prefix, client.url)], capture_output=True, text=True, timeout=30, check=True)
    data = json.loads(process.stdout)['data']
    assert (data['topic_key'], data['metric']['metric_key'], data['limit'], len(data['intervals'])) == ('cushion', 'posts', 12, 8)


def test_e108_the_checklist_is_not_run_and_each_step_names_one_existing_node_test():
    text = section('docs/client-review-checklist.md', '## S21 interval history')
    assert text.strip().startswith('State: not run.') and 'They are not a build gate' in text
    steps = re.findall(r'^(\d+)\. (.+)$', text, re.M)
    assert len(steps) >= 6 and [int(number) for number, _ in steps] == list(range(1, len(steps) + 1))
    names = re.findall(r"^test\('([^']+)'", read('tests/client/monitoring-history-screen.test.mjs'), re.M)
    for number, step in steps:
        proof = re.search(r'Expected: .+ Proof: `([^`]+)`\.$', step)
        assert proof and sum(name.startswith(proof[1]) for name in names) == 1, number


def test_e109_the_documents_give_the_bounds_of_the_history():
    text = section(MONITORING, RULES)
    for phrase in ('A value needs captures that are retained and that the source policy permits now.', 'A stop before S21 has no recorded time.', 'A chart is not a census of the market.'):
        assert text.count(phrase) == 1, phrase
    for claim in ('every post', 'all posts', 'every interval', 'all intervals', 'never misses', 'complete history'):
        assert claim not in text + section(REVIEW, HEADING), claim


def test_ac17_the_local_instructions_and_the_guide_name_their_part():
    for path, phrases in {
            'src/smi_monitoring/AGENTS.md': ['[guidance](history/AGENTS.md)'],
            'src/smi_monitoring/recent/AGENTS.md': ['window_spans', 'history_frontier'],
            'src/smi_monitoring/polling/AGENTS.md': ['disabled_at', '`schedule(moment, topic)`'],
            'src/smi_monitoring/alerts/AGENTS.md': ['newest_for_windows'],
            'src/smi_monitoring/semantic/AGENTS.md': ['newest_for_windows'],
            'src/smi_review/AGENTS.md': ['`history_reads` (S21)', 'MR10'],
            'src/smi_review/static/client/AGENTS.md': ['monitoring-history.mjs', 'monitoring-history-view.mjs', 'monitoring-history-display.mjs'],
            'docs/architecture.md': ['`src/smi_monitoring/history/`', 'MR10'],
            GUIDE: ['**Stream over time**', '**Older intervals**', '**Newest intervals**']}.items():
        for phrase in phrases:
            assert phrase in read(path), (path, phrase)
    for path in ('src/smi_monitoring', 'src/smi_monitoring/history', *(f'src/smi_monitoring/{name}' for name in OWNERS), 'src/smi_review', 'src/smi_review/static/client'):
        link = ROOT / path / 'CLAUDE.md'
        assert link.is_symlink() and str(link.readlink()) == 'AGENTS.md', path
    catalog = read('src/smi_review/static/client/catalogs.mjs')
    for name in ('Stream over time', 'Older intervals', 'Newest intervals'):
        assert f"'{name}'" in catalog, name
