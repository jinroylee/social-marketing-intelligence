"""S22 AC16 and AC17: the documents state the installed M2 behavior, and their steps run (rows E35-E40)."""

import inspect
import json
import re
import runpy
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Any

from decisions_support import served
from s22_support import OPERATOR, forbidden_ports, promotion_case, volume_case
from smi_ingestion.evidence import EvidenceStore
from smi_monitoring.context import store as context_store
from smi_monitoring.promotion import MonitoringPromotion
from smi_review.app import MONITORING_ADDRESS
from smi_review.investigation_reads import M2_REASONS, MAX_SELECTION, InvestigationReads
from test_s19_live_volume import review_app
from test_s20_docs import bash_lines, read, section, table_routes

ROOT = Path(__file__).parents[1]
REVIEW, GUIDE, CHECKLIST = 'docs/local-review.md', 'docs/user-guide.md', 'docs/client-review-checklist.md'
M2_HEADING = '## Alert investigation and promotion (M2)'
BASE = '1ca76ac785fa34728de4768471ac0b3a241f5586'
READS = {'IR1': 'GET /api/v1/monitoring/alerts/{method}/{alert_id}/investigations',
         'IR2': 'GET /api/v1/monitoring/alert-investigations/{investigation_id}',
         'IR3': 'GET /api/v1/monitoring/windows/{window_id}/promotions',
         'IR4': 'GET /api/v1/monitoring/promotions/{promotion_id}'}
COMMANDS = {'IC1': 'POST /api/v1/monitoring/alerts/{method}/{alert_id}/investigations',
            'IC2': 'POST /api/v1/monitoring/windows/{window_id}/promotions'}
ADDRESSES = ['GET /monitoring/windows/{id}', 'GET /monitoring/alerts/{id}', 'GET /monitoring/semantic-alerts/{id}',
             'GET /monitoring/semantic-shift-alerts/{id}', 'GET /monitoring/alert-investigations/{id}', 'GET /monitoring/promotions/{id}']
RETIRED = ['POST /monitoring/windows/{id}/promote', 'POST /monitoring/alerts/{id}/investigations',
           'POST /monitoring/semantic-alerts/{id}/investigations']
# AC16: the documents that describe M2, and the four AGENTS.md files of "Interfaces touched".
DOCS = ('docs/local-review.md', 'docs/monitoring.md', 'docs/knowledge.md', 'docs/implementation-spec.md', 'docs/architecture.md',
        'docs/data-model.md', 'docs/user-guide.md', 'docs/roadmap.md', 'docs/client-review-checklist.md', 'implementation-roadmap/traceability.md')
AGENTS = ('src/smi_review/AGENTS.md', 'src/smi_review/static/client/AGENTS.md', 'src/smi_monitoring/context/AGENTS.md',
          'src/smi_monitoring/promotion/AGENTS.md')


def subsection(heading):
    return section(REVIEW, M2_HEADING).split(f'### {heading}\n', 1)[1].split('\n### ', 1)[0]


def changed_sections():
    """The sections that S22 changes: the bounds of E40 apply to each sentence in them."""
    return [section(REVIEW, M2_HEADING), section(REVIEW, '## Existing-KB alert investigations'), section(REVIEW, '## Selected monitoring promotion'),
            section('docs/monitoring.md', '## Existing-KB alert investigations'), section('docs/monitoring.md', '## Selected recent evidence promotion'),
            section(GUIDE, '## 18. Investigate alerts and promote selected captures'), section(CHECKLIST, '## S22 investigation and promotion (M2)')]


def git(*arguments):
    return subprocess.run([shutil.which('git') or 'git', *arguments], cwd=ROOT, capture_output=True, text=True, check=True).stdout


# --- E35 --------------------------------------------------------------------------------------

