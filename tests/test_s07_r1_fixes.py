"""Accepted S07 round-one regressions at compiler and installed public boundaries."""

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from smi_ingestion.evidence import EvidenceError

from smi_assistant import KnowledgeAssistant
from smi_ingestion.contracts import ExternalKey, FieldCandidate, NormalizedBatch
from smi_ingestion.canonical import CanonicalWriter
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import Catalog, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.queries import derive_scope
from support.retrieval import RetrievalFixture
from test_current_comparisons import current_campaign, prepare
from test_publications import HUMAN, WORKER


def context(count=1):
    document = {'catalog_id': 'r1', 'version': 'v1', 'brands': [
        {'id': f'brand{i:03}', 'name': f'Name{i:03}', 'aliases': ['Aster']} for i in range(count)], 'products': [], 'topics': []}
    catalog = Catalog.from_document(document)
    return {'catalog_id': 'r1', 'digest': catalog.digest, 'document': document}


def words(count):
    return ' '.join(f'word{i}' for i in range(count))


def test_subject_restriction_combines_with_explicit_literal_interests(stack):
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    data.batch(['alpha caption'])
    query = KnowledgeQueries(stack[0])
    first = query.search(QueryScope(text='alpha'), HUMAN, request_id='first')
    subject = next(a['subject_id'] for a in first['members'][0]['assertions'] if a['field'] == 'caption')
    for number, controls in enumerate(({'text': 'alpha'}, {'logical_terms': ('alpha',)}, {'text': 'zzzunrelated'}, {'logical_terms': ('zzzunrelated',)})):
        result = query.search(QueryScope(subject_ids=(subject,), **controls), HUMAN, request_id=f'subject-{number}')
        matching = number < 2
        assert len(result['members']) == int(matching)
        assert result['coverage']['nonmatching_members'] == int(not matching)
    assert len(query.search(QueryScope(subject_ids=(subject,)), HUMAN, request_id='subject-browse')['members']) == 1
    wrong = query.search(QueryScope(subject_ids=('00000000-0000-0000-0000-000000000000',), text='alpha'), HUMAN, request_id='wrong-subject')
    assert wrong['members'] == [] and wrong['coverage']['nonmatching_members'] == 1
    assert len(query.search(QueryScope(subject_ids=(subject,), text='zzzunrelated', selection_mode='accounts'), HUMAN, request_id='account-mode')['members']) == 1


def dated(data, caption, account, date, *, captured_at=None, selected=True):
    """Add one observed source-publication date through the canonical owner."""
    observations, references, _ = data.batch([caption], account=account, publish=False,
        captured_at=captured_at or datetime(2026, 10, 1, tzinfo=timezone.utc))
    observation = observations[0]
    member = IngestedEvidence(data.db).read(references, HUMAN)[0]
    content = next(a for a in member['assertions'] if a['field'] == 'caption')
    key = ExternalKey(content['platform'], content['namespace'], content['kind'], content['native_id'])
    author = next(a['value'] for a in member['assertions'] if a['field'] == 'author_account')
    fields = [FieldCandidate(key, 'caption', 'observed', caption, '$.caption'), FieldCandidate(key, 'author_account', 'observed', author, '$.author')]
    if date is not None:
        fields.append(FieldCandidate(key, 'published_at', 'observed', date, '$.published_at'))
    CanonicalWriter(data.db).apply(observation.id, NormalizedBatch((key,), tuple(fields), ()), 'r1-dates:v1')
    # Select the current exact derivation, without admitting an unselected date.
    support = IngestedEvidence(data.db).select_run(observation.run_id, HUMAN)
    if not selected:
        member = IngestedEvidence(data.db).read(support, HUMAN)[0]
        ids = tuple(a['assertion_id'] for a in member['assertions'] if a['field'] != 'published_at')
        support = (replace(support[0], assertion_ids=ids),)
    data.publications.publish(support, WORKER, request_id='dated:' + observation.id)
    return observation


def test_publication_window_precedes_account_caps_and_pins_exact_retries(stack):
    store, campaign = current_campaign(stack, objective='common', publication_from='2026-01-01T00:00:00+00:00', publication_to='2026-12-31T00:00:00+00:00')
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    old = dated(data, 'common', 'old-eligible', '2026-06-01T00:00:00+00:00', captured_at=datetime(2026, 7, 1, tzinfo=timezone.utc))
    for number in range(120):
        dated(data, 'common', f'competitor-{number}', '2020-01-01T00:00:00+00:00')
    result = prepare(store, campaign, 'window')
    assert [c['account_key']['native_id'] for c in result['candidates']] == ['old-eligible']
    query = result['knowledge_query']
    assert [m['observation_id'] for m in query['manifest']] == [old.id]
    assert query['coverage']['metadata_inspections'] == query['coverage']['candidate_inspections'] == 121
    assert query['coverage']['nonmatching_members'] == 120
    assert query['coverage']['distinct_accounts_considered'] == query['coverage']['distinct_accounts_selected'] == 1
    assert query['scope']['publication_from'] == '2026-01-01T00:00:00+00:00'
    dated(data, 'common', 'later-eligible', '2026-07-01T00:00:00+00:00')
    assert prepare(store, campaign, 'window')['knowledge_query']['manifest'] == query['manifest']


