"""The documents of the inbox and the email channel (S29 AC21): E131, E158 to E162, E171 and E231 to E234.

The expected texts and numbers are literals of the contract. The keys, ranges and closed sets come from the notification owner,
because the documents must show what that owner accepts.
"""

from __future__ import annotations

import ast
import re
import shutil
import subprocess
import tomllib
from datetime import timedelta
from pathlib import Path

import h3_registry_scan as scan
import smi_notifications
from s29_support import RUNTIME, command, finished_task, listed, read, rows, seed_completions, sql
from smi_notifications import codes
from smi_notifications.contracts import BOUNDS, EMAIL_KEYS
from smi_review.configuration import PilotConfig, compose
from smi_runtime import codes as runtime_codes

ROOT = Path(__file__).resolve().parents[1]
BASE = '60598d0d49bd9dda7d0ff3929e288d3c1369aa3a'
GUIDE, DEVELOPMENT, REVIEW, MODEL = 'docs/user-guide.md', 'docs/development.md', 'docs/local-review.md', 'docs/data-model.md'
ADR = 'docs/adr/0030-source-free-external-notifications.md'
OWNER_AGENTS = 'src/smi_notifications/AGENTS.md'
OPERATOR_VALUES = ('timeout_seconds', 'max_attempts', 'retry_base_seconds', 'retry_max_seconds', 'batch_size', 'max_reissues', 'retention_days')
TABLES = ('notification_preferences', 'notification_sources', 'notification_events', 'notification_attention', 'notification_deliveries',
          'notification_attempts', 'notification_requests')
# The text table of AC21: a text of the time before S29, and the active document that holds it at the base.
RETIRED = {
    'Email transport stays uninstalled': 'docs/architecture.md',
    'External transports are future work': 'docs/architecture.md',
    'email_transport_uninstalled': DEVELOPMENT,
    'S02 sends no email': DEVELOPMENT,
    'External transports stay later work': REVIEW,
    'latest 100 task completions': REVIEW,
    'up to 100 notifications for each method': REVIEW,
    'Notifications are local and require no external transport': 'docs/monitoring.md',
    'future email routes': 'docs/source-integrations.md',
    'Read and unread flags, external transports': 'docs/tasks.md',
    'No email, Slack or push transport is installed': 'docs/tasks.md',
    'There is no email or Slack delivery transport': GUIDE,
    'Email transmission is still not installed': GUIDE,
    'Render `/inbox` and completion detail through `CompletionInbox`': 'src/smi_review/AGENTS.md',
    '`/inbox` composes the latest 100': 'src/smi_review/AGENTS.md',
    'Email sending and business setup commands belong to later tickets': 'src/smi_review/configuration/AGENTS.md',
}
TWO_SENTENCES = ('An accepted email is not proof of receipt.', 'Actual delivery validation belongs to S31.')


