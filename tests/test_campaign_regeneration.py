"""Explicit campaign regeneration at public owner and protected HTTP seams."""

import pytest

from smi_tasks import CompletionInbox, OfflineTaskWorker
from test_campaign_coverage import freeze_clock, journey, recommend
from test_keyword_discovery import record
from test_publications import HUMAN
from test_tasks import WORKER


def completed_discovery(stack, tmp_path, monkeypatch, *, mode='usable', ranked=False, initial_support=False, display_denied=False):
    import hashlib
    import json
    freeze_clock(monkeypatch)
    app, campaign, evidence = journey(stack, tmp_path)
    response = tmp_path / 'discovery-response.json'
    records = [record('campaign-update', caption='Hero Cushion source-only-regeneration-secret', subjects=('product:aprilskin-hero-cushion',))]
    if mode == 'none':
        records = []
    elif mode == 'partial':
        records.append({'invalid': 'record'})
    response.write_text(json.dumps({'records': records}))
    manifest = app.tasks.route.manifest_path
    document = json.loads(manifest.read_text())
    if display_denied:
        document['policy']['can_display'] = False
    document['response_sha256'] = hashlib.sha256(response.read_bytes()).hexdigest()
    manifest.write_text(json.dumps(document))
    if ranked:
        from test_criteria_interpretation import configured
        from test_ranked_recommendations import RankingTransport
        app.campaigns, _, _ = configured((app.campaigns,))
        app.campaigns.model_transport = RankingTransport()
    if initial_support:
        from test_campaign_coverage import publish_captions
        publish_captions(app, stack, tmp_path, count=1)
    saved = recommend(app, campaign, ranked=ranked, include_synthetic=True)
    original = app.campaigns.read_shortlist(saved['shortlist_id'], HUMAN, include_synthetic=True)
    task_id = app.read(saved['shortlist_id'], HUMAN, include_synthetic=True)['enrichment']['task_id']
    if mode == 'failure':
        response.unlink()
    completed = OfflineTaskWorker(app.tasks.db, evidence.root).run_one(task_id, WORKER)
    return app, campaign, original, completed


@pytest.mark.parametrize('initial_support', [False, True])
def test_campaign_completion_offers_exact_regeneration_without_changing_saved_history(stack, tmp_path, monkeypatch, initial_support):
    app, campaign, original, completed = completed_discovery(stack, tmp_path, monkeypatch, initial_support=initial_support)
    assert completed['outcome'] == 'usable_update'
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    assert event['campaign_discovery'] == {
        'campaign_id': campaign['campaign_id'], 'shortlist_id': original['shortlist_id'],
        'regeneration_href': '/inbox/' + event['event_id'] + '/regenerate', 'reason': None}
    assert [p['publication_id'] for p in event['publications']] == completed['publication_ids']
    assert app.campaigns.read_shortlist(original['shortlist_id'], HUMAN, include_synthetic=True) == original
    assert app.campaigns.read_campaign(campaign['campaign_id'], HUMAN)['shortlist_version'] == 1


