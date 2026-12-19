"""S16 AC16 (rows E32-E35, E37, E104): the documents state the D1 screen, reads and commands, and the documented reads run."""

from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from smi_review.schedule_reads import D1_REASONS

ROOT = Path(__file__).parents[1]

# The AC16 phrase table: each file, its required exact substrings and its removed exact substrings.
PHRASES = {
    'docs/local-review.md': (
        ['## Scheduled discovery and the D1 screen', 'GET /api/v1/schedules', 'GET /api/v1/schedules/configurations/{version}',
         'GET /api/v1/runtime/health', 'POST /api/v1/schedules/configuration', 'POST /api/v1/schedules/activation',
         'POST /api/v1/schedules/tick', 'schedule_live_activation_active', '`POST /schedules` and `POST /schedules/tick` answer 404'],
        ['`POST /schedules/tick` acknowledges due tasks']),
    'docs/tasks.md': (['POST /api/v1/schedules/activation'],
                      ['POST settings and POST tick keep', '`/schedules` exposes the explicit selection of offline or live']),
    'docs/user-guide.md': (['POST /api/v1/schedules/tick', 'Activate live'],
                           ['(`POST /schedules/tick`)',
                            'Save the timezone, the daily `HH:MM`, 1–30 lookback days, the shared daily allowance and the keywords JSON']),
    'docs/adr/0015-recorded-live-schedule-authority.md': (
        ['Require an explicit activation command by a configured human operator', 'A settings save never changes the mode'],
        ['Require an explicit save by a configured human operator']),
    'docs/data-model.md': (['keyword_schedule_configuration_request'], []),
    'docs/client-review-checklist.md': (['## S16 discovery operations'], []),
    'docs/architecture.md': (['schedule_reads'], []),
    'src/smi_review/AGENTS.md': (['schedule_reads', 'DR1', 'DC1', 'D1_REASONS'], ['Render `/schedules` through `ScheduledDiscovery`']),
    'src/smi_review/api/AGENTS.md': (['/schedules/configuration', '/runtime/health'], []),
    'src/smi_review/static/client/AGENTS.md': (['discovery.mjs', 'schedule-form.mjs'], []),
    'src/smi_tasks/schedules/AGENTS.md': (
        ['save_settings', 'change_activation', 'request_digest', 'ACCOUNTING_TIMEZONES', 'no_occurrence_reason', 'schedule_automations'],
        ['Explicit `configure(..., live=True)` requires']),
    'src/smi_runtime/AGENTS.md': (['instance_count'], []),
    'implementation-roadmap/implementation-sequence.md': ([], ['keyword schedules use the legacy /schedules form until S16']),
}


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding='utf-8')


def section(relative: str, heading: str) -> str:
    """The text of one `## ` section, up to the next `## ` heading."""
    text = read(relative)
    assert heading in text, heading
    return text.split(heading, 1)[1].split('\n## ', 1)[0]


def test_e32_each_file_has_its_required_phrases_and_none_of_its_removed_phrases():
    for relative, (required, removed) in PHRASES.items():
        text = read(relative)
        for phrase in required:
            assert phrase in text, (relative, phrase)
        for phrase in removed:
            assert phrase not in text, (relative, phrase)


def test_e33_the_d1_section_states_the_installed_bounds_and_every_reason():
    text = section('docs/local-review.md', '## Scheduled discovery and the D1 screen')
    for number in ('10 keywords', '262,144 bytes', '22 codes', '100 occurrences', '20 versions', '20 instances', '3 × the runtime interval',
                   '1–30', '1–100,000', '597 time zones', '50'):
        assert number in text, number
    listed = re.findall(r'`([a-z_]+)`', text.split('### D1 reasons', 1)[1].split('###', 1)[0])
    assert [code for code in listed if code in D1_REASONS] == list(D1_REASONS)


