"""D1 AC1: ``smi-ingest migrate`` is the one setup command. Rows E1 to E11."""

from __future__ import annotations

import ast
import json
import re
import runpy
import shutil
import subprocess
import sys
import uuid

import pytest

from a1_support import loopback
from conftest import DSN
from d1_support import (REVIEW_TABLES, ROOT, UNKNOWN, campaign_workspace, empty_workspace, forms, page_addresses, shape, tables)
from smi_ingestion.support import IngestedEvidence
from smi_review.quality import OperationalReviews
from test_review import request, running

CREATE = re.compile(r'CREATE TABLE(?: IF NOT EXISTS)?\s+(\w+)', re.I)
CONVERSATIONS = {'/conversations', '/conversations/{}', '/conversation-turns/{}'}
# Each page address with an ID, and the saved record of the workspace that gives this ID. None: the workspace has no such record.
SAMPLES = {
    '/assistant-enrichments/{}': None, '/campaigns/{}/dataset-comparison': 'campaign_id', '/campaigns/{}/planning': 'campaign_id',
    '/campaigns/{}/tasks/new': 'campaign_id', '/costs/{}': None, '/inbox/{}': None, '/insights/{}': None, '/investigations/{}': None,
    '/investigations/{}/edit': None, '/knowledge/answers/{}': None, '/knowledge/answers/{}/enrichment/new': None,
    '/knowledge/conversations/{}': None, '/knowledge/graph/{}': None, '/knowledge/publications/{}': 'publication_id',
    '/knowledge/results/{}': 'result_id', '/learning/packets/{}': None, '/monitoring/alert-investigations/{}': None,
    '/monitoring/alerts/{}': None, '/monitoring/assessments/{}': None, '/monitoring/engagement-assessments/{}': None,
    '/monitoring/observations/{}': None, '/monitoring/promotions/{}': None, '/monitoring/semantic-alerts/{}': None,
    '/monitoring/semantic-assessments/{}': None, '/monitoring/semantic-shift-alerts/{}': None,
    '/monitoring/semantic-shift-assessments/{}': None, '/monitoring/topics/{}': None, '/monitoring/windows/{}': None, '/proposals/{}': None,
    '/tasks/{}': None, '/tasks/{}/costs': None, '/tasks/{}/lineage': None,
}
PLAIN = {'/', '/costs', '/inbox', '/investigations', '/investigations/new', '/knowledge/graph', '/knowledge/publications', '/knowledge/questions',
         '/knowledge/search', '/learning', '/monitoring/assessments', '/monitoring/engagement-assessments', '/monitoring/semantic-assessments',
         '/monitoring/semantic-shift-assessments', '/monitoring/topics', '/proposals', '/proposals/new', '/readiness', '/schedules', '/tasks'}


@pytest.fixture
def workspace(tmp_path, capsys):
    with empty_workspace(tmp_path / 'evidence', capsys) as value:
        yield value


@pytest.fixture
def before_d1(monkeypatch):
    """Run the ``migrate`` command without its review step, as the installed command before D1 did."""
    def run(workspace):
        with monkeypatch.context() as patch:
            patch.setattr(OperationalReviews, 'migrate', lambda self: None)
            assert workspace.ok('migrate') == {'status': 'migrated'}
        assert not tables(workspace) & REVIEW_TABLES
    return run


def quality_tool(monkeypatch, capsys, workspace, *args):
    """Run ``tools/operational_quality.py`` on the workspace schema and return its JSON output."""
    monkeypatch.setenv('SMI_DATABASE_URL', DSN)
    monkeypatch.setattr(sys, 'argv', ['operational_quality.py', '--schema', workspace.db.schema, '--actor', 'local-marketer', *args])
    with pytest.raises(SystemExit) as stop:
        runpy.run_path(str(ROOT / 'tools/operational_quality.py'), run_name='__main__')
    assert stop.value.code == 0
    return json.loads(capsys.readouterr().out)


def shortlist(workspace, ids) -> str:
    """Publish the sample with its supported caption interpretations and save one generated current-KB shortlist."""
    app = workspace.app()
    prepared = app.knowledge.read(ids['knowledge_run_id'], app.actor)
    claims = tuple(item['id'] for item in prepared['interpretations'] if item['state'] == 'supported')
    assert claims
    app.publications.publish(IngestedEvidence(workspace.db).select_run(ids['run_id'], app.actor), app.actor, request_id='claims',
                             interpretation_ids=claims)
    saved = app.campaigns.recommend(ids['campaign_id'], ids['brief_id'], app.worker, expected_brief_version=1, expected_shortlist_version=0,
                                    request_id='shortlist')
    assert app.campaigns.read_shortlist(saved['shortlist_id'], app.actor)['selected']
    return saved['shortlist_id']


