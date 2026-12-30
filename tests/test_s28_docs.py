"""S28 AC15 and AC16: the documents of the detail kinds and the changed interfaces of the owners."""

from pathlib import Path
import re

import pytest

from smi_ingestion.adapters import capabilities
from smi_tasks.supplementation import policy
from test_s27_docs import tracked

ROOT = Path(__file__).parents[1]
ROUTE = 'brightdata-tiktok-detail'
OWNERS = ('smi_tasks', 'smi_tasks/plans', 'smi_tasks/supplementation', 'smi_ingestion/adapters', 'smi_costs', 'smi_review', 'smi_review/static/client')
STATED = {
    'docs/tasks.md': ['profile_metrics', 'post_history', 'supplementary-detail-v1', 'field_support', 'legacy_unrecorded', 'no_rows_returned', 'earlier_unknown',
                      'after the approval', 'The record bound is a second, separate limit', 'can each pay for one detail request of up to 10 units',
                      'not a complete history', '## One missing profile nickname', 'can each pay for one profile request'],
    'docs/source-integrations.md': [ROUTE, 'BrightDataDetailCollector', 'BrightDataDetailMapper', 'stored as received', 'the capture time is unknown',
                                    'follow the configured policy only'],
    'docs/costs.md': [ROUTE, 'brightdata-tiktok-detail-http-v1', 'max_units=10', 'up to 10 units', 'No rollback to a build before S28'],
    'docs/data-model.md': ['jsonb field_support', '`field_support` holds', '`x-recent-search` and `brightdata-tiktok-detail` have 10 units'],
    'docs/development.md': ['`nickname`, `profile_metrics` or `post_history`', 'supplementary-detail-v1', 'not an installed pair'],
    'docs/user-guide.md': ['profile_metrics', 'post_history', 'activate each live schedule again', 'after the approval', 'No rollback to a build before S28'],
    'docs/local-review.md': ['field_support', 'earlier_unknown', 'Optional nickname supplementation: ', 'Optional profile counts: ', 'Optional post history: ',
                             'The configured limits leave no record for a detail request.', 'not an installed pair'],
    'docs/architecture.md': [ROUTE], 'docs/roadmap.md': ['The detail step can also collect the profile counts or up to 10 posts of one approved profile', 'no live readiness'], 'docs/functional-requirements.md': ['supplementary detail'],
    'docs/adr/0016-explicit-bounded-profile-supplementation.md': ['supplementary-detail-v1'],
    'docs/adr/0028-finite-acquisition-plans.md': ['can each pay for one detail request of up to 10 units', 'field_support'],
    'GLOSSARY.md': ['**Detail kind**:', '**Field support**:', '**Post history**:', '**Record bound**:']}


def read(name):
    return (ROOT / name).read_text(encoding='utf-8')


@pytest.mark.parametrize('name', STATED)
def test_e160_each_document_states_its_key_phrases(name):
    content = read(name)
    assert [text for text in STATED[name] if text not in content] == []


@pytest.mark.parametrize('owner', OWNERS)
def test_e160_each_changed_owner_names_s28_in_its_instruction_pair(owner):
    folder = ROOT / 'src' / owner
    assert (folder / 'CLAUDE.md').is_symlink() and (folder / 'CLAUDE.md').readlink() == Path('AGENTS.md')
    assert 'S28' in (folder / 'AGENTS.md').read_text(encoding='utf-8')


def test_e161_each_nickname_only_sentence_names_its_kind():
    old = ('maps no profile metrics', 'It never goes on to posts', 'only `nickname`', 'only the authorized nickname', 'one fixture/Bright Data unit',
           'The only field is the', 'there are no profile metrics', 'sole supported secondary capability', 'the sole field', 'at most one profile request',
           'can each pay for one profile request')
    kept = [(name, line) for name in tracked('docs', 'src', 'GLOSSARY.md') if name.endswith(('.md', '.py', '.sql', '.mjs'))
            for line in read(name).splitlines() if any(text in line for text in old)]
    assert kept and [(name, line) for name, line in kept if not re.search('nickname|missing-nickname-v1|brightdata-tiktok-profile', line, re.I)] == []


def test_e162_the_registry_table_has_12_routes():
    section = read('docs/source-integrations.md').split('## Source capability registry', 1)[1].split('### Readiness facets', 1)[0]
    listed = re.findall(r'^\| `([a-z0-9-]+)` \|', section, re.M)
    assert listed == [entry['route_id'] for entry in capabilities.entries()] and len(listed) == 12
    ddl = {name for path in tracked('src') if path.endswith('.sql') for name in re.findall(r'CREATE TABLE IF NOT EXISTS (\w+)', read(path))}
    assert len(ddl) == 114


LIVE = ('live access is verified', 'access is verified', 'live-ready', 'is ready for live use', 'verified live', 'accepted live')


def test_e163_no_sentence_claims_live_access_or_completeness_of_the_detail_route():
    sentences = [(name, sentence) for name in STATED for sentence in re.split(r'(?<=[.!?])\s+|\n', read(name)) if ROUTE in sentence]
    assert sentences and [item for item in sentences if any(text in item[1].lower() for text in LIVE)] == []
    guide = read('docs/tasks.md').split('\n## Other detail kinds\n')[1].split('\n## ')[0]
    assert 'The final charge is unknown' in guide and 'The original capture time stays unknown' in guide and 'not a complete history' in guide


def test_e164_the_erd_block_of_the_steps_has_the_columns_of_the_ddl():
    ddl = read('src/smi_tasks/plans/schema.sql').split('CREATE TABLE IF NOT EXISTS acquisition_plan_steps (')[1].split('\n);')[0]
    columns = [name for name in re.findall(r'^\s{4}([a-z_]+) ', ddl, re.M)]
    block = read('docs/data-model.md').split('    acquisition_plan_steps {\n')[1].split('    }')[0]
    assert [line.split()[1] for line in block.splitlines()] == columns and 'field_support' in columns


def test_ac16_the_documents_have_each_name_that_the_route_requests():
    guide = read('docs/source-integrations.md')
    names = {name.removeprefix('brightdata.').removesuffix('.v1') for kinds in policy.DETAIL_NAMES.values() for values in kinds.values() for name in values}
    assert [name for name in sorted(names) if f'`{name}`' not in guide] == []


def test_ac5_the_source_contract_states_the_empty_list_of_posts():
    section = read('docs/source-integrations.md').split('\n## Profile counts and post history\n')[1].split('\n## ')[0]
    assert 'A response with no mapped record' not in section
    assert [text for text in ('one or more rows and no mapped record', 'An empty list is refused for `profile_metrics`', 'field_still_unknown',
                              'does not show that the account has no posts') if text not in section] == []
