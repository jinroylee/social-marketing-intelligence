"""S12 AC17 and rows E29-E33: the docs state the installed campaign decision behaviour.

These tests read tracked files only; they need no database.
"""

from __future__ import annotations

from pathlib import Path
import re
import shlex
import shutil
import subprocess

import pytest

from smi_review.decisions import DecisionWorkspace
from smi_review.decisions.faults import REASONS

ROOT = Path(__file__).parents[1]
AGENTS = ('src/smi_review/AGENTS.md', 'src/smi_review/api/AGENTS.md', 'src/smi_review/static/client/AGENTS.md',
          'src/smi_campaigns/AGENTS.md', 'src/smi_tasks/campaigns/AGENTS.md')
# AC1: the 17 S12 routes, as the docs spell them.
S12_ROUTES = {
    'R1': 'POST /api/v1/campaigns',
    'R2': 'POST /api/v1/campaigns/{campaign_id}/briefs',
    'R3': 'POST /api/v1/campaigns/{campaign_id}/interpretations',
    'R4': 'POST /api/v1/campaigns/{campaign_id}/comparisons',
    'R5': 'POST /api/v1/campaigns/{campaign_id}/recommendations',
    'R6': 'POST /api/v1/shortlists/{shortlist_id}/curations',
    'R7': 'POST /api/v1/shortlists/{shortlist_id}/discovery-admission',
    'R8': 'POST /api/v1/regeneration-offers/{event_id}/accept',
    'R9': 'GET /api/v1/briefs/{brief_id}',
    'R10': 'GET /api/v1/campaigns/{campaign_id}/briefs',
    'R11': 'GET /api/v1/campaigns/{campaign_id}/shortlists',
    'R12': 'GET /api/v1/interpretations/{interpretation_id}',
    'R13': 'GET /api/v1/comparisons/{comparison_id}',
    'R14': 'GET /api/v1/shortlists/{shortlist_id}',
    'R15': 'GET /api/v1/regeneration-offers/{event_id}',
    'R16': 'GET /api/v1/regenerations/{request_id}',
    'R17': 'GET /api/v1/briefs/{brief_id}/interpretations',
    'R18': 'GET /api/v1/brief-options',
    'R19': 'GET /api/v1/campaigns/{campaign_id}/comparisons',
}
# AC15: the retired legacy routes.
RETIRED = ('GET /campaigns/new', 'POST /campaigns', 'GET /campaigns/{id}', 'GET /campaigns/{id}/edit',
           'POST /campaigns/{id}/briefs', 'POST /campaigns/{id}/interpretations', 'POST /campaigns/{id}/current-comparisons',
           'POST /campaigns/{id}/recommendations', 'POST /campaigns/{id}/ranked-recommendations', 'GET /comparisons/{id}',
           'POST /comparisons/{id}/shortlists', 'GET /shortlists/{id}', 'GET /inbox/{id}/regenerate', 'POST /inbox/{id}/regenerate')
# A non-API path of a retired route, in any spelling the docs use; kept routes such as
# `/campaigns/{id}/dataset-comparison`, `/campaigns/{id}/comparisons`, `/tasks` and `/planning` do not match.
RETIRED_PATH = re.compile(
    r'(?<![\w/])(?<!/api/v1)/(?:campaigns/(?:new|CAMPAIGN_ID|\{id\}|ID)'
    r'(?:/edit|/briefs|/interpretations|/current-comparisons|/recommendations|/ranked-recommendations)?'
    r'|comparisons/(?:COMPARISON_ID|\{id\}|ID)(?:/shortlists)?|shortlists/(?:SHORTLIST_ID|\{id\}|ID)'
    r'|inbox/(?:EVENT_ID|\{id\}|ID)/regenerate)(?![\w/{-])')
# Button labels that only the retired legacy pages had.
RETIRED_LABELS = ('Create successor revision', 'Save draft', 'Offer to regenerate', 'Regenerate and save successor',
                  'Rank and save automatically', 'Recommend and save automatically', 'Open the campaign page')
CONTRACT_NUMBER = re.compile(r'(?<![\d,.])(1,048,576|2,147,483,647|20,000|5,000|2,000|500|100|50|23|20)(?![\d,])')


def read(path: str) -> str:
    return (ROOT / path).read_text()