def test_explicit_marketer_action_saves_attributed_current_successor_and_reopens_exact_retry(stack, tmp_path, monkeypatch):
    from dataclasses import replace
    from smi_tasks import CampaignRecommendations, AcquisitionTasks
    from smi_campaigns import CampaignStore
    from test_campaigns import AUTOMATION, BRIEF
    app, campaign, original, completed = completed_discovery(stack, tmp_path, monkeypatch)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    options = dict(brief_id=campaign['brief_id'], expected_brief_version=1, expected_shortlist_version=1,
                   request_id='explicit-regeneration', include_synthetic=True)
    from test_criteria_interpretation import configured
    app.campaigns, _, unused_model = configured((app.campaigns,))
    saved = app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options)
    assert unused_model.calls == []
    successor = app.campaigns.read_shortlist(saved['shortlist_id'], HUMAN, include_synthetic=True)
    assert successor['version'] == 2 and successor['selected'][0]['account_key']['native_id'] == 'creator-1'
    assert successor['method_version'] == original['method_version']
    assert successor['status'] == 'generated' and successor['recorded_by'] == AUTOMATION.actor_id
    assert successor['selected'][0]['acknowledged_unknowns'] == []
    assert {s['publication_id'] for s in successor['selected'][0]['support_manifest']} == set(completed['publication_ids'])
    app.tasks.migrate()
    action = app.read_regeneration('explicit-regeneration', HUMAN)
    assert action['initiator'] == {'actor_id': HUMAN.actor_id, 'kind': 'human'}
    assert action['event_id'] == event['event_id'] and action['source_shortlist_id'] == original['shortlist_id']
    app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, objective='Later needs'), HUMAN,
                              expected_version=1, request_id='later-brief')
    freeze_clock(monkeypatch, '2027-01-01T00:00:00+00:00')
    app.tasks.route.manifest_path.unlink()
    restarted = CampaignRecommendations(CampaignStore(app.tasks.db), AcquisitionTasks(app.tasks.db))
    assert restarted.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options) == saved
    assert restarted.read_regeneration('explicit-regeneration', HUMAN) == action
    assert restarted.campaigns.read_shortlist(original['shortlist_id'], HUMAN, include_synthetic=True)['selected'] == original['selected']
    assert restarted.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 2


def test_http_restart_journey_requires_action_preserves_history_and_rejects_forged_authority(stack, tmp_path, monkeypatch):
    import json
    from smi_review import ReviewApp
    from decisions_support import body, heads, served
    from test_review import request
    from test_knowledge_queries import publish_account
    from dataclasses import replace
    from test_campaigns import BRIEF
    app, campaign, original, completed = completed_discovery(stack, tmp_path, monkeypatch)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    offer = '/regeneration-offers/' + event['event_id']
    action = offer + '/accept'
    publish_account(stack, 'after-discovery', native_id='current-account')
    revised = app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, platforms=('test', 'tiktok')), HUMAN,
                                       expected_version=1, request_id='current-context')
    with served(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as client:
        from s29_support import open_inbox
        assert request(client.url, path='/inbox')[0] == 200
        links = open_inbox(client.url).hrefs
        assert '/?view=offer&offer=' + event['event_id'] in links and any(completed['publication_ids'][0] in href for href in links)
        _, page = client.get(offer)
        assert 'accept_regeneration' in page['allowed_actions'] and page['data']['method'] == 'deterministic'
        assert page['data']['campaign']['brief_id'] == revised['brief_id']
        assert page['data']['campaign']['brief_version'] == 2 and page['data']['campaign']['shortlist_version'] == 1
        fields = body(target=revised['brief_id'], expected_head=heads(2, 1), payload={'interpretation_id': None})
        assert app.campaigns.read_campaign(campaign['campaign_id'], HUMAN)['shortlist_version'] == 1
        for forged in ('actor', 'producer', 'method', 'ranked', 'provider', 'cost', 'approval', 'origin'):
            status, error = client.post(action, {**fields, 'payload': {**fields['payload'], forged: 'forged-authority'}})
            assert status == 400 and error['error']['code'] == 'invalid_request' and 'forged-authority' not in json.dumps(error)
            # The same forged key beside the four envelope keys, as the base form field was.
            status, error = client.post(action, {**fields, forged: 'forged-authority'})
            assert status == 400 and error['error']['code'] == 'invalid_request' and 'forged-authority' not in json.dumps(error), forged
        assert client.post(action, fields, headers={'Origin': 'http://evil.invalid'})[0] == 403
        assert client.post(action, fields, headers={'Host': 'evil.invalid'})[0] == 403
        assert client.post(action, fields, csrf=False, headers={'X-CSRF-Token': 'bad'})[0] == 403
        status, page = client.post(action, fields)
        assert status == 200, page
        saved_path = '/shortlists/' + page['receipt']['successor_shortlist_id']
        status, saved = client.get(saved_path)
        assert status == 200 and saved['data']['shortlist_id'] == page['receipt']['successor_shortlist_id']
        assert client.post(action, fields)[1]['receipt']['successor_shortlist_id'] == saved_path.split('/')[-1]
    with served(ReviewApp(app.tasks.db, HUMAN.actor_id)) as client:
        assert client.get(saved_path)[0] == 200
        assert client.get('/shortlists/' + original['shortlist_id'])[0] == 200
        history = client.get('/campaigns/' + campaign['campaign_id'] + '/shortlists')[1]['data']['shortlists']
        assert {saved_path.split('/')[-1], original['shortlist_id']} <= {s['shortlist_id'] for s in history}
        page = client.get(offer)[1]['data']
        assert page['actions'][0]['initiator']['actor_id'] == HUMAN.actor_id and page['successor_shortlist_id'] == saved_path.split('/')[-1]
        assert client.post(action, fields)[1]['receipt']['successor_shortlist_id'] == saved_path.split('/')[-1]
    successor = app.campaigns.read_shortlist(saved_path.split('/')[-1], HUMAN)
    assert successor['brief_id'] == revised['brief_id'] and successor['version'] == 2
    assert successor['selected'][0]['account_key']['native_id'] == 'current-account'
    assert app.campaigns.read_shortlist(original['shortlist_id'], HUMAN)['selected'] == original['selected']


@pytest.mark.parametrize('mode,outcome,offered', [('partial', 'partial_update', True), ('none', 'no_usable_update', False), ('failure', 'failure', False)])
def test_notification_offers_only_actual_usable_published_campaign_updates(stack, tmp_path, monkeypatch, mode, outcome, offered):
    from smi_ingestion.evidence import EvidenceError
    from test_campaigns import AUTOMATION
    app, campaign, original, completed = completed_discovery(stack, tmp_path, monkeypatch, mode=mode)
    assert completed['outcome'] == outcome
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    assert bool(event['campaign_discovery']['regeneration_href']) is offered
    if not offered:
        assert 'No new publication.' in event['message']
        with pytest.raises(EvidenceError, match='campaign_regeneration_unavailable'):
            app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, brief_id=campaign['brief_id'],
                expected_brief_version=1, expected_shortlist_version=1, request_id='not-offered')
    assert app.campaigns.read_campaign(campaign['campaign_id'], HUMAN)['shortlist_version'] == 1
    assert app.campaigns.read_shortlist(original['shortlist_id'], HUMAN, include_synthetic=True) == original