@pytest.mark.parametrize(('date', 'selected', 'expected'), [
    ('2026-06-01T00:00:00+00:00', True, 1), ('2026-06-30T00:00:00+00:00', True, 1),
    ('2026-05-31T23:59:59+00:00', True, 0), ('2026-06-30T00:00:01+00:00', True, 0),
    (None, True, 0), ('2026-06-10T00:00:00+00:00', False, 0),
    ('2026-06-10T00:00:00', True, 0), ('not-a-date', True, 0),
])
def test_publication_window_inclusive_endpoints_and_exact_selected_dates(stack, date, selected, expected):
    store, campaign = current_campaign(stack, objective='common', publication_from='2026-06-01T00:00:00+00:00', publication_to='2026-06-30T00:00:00+00:00')
    dated(RetrievalFixture(stack[0], stack[1], HUMAN, WORKER), 'common', 'account', date, selected=selected)
    result = prepare(store, campaign)
    assert len(result['candidates']) == expected
    assert result['knowledge_query']['coverage']['nonmatching_members'] == 1 - expected
    no_window = KnowledgeQueries(stack[0]).search(QueryScope(selection_mode='accounts'), HUMAN, request_id='without-window')
    assert len(no_window['members']) == 1
    assert 'publication_from' not in no_window['scope'] and 'publication_to' not in no_window['scope']


@pytest.mark.parametrize('count', [64, 65])
def test_generated_term_limit_is_deterministic_and_disclosed(count):
    scope = derive_scope(question=words(count))
    assert scope.logical_terms == tuple(sorted(words(count).split())[:64])
    assert ('derived_logical_terms_limited' in scope.diagnostics) == (count == 65)
    assert scope.context_digest() == derive_scope(question=words(count)).context_digest()


@pytest.mark.parametrize('length', [256, 257])
def test_generated_overlong_runs_are_omitted_without_browse(length):
    scope = derive_scope(question='x' * length)
    assert scope.logical_terms == (('x' * length,) if length == 256 else ())
    assert scope.selection_mode == ('literal' if length == 256 else 'insufficient')
    assert ('derived_overlong_runs_omitted' in scope.diagnostics) == (length == 257)
    brief = derive_scope(human_brief={'objective': 'x' * length})
    assert brief.selection_mode == ('accounts' if length == 256 else 'insufficient')


@pytest.mark.parametrize('count', [100, 101])
def test_ambiguous_target_overflow_keeps_whole_group_or_discloses_omission(count):
    catalog = context(count)
    scope = derive_scope(question='Aster', catalog_contexts=(catalog,))
    assert len(scope.derived_targets) == (100 if count == 100 else 0)
    assert len(scope.catalog_contexts) == 1
    assert scope.logical_terms == ()
    assert scope.selection_mode == ('literal' if count == 100 else 'insufficient')
    assert ('derived_targets_limited' in scope.diagnostics) == (count == 101)
    assert ('ambiguous_alias_targets_omitted' in scope.diagnostics) == (count == 101)
    assert scope.context_digest() == derive_scope(question='Aster', catalog_contexts=(catalog,)).context_digest()


def test_installed_callers_pin_70_word_bounded_compilation_and_exact_retries(stack):
    prose = words(70)
    assert len(prose.encode()) == 479
    store, campaign = current_campaign(stack, objective=prose)
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    data.batch(['word0'])
    assistant = KnowledgeAssistant(stack[0])
    assistant.migrate()
    answer = assistant.ask(prose, HUMAN, request_id='70-word-question')
    comparison = prepare(store, campaign, '70-word-comparison')
    for query in (answer['knowledge_query'], comparison['knowledge_query']):
        assert len(query['scope']['logical_terms']) == 64
        assert 'derived_logical_terms_limited' in query['scope']['diagnostics']
        assert 'derived_scope_limited_recall' in query['unknowns']
        assert query['scope']['compiler_version'] == 'human-literal-scope-v2'
    knowledge = KnowledgeStore(stack[0])
    knowledge.register_catalog(Catalog.from_document(context()['document']), HUMAN)
    data.batch(['word1'], account='later')
    assert assistant.ask(prose, HUMAN, request_id='70-word-question')['knowledge_query'] == answer['knowledge_query']
    assert prepare(store, campaign, '70-word-comparison')['knowledge_query'] == comparison['knowledge_query']


def test_alias_removal_does_not_invent_a_fragment_term():
    scope = derive_scope(question='Aster asterisk', catalog_contexts=(context(),))
    assert scope.logical_terms == ('asterisk',)
    assert scope.derived_targets == (('r1', 'brand', 'brand000'),)


