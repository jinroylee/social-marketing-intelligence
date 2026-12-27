"""S23 AC14: the documents state the installed engagement method, and the documented example loads (rows E109-E112, E114-E116).

The expected names and numbers are literals of the contract, not values that the code under test computes.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

from smi_review.configuration import PilotConfig

ROOT = Path(__file__).parents[1]
MONITORING = 'docs/monitoring.md'
COMPONENTS = '`schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications`, `maintenance`'
NAMES = ['schedule', 'tasks', 'polling', 'volume', 'engagement', 'notifications', 'maintenance']
DEFINITION = {'platform': 'x', 'metric': 'like_count', 'unit': 'likes', 'statistic': 'median', 'reference_age_seconds': 3600,
              'age_tolerance_seconds': 900, 'indexing_delay_seconds': 600, 'minimum_sample_posts': 3, 'minimum_increase': 5,
              'minimum_ratio': 2, 'missing_value_policy': 'exclude'}
NEW_TABLES = {
    'monitoring_engagement_assessments': ['uuid id PK', 'text workspace_id', 'uuid detection_window_id FK', 'uuid baseline_window_id FK',
                                          'text pair_digest', 'jsonb method', 'text input_digest', 'text outcome', 'jsonb limitations',
                                          'text recorded_by', 'text actor_kind', 'timestamptz recorded_at'],
    'monitoring_engagement_requests': ['text workspace_id PK', 'text request_id PK', 'text request_digest', 'uuid assessment_id FK'],
    'monitoring_engagement_alerts': ['uuid id PK', 'uuid assessment_id FK,UK', 'uuid notification_id UK', 'timestamptz created_at'],
}


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def section(path, heading):
    """The text of one level-2 section."""
    found = re.search(rf'^{re.escape(heading)}\n(.*?)(?=^## |\Z)', read(path), re.M | re.S)
    assert found, (path, heading)
    return found[1]


def sentences(text):
    return [part.strip() for part in re.split(r'(?<=[.!?])\s+', text) if part.strip()]


def git(*arguments):
    return subprocess.run([shutil.which('git') or 'git', *arguments], cwd=ROOT, capture_output=True, text=True, check=False).stdout


def documented_example():
    blocks = [block for block in re.findall(r'^```toml\n(.*?)^```', read(MONITORING), re.M | re.S) if '[monitoring.engagement]' in block]
    assert len(blocks) == 1
    return blocks[0]


# --- E109 ------------------------------------------------------------------------------------

def test_e109_the_monitoring_section_states_each_part_of_the_method():
    text = section(MONITORING, '## Matched-age native engagement')
    for fact in ('`EngagementDefinition`', '`reference_age_seconds`', '`age_tolerance_seconds`', 'in the band', 'chosen capture',
                 '`0000123` and `123` are two posts', 'T ≥ B + 2 × `minimum_increase`', 'T ≥ `minimum_ratio` × B', '`significant_change`',
                 '`no_change`', '`3`, `2.5` or `10.5`', '`matched-age-engagement-v1`', '`matched-age-engagement-live-page-v1`',
                 '`young_age`', '`receipt_upper_bound`', '`sample_not_population`', 'not population growth'):
        assert fact in text, fact
    for code in ('baseline_missing', 'native_publication_incomparable', 'topic_incomparable', 'windows_incomparable',
                 'source_support_unavailable', 'collection_incomplete', 'collection_saturated', 'measurement_time_unknown',
                 'metric_capability_absent', 'age_tolerance_exceeds_cadence', 'metric_value_missing', 'engagement_sample_below_minimum',
                 'method_version_unsupported'):
        assert f'- `{code}`' in text or f'`{code}`,' in text or f'`{code}` (' in text, code


def test_e109_variant_the_recent_evidence_section_names_the_two_measurement_times():
    text = section(MONITORING, '## Bounded offline recent X evidence')
    [sentence] = [s for s in sentences(text) if 'engagement method' in s and 'as the measurement time' in s]
    assert '`metric_measured_at`' in sentence
    [bound] = [s for s in sentences(text) if '`metrics_retrieved_at` of a live window as an upper bound' in s]
    assert '`matched-age-engagement-live-page-v1`' in bound


# --- E110, E111 ------------------------------------------------------------------------------

def test_e110_each_engagement_exception_sentence_names_its_method():
    found = [s for s in sentences(read(MONITORING)) if re.search(r'does not use engagement metrics|no combined engagement metric', s)]
    assert len(found) == 2
    for sentence in found:
        # S23-D10 (2): the method is named in the same sentence, not in the next one.
        assert 'The volume method' in sentence or 'engagement method' in sentence, sentence


def test_e111_each_old_sentence_names_the_installed_method_or_the_coded_negative_share():
    hits = git('grep', '-n', '-i', 'does not use engagement\\|no method is installed\\|engagement method future', '--',
               'docs', 'implementation-roadmap/traceability.md').splitlines()
    assert hits
    for hit in hits:
        assert 'volume method' in hit or '`coded_negative_share`' in hit, hit
    catalog = read('src/smi_review/static/client/catalogs.mjs')
    texts = re.findall(r"'monitoring\.historyDefinition\.matched_age_likes': '([^']*)'", catalog)
    assert len(texts) == 2 and 'No method is installed' not in texts[0] and 'matched-age native engagement' in texts[0]
    row = next(line for line in read(MONITORING).splitlines() if line.startswith('| Matched-age likes (`matched_age_likes`) |'))
    assert '`matched-age-engagement-live-page-v1`' in row and 'Declared' not in row


def test_ac14_the_state_cell_of_each_s23_traceability_row_names_s23_installed():
    """S23-D10 (3): FR-C02, PROP-33 and R2-STREAM name S23 as installed in the "Installed foundation" cell; the JSON mirrors agree."""
    rows = {line.split(' | ')[0].removeprefix('| '): line.split(' | ') for line in read('implementation-roadmap/traceability.md').splitlines()
            if line.startswith('| ')}
    assert rows['ID'][2] == 'Installed foundation'
    trace = {row['id']: row for row in json.loads(read('implementation-roadmap/traceability.json')) if isinstance(row, dict) and 'id' in row}
    built = json.loads(read('implementation-roadmap/source/plan_source.json'))['built_foundations']
    for key in ('FR-C02', 'PROP-33', 'R2-STREAM'):
        state = rows[key][2]
        assert re.search(r'S23 installs the matched-age (native )?engagement method', state), (key, state)
        assert trace[key]['foundation'] == state == built[key], key

# --- E112 ------------------------------------------------------------------------------------

def test_e112_each_count_in_the_documents_names_the_s23_set():
    documents = [path for path in git('ls-files', '--', 'docs', 'src', '*.md').split()
                 if path.endswith('.md') and not path.startswith(('.scratch/', 'implementation-roadmap/specs/')) and (ROOT / path).is_file()]
    assert len(documents) > 50
    for path in documents:
        text = read(path)
        assert all(found == '55' for found in re.findall(r'`M1_REASONS` (?:\(|stays at )(\d+) codes', text)), path
        assert all(found == '17' for found in re.findall(r'serves the (\d+) routes below', text)), path
        assert all(found == '114' for found in re.findall(r'all (\d+) installed tables', text)), path
        for listed in re.findall(r'`schedule`, `tasks`, `polling`, `volume`(?:,? (?:and |or )?`\w+`)*', text):
            names = re.findall(r'`(\w+)`', listed)
            assert names == NAMES or (names == [n for n in NAMES if n not in ('engagement', 'notifications')] and 'Add `engagement`' in text
                                      and 'Add `notifications`' in text), (path, listed)
    assert 'all 114 installed tables' in read('docs/data-model.md')


def test_e112_variant_each_runtime_component_list_has_engagement():
    for path in ('docs/user-guide.md', 'docs/development.md', 'docs/tasks.md', 'docs/architecture.md', 'src/smi_runtime/AGENTS.md'):
        assert COMPONENTS in read(path), path
    for path, phrase in (('docs/data-model.md', '`polling`, `volume`, `engagement`, `notifications` and `maintenance`'),
                         ('docs/data-model.md', '`polling`, `volume`, `engagement`, `notifications` or `maintenance`')):
        assert phrase in read(path), (path, phrase)
    # The guide example enables a valid subset and says so.
    assert 'This example enables `schedule`, `tasks`, `polling`, `volume`, `maintenance`. Add `engagement`' in read('docs/user-guide.md')


# --- E114 ------------------------------------------------------------------------------------

def test_e114_the_method_sentences_hold_with_three_methods():
    text = read(MONITORING)
    assert 'both alert methods' not in text
    assert 'is installed for the volume and the controversy alert methods. The engagement method has no investigation.' in text
    review = read('docs/local-review.md')
    assert '`method` (`volume`, `controversy` or `engagement`, required)' in review


# --- E115 ------------------------------------------------------------------------------------

def test_e115_the_erd_shows_the_three_tables_with_their_keys():
    text = read('docs/data-model.md')
    schema = read('src/smi_monitoring/engagement/schema.sql')
    for table, expected in NEW_TABLES.items():
        [body] = re.findall(rf'^    {table} \{{\n(.*?)^    \}}', text, re.M | re.S)
        assert [line.strip() for line in body.splitlines()] == expected, table
        [created] = re.findall(rf'CREATE TABLE IF NOT EXISTS {table} \((.*?)^\);', schema, re.M | re.S)
        assert [line.split()[1] for line in expected] == re.findall(r'^    ([a-z_]+) [A-Z]', created, re.M), table
    for relation in ('monitoring_windows ||--o{ monitoring_engagement_assessments', 'monitoring_windows |o--o{ monitoring_engagement_assessments',
                     'monitoring_engagement_assessments ||--|{ monitoring_engagement_requests', 'monitoring_engagement_assessments ||--o| monitoring_engagement_alerts'):
        assert relation in text, relation
    assert '### Recent X evidence, alerts and context — 20 tables' in text
    for table in NEW_TABLES:
        assert sum(line.startswith(f'| `{table}` |') for line in text.splitlines()) == 1, table


# --- E116 ------------------------------------------------------------------------------------

def test_e116_the_documented_example_loads_as_written_and_changes_no_file(tmp_path):
    before = git('status', '--porcelain', '--untracked-files=all')
    path = tmp_path / 'pilot.toml'
    path.write_text(documented_example(), encoding='utf-8')
    config = PilotConfig.load(path)
    definition = config.engagement_definition
    assert definition is not None
    assert {name: getattr(definition, name) for name in DEFINITION} == DEFINITION
    assert git('status', '--porcelain', '--untracked-files=all') == before


def test_e116_variant_the_example_names_every_key_once_and_no_platform():
    keys = re.findall(r'^(\w+) = ', documented_example(), re.M)
    assert keys[0] == 'version' and sorted(keys[1:]) == sorted(set(DEFINITION) - {'platform'})


# --- AC14 table ------------------------------------------------------------------------------

def test_ac14_each_document_states_the_sentence_of_its_row():
    for path, phrases in {
            'docs/local-review.md': ['| `POST /api/v1/monitoring/assessments/engagement` (MC7) |', '| `GET /monitoring/engagement-assessments` |',
                                     '| `GET /monitoring/engagement-assessments/{id}` |', '`M1_REASONS` (55 codes)', '`methods.engagement`',
                                     '`assess_engagement`', 'serves the 17 routes below', '"X engagement alert"'],
            'docs/adr/0019-source-free-quantitative-alert-history.md': ['Amendment (S23, engagement versions):', '`matched-age-engagement-v1`',
                                                                        '`matched-age-engagement-live-page-v1`'],
            'docs/roadmap.md': ['The matched-age native engagement method (S23) is installed'],
            'docs/source-integrations.md': ['`young_age` (young-age engagement)', 'as an upper bound of the measurement time'],
            'docs/evaluation.md': ['It is not population growth'],
            'docs/data-model.md': ['S23 note: the [engagement schema]'],
            'implementation-roadmap/traceability.md': ['S23 note (planning snapshot, not a row update): S23 installs the matched-age native engagement method for FR-C02, PROP-33 and R2-STREAM.'],
            'src/smi_monitoring/engagement/AGENTS.md': ['`0000123` and `123` are two posts'],
            'src/smi_monitoring/AGENTS.md': ['The distinct `engagement/` owner'],
            'src/smi_monitoring/history/AGENTS.md': ['The installed registered series is `matched_age_likes` (S23)'],
            'src/smi_review/AGENTS.md': ['S23 adds the engagement method to M1.', '`M1_REASONS` (55 codes)', '`EngagementAlerts`) beside the `CompletionInbox`'],
            'src/smi_review/static/client/AGENTS.md': ['S23 adds the engagement method to M1. Reducer interface of `monitoring-form.mjs`'],
            'src/smi_runtime/AGENTS.md': ['`engagement.requested` (`NO_COUNT`) and `engagement.assess` (`ITEM`)', 'engagement_baseline_unavailable'],
    }.items():
        for phrase in phrases:
            assert phrase in read(path), (path, phrase)
    assert 'Engagement method future.' not in read('implementation-roadmap/traceability.md')
    assert read('src/smi_monitoring/recent/AGENTS.md') == git('show', '03400ef7e483d04f492b765ee41441cfb0e66faf:src/smi_monitoring/recent/AGENTS.md')
    for directory in ('smi_monitoring', 'smi_monitoring/engagement', 'smi_monitoring/history', 'smi_review', 'smi_review/static/client', 'smi_runtime'):
        link = ROOT / 'src' / directory / 'CLAUDE.md'
        assert link.is_symlink() and str(link.readlink()) == 'AGENTS.md', directory