def test_ranked_regeneration_preserves_actual_method_and_completed_retry_never_calls_again(stack, tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import replace
    from smi_campaigns import CampaignStore
    from smi_tasks import AcquisitionTasks, CampaignRecommendations
    from test_campaigns import AUTOMATION, BRIEF
    app, campaign, original, _ = completed_discovery(stack, tmp_path, monkeypatch, ranked=True)
    transport = app.campaigns.model_transport
    assert transport.calls == []  # Original empty ranked assessment made no call.
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    options = dict(brief_id=campaign['brief_id'], expected_brief_version=1, expected_shortlist_version=1,
                   request_id='ranked-action', include_synthetic=True)
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options), range(2)))
    saved = next(r for r in results if r.get('shortlist_id'))
    successor = app.campaigns.read_shortlist(saved['shortlist_id'], HUMAN, include_synthetic=True)
    assert successor['ordering'] == 'llm_assessment_order' and successor['method_version'] == original['method_version']
    assert successor['ranking_assessment']['status'] == 'succeeded'
    assert successor['ranking_assessment']['operation_id']
    assert len(transport.calls) == 1
    app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, objective='Changed after completion'), HUMAN,
                              expected_version=1, request_id='later')
    restarted = CampaignRecommendations(CampaignStore(app.tasks.db), AcquisitionTasks(app.tasks.db))
    assert restarted.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options) == saved
    assert len(transport.calls) == 1
    assert restarted.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 2


