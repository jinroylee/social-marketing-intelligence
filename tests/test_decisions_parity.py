"""S12 AC15 parity (row E50): each retired legacy campaign route has its fields and actions on the new
screen, proved through the public HTTP server and the real bundled client modules.

One test for each retired route. Each test starts the loopback server on fixture F12, runs
``tests/client/decisions-http.mjs`` with the screen URL and the steps of a person, and checks the
rendered elements and the owner rows. The legacy field lists are literals from the retired pages.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from decisions_support import (BRAND_B1, C_TOPIC, F12_CATALOG_ID, HUMAN, PRODUCT_P1, all_candidates, build_f12, completed_offer,
                               interpretation_options, make_app, model_options, recommend, served, start)

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'
SCRIPT = ROOT / 'tests/client/decisions-http.mjs'

# Controls of the retired brief form (GET /campaigns/new, GET /campaigns/{id}/edit) and their screen inputs.
BRIEF_FIELDS = ('catalog_id', 'brand_id', 'product_ids', 'objective', 'target_market', 'platforms', 'campaign_dates', 'budget',
                'currency', 'audience_detail', 'publication_from', 'publication_to', 'original_input')
CRITERION_FIELDS = ('criterion_id', 'criterion_label', 'criterion_kind', 'criterion_value', 'criterion_required',
                    'criterion_operator', 'criterion_unknown_handling')
LEGACY_KINDS = ('product_mention', 'brand_mention', 'topic_mention', 'script_evidence', 'literal_marker', 'caption_language',
                'audience_geography', 'fee', 'availability', 'sales', 'recent_history', 'custom')


@dataclass
class Screen:
    url: str
    elements: list[dict]

    @property
    def query(self) -> dict[str, str]:
        return {key: values[0] for key, values in parse_qs(urlsplit(self.url).query).items()}

    def having(self, attribute: str, value: str | None = None) -> list[dict]:
        return [node for node in self.elements if attribute in node['attrs'] and (value is None or node['attrs'][attribute] == value)]

    def values(self, attribute: str) -> list[str]:
        return [node['attrs'][attribute] for node in self.having(attribute)]

    def one(self, attribute: str, value: str | None = None) -> dict:
        found = self.having(attribute, value)
        assert len(found) == 1, (attribute, value, len(found))
        return found[0]

    def codes(self) -> list[str]:
        return [node['own'] for node in self.elements if node['tag'] == 'code']


def screen(url: str, search: str, steps: list | tuple = ()) -> Screen:
    """Run the client modules on ``search`` against the server at ``url`` and return the decisions region."""
    process = subprocess.run([NODE, str(SCRIPT), url, search, json.dumps(list(steps))], capture_output=True,
                             text=True, timeout=120, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    report = json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))
    return Screen(report['url'], report['elements'])


def w1_steps() -> list[list]:
    """A person types brief W1 (one required brand criterion) into the empty brief form."""
    return [['select', '[data-input="catalog_id"]', F12_CATALOG_ID], ['input', '[data-input="brand_id"]', BRAND_B1],
            ['input', '[data-input="product_ids"]', PRODUCT_P1], ['input', '[data-input="objective"]', 'Orbelle skincare'],
            ['input', '[data-input="target_market"]', 'KR'], ['input', '[data-input="platforms"]', 'instagram'],
            ['input', '[data-input="criterion_id"]', 'c-brand'], ['input', '[data-input="criterion_label"]', 'Brand mention'],
            ['select', '[data-input="criterion_kind"]', 'brand_mention'], ['input', '[data-input="criterion_value"]', BRAND_B1],
            ['input', '[data-input="original_input"]', 'Original marketer input 가나다']]


@pytest.fixture
def f12(stack, tmp_path):
    return build_f12(stack, tmp_path)


def test_e50_get_campaigns_new_brief_form_has_every_legacy_field_and_the_criteria_editor(f12):
    app = make_app(f12)
    with served(app) as client:
        view = screen(client.url, '?view=new-brief', [['click', '[data-add-account]'], ['click', '[data-add-criterion]']])
    inputs = view.values('data-input')
    assert set(BRIEF_FIELDS) <= set(inputs), set(BRIEF_FIELDS) - set(inputs)
    assert [inputs.count(name) for name in CRITERION_FIELDS] == [2] * len(CRITERION_FIELDS), 'two criterion rows after one add'
    assert {'account_platform', 'account_namespace', 'account_native_id'} <= set(inputs)
    kinds = view.one('data-criterion-row', '0')
    options = [node['attrs']['value'] for node in view.elements if node['tag'] == 'option' and node['attrs']['value'] in LEGACY_KINDS]
    assert kinds and set(options) == set(LEGACY_KINDS)
    assert len(view.having('data-remove-criterion')) == 2 and view.having('data-add-criterion')
    assert view.having('data-submit') and not view.having('data-input', 'actor') and not view.having('data-input', 'confirmed')
    assert all(node['value'] == '' for node in view.having('data-input', 'objective'))


def test_e50_post_campaigns_is_the_brief_form_submit_through_r1(f12):
    app = make_app(f12)
    with served(app) as client:
        view = screen(client.url, '?view=new-brief', [*w1_steps(), ['click', '[data-submit]']])
    query = view.query
    assert query['view'] == 'interpretation' and set(query) == {'view', 'campaign', 'brief'}
    campaign = app.campaigns.read_campaign(query['campaign'], HUMAN)
    document = campaign['briefs'][0]['document']
    assert campaign['briefs'][0]['id'] == query['brief'] and campaign['brief_version'] == 1
    assert (document['objective'], document['brand_id'], document['product_ids'], document['platforms']) == (
        'Orbelle skincare', BRAND_B1, [PRODUCT_P1], ['instagram'])
    assert document['original_input'] == 'Original marketer input 가나다'
    assert [c['id'] for c in document['criteria']] == ['c-brand'] and document['criteria'][0]['required'] is True
    assert len(app.campaigns.list_campaigns(HUMAN)) == 1


def test_e50_get_campaign_edit_opens_the_current_brief_in_the_form(f12):
    app = make_app(f12)
    with served(app) as client:
        campaign = start(client, f12.brief(original_input='Keep this prose'))
        view = screen(client.url, f"?view=edit-brief&campaign={campaign['campaign_id']}")
    value = {node['attrs']['data-input']: node['value'] for node in view.having('data-input') if 'value' in node}
    assert (value['objective'], value['original_input'], value['catalog_id'], value['platforms']) == (
        'Orbelle skincare', 'Keep this prose', F12_CATALOG_ID, 'instagram')
    assert [node['value'] for node in view.having('data-input', 'criterion_id')] == ['c-brand', 'c-product', 'c-fee']
    assert view.having('data-heads') and view.having('data-submit')
    assert value['objective'] != 'Orbelle skincare ' and value['original_input'] != 'Keep this prose.'


def test_e50_post_campaign_briefs_is_the_edit_submit_through_r2(f12):
    app = make_app(f12)
    with served(app) as client:
        campaign = start(client, f12.brief())
        view = screen(client.url, f"?view=edit-brief&campaign={campaign['campaign_id']}",
                      [['input', '[data-input="objective"]', 'Orbelle skincare, second version'], ['click', '[data-submit]']])
    stored = app.campaigns.read_campaign(campaign['campaign_id'], HUMAN)
    assert stored['brief_version'] == 2 and [b['document']['objective'] for b in stored['briefs']] == [
        'Orbelle skincare', 'Orbelle skincare, second version']
    assert view.query == {'view': 'interpretation', 'campaign': campaign['campaign_id'], 'brief': stored['briefs'][1]['id']}


def test_e50_get_campaign_page_history_interpretations_actions_and_shortlists(f12):
    app = make_app(f12, **interpretation_options(f12.db, [C_TOPIC]))
    with served(app) as client:
        campaign = start(client, f12.brief(original_input='Original marketer input'))
        status, interpreted = client.command(f"/campaigns/{campaign['campaign_id']}/interpretations", target=campaign['brief_id'],
                                             expected_head=1, payload={})
        assert status == 200 and interpreted['receipt']['status'] == 'succeeded', interpreted
        status, saved = recommend(client, campaign)
        assert status == 200, saved
        history = screen(client.url, f"?campaign={campaign['campaign_id']}")
        brief = screen(client.url, f"?view=interpretation&campaign={campaign['campaign_id']}&brief={campaign['brief_id']}"
                                   f"&interpretation={interpreted['receipt']['interpretation_id']}")
    cid = campaign['campaign_id']
    assert history.values('data-brief-id') == [campaign['brief_id']]
    assert history.values('data-shortlist-id') == [saved['receipt']['shortlist_id']]
    assert history.values('data-method-label') == ['automated_deterministic_unranked']
    assert {node['attrs']['href'] for node in history.having('data-page')} == {
        f'/campaigns/{cid}/tasks/new', f'/campaigns/{cid}/planning', f'/campaigns/{cid}/dataset-comparison'}
    assert history.having('data-edit-brief')
    field = {node['attrs']['data-field']: node['own'] for node in brief.having('data-field')}
    assert (field['objective'], field['original_input'], field['catalog_id']) == ('Orbelle skincare', 'Original marketer input', F12_CATALOG_ID)
    assert {'structured-caption-criteria-v1', 'unranked-caption-comparison-v1'} <= set(brief.codes())
    assert brief.values('data-interpretation-id') == [interpreted['receipt']['interpretation_id']]
    assert brief.one('data-detail-id')['own'] == interpreted['receipt']['interpretation_id']
    assert [node['attrs']['data-status'] for node in brief.having('data-status')] == ['succeeded', 'succeeded']
    generated = brief.one('data-generated-criteria')
    assert generated and 'Glow routine topic' in [node['own'] for node in brief.elements]
    assert brief.values('data-action') == ['interpret_criteria', 'prepare_comparison', 'recommend']
    assert brief.values('data-method') == ['deterministic', 'ranked']
    assert all(node.get('checked') is False for node in brief.having('data-method')), 'no method is preselected'
    assert brief.having('data-use-interpretation')


def test_e50_post_campaign_interpretations_is_the_interpret_action_through_r3(f12):
    options = interpretation_options(f12.db, [C_TOPIC])
    app = make_app(f12, **options)
    with served(app) as client:
        campaign = start(client, f12.brief(original_input='Prefer glow routine posts'))
        view = screen(client.url, f"?view=interpretation&campaign={campaign['campaign_id']}&brief={campaign['brief_id']}",
                      [['click', '[data-submit="interpret"]']])
    interpretations = app.campaigns.read_campaign(campaign['campaign_id'], HUMAN)['interpretations']
    assert [i['status'] for i in interpretations] == ['succeeded'] and len(options['model_transport'].calls) == 1
    assert view.query['interpretation'] == interpretations[0]['interpretation_id']
    assert view.values('data-receipt-status') == ['succeeded']


def test_e50_post_current_comparisons_is_the_prepare_comparison_action_through_r4(f12):
    app = make_app(f12)
    with served(app) as client:
        campaign = start(client, f12.brief())
        view = screen(client.url, f"?view=interpretation&campaign={campaign['campaign_id']}&brief={campaign['brief_id']}",
                      [['click', '[data-submit="prepare_comparison"]']])
    query = view.query
    assert query['view'] == 'comparison' and query['campaign'] == campaign['campaign_id']
    comparison = app.campaigns.read_comparison(query['comparison'], HUMAN)
    assert comparison['knowledge_query'] is not None and comparison['dataset_id'] is None
    assert comparison['method_version'] == 'current-kb-caption-comparison-v1' and comparison['prepared_by'] == 'local-rule-preparation'
    assert view.values('data-candidate-id'), 'the comparison screen shows the candidates'


def test_e50_post_campaign_recommendations_is_the_deterministic_recommend_action_through_r5(f12):
    app = make_app(f12)
    with served(app) as client:
        campaign = start(client, f12.brief())
        path = f"?view=interpretation&campaign={campaign['campaign_id']}&brief={campaign['brief_id']}"
        refused = screen(client.url, path, [['click', '[data-submit="recommend"]']])
        view = screen(client.url, path, [['check', '[data-method="deterministic"]'], ['click', '[data-submit="recommend"]']])
    assert refused.having('data-method-hint') and refused.query.get('view') == 'interpretation', 'no method, no request'
    query = view.query
    assert query['view'] == 'shortlist'
    shortlist = app.campaigns.read_shortlist(query['shortlist'], HUMAN)
    assert (shortlist['actor_kind'], shortlist['recorded_by'], shortlist['method_version'], shortlist['status']) == (
        'automation', 'local-rule-preparation', 'current-kb-deterministic-shortlist-v1', 'generated')
    assert app.campaigns.read_campaign(campaign['campaign_id'], HUMAN)['shortlist_version'] == 1


def test_e50_post_campaign_ranked_recommendations_is_the_ranked_recommend_action_through_r5(f12):
    options = model_options(f12.db)
    app = make_app(f12, **options)
    with served(app) as client:
        campaign = start(client, f12.brief())
        view = screen(client.url, f"?view=interpretation&campaign={campaign['campaign_id']}&brief={campaign['brief_id']}",
                      [['check', '[data-method="ranked"]'], ['click', '[data-submit="recommend"]']])
        assert view.query['view'] == 'shortlist'
        shortlist = screen(client.url, f"?view=shortlist&campaign={campaign['campaign_id']}&shortlist={view.query['shortlist']}")
    saved = app.campaigns.read_shortlist(view.query['shortlist'], HUMAN)
    assert saved['ranking_assessment']['status'] == 'succeeded' and len(options['model_transport'].calls) == 1
    assert shortlist.values('data-method-label') == ['automated_model_ranked']
    assert shortlist.values('data-ranking-status') == ['succeeded']


def generated(client, campaign) -> tuple[str, str]:
    status, saved = recommend(client, campaign)
    assert status == 200, saved
    shortlist_id = saved['receipt']['shortlist_id']
    status, read = client.get(f'/shortlists/{shortlist_id}')
    assert status == 200 and read['data']['selected'], read
    return shortlist_id, read['data']['comparison_id']


def test_e50_get_comparison_page_candidates_judgments_and_the_curation_form(f12):
    app = make_app(f12)
    with served(app) as client:
        campaign = start(client, f12.brief())
        shortlist_id, comparison_id = generated(client, campaign)
        candidates = all_candidates(client, comparison_id)
        _, source = client.get(f'/shortlists/{shortlist_id}')
        view = screen(client.url, f"?view=comparison&campaign={campaign['campaign_id']}&comparison={comparison_id}&shortlist={shortlist_id}")
    assert view.values('data-candidate-id') == [c['candidate_id'] for c in candidates] and candidates
    assert {'c-brand', 'c-product', 'c-fee'} <= set(view.values('data-judgment'))
    assert {node['own'] for node in view.having('data-field', 'account_key')} >= {'instagram · public · a1-creator'}
    assert view.having('data-field', 'unknowns') and view.having('data-support-id')
    assert {'current-kb-caption-comparison-v1', 'local-rule-preparation'} <= set(view.codes())
    saved = [item['candidate_id'] for item in source['data']['selected']]
    assert view.values('data-curated') == saved and saved, 'the dialog starts from the saved order'
    assert all(view.one('data-select', cid)['checked'] for cid in saved)
    assert len(view.having('data-input', 'reason')) == len(saved) and view.having('data-cite') and view.having('data-acknowledged')
    assert view.having('data-move-up') and view.having('data-move-down') and view.having('data-confirm')
    assert view.values('data-submit') == ['curation'], 'one confirmed save; the draft save is dropped on purpose'


def test_e50_post_comparison_shortlists_is_the_confirmed_curation_through_r6(f12):
    app = make_app(f12)
    with served(app) as client:
        campaign = start(client, f12.brief())
        shortlist_id, comparison_id = generated(client, campaign)
        _, source = client.get(f'/shortlists/{shortlist_id}')
        # A human confirmation cites relevance support for each account, so the person removes the account without support.
        unsupported = [item['candidate_id'] for item in source['data']['selected'] if not item['support_ids']]
        order = [item['candidate_id'] for item in source['data']['selected'] if item['support_ids']]
        assert order and unsupported, source
        steps = [*(['click', f'[data-curated="{cid}"] [data-remove]'] for cid in unsupported),
                 *(['input', f'[data-curated="{cid}"] [data-input="reason"]', f'Human reason {n}'] for n, cid in enumerate(order))]
        view = screen(client.url, f"?view=comparison&campaign={campaign['campaign_id']}&comparison={comparison_id}&shortlist={shortlist_id}",
                      [*steps, ['check', '[data-confirm]'], ['click', '[data-submit="curation"]']])
    assert view.query['view'] == 'shortlist' and view.query['shortlist'] != shortlist_id, (view.values('data-error'), view.values('data-reason'))
    saved = app.campaigns.read_shortlist(view.query['shortlist'], HUMAN)
    assert (saved['status'], saved['actor_kind'], saved['recorded_by'], saved['source_shortlist_id'], saved['version']) == (
        'confirmed', 'human', 'local-marketer', shortlist_id, 2)
    assert [s['candidate_id'] for s in saved['selected']] == order
    assert [s['reason'] for s in saved['selected']] == [f'Human reason {n}' for n in range(len(order))]
    assert [s['support_ids'] for s in saved['selected']] == [item['support_ids'] for item in source['data']['selected'] if item['support_ids']]


def test_e50_get_shortlist_page_items_producer_method_coverage_and_disposition(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    with served(app) as client:
        campaign = start(client, fixture.brief())
        status, saved = recommend(client, campaign)
        assert status == 200 and saved['receipt']['disposition']['status'] == 'submitted', saved
        shortlist_id, task_id = saved['receipt']['shortlist_id'], saved['receipt']['disposition']['task_id']
        _, read = client.get(f'/shortlists/{shortlist_id}')
        view = screen(client.url, f"?view=shortlist&campaign={campaign['campaign_id']}&shortlist={shortlist_id}")
    selected = [item['candidate_id'] for item in read['data']['selected']]
    assert view.values('data-selected-id') == selected and selected
    for field in ('reason', 'rationale', 'gaps', 'evidence', 'account_key'):
        assert len(view.having('data-field', field)) == len(selected), field
    assert view.one('data-producer')['own'] == 'local-rule-preparation' and view.one('data-producer-kind')['own'] == 'automation'
    assert view.values('data-method-label') == ['automated_deterministic_unranked']
    assert view.one('data-ordering')['own'] == read['data']['ordering']
    assert view.values('data-coverage-count') == ['quantity', 'relevance', 'freshness']
    assert view.values('data-disposition-status') == ['submitted']
    assert view.one('data-task', task_id)['attrs']['href'] == f'/tasks/{task_id}'
    assert view.having('data-curate') and view.having('data-open-comparison')


def test_e50_get_inbox_regenerate_is_the_offer_screen(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    with served(app) as client:
        offer = completed_offer(app, fixture, client)
        view = screen(client.url, f"?view=offer&offer={offer['event_id']}")
    assert view.one('data-event-id')['own'] == offer['event_id']
    assert view.values('data-outcome')[0] in {'usable_update', 'partial_update'}
    assert view.values('data-saved-method') == ['deterministic']
    assert view.one('data-task', offer['task_id'])['attrs']['href'] == f"/tasks/{offer['task_id']}"
    assert view.having('data-source-link') and view.having('data-heads')
    assert 'hidden' not in view.one('data-accept')['attrs'] and view.values('data-submit') == ['accept']
    assert view.values('data-chosen') == ['human']


def test_e50_post_inbox_regenerate_is_the_accept_action_through_r8(stack, tmp_path):
    fixture = build_f12(stack, tmp_path, platform='tiktok')
    app = make_app(fixture)
    with served(app) as client:
        offer = completed_offer(app, fixture, client)
        view = screen(client.url, f"?view=offer&offer={offer['event_id']}", [['click', '[data-submit="accept"]']])
        status, reopened = client.get(f"/regeneration-offers/{offer['event_id']}")
    successor = reopened['data']['successor_shortlist_id']
    assert status == 200 and successor and view.values('data-receipt-status') == ['generated']
    assert successor in view.values('data-successor-link') and 'accept_regeneration' not in reopened['allowed_actions']
    saved = app.campaigns.read_shortlist(successor, HUMAN)
    assert (saved['actor_kind'], saved['version']) == ('automation', 2)
    assert app.campaigns.read_shortlist(offer['shortlist_id'], HUMAN)['version'] == 1, 'the original stays unchanged'