def test_e37_e104_kept_and_changed_authority_sentences():
    adr = read('docs/adr/0015-recorded-live-schedule-authority.md').splitlines()
    assert adr[4].count('Require an explicit activation command by a configured human operator') == 1
    assert 'Later saves affect only future occurrences' in adr[6] and 'activation command' in adr[6]
    assert 'Edits keep earlier authority' in read('docs/data-model.md')
    block = read('docs/data-model.md').split('    keyword_schedule_configurations {', 1)[1].split('}', 1)[0]
    assert 'text request_id' in block and 'text request_digest' in block
    server = read('src/smi_review/server.py')
    help_text = re.search(r'"--schedule-operator".*?help="([^"]+)"', server)
    assert help_text and all(route in help_text[1] for route in ('/api/v1/schedules/configuration', '/api/v1/schedules/activation',
                                                                   '/api/v1/schedules/tick'))


def documented_curls() -> list[str]:
    block = section('docs/local-review.md', '## Scheduled discovery and the D1 screen').split('```bash\n', 1)[1].split('```', 1)[0]
    lines = block.strip().splitlines()
    assert lines[0] == 'uv run --locked smi-review --config pilot.toml'
    return [line.split(' ', 2)[2] for line in lines[1:]]


def test_e35_documented_d1_reads_run_against_a_local_server(stack, tmp_path, monkeypatch):
    from smi_review.configuration import PilotConfig, compose
    from smi_ingestion.cli import main as ingest_main
    from test_review import request, running

    targets = documented_curls()
    assert [urlsplit(target).path for target in targets] == ['/api/v1/schedules', '/api/v1/runtime/health']
    assert {urlsplit(target).netloc for target in targets} == {'127.0.0.1:8765'}
    db = stack[0]
    monkeypatch.setenv('PILOT_TEST_DATABASE', db.dsn)
    app = compose(PilotConfig.from_document({'version': 1, 'database': {'url_env': 'PILOT_TEST_DATABASE', 'schema': db.schema}},
                                            base=tmp_path)).app
    # The documented setup runs `smi-ingest migrate` before the server starts.
    assert ingest_main(['--dsn', db.dsn, '--schema', db.schema, '--evidence-dir', str(tmp_path / 'evidence'), 'migrate']) == 0
    with running(app) as url:
        replies = [request(url, path=urlsplit(target).path) for target in targets]
    assert [status for status, _, _ in replies] == [200, 200]
    schedule, health = (json.loads(body)['data'] for _, _, body in replies)
    assert schedule['version'] == 0 and schedule['mode'] is None and schedule['defaults']['daily_allowance'] == 50
    assert {'instances', 'instance_count', 'checked_at'} <= set(health)


def test_d1_docs_dc3_receipt_is_acknowledged_only():
    """S16-R1-C5: DC3 returns only `acknowledged`; only DC1 and DC2 replay a saved request as `duplicate`."""
    text = read('docs/local-review.md')
    [row] = [line for line in text.splitlines() if line.startswith('| `POST /api/v1/schedules/tick` (DC3)')]
    assert 'duplicate' not in row and '`acknowledged`' in row
    [replay] = [sentence for sentence in re.split(r'(?<=\.) ', text) if 'exact replay of a request ID returns `duplicate`' in sentence]
    assert 'DC1' in replay and 'DC2' in replay
    assert ('DC3 requires its `request_id` and does not store it. A retry is idempotent by day and keyword: it returns `acknowledged` '
            'with no new occurrence (`already_created_today` on the same day).') in text


def test_runtime_owner_doc_names_instance_count_as_its_own_read():
    """S16-R1-C7: `health` keeps its keys; the count is the separate read `RuntimeStore.instance_count()`."""
    text = read('src/smi_runtime/AGENTS.md')
    assert 'RuntimeStore.instance_count()' in text
    assert ('`RuntimeStore.health` reads stored times as text, so a damaged value reads as unreadable instead of failing, and adds '
            '`instance_count`') not in text