def test_e35_the_route_tables_list_the_reads_the_commands_the_addresses_and_the_retired_forms():
    stub: Any = object()
    routes = InvestigationReads(stub, stub, stub, lambda: OPERATOR, monitoring_operator=False).routes()
    assert len(routes) == 6 and 'serves the six routes below' in section(REVIEW, M2_HEADING)
    assert table_routes(subsection('M2 reads')) == list(READS.values())
    assert table_routes(subsection('M2 commands')) == list(COMMANDS.values())
    for name, route in {**READS, **COMMANDS}.items():
        assert f'| `{route}` ({name}) |' in section(REVIEW, M2_HEADING), name
    assert table_routes(subsection('M2 screen')) == ADDRESSES
    for address in ADDRESSES:
        assert MONITORING_ADDRESS.fullmatch(address.split(' ', 1)[1].replace('{id}', 'x')), address
    assert table_routes(subsection('Monitoring routes retired by S22')) == RETIRED
    others = [route for route in table_routes(read(REVIEW).replace(subsection('Monitoring routes retired by S22'), '')) if route in RETIRED]
    assert others == []


# --- E36 --------------------------------------------------------------------------------------

def test_e36_each_count_in_the_documents_equals_the_code():
    assert len(M2_REASONS) == 17 and f'`M2_REASONS` ({len(M2_REASONS)} codes)' in subsection('M2 reasons')
    listed = re.findall(r'`([a-z_0-9-]+)`', '\n'.join(line for line in subsection('M2 reasons').splitlines() if line.startswith('- ')))
    kinds = {'not_found', 'conflict', 'invalid_request', 'configuration_required', 'new-human-request', 'operator-reconciliation'}
    assert [code for code in listed if code not in kinds] == list(M2_REASONS)
    for path in (*DOCS, *AGENTS):
        for found in re.findall(r'`M2_REASONS` \((\d+) codes\)', read(path)):
            assert int(found) == len(M2_REASONS), path
    # 20 captures and 20 KB members.
    assert MAX_SELECTION == 20 and '1–20 different canonical capture IDs' in subsection('M2 commands')
    assert 'QueryScope(text=window' in inspect.getsource(context_store.AlertInvestigations.save) and 'limit=20)' in inspect.getsource(context_store.AlertInvestigations.save)
    assert 'one KB query result of at most 20 members' in subsection('M2 commands') and '**20 selected support bundles**' in read('docs/monitoring.md')
    # 5,000 investigations and 5,000 promotions for each workspace.
    assert context_store.MAX_INVESTIGATIONS == 5000 and 'require(count < 5000, ' in inspect.getsource(MonitoringPromotion.promote_with_disposition)
    for phrase in ('the limit of 5,000 investigations for each workspace', 'the limit of 5,000 promotions for each workspace'):
        assert phrase in subsection('M2 commands'), phrase
    for phrase in ('at most **5,000 investigations per workspace**', 'at most **5,000 promotion requests per workspace**'):
        assert phrase in read('docs/monitoring.md'), phrase
    for path in (*DOCS, *AGENTS):
        for found in re.findall(r'([\d,]+) (?:investigations|promotions|promotion requests) (?:for each|per) workspace', read(path)):
            assert found == '5,000', path
    # 104 installed tables (S23 and S27 add three each): S22 adds no table.
    installed = {name.lower() for path in (ROOT / 'src').rglob('*.sql')
                 for name in re.findall(r'CREATE TABLE(?: IF NOT EXISTS)?\s+(\w+)', path.read_text(encoding='utf-8'), re.I)}
    assert len(installed) == 114 and 'all 114 installed tables' in read('docs/data-model.md') and 'S22 adds no table' in read('docs/architecture.md')


# --- E37 --------------------------------------------------------------------------------------

def test_e37_no_active_sentence_says_that_the_retired_pages_exist():
    found = git('grep', '-n', '-i', '-e', 'stay in English', '-e', 'kept alert page', '-e', 'kept window page', '-e', 'until S22', '--', 'docs', 'implementation-roadmap')
    lines = found.splitlines()
    # The heading of the snapshot pages and the S10 locale notice stay; neither names a retired monitoring page.
    assert len(lines) == 2 and all(not re.search(r'window|alert|promotion|kept', line.split(':', 2)[2], re.I) for line in lines), lines
    assert table_routes(section(REVIEW, '## Monitoring workspace and the M1 screen').split('### Monitoring pages that stay in English\n', 1)[1].split('\n### ', 1)[0]) == [
        '/investigations', '/investigations/{id}', '/insights/{id}']
    assert 'The M1 screen and the M2 window view label the publication' in read(GUIDE)
    assert 'The alert view of [M2](#alert-investigation-and-promotion-m2) links to the topic view of its alert' in read(REVIEW)