def test_e1_the_command_installs_the_review_tables_of_an_empty_schema(workspace):
    result = subprocess.run([sys.executable, '-m', 'smi_ingestion', '--dsn', DSN, '--schema', workspace.db.schema, 'migrate'],
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {'status': 'migrated'}
    assert tables(workspace) >= REVIEW_TABLES


def test_e2_the_command_installs_exactly_the_tables_of_the_tracked_sql_files(workspace):
    git = shutil.which('git')
    assert git
    listed = subprocess.run([git, 'ls-files', 'src/*.sql', 'src/**/*.sql'], cwd=ROOT, capture_output=True, text=True, check=True)
    named = {name.lower() for path in listed.stdout.split() for name in CREATE.findall((ROOT / path).read_text(encoding='utf-8'))}
    assert named > REVIEW_TABLES
    workspace.ok('migrate')
    assert tables(workspace) == named


def test_e3_no_page_answers_503_after_the_setup(workspace):
    addresses = page_addresses()
    assert {address for address in addresses if '{}' in address} == set(SAMPLES)
    assert {address for address in addresses if '{}' not in address} == PLAIN
    ids = campaign_workspace(workspace)
    with running(workspace.app()) as url:
        seen = {address: request(url, path=address.format(ids.get(SAMPLES.get(address) or '', UNKNOWN)))[0] for address in sorted(addresses)}
    assert {address: status for address, status in seen.items() if status == 503} == {}
    known = PLAIN | {address for address, name in SAMPLES.items() if name}
    assert {address: seen[address] for address in known} == dict.fromkeys(known, 200)
    assert {seen[address] for address in addresses - known} <= {200, 303, 404}


@pytest.mark.parametrize('change', ["        if path == '/new-page':\n            return None\n", "        if re.fullmatch(r'/new/([^/]+)', path):\n            return None\n"])
def test_e3_a_new_page_address_has_no_sample(tmp_path, change):
    source = (ROOT / 'src/smi_review/app.py').read_text(encoding='utf-8')
    anchor = '    def _get(self, path, query):\n'
    assert source.count(anchor) == 1
    changed = tmp_path / 'app.py'
    changed.write_text(source.replace(anchor, anchor + change), encoding='utf-8')
    assert page_addresses(changed) - set(SAMPLES) - PLAIN in ({'/new-page'}, {'/new/{}'})


@pytest.mark.parametrize('change', ["        if path.startswith('/new'):\n            return None\n", "        if path in ('/new', '/newer'):\n            return None\n"])
def test_e3_a_page_address_in_an_unknown_form_fails(tmp_path, change):
    source = (ROOT / 'src/smi_review/app.py').read_text(encoding='utf-8')
    anchor = '    def _get(self, path, query):\n'
    changed = tmp_path / 'app.py'
    changed.write_text(source.replace(anchor, anchor + change), encoding='utf-8')
    ast.parse(changed.read_text(encoding='utf-8'))
    with pytest.raises(AssertionError, match='unknown use of the page path'):
        page_addresses(changed)


def test_e3_the_address_forms_of_a_pattern():
    assert forms(r'/a/(?:first|second)(?:/[^/]+)?') == ['/a/first', '/a/first/{}', '/a/second', '/a/second/{}']
    assert forms(r'/a/([^/]+)(/edit)?|/d') == ['/a/{}', '/a/{}/edit', '/d']
    for unknown in (r'/a/\d+', '/a/[0-9]+', '/a.', '/a*', '/a{2}', '/(a', '/a)', '/(?P<name>a)', '/a??'):
        with pytest.raises(AssertionError, match='unknown address pattern'):
            forms(unknown)


def api_paths(app, ids):
    """Each registered GET read as ``(pattern with {} segments, concrete path)``."""
    for route in app.api.routes:
        if route.method == 'GET' and not route.post_only:
            name = re.sub(r'\(\?P<\w+>[^)]*\)', '{}', route.pattern)
            yield name, re.sub(r'\(\?P<(\w+)>[^)]*\)', lambda match: ids.get(match[1], UNKNOWN), route.pattern)


def test_e4_no_registered_read_is_unavailable_after_the_setup(workspace):
    ids = campaign_workspace(workspace)
    app = workspace.app()
    paths = dict(api_paths(app, ids))
    assert len(paths) > 40 and set(paths) > CONVERSATIONS and not any('(' in path for path in paths.values())
    with running(app) as url:
        api = loopback(url)
        answers = {name: api.get(path) for name, path in paths.items()}
        assert api.get('/learning/packets')[0] == 200
        assert api.get(f'/learning/campaigns/{ids["campaign_id"]}')[0] == 200
    refused = {name: body['error']['code'] for name, (status, body) in answers.items() if status == 503}
    assert refused == dict.fromkeys(CONVERSATIONS, 'configuration_required')


def test_e5_the_conversation_reads_keep_their_configuration_answer(workspace):
    ids = campaign_workspace(workspace)
    app = workspace.app()
    paths = dict(api_paths(app, ids))
    with running(app) as url:
        api = loopback(url)
        for name in sorted(CONVERSATIONS):
            status, body = api.get(paths[name])
            assert (status, body['error']['code'], body['error']['reason']) == (503, 'configuration_required', 'conversation_persistence_disabled')


def test_e6_lc3_exports_a_packet_after_the_setup(workspace):
    ids = campaign_workspace(workspace)
    result_id = shortlist(workspace, ids)
    with running(workspace.app()) as url:
        api = loopback(url)
        status, body = api.post('/learning/packets', {'request_id': str(uuid.uuid4()),
                                                      'payload': {'result_kind': 'recommendation', 'result_id': result_id}})
        assert status == 200 and body['receipt']['status'] == 'exported', body
        packet_id = body['receipt']['packet_id']
        assert [item['packet_id'] for item in api.get('/learning/packets')[1]['data']['packets']] == [packet_id]
        assert api.get(f'/learning/packets/{packet_id}')[0] == 200
        assert request(url, path=f'/learning/packets/{packet_id}')[0] == 200


def test_e7_the_command_adds_only_the_review_tables_to_an_installed_schema(workspace, monkeypatch):
    with monkeypatch.context() as patch:
        patch.setattr(OperationalReviews, 'migrate', lambda self: None)
        campaign_workspace(workspace)
    others = tables(workspace)
    assert not others & REVIEW_TABLES
    before = shape(workspace, others)
    assert before['rows']['campaigns'] and before['rows']['knowledge_publications']
    workspace.ok('migrate')
    assert tables(workspace) - others == REVIEW_TABLES
    assert shape(workspace, others) == before


def test_e8_the_rows_that_the_quality_tool_made_stay(workspace, monkeypatch, capsys, tmp_path):
    with monkeypatch.context() as patch:
        patch.setattr(OperationalReviews, 'migrate', lambda self: None)
        ids = campaign_workspace(workspace)
        result_id = shortlist(workspace, ids)
    assert not tables(workspace) & REVIEW_TABLES
    packet = quality_tool(monkeypatch, capsys, workspace, 'export', 'recommendation', result_id, '--request-id', 'packet')
    member = packet['membership'][0]
    review = {'reviewer': 'local-marketer', 'attested': True, 'reviewed_at': '2026-10-29T10:00:00+09:00', 'method_version': 'synthetic-review-v1',
              'denominator': len(packet['membership']), 'marketer_usefulness': None,
              'items': [{'item_id': member, 'translation': 'Synthetic translation.', 'label': 'ambiguous', 'ambiguity': None, 'material_error': False,
                         'error': None, 'correction': None, 'translator': {'actor_id': 'synthetic-translator', 'kind': 'human',
                                                                           'method_version': 'synthetic-v1', 'model_version': None}}]}
    path = tmp_path / 'review.json'
    path.write_text(json.dumps(review))
    quality_tool(monkeypatch, capsys, workspace, 'record', packet['packet_id'], str(path), '--request-id', 'review')
    before = shape(workspace, REVIEW_TABLES)
    assert [len(before['rows'][name]) for name in sorted(REVIEW_TABLES)] == [1, 1]
    workspace.ok('migrate')
    assert shape(workspace, REVIEW_TABLES) == before


def test_e9_a_second_run_changes_nothing(workspace):
    campaign_workspace(workspace)
    names = tables(workspace)
    before = shape(workspace, names)
    workspace.ok('migrate')
    assert tables(workspace) == names
    assert shape(workspace, names) == before


def test_e10_the_command_adds_the_absent_review_table(workspace, before_d1, tmp_path, capsys):
    before_d1(workspace)
    statements = (ROOT / 'src/smi_review/quality/schema.sql').read_text(encoding='utf-8').split(';')
    assert 'operational_review_packets' in statements[0] and 'operational_review_records' in statements[1]
    with workspace.db.connect() as connection:
        connection.execute(statements[0])
    packets = shape(workspace, {'operational_review_packets'})
    workspace.ok('migrate')
    assert tables(workspace) >= REVIEW_TABLES
    assert shape(workspace, {'operational_review_packets'}) == packets
    with empty_workspace(tmp_path / 'other', capsys) as complete:
        complete.ok('migrate')
        expected = shape(complete, {'operational_review_records'})
    found = shape(workspace, {'operational_review_records'})
    assert [(item['column_name'], item['data_type']) for item in found['columns']] == [(item['column_name'], item['data_type']) for item in expected['columns']]
    assert found['constraints'] == expected['constraints'] and len(found['indexes']) == len(expected['indexes'])


def test_e11_a_running_server_reads_the_packets_after_the_command(workspace):
    with running(workspace.app()) as url:
        api = loopback(url)
        status, body = api.get('/learning/packets')
        assert (status, body['error']['code']) == (503, 'unavailable')
        workspace.ok('migrate')
        status, body = api.get('/learning/packets')
        assert (status, body['data']['packets']) == (200, [])