def test_public_alias_fragment_negative_keeps_literal_and_typed_positive_paths(stack):
    knowledge = KnowledgeStore(stack[0])
    knowledge.migrate()
    catalog = context()
    knowledge.register_catalog(Catalog.from_document(catalog['document']), HUMAN)
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    observations, _, _ = data.batch(['isk', 'asterisk', 'Aster'], catalog_ids=('r1',))
    scope = derive_scope(question='Aster asterisk', catalog_contexts=(catalog,))
    result = KnowledgeQueries(stack[0]).search(scope, HUMAN, request_id='no-invented-fragment')
    assert {m['observation_id'] for m in result['members']} == {observations[1].id, observations[2].id}
    assert result['coverage']['nonmatching_members'] == 1


def test_equal_publication_endpoints_and_no_window_campaign_eligibility(stack):
    instant = '2026-06-01T00:00:00+00:00'
    store, campaign = current_campaign(stack, objective='common', publication_from=instant, publication_to=instant)
    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    dated(data, 'common', 'endpoint', instant)
    dated(data, 'common', 'unknown', None)
    dated(data, 'common', 'outside', '2020-01-01T00:00:00+00:00')
    assert [c['account_key']['native_id'] for c in prepare(store, campaign)['candidates']] == ['endpoint']
    from test_campaigns import BRIEF
    no_window = store.start(replace(BRIEF, platforms=('test',), objective='common'), HUMAN, request_id='no-window-campaign')
    assert {c['account_key']['native_id'] for c in prepare(store, no_window, 'no-window')['candidates']} == {'endpoint', 'unknown', 'outside'}
    scope = QueryScope(publication_from=instant, publication_to=instant, limit=20)
    assert scope.legacy_document() is None
    assistant = KnowledgeAssistant(stack[0])
    assistant.migrate()
    answer = assistant.ask('common', HUMAN, request_id='date-scoped-question', scope=scope)
    assert len(answer['knowledge_query']['members']) == 1
    assert assistant.ask('common', HUMAN, request_id='date-scoped-question', scope=scope)['knowledge_query'] == answer['knowledge_query']
    with pytest.raises(EvidenceError, match='invalid_knowledge_query_scope'):
        QueryScope(publication_from='2026-06-02T00:00:00+00:00', publication_to=instant)
    with pytest.raises(EvidenceError, match='invalid_knowledge_query_scope'):
        QueryScope(publication_from='2026-06-01')


def test_target_groups_are_atomic_across_catalogs_and_direct_references_are_bounded():
    first = context(50)
    second = context(51)
    second['catalog_id'] = second['document']['catalog_id'] = 'second'
    second['digest'] = Catalog.from_document(second['document']).digest
    scope = derive_scope(question='Aster', catalog_contexts=(second, first))
    assert scope.derived_targets == () and scope.selection_mode == 'insufficient'
    assert len(scope.catalog_contexts) == 2 and 'ambiguous_alias_targets_omitted' in scope.diagnostics
    assert scope.context_digest() == derive_scope(question='Aster', catalog_contexts=(first, second)).context_digest()
    direct = derive_scope(human_brief={'catalog_id': 'r1', 'product_ids': [f'product{i:03}' for i in range(101)]})
    assert direct.derived_targets == tuple(('r1', 'product', f'product{i:03}') for i in range(100))
    assert 'derived_targets_limited' in direct.diagnostics


def test_alias_masks_only_actual_cjk_run_matches_and_longest_overlaps():
    catalog = context()
    catalog['document']['brands'][0]['aliases'] = ['별', 'Aster', 'Aster Labs']
    scope = derive_scope(question='별 별장놀이 a별b Aster Labs asterisk', catalog_contexts=(catalog,))
    assert scope.logical_terms == ('asterisk', 'b', '별장놀이')
    assert scope.derived_targets == (('r1', 'brand', 'brand000'),)


def test_optional_default_date_controls_preserve_existing_query_request_document(stack):
    import hashlib
    import json

    data = RetrievalFixture(stack[0], stack[1], HUMAN, WORKER)
    data.batch(['alpha'])
    scope = QueryScope(text='alpha')
    document = scope.document()
    assert 'publication_from' not in document and 'publication_to' not in document
    query = KnowledgeQueries(stack[0])
    result = query.search(scope, HUMAN, request_id='pre-publication-controls')
    payload = {'scope': document, 'purpose': 'display', 'include_synthetic': False,
               'producer': {'actor_id': HUMAN.actor_id, 'kind': HUMAN.kind}, 'method_version': query.method_version}
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    with stack[0].connect() as connection:
        assert connection.execute('SELECT request_digest FROM knowledge_query_results WHERE id=%s', (result['result_id'],)).fetchone()['request_digest'] == digest
    assert query.search(scope, HUMAN, request_id='pre-publication-controls')['manifest'] == result['manifest']
    with pytest.raises(EvidenceError, match='knowledge_query_request_conflict'):
        query.search(replace(scope, publication_from='2026-01-01T00:00:00+00:00'), HUMAN, request_id='pre-publication-controls')