# --- E38 --------------------------------------------------------------------------------------

def guide_blocks():
    """The two Python blocks of section 18; the section has no shell step."""
    text = section(GUIDE, '## 18. Investigate alerts and promote selected captures')
    blocks = re.findall(r'```python\n(.*?)```', text, re.S)
    assert len(blocks) == 2 and not bash_lines(text)
    return blocks


def run_step(path: Path, code: str, namespace: dict[str, Any]) -> dict[str, Any]:
    """Run one guide step as a script outside the repository, with the names of the earlier guide sections; return its globals."""
    path.write_text(code, encoding='utf-8')
    return runpy.run_path(str(path), init_globals=namespace)


def test_e38_the_code_step_of_user_guide_18_1_runs_as_written(stack, tmp_path, monkeypatch, capsys):
    before = git('status', '--porcelain')
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    with forbidden_ports(monkeypatch):
        # The guide text as written; only the alert ID placeholder changes.
        namespace = run_step(tmp_path / 'step_18_1.py', guide_blocks()[0].replace('"ALERT_ID"', repr(alert['alert_id'])),
                             {'recent': m2.recent, 'human': OPERATOR})
    context = namespace['context']
    # "Record investigation_id, the original alert, window and capture IDs, and the exact knowledge-query result_id."
    assert (context['alert_kind'], context['alert_id']) == ('quantitative', alert['alert_id']) and context['investigation_id']
    assert {dependency['window_id'] for dependency in context['recent_dependencies']} == {detection, baseline}
    assert all(dependency['observation_ids'] for dependency in context['recent_dependencies']) and context['knowledge_context']['result_id']
    # "An empty KB context is an explicit unresolved gap."
    assert context['gaps'] == ['existing_kb_context_missing'] and context['explanation']['finding'] == context_store.FINDING_NONE
    # "To reopen, ... call contexts.read(id, human)."
    reopened = namespace['contexts'].read(context['investigation_id'], OPERATOR)
    keys = ('investigation_id', 'recent_dependencies', 'explanation', 'gaps')
    assert {key: reopened[key] for key in keys} == {key: context[key] for key in keys}
    assert reopened['knowledge_context']['result_id'] == context['knowledge_context']['result_id']
    assert context['investigation_id'] in capsys.readouterr().out
    assert git('status', '--porcelain') == before


def test_e38_the_code_step_of_user_guide_18_2_runs_as_written(stack, tmp_path, monkeypatch, capsys):
    before = git('status', '--porcelain')
    m2, window = promotion_case(stack, tmp_path)
    with forbidden_ports(monkeypatch):
        namespace = run_step(tmp_path / 'step_18_2.py', guide_blocks()[1], {'current_recent': m2.recent, 'current_window': window, 'db': stack[0],
                                                                         'evidence_root': tmp_path / 'guide-evidence', 'human': OPERATOR})
    saved = namespace['saved_promotion']
    # "Record promotion_id and the exact links of each item to the monitoring and source run, the observation and the publication."
    [item] = saved['items']
    assert saved['promotion_id'] and saved['status'] == 'published' and item['state'] == 'published'
    assert item['monitoring_observation_id'] == window['observations'][0]['observation_id']
    assert all(item[key] for key in ('run_id', 'observation_id', 'publication_id'))
    # "Retries keep the exact receipt."
    again = MonitoringPromotion(m2.recent, EvidenceStore(stack[0], tmp_path / 'guide-evidence')).promote(
        window['window_id'], (item['monitoring_observation_id'],), OPERATOR, request_id='guide-promotion-1')
    assert again == saved
    assert saved['promotion_id'] in capsys.readouterr().out
    assert git('status', '--porcelain') == before