def section(text: str, heading: str) -> str:
    """The text under ``heading`` up to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip('#'))
    start = text.index('\n' + heading + '\n') + 1
    following = re.compile(rf'^#{{1,{level}}} ', re.M)
    end = following.search(text, start + len(heading))
    return text[start:end.start() if end else len(text)]


def review() -> str:
    return section(read('docs/local-review.md'), '## Campaign decisions')


def campaign_routes() -> str:
    return section(read('docs/campaigns.md'), '## Campaign decision routes')


def checked_documents() -> list[str]:
    git = shutil.which('git')
    assert git
    tracked = subprocess.run([git, 'ls-files', 'docs', 'src'], cwd=ROOT, capture_output=True, text=True, check=True)
    return [path for path in tracked.stdout.splitlines()
            if path.endswith('.md') and (path.startswith('docs/') or path.endswith('/AGENTS.md'))]


# E29: each changed public behaviour of AC1-AC16 is stated in an AC17 file ----------------------------------------


def test_e29_local_review_lists_the_nineteen_s12_routes():
    routes = section(review(), '### Decision routes')
    for row, route in S12_ROUTES.items():
        assert f'| {row} | `{route}` |' in routes, row
    assert '| R20 |' not in routes


def test_e29_every_registered_s12_route_is_in_the_local_review_table():
    workspace = DecisionWorkspace(None, None, None, None, None, reviewer=lambda: None, automation=None)
    registered = [route for route in workspace.routes() if route.reasons]
    assert len(registered) >= 15
    routes = section(review(), '### Decision routes')
    for route in registered:
        path = re.sub(r'\(\?P<(\w+)>\[\^/\]\+\)', r'{\1}', route.pattern)
        assert f'`{route.method} /api/v1{path}`' in routes, (route.method, route.pattern)


def test_e29_the_documented_reason_list_equals_the_closed_server_list():
    listed = re.findall(r'`([a-z][a-z0-9_.]*)`', section(review(), '### Campaign reasons'))
    assert listed and len(listed) == len(set(listed))
    assert set(listed) == set(REASONS)
    assert len(REASONS) == 72


def test_e29_local_review_states_envelope_receipts_errors_and_save_first():
    text = review()
    for phrase in ('`content_state: "source_free"`', '`content_state: "governed"`', '`error.reason`', '`error.expected_head`',
                   '`error.current_head`', '`request_id`, `target`, `expected_head` and `payload`', '`receipt.status: "duplicate"`',
                   '`not_recorded`', '`retry_discovery_admission`', '`not_applicable`', '`human_review_acknowledgement_required`',
                   '`invalid_recommendation_method`', '`human_action_required`', 'The server has no default method.',
                   'Nothing selects an interpretation by default.', '`include_synthetic`', 'An event has at most one successor.',
                   '`result_statement`', '`synthetic_support_excluded`', '`method_label`', '`truncated_fields`',
                   '`original_input` in full'):
        assert phrase in text, phrase


def test_e29_local_review_lists_each_retired_route_and_its_replacement():
    retired = section(review(), '### Retired legacy routes')
    for route in RETIRED:
        assert f'`{route}`' in retired, route
    for phrase in ('return 404', '`GET /campaigns/{id}/dataset-comparison`', '`POST /campaigns/{id}/comparisons`',
                   '`/?campaign=<id>&view=comparison&comparison=<comparison_id>`',
                   'The draft save of the legacy curation form is dropped on purpose.'):
        assert phrase in retired, phrase


def test_e29_local_review_marks_the_d4_s12_row_installed_and_keeps_the_s10_sentence():
    text = read('docs/local-review.md')
    d4 = section(text, '### D4. Governed display validity')
    rows = [line for line in d4.splitlines() if line.startswith('| S12 campaign decisions |')]
    assert len(rows) == 1 and rows[0].startswith('| S12 campaign decisions | Installed in S12.')
    assert [line for line in d4.splitlines() if line.startswith('| S15 conversations |')][0].startswith('| S15 conversations | Installed in S15.')
    assert 'both comparison modes, frozen-dataset and current-knowledge' in text
    table = section(text, '## Implemented routes and ownership')
    for route in RETIRED:
        assert f'| `{route}`' not in table and f', `{route}`' not in table, route
    assert '`GET /campaigns/{id}/dataset-comparison`' in table


def test_e29_campaigns_contract_states_owner_calls_disposition_regeneration_and_selection():
    text = campaign_routes()
    for phrase in ('`CampaignStore.start`', '`revise_brief`', '`interpret_criteria`', '`prepare_current_comparison`',
                   '`CampaignRecommendations.recommend_with_disposition`', '`save_shortlist`', '`CampaignRecommendations.admit`',
                   '`CampaignRecommendations.regenerate`', '`not_recorded`', '`POST /api/v1/shortlists/{shortlist_id}/discovery-admission`',
                   '`GET /api/v1/regeneration-offers/{event_id}`', '`POST /api/v1/regeneration-offers/{event_id}/accept`',
                   'Nothing selects an interpretation by default.', 'R7 never makes a second admission.',
                   'An event has at most one successor.', 'holds no SQL'):
        assert phrase in text, phrase


def test_e29_user_guide_walks_the_campaign_journey_on_the_new_screens():
    guide = read('docs/user-guide.md')
    journey = guide[guide.index('## 8. Create and revise a campaign brief'):guide.index('## 12. Proposals')]
    for phrase in ('`/?view=new-brief`', '`/?campaign=CAMPAIGN_ID`', 'view=interpretation', 'view=comparison', 'view=shortlist',
                   'view=offer', '**Use this interpretation**', '**Recommend and save**', '**Save the confirmed shortlist**',
                   '**Try the discovery admission again**', '**Regenerate and save a successor**',
                   '`GET /campaigns/CAMPAIGN_ID/dataset-comparison`'):
        assert phrase in journey, phrase
    for stale in ('/campaigns/new', '/inbox/EVENT_ID/regenerate', '/shortlists/SHORTLIST_ID', 'Save draft'):
        assert stale not in journey, stale


def test_e29_architecture_names_the_decision_facade_that_holds_no_sql():
    paragraph = next(block for block in read('docs/architecture.md').split('\n\n') if '`smi_review.decisions.DecisionWorkspace`' in block)
    for phrase in ('holds no SQL', '`CampaignStore`', '`CampaignRecommendations`', '`AcquisitionTasks`', '`include_synthetic=False`'):
        assert phrase in paragraph, phrase


@pytest.mark.parametrize('path', AGENTS)
def test_e29_each_protected_agents_file_keeps_its_claude_symlink(path):
    link = ROOT / path.replace('AGENTS.md', 'CLAUDE.md')
    assert link.is_symlink() and str(link.readlink()) == 'AGENTS.md'


def test_e29_agents_files_state_the_s12_rules():
    expected = {
        'src/smi_review/AGENTS.md': ('`smi_review.decisions`', '`DecisionWorkspace`', 'holds no SQL', '`REASONS`',
                                     '`reasons=True`', '`include_synthetic=False`', '`app.actor`', 'Antipatterns'),
        'src/smi_review/api/AGENTS.md': ('`ApiFault`', '`detail`', '`reason`', '`expected_head`', '`current_head`', '`Route.reasons`',
                                         '`POST /api/v1/preferences/locale`', 'R1 to R8'),
        'src/smi_review/static/client/AGENTS.md': ('`decisions.mjs`', '`decision-results.mjs`', '`REASON_TEXT`', '`decisions.*`',
                                                   'no draft save'),
        'src/smi_campaigns/AGENTS.md': ('`brief_page`', '`shortlist_page`', '`interpretation_page`', '`read_brief`',
                                        '`readable_count`'),
        'src/smi_tasks/campaigns/AGENTS.md': ('`recommend_with_disposition`', '`admit`', '`disposition`', '`not_recorded`',
                                              'at most one successor'),
    }
    for path, phrases in expected.items():
        text = read(path)
        for phrase in phrases:
            assert phrase in text, (path, phrase)
    api = read('src/smi_review/api/AGENTS.md')
    assert 'Keep other production command routes unavailable until their owning screen lands' not in api
    assert 'is the only S10 command' not in api


def test_e29_the_checklist_has_an_s12_section_for_humans_in_en_and_ko():
    s12 = section(read('docs/client-review-checklist.md'), '## S12 campaign decisions')
    for phrase in ('S25/S35', 'They are not a build gate.', 'EN', 'KO', '**추천하고 저장**', '**Recommend and save**',
                   '`decisions.uncertain`', 'no draft'):
        assert phrase in s12, phrase
    assert len(re.findall(r'^\d+\. ', s12, re.M)) >= 6


# E30: the repeated limits appear with the S12 values -----------------------------------------------------------------

LIMITS = ('from 1 to 50, default 20', 'from 1 to 23, default 20', '500 code points', '2,000 code points', '20,000 code points',
          '1,048,576 bytes', '2,147,483,647', '100 candidates', 'scan bound of 5,000',
          'at most 50 criteria, 50 product IDs, 10 platforms and 100 known accounts')


@pytest.mark.parametrize('document', ('local-review', 'campaigns'))
def test_e30_both_docs_state_each_s12_limit(document):
    text = review() if document == 'local-review' else campaign_routes()
    for limit in LIMITS:
        assert limit in text, limit
    assert '1 to 100' not in text and '1–100' not in text


# E31: no current doc sends a user to a retired route or label ------------------------------------------------------


def test_e31_retired_routes_and_labels_appear_only_in_the_retired_route_list():
    retired = section(review(), '### Retired legacy routes')
    hits = []
    for path in checked_documents():
        text = read(path)
        if path == 'docs/local-review.md':
            text = text.replace(retired, '')
        for number, line in enumerate(text.splitlines(), 1):
            if RETIRED_PATH.search(line) or any(label in line for label in RETIRED_LABELS):
                hits.append(f'{path}:{number}')
    assert hits == []
    assert RETIRED_PATH.search(retired) and RETIRED_PATH.search('see `/campaigns/CAMPAIGN_ID`')
    for kept in ('`/campaigns/CAMPAIGN_ID/dataset-comparison`', '`/campaigns/{id}/comparisons`', '`/campaigns/{id}/planning`',
                 '`/api/v1/campaigns/{campaign_id}/briefs`', '`/inbox/{id}`', '`/campaigns/CAMPAIGN_ID/tasks/new`'):
        assert not RETIRED_PATH.search(kept), kept


# E32: the documented developer commands run as written ------------------------------------------------------------


def developer_commands() -> list[str]:
    block = section(review(), '### Developer checks').split('```bash\n', 1)[1].split('```', 1)[0]
    return [line for line in block.splitlines() if line.strip()]


def test_e32_each_documented_check_names_a_tracked_file():
    commands = developer_commands()
    assert commands[0] == 'uv run --locked python tools/check.py --static'
    for command in commands:
        files = [word for word in shlex.split(command) if '/' in word]
        assert files and all((ROOT / word).is_file() for word in files), command


@pytest.mark.parametrize('command', ['node tools/check_client.mjs',
                                     'node --test tests/client/decisions.test.mjs tests/client/decisions-catalog.test.mjs'])
def test_e32_the_documented_client_checks_pass_as_written(command):
    assert command in developer_commands()
    words = shlex.split(command)
    result = subprocess.run([shutil.which(words[0]), *words[1:]], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]


# E33: each contract number in the S12 sections names the bound that it states ----------------------------------------

BOUND_WORDS = ('code points', 'bytes', 'limit', 'cursor', 'criteria', 'candidate', 'product IDs', 'platforms', 'known accounts',
               'default', 'interpretation', 'scan bound', 'version', 'page', 'members', 'accounts', 'nesting')


@pytest.mark.parametrize('document', ('local-review', 'campaigns'))
def test_e33_each_contract_number_names_its_bound(document):
    text = review() if document == 'local-review' else campaign_routes()
    prose = re.sub(r'```.*?```', '', text, flags=re.S)
    sentences = [s for s in re.split(r'(?<=[.!?|])\s+', prose) if CONTRACT_NUMBER.search(s)]
    assert len(sentences) >= 5
    for sentence in sentences:
        assert any(word in sentence for word in BOUND_WORDS), sentence


def test_offer_screen_doc_states_installed_content():
    """S12-R1-C10: the offer screen section states what the screen shows; the brief and its criteria open on another screen."""
    text = ' '.join(section(read('docs/local-review.md'), '## Explicit discovery regeneration').split())
    for claim in ('shows the current human brief and executable criteria', 'Costs link to the existing accounting view'):
        assert claim not in text, claim
    for phrase in ('the event and its outcome', 'the task link', 'the source shortlist link', 'the current brief ID and heads',
                   'a link that opens the brief and its criteria on the interpretation screen',
                   'the succeeded interpretations of the current brief', 'the saved method', 'the action history'):
        assert phrase in text, phrase
    guide = ' '.join(read('docs/user-guide.md').split())
    assert 'Inspect the current human brief and profile.' not in guide


@pytest.mark.parametrize('document', ['docs/tasks.md', 'docs/user-guide.md'])
def test_regeneration_href_is_documented_as_an_open_offer_flag(document):
    """S12-R3-C10: the owner value ``regeneration_href`` stays; it marks an open offer and is not a link to open."""
    text = ' '.join(read(document).split())
    for sentence in ('The completion value `regeneration_href` is non-null while an offer is open.', 'It is not a link to open.',
                     'The offer screen is `/?view=offer&offer=EVENT_ID`.'):
        assert sentence in text, (document, sentence)