def test_regeneration_identity_retains_body_actual_actor_and_server_producer(stack, tmp_path, monkeypatch):
    from smi_ingestion.evidence import EvidenceError
    from smi_ingestion.evidence_sets import ActorContext
    from test_campaigns import AUTOMATION
    app, campaign, _, _ = completed_discovery(stack, tmp_path, monkeypatch)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    options = dict(brief_id=campaign['brief_id'], expected_brief_version=1, expected_shortlist_version=1,
                   request_id='identity', include_synthetic=True)
    app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options)
    changes = [({'expected_shortlist_version': 2}, HUMAN, AUTOMATION), ({'include_synthetic': False}, HUMAN, AUTOMATION),
               ({}, ActorContext('local', 'other-marketer', 'human'), AUTOMATION),
               ({}, HUMAN, ActorContext('local', 'other-automation', 'automation'))]
    for changed, actor, producer in changes:
        with pytest.raises(EvidenceError, match='campaign_regeneration_request_conflict'):
            app.regenerate(event['event_id'], actor, producer=producer, **{**options, **changed})
    with pytest.raises(EvidenceError, match='human_action_required'):
        app.regenerate(event['event_id'], AUTOMATION, producer=AUTOMATION, **options)
    with pytest.raises(EvidenceError, match='campaign_task_authority_required'):
        app.regenerate(event['event_id'], HUMAN, producer=changes[-1][2], **{**options, 'request_id': 'unauthorized'})


@pytest.mark.parametrize('changed', ['brief', 'shortlist'])
def test_stale_http_action_preserves_retry_context_and_recovers_with_new_current_request(stack, tmp_path, monkeypatch, changed):
    from dataclasses import replace
    from smi_review import ReviewApp
    from test_campaigns import AUTOMATION, BRIEF
    from decisions_support import body, heads, served
    app, campaign, _, _ = completed_discovery(stack, tmp_path, monkeypatch)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    offer = '/regeneration-offers/' + event['event_id']
    with served(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as client:

        def current_body():
            context = client.get(offer)[1]['data']['campaign']
            return body(target=context['brief_id'], expected_head=heads(context['brief_version'], context['shortlist_version']),
                        payload={'interpretation_id': None})
        fields = current_body()
        if changed == 'brief':
            app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, objective='New campaign context'), HUMAN,
                                      expected_version=1, request_id='changed')
        else:
            app.campaigns.recommend(campaign['campaign_id'], campaign['brief_id'], AUTOMATION,
                expected_brief_version=1, expected_shortlist_version=1, request_id='another-save')
        status, page = client.post(offer + '/accept', fields)
        assert status == 409 and page['error']['reason'] == changed + '_version_conflict'
        assert page['error']['expected_head'] == 1 and page['error']['current_head'] == 2
        fresh = current_body()
        assert fresh['request_id'] != fields['request_id']
        status, page = client.post(offer + '/accept', fresh)
        assert status == 200, page
        saved = app.campaigns.read_shortlist(page['receipt']['successor_shortlist_id'], HUMAN)
        assert saved['version'] == (2 if changed == 'brief' else 3)
        assert saved['execution_profile']['brief_version'] == (2 if changed == 'brief' else 1)


@pytest.mark.parametrize('policy', ['withdrawn', 'display_denied'])
def test_unavailable_publication_withholds_offer_and_source_wording_on_action_and_errors(stack, tmp_path, monkeypatch, policy):
    import json
    from smi_knowledge import KnowledgePublications
    from smi_review import ReviewApp
    from decisions_support import body, heads, served
    from test_review import request
    app, campaign, original, completed = completed_discovery(stack, tmp_path, monkeypatch, display_denied=policy == 'display_denied')
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    offer = '/regeneration-offers/' + event['event_id']
    publication = KnowledgePublications(app.tasks.db).read(completed['publication_ids'][0], HUMAN, include_synthetic=True)
    with served(ReviewApp(app.tasks.db, HUMAN.actor_id)) as client:
        url = client.url
        fields = body(target=campaign['brief_id'], expected_head=heads(1, 1), payload={'interpretation_id': None})
        observation = publication['members'][0]['observation_id']
        if policy == 'withdrawn':
            stack[1].revoke(observation)
        for path in ('/inbox', '/inbox/' + event['event_id']):
            status, _, page = request(url, path=path)
            assert status == 200
            from s29_support import open_inbox
            opened = open_inbox(url, path)
            assert [item['event_id'] for item in opened.items] == [event['event_id']]
            page += opened.everything
            assert '/knowledge/publications/' + completed['publication_ids'][0] not in page
            assert 'source-only-regeneration-secret' not in page and 'creator-1' not in page and 'synthetic://' not in page
            assert 'Offer to regenerate' not in page and 'Regenerate and save successor' not in page
        status, page = client.get(offer)
        assert status == 200 and 'accept_regeneration' not in page['allowed_actions']
        page = json.dumps(page)
        assert '/knowledge/publications/' not in page and completed['publication_ids'][0] not in page
        assert 'source-only-regeneration-secret' not in page and 'creator-1' not in page and 'synthetic://' not in page
        status, page = client.post(offer + '/accept', fields)
        assert status == 409 and page['error']['reason'] == 'campaign_regeneration_unavailable'
        page = json.dumps(page)
        assert 'source-only-regeneration-secret' not in page and 'creator-1' not in page and 'synthetic://' not in page
    assert app.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 1
    assert CompletionInbox(app.tasks.db).read(event['event_id'], HUMAN)['coverage']['published_members'] == 1