def test_the_m2_reads_of_local_review_run_as_written(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    lines = bash_lines(section(REVIEW, M2_HEADING))
    prefix = 'http://127.0.0.1:8765'
    assert len(lines) == 2
    with served(review_app(stack, m2.recent)) as client:
        answers = []
        for line in lines:
            words = shlex.split(line)
            assert words[:2] == ['curl', '-s'] and len(words) == 3 and words[2].startswith(prefix)
            url = words[2].replace(prefix, client.url).replace('ALERT_ID', alert['alert_id']).replace('WINDOW_ID', detection)
            process = subprocess.run([shutil.which('curl') or 'curl', '-s', url], capture_output=True, text=True, timeout=30, check=True)
            answers.append(json.loads(process.stdout))
    investigations, promotions = (answer['data'] for answer in answers)
    assert (investigations['alert']['alert_id'], investigations['investigation_count'], investigations['next_cursor']) == (alert['alert_id'], 0, None)
    assert answers[0]['allowed_actions'] == ['investigate_alert']
    assert (promotions['window_id'], promotions['promotion_count'], promotions['promotions']) == (detection, 0, [])


# --- E39, AC17 --------------------------------------------------------------------------------

def test_e39_the_m2_checklist_is_not_run_and_each_step_names_one_existing_node_test():
    text = section(CHECKLIST, '## S22 investigation and promotion (M2)')
    assert text.strip().startswith('State: not run.') and 'They are not a build gate' in text and 'S25/S35' in text
    steps = re.findall(r'^(\d+)\. (.+)$', text, re.M)
    assert len(steps) >= 10 and [int(number) for number, _ in steps] == list(range(1, len(steps) + 1))
    for number, step in steps:
        proof = re.search(r'Expected: .+ Proof: `([^`]+)` \(`([a-z-]+\.test\.mjs)`\)\.$', step)
        assert proof, number
        names = re.findall(r"^test\('([^']+)'", read(f'tests/client/{proof[2]}'), re.M)
        assert sum(name.startswith(proof[1]) for name in names) == 1, number
    assert 'S20/S21/S22/S26' in read(CHECKLIST)


# --- E40 --------------------------------------------------------------------------------------

def test_e40_each_permanent_withhold_names_a_read_that_found_lost_support():
    sentences = [sentence for text in changed_sections() for sentence in re.split(r'(?<=[.!?])\s+', text)]
    withheld = [sentence for sentence in sentences if re.search(r'\bpermanent', sentence, re.I) and re.search(r'withh|explanation', sentence, re.I)]
    assert withheld
    for sentence in withheld:
        assert re.search(r'\bread\b', sentence) and re.search(r'\blos[st]\b|\bloss\b', sentence), sentence
    for unbounded in ('loss of any', 'any necessary dependency', 'every dependency', 'all dependencies', 'every copy', 'all copies', 'every retry',
                      'all retries', 'never withheld', 'kept window', 'kept alert'):
        assert all(unbounded not in text for text in changed_sections()), unbounded
    for bounded in ('Damage alone does not set it', 'Damage is not lost support.', 'stores no flag'):
        assert any(bounded in text for text in changed_sections()), bounded


# The two insertions of S23 in docs/development.md (S23-D9): each pair is (current text, S22 base text).
S23_DEVELOPMENT_INSERTIONS = (
    ('`minimum_counterposition_posts`. Optional `engagement` with exactly the ten keys of the [engagement definition](monitoring.md#matched-age-native-engagement), '
     'each necessary; a bad key gives `invalid_engagement_definition`. Without `engagement`, the configuration digest does not change. The existing',
     '`minimum_counterposition_posts`. The existing'),
    ('`volume`, `engagement`, `maintenance`; `engagement` needs the table `monitoring.engagement`, else `engagement_definition_unconfigured`)',
     '`volume`, `maintenance`)'))
# The S24 insertion of the optional `semantic_shift` table in the `monitoring` row of the same document (S24-D6), in the same form.
S24_DEVELOPMENT_INSERTIONS = (
    ('Without `engagement`, the configuration digest does not change. Optional `semantic_shift` with exactly the four keys `minimum_resolved_posts`, '
     '`maximum_unresolved_percent`, `minimum_change_points` and `maximum_language_difference_points` of the '
     '[shift definition](monitoring.md#provisional-semantic-shift-with-a-baseline), each necessary; a bad key gives `invalid_semantic_shift_definition`. '
     'Without `semantic_shift`, the configuration digest does not change. The existing',
     'Without `engagement`, the configuration digest does not change. The existing'),)
# The S24 paragraph of `src/smi_monitoring/semantic/AGENTS.md` (S24-D6): the file equals the S22 base without it.
S24_SEMANTIC_AGENTS_PARAGRAPH = (
    '\nS24 adds the sibling owner `shift/` (`SemanticShift`): the provisional semantic shift method with a comparable baseline. It calls '
    '`window_limitations` of `method.py` and `model_refusal` and `refusal_status` of `store.py` and copies none; it uses the controversy sets '
    '`CONTROVERSY_STATUSES` and `CONTROVERSY_REASONS`, and its two version literals are `SHIFT_METHOD_VERSION` and `SHIFT_LIVE_PAGE_VERSION` in '
    '`codes.py`. This owner keeps its method, tables, rows and model input unchanged. Read [the shift guidance](shift/AGENTS.md).\n')
# The S24 amendment of `docs/adr/0021-pinned-local-alert-context.md` (S24-D8, T23): the file equals the S22 base without it.
S24_ADR_0021_AMENDMENT = (
    '\nAmendment (S24, semantic shift): S24 adds the third retained alert method. An alert investigation now composes one of three '
    'retained alert methods: volume, controversy and semantic shift. A semantic shift alert uses the same bounded literal query, the same '
    'pinned dependencies and the same lifecycle rules. See [ADR 0029](0029-jointly-coded-semantic-shift.md).\n')
# The S29 changes of the same document (AC21, S29-D2), in the same form: the operator flag, the email route, the runtime component,
# the row of the `notifications` table and the section with its keys.
S29_DEVELOPMENT_CHANGES = (
    ('`notification_operator = false` (S29: the email channel commands; the flag `--notification-operator` sets it, and the key joins the digest only when it is true), ', ''),
    ('| `routes.email` | The email route (S29). An enabled route needs the table `[notifications.email]`, else readiness reports `email_configuration_required`. The mode `provider` also needs `credential_env` and `operation_authorized = true`. The mode `simulated` opens no connection. `source_use_authorized` and `fixture` have no effect. A `scope_id` gives `email_cost_accounting_uninstalled` |',
     '| `routes.email` | Only the classification and an optional secret reference. Readiness reports `email_transport_uninstalled`. S02 sends no email |'),
    ('`engagement`, `notifications`, `maintenance`; `engagement` needs', '`engagement`, `maintenance`; `engagement` needs'),
    ('| `notifications` | Optional. Only the table `[notifications.email]`, with exactly the 15 keys of the [email channel](#email-channel-keys), each necessary |\n', ''),
    ("### Email channel keys\n\nThe optional table `[notifications.email]` configures the email channel (S29). A present table needs each key, and no key has a default. The seven operational keys are an operator value: the product gives no recommended number. The [operator guide](user-guide.md#25-inbox-and-email-notifications) gives the activation steps.\n\n| Key of `[notifications.email]` | Rule |\n| --- | --- |\n| `sender` | One ASCII address `local@domain`, at most 254 characters |\n| `recipient` | One ASCII address, with the same rule |\n| `link_base` | `http://127.0.0.1:<port>`, `http://localhost:<port>`, `http://[::1]:<port>` or `https://<host>` with an optional port; no path and no slash at the end |\n| `language` | `en` or `ko`, the language of the email |\n| `host` | One ASCII host name or IP address of the mail server, with no scheme |\n| `port` | 1–65535 |\n| `security` | `starttls` or `implicit_tls` |\n| `username` | 1–254 printable ASCII characters, with no space at the start or end |\n| `timeout_seconds` | operator value, 1–300: the longest time of one submission |\n| `max_attempts` | operator value, 1–10: attempts of one delivery |\n| `retry_base_seconds` | operator value, 1–86400: the wait after the first attempt; it doubles after each attempt |\n| `retry_max_seconds` | operator value, `retry_base_seconds`–604800: the longest wait |\n| `max_reissues` | operator value, 0–10: how many times a person can send the email of one event again |\n| `batch_size` | operator value, 1–100: attempts in one turn, and the row limit of the registration and of the deletion |\n| `retention_days` | operator value, 1–3650: how long the attempt details of an ended delivery stay |\n\nAn absent key, or a text that breaks its rule, stops loading with `ConfigurationError('invalid_notification_configuration', 'notifications.email.<key>')`. An integer outside its range stops loading with `invalid_bound`. An unknown key stops loading with `unknown_key`. The error names the key and holds no value. The document joins the configuration digest only when the table is present.\n\nThe credential is the value of `routes.email.credential_env`. It is not in the document, a digest, a table, a log or a response. The review application gets only the fact that a credential is present. A `scope_id` on `routes.email` blocks the channel, because cost accounting for email is not installed.\n\n", ''))
# The S29 paragraph of `alerts/AGENTS.md` and of `semantic/AGENTS.md` (S29-D6): each file equals its base without it.
S29_PORTS_PARAGRAPH = (
    '\n'
    'S29 adds the two event ports `event_refs(actor, before=None, limit=...)` and `event_item(event_id, actor)` for the inbox. They call the shared '
    'functions of `../alert_events.py`; `event_refs` reads identity and time only, and `event_item` reads the assessment of the alert at one moment of the '
    'recent owner. The detection, the rows and `notifications(actor)` of this owner stay unchanged.'
    '\n')
# The two texts that S27 changes in the row `runtime.maintenance` of the same document (I1), in the same form.
S27_DEVELOPMENT_CHANGES = (('Each of the four maintenance stages has', 'Each of the three maintenance stages has'),
                           ('up to 4 × `max_items` items', 'up to 3 × `max_items` items'))
# The two texts that S28 changes in the rows `routes.brightdata_profile` and `offline.supplementation` of the same document (AC16), in the same form.
S28_DEVELOPMENT_CHANGES = (
    ('and to the approved detail step of tasks (each installed kind).', 'and to the approved nickname supplementation of tasks.'),
    ('`field` is `nickname`, `profile_metrics` or `post_history` (S28). The two last values need `version = "supplementary-detail-v1"` and `route = "brightdata-tiktok-detail"`. Without this version, loading stops with `invalid_supplementation_policy`. With this version and another route, loading continues, but the kind and the route are not an installed pair, so the detail step makes no request |',
     'Owner validation keeps the scope to nicknames only |'))

# The four texts that M2 changes in the same document (M2-G-C7): the model name and the endpoint from the environment, in the same form.
M2_DEVELOPMENT_CHANGES = (
    ('Provider configuration with a model name in the file uses the supported snapshot, weights, basis and bounds that [costs](costs.md#responses-token-measurement-and-provider-provenance) describes. For another model, use [the model name from the environment](#model-name-and-endpoint-from-the-environment).',
     'Provider configuration uses the exact supported snapshot, weights, basis and bounds that [costs](costs.md#responses-token-measurement-and-provider-provenance) describes. Configuration cannot make it broader.'),
    ('except `execution_mode` (its value comes from `mode`), `endpoint` and `model_contract`. The optional keys `model_env` and `endpoint_env` name [environment variables](#model-name-and-endpoint-from-the-environment). For enabled fixture',
     'except `execution_mode`, which comes from `mode`. For enabled fixture'),
    ('`routes.model.credential_env = "LLM_API_KEY"`',
     '`routes.model.credential_env = "OPENAI_API_KEY"`'),
    (
        '### Model name and endpoint from the environment\n'
        '\n'
        '`[routes.model]` in the mode `provider` accepts two optional keys: `model_env` for the model name and `endpoint_env` for the address of the API. As with `credential_env`, each value is the name of an environment variable. The product reads only the variables that the file names. This example uses the three names of the [operator guide](user-guide.md#change-the-model-and-the-endpoint):\n'
        '\n'
        '```toml\n'
        'version = 1\n'
        '\n'
        '[database]\n'
        'url_env = "SMI_DATABASE_URL"\n'
        '\n'
        '[routes.model]\n'
        'mode = "provider"\n'
        'enabled = true\n'
        'credential_env = "LLM_API_KEY"\n'
        'model_env = "LLM_MODEL"\n'
        'endpoint_env = "LLM_ENDPOINT"\n'
        '\n'
        '[routes.model.contract]\n'
        'scope_id = "pilot-model"\n'
        'rate_version = "operator-rates-v1"\n'
        'input_weight = "1"\n'
        'cached_weight = "0.5"\n'
        'cache_write_weight = "1"\n'
        'output_weight = "2"\n'
        'max_input_tokens = 272000\n'
        'max_output_tokens = 10000\n'
        'max_request_bytes = 1000000\n'
        'max_response_bytes = 1000000\n'
        'timeout_seconds = 30\n'
        'measurement_policy = "verified-model-context-v1"\n'
        '```\n'
        '\n'
        'The weights are synthetic. Replace them with the values of your provider. With `model_env = "LLM_MODEL"`, the contract table has exactly these 12 keys:\n'
        '\n'
        '| Key | Accepted value |\n'
        '| --- | --- |\n'
        '| `scope_id`, `rate_version` | Text of 1 to 200 characters |\n'
        '| `input_weight`, `cached_weight`, `cache_write_weight`, `output_weight` | A decimal number above 0 and at most 1,000 |\n'
        '| `max_input_tokens` | 1 to 1,000,000 |\n'
        '| `max_output_tokens` | 1 to 10,000 |\n'
        '| `max_request_bytes`, `max_response_bytes` | 1 to 1,000,000 |\n'
        '| `timeout_seconds` | 1 to 30 |\n'
        '| `measurement_policy` | `verified-model-context-v1` |\n'
        '\n'
        'The table then has no `model`, no `model_version` and no `model_contract_version`. The model version is the resolved name. The product gives the contract one of two marks:\n'
        '\n'
        '- `verified`: the name, the bounds and the cache-write weight equal the [installed contract](campaigns.md#bounded-natural-language-interpretation).\n'
        '- `operator_declared`: another name or another bound. The product cannot check the bounds and the weights of such a model.\n'
        '\n'
        'With only `endpoint_env = "LLM_ENDPOINT"`, the table keeps the model name of the file and must equal the installed contract.\n'
        '\n'
        'The endpoint is a base address: `https://`, a host name in lowercase, an optional port and a path. It has at most 200 characters. The product adds `/responses` to it. It removes one slash at the end and the port 443. These examples show the rule:\n'
        '\n'
        '| Value of the variable | Result |\n'
        '| --- | --- |\n'
        '| `https://api.openai.com/v1` | Accepted. This is the default endpoint when the file has no `endpoint_env` |\n'
        '| `https://gateway.example.com:8443/openai/v1` | Accepted |\n'
        '| `https://api.openai.com/v1/responses` | Refused, because the product adds the last part |\n'
        '| `https://api.openai.com` | Refused, because it has no path |\n'
        '\n'
        'A model name has 1 to 200 characters from the printable ASCII set, with no space.\n'
        '\n'
        'These codes stop the load of the file. The load reads no variable:\n'
        '\n'
        '| Code | Cause |\n'
        '| --- | --- |\n'
        '| `incompatible_model_source:routes.model` | `model_env` together with a model name or a version in the table |\n'
        '| `model_contract_required:routes.model` | `model_env` without a contract table |\n'
        '| `incompatible_simulation:routes.model` | One of the two keys in the mode `simulated` |\n'
        '| `secret_in_model_setting:routes.model.model_env` or `.endpoint_env` | The key names the variable of a credential or of the database address |\n'
        '\n'
        'These codes stop the start. Each one names the variable and not its value. A disabled route has the same checks:\n'
        '\n'
        '| Code | Cause |\n'
        '| --- | --- |\n'
        '| `missing_model_setting:VARIABLE_NAME` | The variable is absent or empty. No default value replaces it |\n'
        '| `secret_in_model_setting:VARIABLE_NAME` | The value contains the value of a credential or of the database address |\n'
        '| `invalid_model_name:VARIABLE_NAME` | The value is not a model name |\n'
        '| `invalid_model_endpoint:VARIABLE_NAME` | The value is not a base address |\n'
        '\n'
        '`readiness` starts nothing. It lists the same codes in the row of the model route.\n'
        '\n'
        'The start reads the two variables one time. A later change of the environment has an effect only after a new start. The effective digest covers the names of the two variables, the resolved model name and the endpoint. It does not cover the credential. A file without the two keys keeps its digest.\n'
        '\n',
     ''))

# --- AC16 -------------------------------------------------------------------------------------

def test_ac16_each_document_names_m2_and_the_pinned_files_stay():
    link = 'alert-investigation-and-promotion-m2'
    for path in DOCS:
        text = read(path)
        assert 'M2' in text or link in text, path
    for path, names in {
            'src/smi_review/AGENTS.md': ('`investigation_reads` (S22)', '`InvestigationReads`', '`M2_REASONS` (17 codes)', '`m2_fault`', '`window_damaged`'),
            'src/smi_review/static/client/AGENTS.md': ('`investigation-form.mjs`', '`investigation.mjs`', '`investigation-display.mjs`', '`monitoring.window.promoteLink`',
                                                       'Damaged values (S22)', '`monitoring_state_unreadable`'),
            'src/smi_monitoring/context/AGENTS.md': ('`save(', '`alert(moment, kind, alert_id)`', '`page(moment, kind, alert_id, before, limit)`',
                                                     '`record(moment, investigation_id, actor, include_synthetic)`', 'Damaged-window rule', '`window_damaged`'),
            'src/smi_monitoring/promotion/AGENTS.md': ('`promote_with_disposition(', '`page(moment, window_id, before, limit)`', '`record(connection, promotion_id)`',
                                                       'Damaged-window rule', '`window_damaged`', '`quarantined`')}.items():
        text = read(path)
        for name in names:
            assert name in text, (path, name)
        sibling = ROOT / path.replace('AGENTS.md', 'CLAUDE.md')
        assert sibling.is_symlink() and str(sibling.readlink()) == 'AGENTS.md', path
    for name in ('recent_views', 'alert_views', 'semantic_views', 'context_views'):
        assert name not in read('src/smi_review/AGENTS.md'), name
    pinned = ('docs/adr/0022-promoted-source-lifecycle-inheritance.md', 'src/smi_monitoring/recent/AGENTS.md')
    assert git('diff', '--name-only', BASE, '--', *pinned) == ''
    # S24-D8: docs/adr/0021-pinned-local-alert-context.md stays pinned. Only the one S24 amendment may differ.
    adr = read('docs/adr/0021-pinned-local-alert-context.md')
    assert adr.count(S24_ADR_0021_AMENDMENT) == 1
    assert adr.replace(S24_ADR_0021_AMENDMENT, '') == git('show', f'{BASE}:docs/adr/0021-pinned-local-alert-context.md')
    # S29-D6: src/smi_monitoring/alerts/AGENTS.md stays pinned. Only the one S29 paragraph may differ.
    alerts = read('src/smi_monitoring/alerts/AGENTS.md')
    assert alerts.count(S29_PORTS_PARAGRAPH) == 1
    assert alerts.replace(S29_PORTS_PARAGRAPH, '') == git('show', f'{BASE}:src/smi_monitoring/alerts/AGENTS.md')
    # S24-D6, S29-D6: src/smi_monitoring/semantic/AGENTS.md stays pinned. Only the one S24 and the one S29 paragraph may differ.
    semantic = read('src/smi_monitoring/semantic/AGENTS.md')
    assert semantic.count(S24_SEMANTIC_AGENTS_PARAGRAPH) == 1 and semantic.count(S29_PORTS_PARAGRAPH) == 1
    assert semantic.replace(S29_PORTS_PARAGRAPH, '').replace(S24_SEMANTIC_AGENTS_PARAGRAPH, '') == git('show', f'{BASE}:src/smi_monitoring/semantic/AGENTS.md')
    # S23-D9: docs/development.md stays pinned. Only the two S23 insertions of the engagement component and the two S27 texts
    # of the maintenance row, the S29 changes of the email channel, the two S28 texts of the detail kinds and the four M2 texts of the
    # model settings may differ.
    development = read('docs/development.md')
    for inserted, base_text in (*M2_DEVELOPMENT_CHANGES, *S29_DEVELOPMENT_CHANGES, *S24_DEVELOPMENT_INSERTIONS, *S23_DEVELOPMENT_INSERTIONS, *S27_DEVELOPMENT_CHANGES,
                                *S28_DEVELOPMENT_CHANGES):
        assert development.count(inserted) == 1, inserted
        development = development.replace(inserted, base_text)
    assert development == git('show', f'{BASE}:docs/development.md')


# --- S22-R1 C4: the documents state what the screen keeps ------------------------------------------------------------

def test_s22_r1_c4_the_documents_state_what_the_screen_keeps():
    text = read('docs/local-review.md')
    assert 'The screen state holds IDs, codes, flags and numbers only' not in text
    assert 'The screen state holds IDs and codes only, never a source value.' not in text
    for heading in ('## Alert investigation and promotion (M2)', '## Selected monitoring promotion'):
        found = section('docs/local-review.md', heading)
        assert 'command and selection state holds IDs, codes, flags and numbers only' in found
        assert 'applied answers' in found and 'no browser storage' in found
