"""S13 AC13 (E29): the existing task callers give the same result as before S13.

The oracle is literal: each expected value below is written from the same F13 fixture (a completed
campaign task with one input and one queued campaign task; the R14 shortlist of the campaign coverage
journey). ``shape`` replaces each generated UUID, time and SHA-256 digest with a placeholder, and the
test compares every other key and value. The S13 reader change (S13-G20) changes no valid value, so
these literals hold before and after S13; the TR4 composition is the only new read and has its own rows.
"""

from __future__ import annotations

import json
import re

from smi_ingestion.evidence_sets import ActorContext
from smi_tasks import AcquisitionTasks, CompletionInbox, TaskAuthority, TaskLineage
from task_events_support import HUMAN, campaign_task, run
from test_cli import _cli
from test_tasks import submit

TIME = re.compile(r'^\d{4}-\d\d-\d\dT')


def shape(value):
    """``value`` with each UUID, time and SHA-256 digest replaced by a placeholder."""
    if isinstance(value, dict):
        return {k: shape(v) for k, v in value.items()}
    if isinstance(value, list):
        return [shape(v) for v in value]
    if isinstance(value, str) and re.search(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', value):
        return re.sub(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', '<uuid>', value)
    if isinstance(value, str) and TIME.match(value):
        return '<time>'
    if isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value):
        return '<sha256>'
    return value


READ = {'task_id': '<uuid>',
        'workspace_id': 'local',
        'request_id': 'task',
        'discovery_history': None,
        'selection': {'status': 'not_applicable'},
        'supplementation': None,
        'daily_allowance': None,
        'origin': 'campaign',
        'initiator': {'actor_id': 'task-marketer', 'kind': 'human'},
        'scope_version': 'campaign-offline-v1',
        'scope': {'route': 'fixture-json',
                  'purpose': 'Fill campaign account coverage',
                  'brief_id': '<uuid>',
                  'references': ['synthetic://account/0'],
                  'campaign_id': '<uuid>',
                  'brief_version': 1,
                  'manifest_hash': '<sha256>',
                  'route_version': 'offline-fixture-v1'},
        'limits': {'max_bytes': 1048576, 'max_pages': 10, 'max_records': 10, 'max_requests': 10},
        'attempt_limit': 1,
        'status': 'completed',
        'progress': {'phase': 'completed'},
        'outcome': 'usable_update',
        'coverage': {'scope': 'bounded_requested_input',
                     'issues': [],
                     'bytes_used': 64,
                     'unresolved': 1,
                     'requests_used': 1,
                     'input_coverage': 'complete_for_requested_input',
                     'interpretation': {'status': 'prepared',
                                        'run_ids': ['<uuid>'],
                                        'catalogs': [{'digest': '<sha256>', 'catalog_id': 'beauty-caption-lexicon-v1'}],
                                        'coverage': {'members': 1,
                                                     'catalogs': [{'digest': '<sha256>',
                                                                   'run_id': '<uuid>',
                                                                   'coverage': {'members': 1,
                                                                                'producer': {'kind': 'automation',
                                                                                             'actor_id': 'offline-task-worker'},
                                                                                'processed': 0,
                                                                                'not_retained': 0,
                                                                                'zero_matches': 0,
                                                                                'support_digest': '<sha256>',
                                                                                'interpretations': 0,
                                                                                'missing_caption': 1,
                                                                                'include_synthetic': True},
                                                                   'catalog_id': 'beauty-caption-lexicon-v1'}],
                                                     'processed': 0,
                                                     'not_retained': 0,
                                                     'zero_matches': 0,
                                                     'interpretations': 0,
                                                     'missing_caption': 1},
                                        'producer': {'kind': 'automation', 'actor_id': 'offline-task-worker'},
                                        'request_id': 'task:<uuid>',
                                        'method_version': 'caption-literal-rules-v1',
                                        'interpretation_ids': []},
                     'missing_fields': [],
                     'market_coverage': 'unknown',
                     'eligible_members': 1,
                     'remaining_inputs': 0,
                     'requested_inputs': 1,
                     'published_members': 1,
                     'unchanged_members': 0,
                     'unpublished_members': 0,
                     'ingested_observations': 1,
                     'collected_observations': 1,
                     'ineligible_observations': 0,
                     'quarantined_observations': 0},
        'execution': {'state': 'completed', 'execution_id': '<uuid>', 'owner': {'kind': 'automation', 'actor_id': 'offline-task-worker'}},
        'failure': None,
        'submitted_at': '<time>',
        'finished_at': '<time>',
        'proposal_approval': None,
        'publication_ids': ['<uuid>'],
        'attempts': [{'attempt_id': '<uuid>',
                      'number': 1,
                      'run_id': '<uuid>',
                      'producer': {'actor_id': 'offline-task-worker', 'kind': 'automation'},
                      'resumed_by': [],
                      'recovery_count': 0,
                      'publication_support': [{'metric_ids': [],
                                               'assertion_ids': ['<uuid>'],
                                               'derivation_id': '<uuid>',
                                               'observation_id': '<uuid>'}],
                      'phases': ['collecting',
                                 'evidence_committed',
                                 'canonical_committed',
                                 'publication_prepared',
                                 'interpretation_prepared',
                                 'completed'],
                      'started_at': '<time>',
                      'finished_at': '<time>'}]}

LIST = [{'task_id': '<uuid>', 'status': 'queued', 'outcome': None, 'submitted_at': '<time>'},
        {'task_id': '<uuid>', 'status': 'completed', 'outcome': 'usable_update', 'submitted_at': '<time>'}]

LINEAGE = {'task_id': '<uuid>',
           'workspace_id': 'local',
           'authority': {'origin': 'campaign',
                         'initiator': {'actor_id': 'task-marketer', 'kind': 'human'},
                         'scope_version': 'campaign-offline-v1',
                         'route': 'fixture-json',
                         'route_version': 'offline-fixture-v1',
                         'campaign_id': '<uuid>',
                         'brief_id': '<uuid>',
                         'brief_version': 1,
                         'approval': None},
           'status': 'completed',
           'outcome': 'usable_update',
           'submitted_at': '<time>',
           'finished_at': '<time>',
           'execution': {'state': 'completed', 'execution_id': '<uuid>', 'owner': {'kind': 'automation', 'actor_id': 'offline-task-worker'}},
           'progress': {'phase': 'completed'},
           'failure': None,
           'historical_coverage': {'collected_observations': 1,
                                   'ingested_observations': 1,
                                   'published_members': 1,
                                   'quarantined_observations': 0,
                                   'requested_inputs': 1,
                                   'remaining_inputs': 0,
                                   'requests_used': 1,
                                   'bytes_used': 64,
                                   'eligible_members': 1,
                                   'unchanged_members': 0,
                                   'unpublished_members': 0,
                                   'ineligible_observations': 0,
                                   'interpretation_status': 'prepared',
                                   'interpretation_members': 1,
                                   'interpretation_processed': 0,
                                   'interpretation_missing_caption': 1,
                                   'interpretation_zero_matches': 0,
                                   'interpretation_not_retained': 0,
                                   'interpretation_claims': 0},
           'limits': {'max_bytes': 1048576, 'max_pages': 10, 'max_records': 10, 'max_requests': 10},
           'attempt_limit': 1,
           'attempts': [{'attempt_id': '<uuid>',
                         'number': 1,
                         'producer': {'actor_id': 'offline-task-worker', 'kind': 'automation'},
                         'resumed_by': [],
                         'recovery_count': 0,
                         'phases': ['collecting',
                                    'evidence_committed',
                                    'canonical_committed',
                                    'publication_prepared',
                                    'interpretation_prepared',
                                    'completed'],
                         'started_at': '<time>',
                         'finished_at': '<time>',
                         'run': {'run_id': '<uuid>',
                                 'status': 'completed',
                                 'input_complete': True,
                                 'created_at': '<time>',
                                 'requests_used': 1,
                                 'bytes_used': 64,
                                 'records_used': 1,
                                 'counts': {'applied': 1},
                                 'issue_count': 0,
                                 'waiting': None,
                                 'observations': [{'observation_id': '<uuid>',
                                                   'status': 'applied',
                                                   'synthetic': True,
                                                   'source': {'adapter': 'fixture-json', 'provider': 'offline-synthetic', 'format_version': 'v1'},
                                                   'availability': 'available',
                                                   'reason': None,
                                                   'captured_at': '<time>',
                                                   'source_as_of': None,
                                                   'ingested_at': '<time>',
                                                   'derivations': [{'derivation_id': '<uuid>',
                                                                    'mapper_key': 'fixture-json:v1',
                                                                    'policy_version': 'canonical-v1',
                                                                    'support_status': 'current',
                                                                    'derived_at': '<time>'}],
                                                   'derivations_truncated': False}],
                                 'observations_truncated': False,
                                 'limits': {'observations': 100, 'derivations_per_observation': 20}},
                         'prepared_support': [{'metric_ids': [],
                                               'assertion_ids': ['<uuid>'],
                                               'derivation_id': '<uuid>',
                                               'observation_id': '<uuid>'}]}],
           'publications': [{'publication_id': '<uuid>',
                             'published_at': '<time>',
                             'producer': {'actor_id': 'offline-task-worker', 'kind': 'automation'},
                             'method_version': 'ingested-support-publication-v1',
                             'coverage': {'scope': 'selected_ingested_support', 'members': 1, 'interpretations': 0},
                             'support': [{'observation_id': '<uuid>',
                                          'derivation_id': '<uuid>',
                                          'assertion_ids': ['<uuid>'],
                                          'metric_ids': [],
                                          'support_status': 'current',
                                          'availability': 'available'}],
                             'availability': 'available',
                             'current_support': {'available_members': 1, 'unavailable_members': 0},
                             'href': '/knowledge/publications/<uuid>?include_synthetic=yes'}],
           'stages': {'queue': 'accepted',
                      'source': 'completed',
                      'ingestion': 'completed',
                      'publication': 'published',
                      'completion': 'usable_update'},
           'costs': {'operations': [], 'truncated': False, 'limit': 100, 'coverage': 'unknown'},
           'include_synthetic': True,
           'snapshot': 'independent_committed_owner_reads',
           'market_coverage': 'unknown'}

INBOX = [{'event_id': '<uuid>',
          'task_id': '<uuid>',
          'task_href': '/tasks/<uuid>',
          'created_at': '<time>',
          'outcome': 'usable_update',
          'message': 'Usable update completed. Published members: 1; currently available: 1. Remaining inputs: 0.',
          'coverage': {'scope': 'bounded_requested_input',
                       'issues': [],
                       'bytes_used': 64,
                       'unresolved': 1,
                       'requests_used': 1,
                       'input_coverage': 'complete_for_requested_input',
                       'interpretation': {'status': 'prepared',
                                          'run_ids': ['<uuid>'],
                                          'catalogs': [{'digest': '<sha256>', 'catalog_id': 'beauty-caption-lexicon-v1'}],
                                          'coverage': {'members': 1,
                                                       'catalogs': [{'digest': '<sha256>',
                                                                     'run_id': '<uuid>',
                                                                     'coverage': {'members': 1,
                                                                                  'producer': {'kind': 'automation',
                                                                                               'actor_id': 'offline-task-worker'},
                                                                                  'processed': 0,
                                                                                  'not_retained': 0,
                                                                                  'zero_matches': 0,
                                                                                  'support_digest': '<sha256>',
                                                                                  'interpretations': 0,
                                                                                  'missing_caption': 1,
                                                                                  'include_synthetic': True},
                                                                     'catalog_id': 'beauty-caption-lexicon-v1'}],
                                                       'processed': 0,
                                                       'not_retained': 0,
                                                       'zero_matches': 0,
                                                       'interpretations': 0,
                                                       'missing_caption': 1},
                                          'producer': {'kind': 'automation', 'actor_id': 'offline-task-worker'},
                                          'request_id': 'task:<uuid>',
                                          'method_version': 'caption-literal-rules-v1',
                                          'interpretation_ids': []},
                       'missing_fields': [],
                       'market_coverage': 'unknown',
                       'eligible_members': 1,
                       'remaining_inputs': 0,
                       'requested_inputs': 1,
                       'published_members': 1,
                       'unchanged_members': 0,
                       'unpublished_members': 0,
                       'ingested_observations': 1,
                       'collected_observations': 1,
                       'ineligible_observations': 0,
                       'quarantined_observations': 0},
          'failure': None,
          'publications': [{'publication_id': '<uuid>',
                            'href': '/knowledge/publications/<uuid>?include_synthetic=yes',
                            'available_members': 1,
                            'unavailable_members': 0}],
          'campaign_discovery': None,
          'current_coverage': {'available_members': 1, 'unavailable_members': 0}}]

READ_TASK = {'event_id': '<uuid>',
             'task_id': '<uuid>',
             'task_href': '/tasks/<uuid>',
             'created_at': '<time>',
             'outcome': 'usable_update',
             'message': 'Usable update completed. Published members: 1; currently available: 1. Remaining inputs: 0.',
             'coverage': {'scope': 'bounded_requested_input',
                          'issues': [],
                          'bytes_used': 64,
                          'unresolved': 1,
                          'requests_used': 1,
                          'input_coverage': 'complete_for_requested_input',
                          'interpretation': {'status': 'prepared',
                                             'run_ids': ['<uuid>'],
                                             'catalogs': [{'digest': '<sha256>', 'catalog_id': 'beauty-caption-lexicon-v1'}],
                                             'coverage': {'members': 1,
                                                          'catalogs': [{'digest': '<sha256>',
                                                                        'run_id': '<uuid>',
                                                                        'coverage': {'members': 1,
                                                                                     'producer': {'kind': 'automation',
                                                                                                  'actor_id': 'offline-task-worker'},
                                                                                     'processed': 0,
                                                                                     'not_retained': 0,
                                                                                     'zero_matches': 0,
                                                                                     'support_digest': '<sha256>',
                                                                                     'interpretations': 0,
                                                                                     'missing_caption': 1,
                                                                                     'include_synthetic': True},
                                                                        'catalog_id': 'beauty-caption-lexicon-v1'}],
                                                          'processed': 0,
                                                          'not_retained': 0,
                                                          'zero_matches': 0,
                                                          'interpretations': 0,
                                                          'missing_caption': 1},
                                             'producer': {'kind': 'automation', 'actor_id': 'offline-task-worker'},
                                             'request_id': 'task:<uuid>',
                                             'method_version': 'caption-literal-rules-v1',
                                             'interpretation_ids': []},
                          'missing_fields': [],
                          'market_coverage': 'unknown',
                          'eligible_members': 1,
                          'remaining_inputs': 0,
                          'requested_inputs': 1,
                          'published_members': 1,
                          'unchanged_members': 0,
                          'unpublished_members': 0,
                          'ingested_observations': 1,
                          'collected_observations': 1,
                          'ineligible_observations': 0,
                          'quarantined_observations': 0},
             'failure': None,
             'publications': [{'publication_id': '<uuid>',
                               'href': '/knowledge/publications/<uuid>?include_synthetic=yes',
                               'available_members': 1,
                               'unavailable_members': 0}],
             'campaign_discovery': None,
             'current_coverage': {'available_members': 1, 'unavailable_members': 0}}

RUNNABLE = {'tasks': [{'task_id': '<uuid>', 'disposition': 'start'}], 'cursor': None, 'next_not_before': None}

R14 = {'shortlist_id': '<uuid>',
       'campaign_id': '<uuid>',
       'brief_id': '<uuid>',
       'comparison_id': '<uuid>',
       'version': 1,
       'status': 'generated',
       'source_shortlist_id': None,
       'recorded_by': 'comparison-worker',
       'actor_kind': 'automation',
       'recorded_at': '<time>',
       'method_version': 'current-kb-deterministic-shortlist-v1',
       'ordering': 'comparison_order',
       'selection_summary': {'empty_reason': 'no_supported_candidates_in_scope',
                             'deferred_count': 0,
                             'excluded_count': 0,
                             'selected_count': 0,
                             'candidate_count': 0},
       'criteria': [{'criterion_id': 'product-fit',
                     'label': 'Hero Cushion family mentioned in supplied captions',
                     'kind': 'product_mention',
                     'value': 'aprilskin-hero-cushion',
                     'required': True,
                     'operator': 'include',
                     'unknown_handling': 'acknowledge',
                     'importance': 'requirement'},
                    {'criterion_id': 'script-fit',
                     'label': 'Japanese-script evidence in supplied captions',
                     'kind': 'script_evidence',
                     'value': 'kana',
                     'required': True,
                     'operator': 'include',
                     'unknown_handling': 'acknowledge',
                     'importance': 'requirement'},
                    {'criterion_id': 'audience-fit',
                     'label': 'Japan audience geography',
                     'kind': 'audience_geography',
                     'value': 'JP',
                     'required': True,
                     'operator': 'include',
                     'unknown_handling': 'acknowledge',
                     'importance': 'requirement'}],
       'executable_profile': {'basis': 'human_structured_input',
                              'brief_id': '<uuid>',
                              'brief_version': 1,
                              'ranking_profile': {'status': 'unranked',
                                                  'version': 'unranked-caption-comparison-v1',
                                                  'ordering': 'marketer_known_then_dataset_encounter_order'},
                              'coverage_profile': {'scope': 'fixed_selected_observations',
                                                   'status': 'descriptive_only',
                                                   'version': 'fixed-selected-observations-v1',
                                                   'sufficiency_assessment': 'not_implemented'},
                              'baseline_unknowns': ['audience_geography', 'fees', 'availability', 'sales_effectiveness', 'recent_post_history'],
                              'criteria_profile_version': 'structured-caption-criteria-v1',
                              'comparison_method_version': 'campaign-caption-comparison-v1'},
       'execution_profile': {'ranking': 'unranked',
                             'brief_id': '<uuid>',
                             'coverage': 'bounded_current_knowledge',
                             'ordering': 'pinned_query_account_support_order',
                             'scope_digest': '<sha256>',
                             'brief_version': 1,
                             'method_version': 'current-kb-caption-comparison-v1',
                             'scope_compiler': 'human-literal-scope-v4',
                             'query_result_id': '<uuid>',
                             'catalog_contexts': [['beauty-caption-lexicon-v1', '<sha256>']],
                             'criteria_profile_version': 'structured-caption-criteria-v1',
                             'criteria_interpretation_id': None},
       'ranking_assessment': None,
       'coverage': {'retrieval': {'scope_digest': '<sha256>',
                                  'scan_bound': 5000,
                                  'metadata_inspections': 0,
                                  'candidate_inspections': 0,
                                  'publications_scanned': 0,
                                  'publication_limit': 5000,
                                  'publication_limit_reached': False,
                                  'result_limit_reached': False,
                                  'member_limit': 100,
                                  'account_limit': 100,
                                  'account_limit_reached': False},
                    'candidate_count': 0,
                    'candidate_limit': 100,
                    'candidate_limit_reached': False,
                    'discovery_seed_count': 1,
                    'ordering': 'pinned_query_account_support_order',
                    'ranking': 'unranked'},
       'coverage_assessment': {'inputs': {'candidate_ids': [], 'comparison_id': '<uuid>'},
                               'result': {'reasons': ['insufficient_quantity', 'insufficient_relevance', 'insufficient_freshness'],
                                          'sufficient': False,
                                          'fresh_candidates': 0,
                                          'stale_candidates': 0,
                                          'eligible_candidates': 0,
                                          'relevant_candidates': 0,
                                          'unknown_capture_candidates': 0},
                               'profile': {'scope': 'bounded_current_knowledge_not_market_coverage',
                                           'version': 'supported-campaign-coverage-v1',
                                           'discovery': 'first_human_product_else_brand_catalog_name_30_days_intersect_human_window_v1',
                                           'freshness': 'all_candidate_support_captures_known_not_future_and_within_30_days',
                                           'relevance': 'at_least_one_satisfied_include_criterion_with_pinned_support',
                                           'minimum_candidates': 3,
                                           'minimum_fresh_candidates': 3,
                                           'maximum_capture_age_seconds': 2592000,
                                           'minimum_relevant_candidates': 3},
                               'assessed_at': '<time>',
                               'clock_basis': 'server_utc',
                               'support_state': 'available'},
       'current_shortlist_version': 1,
       'exploratory': True,
       'review_required': False,
       'selected': [],
       'selected_count': 0,
       'producer': {'actor_id': 'comparison-worker', 'kind': 'automation'},
       'method_label': 'automated_deterministic_unranked',
       'successor_shortlist_ids': [],
       'disposition': {'status': 'submitted',
                       'reason': None,
                       'task_id': '<uuid>',
                       'task': {'execution_state': 'queued', 'outcome': None, 'reason': None}},
       'next_cursor': None,
       'result_statement': {'decision': {'shortlist_id': '<uuid>',
                                         'version': 1,
                                         'status': 'generated',
                                         'method_label': 'automated_deterministic_unranked',
                                         'producer_kind': 'automation'},
                            'population': {'candidate_count': 0,
                                           'selected_count': 0,
                                           'excluded_count': 0,
                                           'deferred_count': 0,
                                           'empty_reason': 'no_supported_candidates_in_scope'},
                            'market_coverage': {'target_market': 'JP', 'platforms': ['tiktok']},
                            'source_coverage': {'retrieval': {'scope_digest': '<sha256>',
                                                              'scan_bound': 5000,
                                                              'metadata_inspections': 0,
                                                              'candidate_inspections': 0,
                                                              'publications_scanned': 0,
                                                              'publication_limit': 5000,
                                                              'publication_limit_reached': False,
                                                              'result_limit_reached': False,
                                                              'member_limit': 100,
                                                              'account_limit': 100,
                                                              'account_limit_reached': False},
                                                'candidate_count': 0,
                                                'candidate_limit': 100,
                                                'candidate_limit_reached': False,
                                                'discovery_seed_count': 1,
                                                'ordering': 'pinned_query_account_support_order',
                                                'ranking': 'unranked'},
                            'time_window': {'publication_from': None, 'publication_to': None, 'max_age_seconds': None},
                            'method_versions': {'method_version': 'current-kb-deterministic-shortlist-v1',
                                                'criteria_profile_version': 'structured-caption-criteria-v1',
                                                'criteria_interpretation_id': None,
                                                'scope_compiler': 'human-literal-scope-v4',
                                                'coverage_profile': 'supported-campaign-coverage-v1',
                                                'ranking_profile': None},
                            'evidence': [],
                            'uncertainty': [],
                            'freshness': {'fresh_candidates': 0, 'stale_candidates': 0, 'unknown_capture_candidates': 0, 'checked_at': '<time>'},
                            'limits': ['bounded_current_knowledge',
                                       'no_audience_fee_or_sales_evidence',
                                       'no_creator_availability',
                                       'no_campaign_effectiveness',
                                       'synthetic_support_excluded',
                                       'unranked_order']}}


def test_e29_task_owner_reads_inbox_cli_and_runnable_equal_the_literal_values(stack, tmp_path):
    tasks, campaign, evidence, task_id = campaign_task(stack, tmp_path)
    run(tasks, evidence, task_id)
    queued = submit(tasks, campaign, request_id='queued')['task_id']
    read = tasks.read(task_id, HUMAN)
    assert shape(json.loads(json.dumps(read))) == READ
    listed = tasks.list(HUMAN)
    assert [item['task_id'] for item in listed] == [queued, task_id]
    assert shape(listed) == LIST
    assert shape(json.loads(json.dumps(TaskLineage(tasks.db).read(task_id, HUMAN, include_synthetic=True)))) == LINEAGE
    inbox = CompletionInbox(tasks.db)
    assert shape(inbox.list(HUMAN)) == INBOX
    assert shape(inbox.read_task(task_id, HUMAN)) == READ_TASK
    completed = _cli(tasks.db, evidence.root, 'inspect-task', task_id)
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == json.loads(json.dumps(read))
    runtime = ActorContext('local', 'local-runtime', 'automation')
    owner = AcquisitionTasks(tasks.db, route=tasks.route, authority=TaskAuthority(
        campaign_automations=tasks.authority.campaign_automations, runtime_automations=frozenset({'local-runtime'})))
    eligible = owner.runnable(runtime)
    assert shape(eligible) == RUNNABLE and eligible['tasks'][0]['task_id'] == queued


def test_e29_s12_r14_composes_the_task_read_with_the_literal_data_byte_equal_on_reread(stack, tmp_path):
    from decisions_support import served
    from smi_review import ReviewApp
    from test_campaign_coverage import journey, recommend

    app, campaign, _ = journey(stack, tmp_path)
    result = recommend(app, campaign)
    with served(ReviewApp(app.tasks.db)) as http:
        status, first = http.get('/shortlists/' + result['shortlist_id'])
        again = http.get('/shortlists/' + result['shortlist_id'])[1]
    assert status == 200
    assert shape(first['data']) == R14
    assert first['data']['disposition']['task_id'] == app.tasks.list(HUMAN)[0]['task_id']
    encoded = json.dumps(first['data'], ensure_ascii=False, sort_keys=True).encode()
    assert encoded == json.dumps(again['data'], ensure_ascii=False, sort_keys=True).encode()


def test_e62_no_agent_task_tool_and_no_tool_registry_module():
    """AC13: S13 adds no `task.status` or `task.events` agent tool; S14 registers them over TR2 and TR3."""
    import shutil
    import subprocess
    from pathlib import Path

    root = Path(__file__).parents[1]
    found = subprocess.run([shutil.which('git') or 'git', 'grep', '-n', r'task\.status\|task\.events', '--', 'src', ':(exclude)src/smi_review/tools/__init__.py'], capture_output=True, text=True, cwd=root)
    assert found.returncode == 1 and found.stdout == '', found.stdout
    assert not [path for path in (root / 'src').rglob('*.py') if 'tool_registry' in path.name or path.name == 'tools.py']


def test_e46_every_item_assertions_of_the_s13_tests_follow_a_non_empty_check():
    """E46: an `assert all(...)` in an S13 test follows, in the three lines before it, an assertion that the set is not empty."""
    import re
    from pathlib import Path

    root = Path(__file__).parent
    modules = ('test_task_events.py', 'test_task_status.py', 'test_task_reads_http.py', 'test_task_lineage_support.py',
               'test_task_reply_budget.py', 'test_task_recovery.py', 'test_task_parity.py', 'test_task_retirement.py')
    checked = 0
    for name in modules:
        lines = (root / name).read_text().splitlines()
        for index, line in enumerate(lines):
            if re.match(r'\s*assert all\(', line):
                checked += 1
                before = '\n'.join(lines[max(0, index - 3):index + 1])
                assert re.search(r'len\(|== list\(range|== set\(|== \[|\) == \d+|assert all\(times\) and', before), f'{name}:{index + 1}'
    assert checked > 0
