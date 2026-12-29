"""D1 AC2: ``submit-campaign-task`` with a configuration file. Rows E12 to E22, E38 and E39."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import DSN
from d1_support import JSON_MANIFEST, KEYWORD_MANIFEST, ROOT, UNKNOWN, Workspace, empty_workspace, keyword_file
from smi_review.server import main as review_main

SELECTION = '''[offline.selection]
version = "v1"
method = "bounded-recency-engagement-v1"
recency_rule = "published_at_desc"
recency_bucket_days = 7
engagement_rule = "route_primary_metric_desc"
trend_baseline = "none"
unknown_disposition = "after_known"
'''
INCOMPATIBLE = {'status': 'failed', 'code': 'incompatible_route_mode', 'prerequisite': 'routes.brightdata_keyword'}


@pytest.fixture
def workspace(tmp_path, capsys):
    with empty_workspace(tmp_path / 'evidence', capsys) as value:
        yield value


def start(workspace) -> dict:
    """The setup and one campaign with its catalog."""
    workspace.ok('migrate')
    workspace.ok('register-catalog', ROOT / 'examples/catalogs/beauty-v1.json', '--actor', 'local-marketer')
    return workspace.ok('start-campaign', ROOT / 'examples/campaigns/hero-cushion-brief.json', '--actor', 'local-marketer', '--request-id', 'campaign')


def command_c(campaign, request_id='task', manifest: Path | None = JSON_MANIFEST, flag='--offline-manifest') -> list:
    return ['submit-campaign-task', campaign['campaign_id'], '--brief-id', campaign['brief_id'], '--purpose', 'Fill coverage',
            '--request-id', request_id, *([flag, manifest] if manifest else [])]


def task_count(workspace) -> int:
    return workspace.rows('SELECT count(*) AS n FROM acquisition_tasks')[0]['n']


def scope(workspace, task_id) -> dict:
    return workspace.rows('SELECT scope FROM acquisition_tasks WHERE id=%s', task_id)[0]['scope']


@pytest.mark.parametrize('variant', [
    pytest.param({}, id='E12-config-s'),
    pytest.param({'mode': None}, id='E38-no-mode-key'),
    pytest.param({'enabled': False}, id='E14-route-disabled'),
    pytest.param({'mode': 'provider'}, id='E14-provider-route'),
    pytest.param(None, id='E14-no-file'),
])
def test_e12_e14_e38_the_command_admits_the_supplied_references(workspace, tmp_path, variant):
    campaign = start(workspace)
    config = None if variant is None else keyword_file(tmp_path / 'file.toml', **variant)
    text = config.read_text() if config else None
    document = workspace.ok(*command_c(campaign), config=config)
    assert document['status'] == 'accepted'
    assert scope(workspace, document['task_id'])['route'] == 'fixture-json'
    assert (config.read_text() if config else None) == text


def test_e12_the_shipped_process_admits_the_task(workspace, tmp_path):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml')
    result = subprocess.run([sys.executable, '-m', 'smi_ingestion', '--config', str(config), '--dsn', DSN, '--schema', workspace.db.schema,
                             *map(str, command_c(campaign))], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    document = json.loads(result.stdout)
    assert document['status'] == 'accepted' and scope(workspace, document['task_id'])['route'] == 'fixture-json'


@pytest.mark.parametrize('with_file', [True, False])
def test_e13_the_task_runs_with_and_without_the_file(workspace, tmp_path, with_file):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml')
    task_id = workspace.ok(*command_c(campaign), config=config)['task_id']
    done = workspace.ok('run-offline-task', task_id, '--worker-id', 'worker', config=config if with_file else None)
    assert (done['task_id'], done['status'], done['outcome']) == (task_id, 'completed', 'usable_update')


def test_e15_a_selection_table_does_not_reach_the_task_scope(workspace, tmp_path):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml', extra=SELECTION)
    document = workspace.ok(*command_c(campaign), config=config)
    assert document['status'] == 'accepted'
    saved = scope(workspace, document['task_id'])
    assert saved['route'] == 'fixture-json' and 'selection_policy' not in saved


def test_e16_an_abbreviated_flag_gives_the_same_result(workspace, tmp_path):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml')
    full = workspace.ok(*command_c(campaign), config=config)
    # The equal request digest proves that both spellings give the same scope, limits and manifest.
    assert workspace.ok(*command_c(campaign, flag='--offline-man'), config=config) == {'status': 'duplicate', 'task_id': full['task_id']}
    other = workspace.ok(*command_c(campaign, 'second', flag='--offline-man'), config=config)
    assert other['status'] == 'accepted' and scope(workspace, other['task_id']) == scope(workspace, full['task_id'])


def test_e17_an_equal_request_gives_the_first_task(workspace, tmp_path):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml')
    first = workspace.ok(*command_c(campaign), config=config)
    assert first['status'] == 'accepted'
    assert workspace.ok(*command_c(campaign), config=config) == {'status': 'duplicate', 'task_id': first['task_id']}
    assert task_count(workspace) == 1


@pytest.mark.parametrize('manifest', [KEYWORD_MANIFEST, None], ids=['flag', 'no-flag'])
def test_e18_the_keyword_manifest_still_needs_a_proposal(workspace, tmp_path, manifest):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml')
    code, document, _ = workspace.run(*command_c(campaign, manifest=manifest), config=config)
    assert (code, document['code']) == (1, 'keyword_discovery_requires_explicit_proposal_scope')
    assert task_count(workspace) == 0


@pytest.mark.parametrize('content', [None, '{'], ids=['absent', 'damaged'])
def test_e19_a_manifest_that_cannot_be_read_is_refused_without_its_path(workspace, tmp_path, content):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml')
    manifest = tmp_path / 'private-manifest-name.json'
    if content is not None:
        manifest.write_text(content)
    code, document, text = workspace.run(*command_c(campaign, manifest=manifest), config=config)
    assert (code, document['code']) == (1, 'invalid_offline_route')
    assert 'private-manifest-name' not in text and str(tmp_path) not in text
    assert task_count(workspace) == 0


def test_e20_save_proposal_keeps_the_route_check(workspace, tmp_path):
    workspace.ok('migrate')
    code, document, _ = workspace.run('save-proposal', ROOT / 'examples/synthetic/keyword-discovery-proposal.json', '--offline-manifest', JSON_MANIFEST,
                                      '--request-id', 'proposal', config=keyword_file(tmp_path / 'file.toml'))
    assert (code, document) == (1, INCOMPATIBLE)


def test_e20_the_server_keeps_the_route_check(tmp_path, capsys):
    assert review_main(['--config', str(keyword_file(tmp_path / 'file.toml')), '--offline-manifest', str(JSON_MANIFEST)]) == 1
    assert capsys.readouterr().out == 'Could not start local review. incompatible_route_mode:routes.brightdata_keyword\n'


def test_e21_a_file_with_an_incompatible_manifest_is_refused(workspace, tmp_path):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml', manifest=JSON_MANIFEST)
    for command in (['inspect-proposal', UNKNOWN], command_c(campaign, manifest=None)):
        code, document, _ = workspace.run(*command, config=config)
        assert (code, document) == (1, INCOMPATIBLE)
    assert task_count(workspace) == 0


def test_e22_a_live_task_without_authorization_waits_and_sends_nothing(stack, tmp_path, monkeypatch, capsys):
    from test_live_discovery import approved_task, http_boundary, live_costs, live_setup

    tasks, evidence = live_setup(stack, tmp_path)
    live_costs(tasks)
    calls = http_boundary(monkeypatch, [])
    task_id = approved_task(tasks)
    code, document, _ = Workspace(tasks.db, evidence.root, capsys).run(
        'run-live-discovery-task', task_id, '--worker-id', 'worker', config=keyword_file(tmp_path / 'file.toml', mode='provider'))
    assert (code, document['status'], document['outcome']) == (0, 'waiting', None)
    assert document['progress']['reason'] == 'live_operation_authorization_required' and document['progress']['resumable'] is True
    assert calls == []


def test_e39_another_route_version_needs_a_new_request_id(workspace, tmp_path):
    campaign, config = start(workspace), keyword_file(tmp_path / 'file.toml')
    assert workspace.ok(*command_c(campaign))['status'] == 'accepted'
    code, document, _ = workspace.run(*command_c(campaign), config=config)
    assert (code, document['code'], task_count(workspace)) == (1, 'task_request_conflict', 1)
    assert workspace.ok(*command_c(campaign, 'second'), config=config)['status'] == 'accepted'
    assert task_count(workspace) == 2


def test_only_this_command_with_the_flag_turns_the_route_off(tmp_path, monkeypatch):
    """AC2: the settings that ``compose`` gets. Each other command and a command with no flag keep the route of the file."""
    from smi_ingestion.cli import main

    class Stop(Exception):
        """Ends the command after its settings are known."""

    def route(*args):
        captured = []

        def stop(config, **_):
            captured.append(config.route('brightdata_keyword'))
            raise Stop
        monkeypatch.setattr('smi_review.configuration.compose', stop)
        with pytest.raises(Stop):
            main(['--config', str(keyword_file(tmp_path / 'file.toml')), '--dsn', DSN, *map(str, args)])
        return captured[0]
    campaign, flag = {'campaign_id': UNKNOWN, 'brief_id': UNKNOWN}, ('--offline-manifest', JSON_MANIFEST)
    changed = route(*command_c(campaign))
    assert (changed.enabled, changed.mode) == (False, 'simulated')
    for args in (command_c(campaign, manifest=None), ['save-proposal', 'proposal.json', '--request-id', 'x', *flag], ['migrate'], ['run-offline-task', UNKNOWN]):
        kept = route(*args)
        assert (kept.enabled, kept.mode) == (True, 'simulated')