def test_nonempty_ranked_original_offers_current_context_and_retains_method_after_support_withdrawal(stack, tmp_path, monkeypatch):
    from test_campaigns import AUTOMATION
    app, campaign, original, _ = completed_discovery(stack, tmp_path, monkeypatch, ranked=True, initial_support=True)
    assert len(original['selected']) == 1
    assert len(app.campaigns.model_transport.calls) == 1
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    assert app.regeneration_offer(event['event_id'], HUMAN)['ranked'] is True
    for support in original['selected'][0]['support_manifest']:
        stack[1].revoke(support['observation_id'])
    offer = app.regeneration_offer(event['event_id'], HUMAN)
    assert offer['ranked'] is True and 'Hero Cushion' not in str(offer['actions'])
    saved = app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, brief_id=campaign['brief_id'],
        expected_brief_version=1, expected_shortlist_version=1, request_id='ranked-after-withdrawal', include_synthetic=True)
    successor = app.campaigns.read_shortlist(saved['shortlist_id'], HUMAN, include_synthetic=True)
    assert successor['method_version'] == original['method_version'] and successor['ordering'] == 'llm_assessment_order'
    assert len(app.campaigns.model_transport.calls) == 2
    assert app.regeneration_offer(event['event_id'], HUMAN)['actions'][0]['outcome']['shortlist_id'] == saved['shortlist_id']



def test_interruption_after_ranked_save_reopens_same_successor_without_redispatch_after_withdrawal(stack, tmp_path, monkeypatch):
    import psycopg
    from dataclasses import replace
    from smi_campaigns import CampaignStore
    from smi_tasks import CampaignRecommendations, AcquisitionTasks
    from smi_knowledge import KnowledgePublications
    from test_campaigns import AUTOMATION, BRIEF
    app, campaign, _, completed = completed_discovery(stack, tmp_path, monkeypatch, ranked=True)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    options = dict(brief_id=campaign['brief_id'], expected_brief_version=1, expected_shortlist_version=1,
                   request_id='lost-action-ack', include_synthetic=True)
    with app.tasks.db.connect() as setup:
        setup.execute("CREATE FUNCTION interrupt_regeneration() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'lost action acknowledgment'; END $$")
        setup.execute('CREATE TRIGGER interrupt_regeneration BEFORE UPDATE ON campaign_regeneration_requests FOR EACH ROW EXECUTE FUNCTION interrupt_regeneration()')
    with pytest.raises(psycopg.Error):
        app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options)
    action = app.read_regeneration('lost-action-ack', HUMAN)
    assert action['outcome'] is None and len(app.campaigns.model_transport.calls) == 1
    publication = KnowledgePublications(app.tasks.db).read(completed['publication_ids'][0], HUMAN, include_synthetic=True)
    stack[1].revoke(publication['members'][0]['observation_id'])
    app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, objective='After interrupted acknowledgment'), HUMAN,
                              expected_version=1, request_id='changed-after-save')
    with app.tasks.db.connect() as setup:
        setup.execute('DROP TRIGGER interrupt_regeneration ON campaign_regeneration_requests')
    restarted = CampaignRecommendations(CampaignStore(app.tasks.db), AcquisitionTasks(app.tasks.db, authority=app.tasks.authority))
    saved = restarted.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options)
    assert saved['shortlist_id'] and restarted.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 2
    assert len(app.campaigns.model_transport.calls) == 1
    assert restarted.read_regeneration('lost-action-ack', HUMAN)['outcome'] == saved
    successor = restarted.campaigns.read_shortlist(saved['shortlist_id'], HUMAN, include_synthetic=True)
    assert successor['selected'][0]['reason'] is None and successor['selected'][0]['support_manifest'] is None
    assert restarted.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options) == saved