def git(*arguments: str) -> str:
    return subprocess.run([shutil.which('git') or 'git', *arguments], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def text_of(path: str) -> str:
    return (ROOT / path).read_text(encoding='utf-8')


def joined(text: str) -> str:
    """The text in lower case with each run of white space as one space."""
    return ' '.join(text.split()).lower()


def active(paths: str) -> list[str]:
    """The active documents of AC21 among the paths of a git listing."""
    return [path for path in paths.split() if path.endswith('.md') and not path.startswith('docs/adr/')
            and (path.startswith('docs/') or path in ('README.md', 'GLOSSARY.md') or path.endswith('AGENTS.md'))]


def retired_in(documents: dict[str, str]) -> list[tuple[str, str]]:
    return [(path, text) for path, content in documents.items() for text in RETIRED if joined(text) in joined(content)]


def section(path: str, heading: str) -> str:
    """The text from one heading to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip('#'))
    found = re.search(rf'^{re.escape(heading)}\n(.*?)(?=^#{{1,{level}}} |\Z)', text_of(path), re.M | re.S)
    assert found, (path, heading)
    return found[1]


def table(text: str, header: str) -> dict[str, str]:
    """The rows of the Markdown table with this header: the code of the first cell and the rest of the row."""
    lines = text[text.index(header):].split('\n\n')[0].splitlines()[2:]
    return {re.match(r'\| `([^`]+)`', line)[1]: line.split('|', 2)[2] for line in lines}


# --- E131, E159 -------------------------------------------------------------------------------

def test_e159_e131_no_active_document_holds_a_text_of_the_time_before_s29():
    documents = {path: text_of(path) for path in active(git('ls-files')) if (ROOT / path).is_file()}
    assert len(documents) > 50 and OWNER_AGENTS in documents
    assert retired_in(documents) == []
    for path in git('ls-files', 'src').split():
        if path.endswith(('.py', '.mjs', '.md', '.sql')) and (ROOT / path).is_file():
            assert 'email_transport_uninstalled' not in text_of(path), path


def test_e159_each_text_has_its_hit_at_the_base():
    assert set(active(git('ls-tree', '-r', '--name-only', BASE))) >= set(RETIRED.values())
    for text, path in RETIRED.items():
        assert joined(text) in joined(git('show', f'{BASE}:{path}')), (path, text)


def test_e159_control_a_copy_with_one_text_is_found():
    for text, path in RETIRED.items():
        changed = text_of(path) + '\n' + text.upper().replace(' ', '\n  ', 1)
        assert retired_in({path: changed}) == [(path, text)]


# --- E158 -------------------------------------------------------------------------------------

def tables_of(texts: list[str]) -> set[str]:
    return {name.lower() for text in texts for name in re.findall(r'CREATE TABLE(?: IF NOT EXISTS)?\s+(\w+)', text, re.I)}


def test_e158_the_count_is_the_base_count_plus_seven():
    base = tables_of([git('show', f'{BASE}:{path}') for path in git('ls-tree', '-r', '--name-only', BASE, 'src').split() if path.endswith('.sql')])
    head = tables_of([path.read_text(encoding='utf-8') for path in (ROOT / 'src').rglob('*.sql')])
    assert head - base == set(TABLES) and base <= head and len(base) == 107
    assert 'all 114 installed tables' in text_of(MODEL) and '### Inbox attention and email delivery — 7 tables' in text_of(MODEL)


def test_e158_the_erd_has_each_new_table_with_its_keys_and_each_foreign_key():
    schema, model = text_of('src/smi_notifications/schema.sql'), text_of(MODEL)
    for name in TABLES:
        body = re.search(rf'CREATE TABLE IF NOT EXISTS {name} \((.*?)\n\);', schema, re.S)[1]
        drawn = re.search(rf'^    {name} \{{\n(.*?)^    \}}', model, re.M | re.S)
        assert drawn, name
        columns = [line.split()[0] for line in body.splitlines() if re.match(r' {4}[a-z_]+ (?:uuid|text|integer|jsonb|timestamptz)', line)]
        assert [line.split()[1] for line in drawn[1].splitlines()] == columns, name
        primary = re.search(r'PRIMARY KEY \(([^)]+)\)', body)
        keys = primary[1].replace(' ', '').split(',') if primary else ['id' if ' id uuid PRIMARY KEY' in body else 'event_id']
        assert [line.split()[1] for line in drawn[1].splitlines() if 'PK' in line] == keys, name
        for column, target in re.findall(r'^ {4}(\w+) uuid[^\n]*REFERENCES (\w+)\(id\)', body, re.M):
            assert re.search(rf'^ {{8}}uuid {column} [^\n]*FK', drawn[1], re.M), (name, column)
            assert re.search(rf'^ {{4}}{target} \S+ {name} : ', model, re.M), (target, name)


# --- E160, E234 ------------------------------------------------------------------------------

def test_e160_each_key_has_its_range_and_each_closed_set_is_the_set_of_the_owner():
    keys = table(text_of(DEVELOPMENT), '| Key of `[notifications.email]` | Rule |')
    assert list(keys) == list(EMAIL_KEYS)
    for name, (low, high) in BOUNDS.items():
        expected = f'`retry_base_seconds`–{high}' if name == 'retry_max_seconds' else f'{low}–{high}'
        assert expected in keys[name], name
    for name in OPERATOR_VALUES:
        assert 'operator value' in keys[name], name
    components = ', '.join(f'`{name}`' for name in runtime_codes.COMPONENTS)
    assert components == '`schedule`, `tasks`, `polling`, `volume`, `engagement`, `notifications`, `maintenance`'
    for path in (DEVELOPMENT, GUIDE, 'docs/tasks.md', 'docs/architecture.md', 'src/smi_runtime/AGENTS.md'):
        assert components in text_of(path), path
    guide = section(GUIDE, '### 2.5 Inbox and email notifications')
    for header, closed in (('| Channel state | Meaning |', codes.CHANNEL_STATES), ('| Block reason | What to do |', codes.BLOCK_REASONS),
                           ('| Delivery state | Meaning |', codes.DELIVERY_STATES), ('| Delivery reason | Meaning |', codes.DELIVERY_REASONS),
                           ('| Email decision | Meaning |', (*codes.DISPOSITIONS, codes.NOT_REGISTERED)),
                           ('| Item reason | Meaning |', codes.SYNC_REASONS)):
        assert list(table(guide, header)) == list(closed), header
    reasons = table(section(REVIEW, '## Inbox and email channel (N1)'), '| Reason | HTTP status |')
    assert list(reasons) == list(codes.REFUSAL_REASONS)


def test_e234_the_glossary_the_adr_list_the_planning_row_and_the_operator_values():
    glossary = text_of('GLOSSARY.md')
    for term in ('Attention', 'Delivery', 'Uncertain result', 'Send again', 'Activation frontier'):
        assert len(re.findall(rf'^\*\*{term}\*\*:$', glossary, re.M)) == 1, term
    assert f'({ADR.removeprefix("docs/")})' in text_of('docs/README.md')
    assert [path.name for path in (ROOT / 'docs/adr').glob('0030-*.md')] == [Path(ADR).name]
    assert re.search(r'^Status: proposed\b', text_of(ADR), re.M)
    [row] = [line for line in text_of(REVIEW).splitlines() if line.startswith('| S29 inbox/email |')]
    assert row.startswith('| S29 inbox/email | Installed in S29.')
    for path in (DEVELOPMENT, GUIDE):
        for name in OPERATOR_VALUES:
            assert re.search(rf'`{name}`[^\n]*operator value', text_of(path)), (path, name)
    link = ROOT / 'src/smi_notifications/CLAUDE.md'
    assert link.is_symlink() and str(link.readlink()) == 'AGENTS.md'


# --- E233 -------------------------------------------------------------------------------------

def test_e233_the_seven_files_hold_the_two_sentences():
    for path in (GUIDE, REVIEW, 'docs/architecture.md', 'docs/source-integrations.md', 'docs/client-review-checklist.md', OWNER_AGENTS, ADR):
        for sentence in TWO_SENTENCES:
            assert sentence in text_of(path), (path, sentence)


def test_e233_each_inbox_line_describes_n1_or_an_owner_method():
    lines = [(path, line) for path in (REVIEW, 'docs/tasks.md', GUIDE, 'docs/architecture.md', DEVELOPMENT, 'src/smi_review/AGENTS.md')
             for line in text_of(path).splitlines() if '/inbox' in line or 'Inbox' in line]
    assert len(lines) > 25
    for path, line in lines:
        for sentence in re.split(r'(?<=[.!?])\s+', line):
            if re.search(r'\b100\b', sentence):  # the bound of 100 is a fact of the two owner methods only
                assert re.search(r'`list\(actor\)`|`CompletionInbox\.list`|`notifications\(actor\)`', sentence), (path, sentence)
            assert not re.search(r'after the (?:volume|semantic|engagement)[^.]*notifications', sentence), (path, sentence)
    served = [line for line in text_of(REVIEW).splitlines() if re.match(r'\| `GET /inbox', line) and '/regenerate' not in line]
    assert served and all('N1' in line for line in served)
    for path in (GUIDE, 'docs/tasks.md', 'docs/architecture.md', 'src/smi_review/AGENTS.md'):
        assert re.search(r'`/inbox`[^\n]*\bN1\b|\bN1\b[^\n]*`/inbox`', text_of(path)), path


def orders_by_method(content: str) -> list[str]:
    """The sentences that put the notifications of one method after those of another one."""
    return [sentence for sentence in re.split(r'(?<=[.!?])\s+', ' '.join(content.split()))
            if re.search(r'after the (?:volume|semantic|engagement)[^.]*notifications', sentence, re.I)]


def test_no_active_document_states_an_inbox_order_by_method():
    """AC13: N1 has one list, newest first. The seven files are the monitoring guide and the files of E233."""
    documents = {path: text_of(path) for path in active(git('ls-files')) if (ROOT / path).is_file()}
    assert set(documents) >= {'docs/monitoring.md', REVIEW, 'docs/tasks.md', GUIDE, 'docs/architecture.md', DEVELOPMENT, 'src/smi_review/AGENTS.md'}
    assert [(path, sentence) for path, content in documents.items() for sentence in orders_by_method(content)] == []
    for label in ('X engagement alert', 'Semantic shift X alert'):
        assert re.search(rf'The inbox N1 \(`/inbox`\) lists these alerts by time in its one list, with the label "{label}"\.', documents['docs/monitoring.md']), label


def test_control_a_sentence_of_the_base_is_found():
    """The two old sentences come from the base commit, where the inbox had this order."""
    found = orders_by_method(git('show', f'{BASE}:docs/monitoring.md'))
    assert len(found) == 2
    assert 'The inbox lists these notifications after the volume and the semantic notifications' in found[0]
    assert 'The inbox lists these notifications after the engagement notifications' in found[1]


def test_the_guide_states_the_three_limits_in_one_sentence_each():
    guide = section(GUIDE, '### 2.5 Inbox and email notifications')
    found = re.split(r'(?<=[.!?])\s+', guide)
    for words in (('clock of its owner', 'database time', 'across the frontier'), ('refused login', 'each turn', '`max_attempts`', 'disable the channel'),
                  ('Without the component `notifications`', 'no email leaves')):
        assert len([sentence for sentence in found if all(word in sentence for word in words)]) == 1, words


EVENT_PORTS = '`event_refs(actor, before=None, limit=...)`'
STATED = {
    'docs/costs.md': 'The email channel (S29) starts no cost operation.', 'docs/knowledge.md': 'can send a source-free message about a completion',
    'docs/roadmap.md': '**Email channel delivery — unverified**', 'docs/functional-requirements.md': 'an optional source-free email channel that a person activates (S29)',
    'docs/monitoring.md': 'The notifications are local records.', 'src/smi_monitoring/AGENTS.md': 'S29: `alert_events.py` holds the shared part of the two event ports',
    'src/smi_monitoring/alerts/AGENTS.md': EVENT_PORTS, 'src/smi_monitoring/engagement/AGENTS.md': EVENT_PORTS, 'src/smi_monitoring/semantic/AGENTS.md': EVENT_PORTS,
    'src/smi_monitoring/semantic/shift/AGENTS.md': EVENT_PORTS, 'src/smi_tasks/notifications/AGENTS.md': EVENT_PORTS,
    'src/smi_review/AGENTS.md': '`inbox_reads` (S29) serves the inbox screen N1', 'src/smi_review/configuration/AGENTS.md': 'S29 adds the optional table `[notifications.email]`',
    'src/smi_review/static/client/AGENTS.md': 'its view opens with `leaseSourceFree: true`',
    'src/smi_runtime/AGENTS.md': 'S29: the component `notifications` calls `sync`, `run_due` and `purge`', REVIEW: 'N1 keeps the last channel values until the maximum display age ends',
}


def test_each_changed_document_states_its_s29_fact():
    for path, sentence in STATED.items():
        assert text_of(path).count(sentence) >= 1, path
        assert sentence not in git('show', f'{BASE}:{path}'), path


def test_the_checklist_section_has_at_most_six_cases_and_is_no_build_gate():
    checklist = section('docs/client-review-checklist.md', '## S29 inbox and email (N1)')
    assert 1 <= len(re.findall(r'^\d+\. ', checklist, re.M)) <= 6 and 'not a build gate' in checklist


# --- E162 -------------------------------------------------------------------------------------

# Each S29 sentence with "never", "every", "always" or "one email", by file and first 60 characters. A person read each one against
# AC6, AC9 and AC10. A new such sentence fails this test until a person reads it and adds it here.
E162_SENTENCES = [
    ('docs/development.md', 'When present, every key is required and has no default: `aut'),  # the keys of `[runtime]`; S29 adds one component name
    ('src/smi_review/AGENTS.md', '`ReviewApp` gets the channel settings, `notification_operato'),  # the credential stays with the runtime (AC4)
]


def test_e162_each_strong_sentence_of_s29_is_in_the_read_list():
    added = {}
    for path in active(git('ls-files')) + [ADR]:
        if (ROOT / path).is_file():
            lines = git('diff', '-U0', BASE, '--', path).splitlines()
            added[path] = '\n'.join(line[1:] for line in lines if line.startswith('+') and not line.startswith('+++'))
    before = {sentence for path in added for sentence in re.split(r'(?<=[.!?])\s+', '\n'.join(
        line[1:] for line in git('diff', '-U0', BASE, '--', path).splitlines() if line.startswith('-') and not line.startswith('---')))}
    found = []
    for path, text in added.items():
        for sentence in re.split(r'(?<=[.!?])\s+', text):
            if sentence in before:  # the sentence moved with its line and has no S29 change
                continue
            if re.search(r'\b(?:never|every|always|one email)\b', sentence, re.I):
                found.append((path, sentence.strip()[:60]))
            if re.search(r'exactly[ -]once', sentence, re.I):
                assert re.search(r'\b(?:not|no)\b', sentence), (path, sentence)
    assert sorted(found) == sorted(E162_SENTENCES)


# --- E232, E171 ------------------------------------------------------------------------------

def test_e232_each_registered_literal_of_the_new_client_modules_has_one_used_entry():
    modules = {f'{scan.CLIENT}/{name}' for name in ('inbox-form.mjs', 'inbox.mjs', 'inbox-display.mjs')}
    hits = {(finding.path, finding.text.split("'")[1]) for finding in scan.client_literals(ROOT, []) if finding.path in modules}
    entries = tomllib.loads(text_of('tools/registry_literal_exceptions.toml'))['exception']
    new = [(entry['file'], entry['literal']) for entry in entries if 'S29' in entry['reason']]
    assert len(new) == len(set(new)) and set(new) == hits
    base = tomllib.loads(git('show', f'{BASE}:tools/registry_literal_exceptions.toml'))['exception']
    assert [entry for entry in entries if 'S29' not in entry['reason']] == base


def test_e171_an_s29_test_reads_the_system_time_only_with_the_marker():
    """The event times come from database time. `datetime.now` and `time.time` in an S29 test need the marker `clock_sensitive`."""
    for path in sorted((ROOT / 'tests').glob('test_s29_*.py')) + [ROOT / 'tests/s29_support.py']:
        for node in ast.parse(path.read_text(encoding='utf-8')).body:
            source = ast.unparse(node)
            if re.search(r'\b(?:datetime\.now|datetime\.utcnow|date\.today|time\.time)\(', source):
                # A test that puts its own wrong clock into the product proves that the product does not read it.
                assert 'clock_sensitive' in source or 'def now(cls' in source, (path.name, getattr(node, 'name', None))
    assert git('diff', '--name-only', BASE, '--', 'tests/conftest.py') == ''


# --- E161 -------------------------------------------------------------------------------------

def test_e161_the_documented_steps_give_the_stated_results(stack, tmp_path):
    """Run the numbered steps of the guide one time, in the mode `simulated`, with the configuration text of the guide."""
    guide = section(GUIDE, '#### Try the channel in the simulated mode')
    stated = re.findall(r'^\d+\. .*?Result: `([a-z_]+)`', guide, re.M)
    configured = tomllib.loads(re.search(r'```toml\n(.*?)```', guide, re.S)[1])
    db = stack[0]
    finished_task(stack, tmp_path)
    smi_notifications.migrate(db)
    configured['database'] = {'schema': db.schema}
    built = compose(PilotConfig.from_document(configured, base=tmp_path), environ={}, dsn=db.dsn)
    app, runtime = built.app, built.runtime()
    runtime.migrate()
    runtime.start()

    def tick():
        assert runtime.tick(RUNTIME)['components']['notifications']['state'] == 'healthy'

    def channel_after(action=None):
        state = read(app, '/notifications/channel')['data']
        if action is None:
            return state['state']
        payload = {'action': action, 'configuration_digest': state['configuration_digest'], 'expected_version': state['version'] or 0}
        assert command(app, '/notifications/channel', payload)[0] == 200, payload
        return channel_after()

    def newer(seconds):
        """A time after the frontier in database time. The producer of the column is `OfflineTaskWorker`."""
        return rows(db, 'SELECT max(frontier_at) AS at FROM notification_preferences')[0]['at'] + timedelta(seconds=seconds)

    def email():
        """The delivery of the newest event."""
        return read(app, f"/inbox/{listed(app)[0]['event_id']}")['data']['deliveries'][-1]

    results = [channel_after(), channel_after('activate')]
    sql(db, 'UPDATE task_completion_events SET created_at=%s', newer(1))
    tick()
    results.append(email()['state'])
    assert email()['attempts'][-1]['simulated'] is True
    seed_completions(db, 1, first=newer(2))
    assert command(app, f"/inbox/{listed(app)[0]['event_id']}/attention", {'state': 'read'})[0] == 200
    results.append(email()['state'])
    channel_after('disable')
    results.append(email()['state'])
    channel_after('activate')
    status, body = command(app, f"/notifications/deliveries/{email()['delivery_id']}/reissue", {})
    assert status == 200, body
    results.append(body['data']['status'])
    tick()
    results.append(email()['state'])
    runtime.stop()
    assert results == stated == ['not_activated', 'active', 'accepted', 'waiting', 'cancelled', 'recorded', 'accepted']
