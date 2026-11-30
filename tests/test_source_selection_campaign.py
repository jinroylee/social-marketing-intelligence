"""S11 R55: the campaign coverage admission path pins the capability and the selection policy under its digest."""

from dataclasses import replace

from smi_ingestion.adapters import capabilities
from smi_tasks.contracts import execution_configuration_digest
from smi_tasks.discovery import SelectionPolicy
from test_campaign_coverage import journey, recommend
from test_publications import HUMAN


POLICY = {'version': 'pilot-selection-1', 'method': 'bounded-recency-engagement-v1', 'recency_rule': 'published_at_desc',
          'recency_bucket_days': 1, 'engagement_rule': 'route_primary_metric_desc', 'trend_baseline': 'none',
          'unknown_disposition': 'after_known'}


def test_r55_campaign_discovery_task_pins_capability_and_policy(stack, tmp_path):
    app, campaign, _ = journey(stack, tmp_path)
    app.tasks.route = replace(app.tasks.route, selection=SelectionPolicy(**POLICY))
    result = recommend(app, campaign)
    enrichment = app.read(result['shortlist_id'], HUMAN)['enrichment']
    assert enrichment['status'] == 'submitted'
    task = app.tasks.read(enrichment['task_id'], HUMAN)
    assert task['origin'] == 'campaign'
    assert task['scope']['capability'] == capabilities.pin('offline-keyword-json')
    assert task['scope']['selection_policy'] == POLICY
    with app.tasks.db.connect() as connection:
        manifest_path = connection.execute('SELECT manifest_path FROM acquisition_tasks WHERE id=%s', (task['task_id'],)).fetchone()['manifest_path']
    scope = dict(task['scope'])
    digest = scope.pop('execution_digest')
    assert digest == execution_configuration_digest(scope, task['limits'], manifest_path)
    assert task['selection']['status'] == 'not_started'


def test_r55_campaign_discovery_without_policy_pins_only_capability(stack, tmp_path):
    app, campaign, _ = journey(stack, tmp_path)
    task = app.tasks.read(app.read(recommend(app, campaign)['shortlist_id'], HUMAN)['enrichment']['task_id'], HUMAN)
    assert task['scope']['capability']['entry_digest'] == capabilities.BASELINE_DIGESTS['offline-keyword-json']
    assert 'selection_policy' not in task['scope']
    assert task['selection'] == {'status': 'source_response_order', 'capability': task['scope']['capability']}