def test_ranked_action_failure_is_visible_without_deterministic_fallback_or_later_reissue(stack, tmp_path, monkeypatch):
    from smi_campaigns import CampaignStore
    from smi_tasks import AcquisitionTasks, CampaignRecommendations
    from test_campaigns import AUTOMATION
    app, campaign, _, _ = completed_discovery(stack, tmp_path, monkeypatch, ranked=True)
    configured_store = app.campaigns
    app.campaigns = CampaignStore(app.tasks.db)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    options = dict(brief_id=campaign['brief_id'], expected_brief_version=1, expected_shortlist_version=1,
                   request_id='blocked-model', include_synthetic=True)
    blocked = app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options)
    assert blocked['status'] == 'blocked' and blocked['reason'] == 'model_route_unavailable'
    assert blocked['shortlist_id'] is None and app.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 1
    restarted = CampaignRecommendations(configured_store, AcquisitionTasks(app.tasks.db))
    assert restarted.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options) == blocked
    assert configured_store.model_transport.calls == []
    assert restarted.regeneration_offer(event['event_id'], HUMAN)['actions'][0]['outcome'] == blocked



def test_same_ranked_action_can_reopen_in_flight_without_holding_database_locks_or_calling_again(stack, tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event
    from test_campaigns import AUTOMATION
    app, campaign, _, _ = completed_discovery(stack, tmp_path, monkeypatch, ranked=True)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    entered, release = Event(), Event()
    def pause_external_transport():
        entered.set()
        assert release.wait(10)
    app.campaigns.model_transport.on_call = pause_external_transport
    options = dict(brief_id=campaign['brief_id'], expected_brief_version=1, expected_shortlist_version=1,
                   request_id='in-flight', include_synthetic=True)
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(app.regenerate, event['event_id'], HUMAN, producer=AUTOMATION, **options)
        try:
            assert entered.wait(10)
            duplicate = executor.submit(app.regenerate, event['event_id'], HUMAN, producer=AUTOMATION, **options).result(timeout=5)
            assert duplicate['status'] == 'in_progress' and duplicate['shortlist_id'] is None
            assert app.read_regeneration('in-flight', HUMAN)['outcome'] is None
        finally:
            release.set()
        saved = first.result(timeout=10)
    assert saved['shortlist_id'] and len(app.campaigns.model_transport.calls) == 1
    assert app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, **options) == saved


def test_http_recovers_exact_interrupted_action_after_restart_without_appending_another_successor(stack, tmp_path, monkeypatch):
    from smi_review import ReviewApp
    from decisions_support import body, heads, served
    app, campaign, original, _ = completed_discovery(stack, tmp_path, monkeypatch)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    action = '/regeneration-offers/' + event['event_id'] + '/accept'
    with app.tasks.db.connect() as setup:
        setup.execute("CREATE FUNCTION interrupt_action_receipt() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'interrupted receipt'; END $$")
        setup.execute('CREATE TRIGGER interrupt_action_receipt BEFORE UPDATE ON campaign_regeneration_requests FOR EACH ROW EXECUTE FUNCTION interrupt_action_receipt()')
    fields = body(target=campaign['brief_id'], expected_head=heads(1, 1), payload={'interpretation_id': None})
    with served(ReviewApp(app.tasks.db, HUMAN.actor_id, offline_route=app.tasks.route)) as first:
        status, page = first.post(action, fields)
    assert status == 503 and page['error']['code'] == 'unavailable'
    assert app.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 2
    with app.tasks.db.connect() as setup:
        setup.execute('DROP TRIGGER interrupt_action_receipt ON campaign_regeneration_requests')
    with served(ReviewApp(app.tasks.db, HUMAN.actor_id)) as client:
        status, page = client.get('/regenerations/' + fields['request_id'])
        assert status == 200 and page['data']['outcome'] is None
        assert page['data']['request_id'] == fields['request_id']
        assert page['data']['body']['expected_shortlist_version'] == 1 and page['data']['body']['expected_brief_version'] == 1
        status, page = client.post(action, fields)
        assert status == 200, page
        assert client.get('/shortlists/' + page['receipt']['successor_shortlist_id'])[0] == 200
        assert app.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 2


def test_offer_shows_current_human_needs_and_generated_profile_provenance_before_selection(stack, tmp_path, monkeypatch):
    from dataclasses import replace
    from smi_review import ReviewApp
    from test_campaigns import BRIEF
    from test_criteria_interpretation import configured
    from decisions_support import served
    app, campaign, _, _ = completed_discovery(stack, tmp_path, monkeypatch)
    current = app.campaigns.revise_brief(campaign['campaign_id'], replace(BRIEF, original_input='Exclude PR <script>needs</script>'), HUMAN,
        expected_version=1, request_id='new-needs')
    model, _, _ = configured((app.campaigns,))
    interpretation = model.interpret_criteria(campaign['campaign_id'], current['brief_id'], HUMAN,
        expected_version=2, request_id='visible-profile')
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    with served(ReviewApp(app.tasks.db, HUMAN.actor_id)) as client:
        offer = client.get('/regeneration-offers/' + event['event_id'])[1]['data']['campaign']
        brief = client.get('/briefs/' + offer['brief_id'])[1]['data']
        assert brief['document']['original_input'] == 'Exclude PR <script>needs</script>' and brief['executable_profile']['criteria']
        assert interpretation['interpretation_id'] in [i['interpretation_id'] for i in offer['interpretations']]
        generated = client.get('/interpretations/' + interpretation['interpretation_id'])[1]['data']['generated_criteria']
        assert {c['label'] for c in generated} == {'Exclude PR', 'Prefer skincare'}
        configuration = client.get('/interpretations/' + interpretation['interpretation_id'])[1]['data']['configuration']
        assert configuration['model_version'] == 'synthetic-model-revision-v1'
        assert configuration['method_version'] == 'campaign-criteria-responses-v1'



def test_public_request_preclaim_cannot_supply_the_regeneration_assessment(stack, tmp_path, monkeypatch):
    from test_campaigns import AUTOMATION
    app, campaign, _, _ = completed_discovery(stack, tmp_path, monkeypatch)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    preclaimed = app.campaigns.recommend(campaign['campaign_id'], campaign['brief_id'], AUTOMATION,
        expected_brief_version=1, expected_shortlist_version=1, request_id='regeneration:collision')
    saved = app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, brief_id=campaign['brief_id'],
        expected_brief_version=1, expected_shortlist_version=2, request_id='collision', include_synthetic=True)
    assert saved['shortlist_id'] != preclaimed['shortlist_id'] and saved['version'] == 3
    assert app.campaigns.read_shortlist(saved['shortlist_id'], HUMAN, include_synthetic=True)['selected'][0]['account_key']['native_id'] == 'creator-1'


def test_competing_new_actions_preserve_expected_head_instead_of_appending_both(stack, tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from smi_ingestion.evidence import EvidenceError
    from test_campaigns import AUTOMATION
    app, campaign, _, _ = completed_discovery(stack, tmp_path, monkeypatch)
    event = CompletionInbox(app.tasks.db).list(HUMAN)[0]
    def submit(request_id):
        try:
            return app.regenerate(event['event_id'], HUMAN, producer=AUTOMATION, brief_id=campaign['brief_id'],
                expected_brief_version=1, expected_shortlist_version=1, request_id=request_id)
        except EvidenceError as error:
            return error.code
    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(submit, ['one', 'two']))
    assert sum(isinstance(r, dict) and r.get('shortlist_id') is not None for r in results) == 1
    assert 'shortlist_version_conflict' in results
    assert app.campaigns.list_campaigns(HUMAN)[0]['shortlist_version'] == 2
