"""S11 selection, scope pins and dispatch rechecks through public tasks on real PostgreSQL (AC7-AC11)."""

from dataclasses import replace
from datetime import datetime, UTC
import hashlib
import json

from psycopg import sql
from psycopg.types.json import Jsonb
import pytest

from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.keyword_fixture import KeywordFixtureCollector
from smi_ingestion.contracts import RunLimits
from smi_ingestion.support import IngestedEvidence
from smi_tasks import AcquisitionTasks, OfflineTaskWorker
from smi_tasks.discovery import SelectionPolicy
from test_keyword_discovery import approved_task, discovery_setup, proposal
from test_tasks import HUMAN, WORKER


POLICY = {'version': 'pilot-selection-1', 'method': 'bounded-recency-engagement-v1', 'recency_rule': 'published_at_desc',
          'recency_bucket_days': 1, 'engagement_rule': 'route_primary_metric_desc', 'trend_baseline': 'none',
          'unknown_disposition': 'after_known'}
POLICY_DIGEST = '886bad7db9eafa1072c294f133abdf898702c2319465a21f0903ba9c7b8b724a'
SCOPE = {'subject_ids': ('brand-a',), 'search_queries': ('serum',),
         'published_from': '2026-10-01T00:00:00Z', 'published_before': '2026-11-01T00:00:00Z'}


def record(native_id, published='2026-10-30T10:00:00Z', views=50, *, caption='Night serum routine', subjects=('brand-a',),
           metrics='object'):
    video = {'id': native_id, 'author_id': 'creator-' + native_id, 'caption': caption}
    if published is not None:
        video['published_at'] = published
    if metrics == 'object' and views is not None:
        video['metrics'] = {'views': views}
    elif metrics != 'object':
        video['metrics'] = metrics
    if caption is None:
        video.pop('caption')
    return {'account': {'id': 'creator-' + native_id}, 'video': video, 'subjects': list(subjects),
            'captured_at': '2026-10-31T12:00:00Z', 'reference': f'synthetic://video/{native_id}'}


def standard():
    """The contract's standard fixture R1-R8, in source order."""
    return [record('r1', '2026-10-30T10:00:00Z', 50), record('r2', '2026-10-30T09:00:00Z', 900),
            record('r3', '2026-10-10T00:00:00Z', 5000), record('r4', '2026-10-30T11:00:00Z', None),
            record('r5', '2026-09-01T00:00:00Z', 1), record('r6', '2026-10-20T00:00:00Z', 1, caption='Sunscreen haul'),
            record('r7', None, 1), record('r8', '2026-10-29T00:00:00Z', 10)]


def setup(stack, tmp_path, records, *, max_records=3, policy=POLICY, max_bytes=1_048_576):
    tasks, evidence, response = discovery_setup(stack, tmp_path, records,
                                                limits=RunLimits(max_requests=100, max_pages=100, max_records=max_records, max_bytes=max_bytes))
    route = replace(tasks.route, selection=SelectionPolicy(**policy) if policy else None)
    return AcquisitionTasks(tasks.db, route=route, authority=tasks.authority), evidence, response


def admit(tasks, request_id='selection'):
    return approved_task(tasks, proposal(**SCOPE), request_id=request_id)


def emitted(tasks, task_id):
    run_id = tasks.read(task_id, HUMAN)['attempts'][0]['run_id']
    with tasks.db.connect() as connection:
        rows = connection.execute("SELECT id,coverage->'discovery' AS d FROM source_observations WHERE run_id=%s ORDER BY item_index",
                                  (run_id,)).fetchall()
    return [(str(row['id']), row['d']) for row in rows]


def work(tasks, evidence, task_id, **options):
    return OfflineTaskWorker(tasks.db, evidence.root, **options).run_one(task_id, WORKER)


def test_r2_r62_order_is_computed_first_then_the_cap_applies(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    assert done['outcome'] in {'usable_update', 'partial_update'}
    rows = emitted(tasks, task_id)
    assert rows, 'records were admitted'
    assert [row['source_position'] for _, row in rows] == [2, 1, 8]
    assert [row['selection_rank'] for _, row in rows] == [1, 2, 3]
    run_id = done['attempts'][0]['run_id']
    saved = IngestedEvidence(tasks.db).run_selection(run_id, HUMAN)
    assert saved['ranked'] == [2, 1, 8, 3, 4, 7]
    assert saved['policy_digest'] == POLICY_DIGEST
    selection = done['selection']
    assert selection['status'] == 'recorded'
    assert selection['policy'] == POLICY
    assert selection['capability'] == capabilities.pin('offline-keyword-json')
    assert selection['ranked_count'] == 6
    assert selection['omissions'] == [{'source_position': 5, 'reason': 'outside_query_scope'},
                                      {'source_position': 6, 'reason': 'outside_query_scope'},
                                      {'source_position': 3, 'reason': 'not_collected_run_limit'},
                                      {'source_position': 4, 'reason': 'not_collected_run_limit'},
                                      {'source_position': 7, 'reason': 'not_collected_run_limit'}]


def test_ac8_ranked_observation_coverage_and_checkpoint_hold_exact_keys(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    first = emitted(tasks, task_id)[0][1]
    assert first['priority'] == 'selection_policy'
    assert first['selection_policy'] == {'version': 'pilot-selection-1', 'method': 'bounded-recency-engagement-v1',
                                         'policy_digest': POLICY_DIGEST}
    assert first['rank_inputs'] == {'published_at': '2026-10-30T09:00:00+00:00', 'recency_bucket': 20756,
                                    'engagement': {'metric': 'synthetic.views.v1', 'value': 900},
                                    'trend': 'unknown_no_supported_baseline', 'unknowns': []}
    with tasks.db.connect() as connection:
        checkpoint = connection.execute('SELECT checkpoint FROM ingestion_runs WHERE id=%s', (done['attempts'][0]['run_id'],)).fetchone()['checkpoint']
    text = json.dumps(checkpoint['selection'])
    assert checkpoint['selection']['omitted'] == [[5, 'outside_query_scope'], [6, 'outside_query_scope'], [3, 'not_collected_run_limit'],
                                                  [4, 'not_collected_run_limit'], [7, 'not_collected_run_limit']]
    for source_value in ('serum', 'creator-', 'synthetic://', '900', 'r2'):
        assert source_value not in text


def test_r1_r3_policy_never_adds_records_and_keeps_the_admitted_set(stack, tmp_path):
    results = {}
    for name, policy in (('without', None), ('with', POLICY)):
        directory = tmp_path / name
        directory.mkdir()
        tasks, evidence, _ = setup(stack, directory, standard(), max_records=100, policy=policy)
        task_id = admit(tasks, request_id='set-' + name)
        work(tasks, evidence, task_id)
        results[name] = {row['source_position'] for _, row in emitted(tasks, task_id)}
    assert results['with'], 'records were admitted'
    assert results['with'] <= results['without']
    assert results['with'] == results['without'] == {1, 2, 3, 4, 7, 8}


def test_r7_no_policy_keeps_source_order_coverage_and_pins_only_capability(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100, policy=None)
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    rows = emitted(tasks, task_id)
    assert [row['source_position'] for _, row in rows] == [1, 2, 3, 4, 7, 8]
    for _, row in rows:
        assert row['priority'] == 'source_response_order'
        assert not {'selection_rank', 'rank_inputs', 'selection_policy'} & set(row)
    assert done['selection'] == {'status': 'source_response_order', 'capability': capabilities.pin('offline-keyword-json')}
    assert 'selection_policy' not in done['scope'] and done['scope']['capability']['entry_digest'] == capabilities.BASELINE_DIGESTS['offline-keyword-json']
    with tasks.db.connect() as connection:
        checkpoint = connection.execute('SELECT checkpoint FROM ingestion_runs WHERE id=%s', (done['attempts'][0]['run_id'],)).fetchone()['checkpoint']
    assert 'selection' not in checkpoint


def test_r10_r11_best_ranked_record_behind_ninety_nine_others_is_admitted_first(stack, tmp_path):
    records = [record(f'm{i}', '2026-10-15T00:00:00Z', i) for i in range(1, 60)]
    records += [record(f'n{i}', '2026-10-15T00:00:00Z', 1, caption='Sunscreen haul') for i in range(1, 41)]
    records.append(record('best', '2026-10-31T00:00:00Z', 10))
    assert len(records) == 100
    tasks, evidence, _ = setup(stack, tmp_path, records)
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    rows = emitted(tasks, task_id)
    assert rows[0][1]['source_position'] == 100 and rows[0][1]['selection_rank'] == 1
    assert [row['source_position'] for _, row in rows] == [100, 59, 58]
    reasons = [o['reason'] for o in done['selection']['omissions']]
    assert reasons.count('not_collected_run_limit') == 57
    assert reasons.count('outside_query_scope') == 40
    assert done['selection']['ranked_count'] == 60


def test_r4_corpus_of_101_records_is_refused_unchanged(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, [record(f'x{i}') for i in range(101)])
    failed = work(tasks, evidence, admit(tasks))
    assert failed['failure'] == {'phase': 'collection', 'code': 'invalid_discovery_response'}


def test_r31_views_of_5000_digits_keep_the_json_decode_refusal(stack, tmp_path):
    tasks, evidence, response = setup(stack, tmp_path, [record('a')])
    text = response.read_text().replace('"views": 50', '"views": ' + '9' * 5000)
    response.write_text(text)
    manifest = json.loads(tasks.route.manifest_path.read_text())
    manifest['response_sha256'] = hashlib.sha256(response.read_bytes()).hexdigest()
    tasks.route.manifest_path.write_text(json.dumps(manifest))
    failed = work(tasks, evidence, admit(tasks))
    assert failed['failure'] == {'phase': 'collection', 'code': 'invalid_discovery_response'}


@pytest.mark.parametrize('views', [True, -5, '900', 1e3])
def test_r29_invalid_view_values_are_unknown_engagement_without_collector_errors(stack, tmp_path, views):
    tasks, evidence, _ = setup(stack, tmp_path, [record('bad', '2026-10-30T10:00:00Z', views), record('good', '2026-10-01T00:00:00Z', 1)],
                               max_records=10)
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    rows = emitted(tasks, task_id)
    assert [row['source_position'] for _, row in rows] == [2, 1]
    assert rows[1][1]['rank_inputs']['engagement'] is None and rows[1][1]['rank_inputs']['unknowns'] == ['engagement']


@pytest.mark.parametrize('container', [[900], '900', 900])
def test_r30_malformed_metrics_container_is_unknown_and_the_mapper_still_refuses(stack, tmp_path, container):
    tasks, evidence, _ = setup(stack, tmp_path, [record('bad', '2026-10-30T10:00:00Z', 900, metrics=container),
                                                record('good', '2026-10-01T00:00:00Z', 1)], max_records=10)
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    rows = emitted(tasks, task_id)
    assert [row['source_position'] for _, row in rows] == [2, 1]
    assert rows[1][1]['rank_inputs']['unknowns'] == ['engagement']
    assert any(issue['code'] == 'invalid_metrics_object' for issue in done['coverage']['issues']) or done['coverage']['quarantined_observations'] >= 1


def test_r89_unassessable_with_publication_time_records_present_inputs_after_known(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, [record('na', '2026-10-30T12:00:00Z', 7, caption=None),
                                                record('known', '2026-10-01T00:00:00Z', 1)], max_records=10)
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    rows = emitted(tasks, task_id)
    assert [row['source_position'] for _, row in rows] == [2, 1]
    assert rows[1][1]['selection_status'] == 'unassessable'
    assert rows[1][1]['rank_inputs'] == {'published_at': '2026-10-30T12:00:00+00:00', 'recency_bucket': 20756,
                                         'engagement': {'metric': 'synthetic.views.v1', 'value': 7},
                                         'trend': 'unknown_no_supported_baseline', 'unknowns': []}


class Interrupting:
    """A real fixture collector whose source file changes after two successful collect calls (G17)."""

    def __init__(self, task, response, change):
        self.source = KeywordFixtureCollector(task['scope']['discovery'], task['scope']['route_version'], task['scope']['selection_policy'])
        self.response, self.change, self.calls = response, change, 0

    def collect(self, manifest, checkpoint, limits):
        self.calls += 1
        if self.calls == 3:
            self.change(self.response)
        return self.source.collect(manifest, checkpoint, limits)


def test_r85_run_that_fails_leaves_remaining_candidates_not_collected_run_failed(stack, tmp_path):
    tasks, evidence, response = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    source = Interrupting(tasks.read(task_id, HUMAN), response, lambda path: path.write_text(path.read_text() + ' '))
    failed = work(tasks, evidence, task_id, collector=source)
    assert failed['outcome'] in {'failure', 'partial_update'}
    assert failed['failure']['code'] == 'discovery_response_changed'
    omitted = [o for o in failed['selection']['omissions'] if o['reason'] == 'not_collected_run_failed']
    assert [o['source_position'] for o in omitted] == [8, 3, 4, 7]


def test_r86_oversized_ranked_record_fails_the_run_for_the_remaining_ranks(stack, tmp_path):
    records = standard()
    records[0]['video']['caption'] = 'Night serum routine ' + 'x' * 2000
    tasks, evidence, _ = setup(stack, tmp_path, records, max_records=100, max_bytes=1500)
    failed = work(tasks, evidence, admit(tasks))
    assert failed['failure']['code'] == 'byte_limit_reached'
    omitted = [o['source_position'] for o in failed['selection']['omissions'] if o['reason'] == 'not_collected_run_failed']
    assert omitted == [1, 8, 3, 4, 7]


def test_r72_queued_pinned_task_is_not_started(stack, tmp_path):
    tasks, _, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'not_started', 'policy': POLICY,
                                                       'capability': capabilities.pin('offline-keyword-json'),
                                                       'ranked_count': 0, 'omissions': []}


def test_r76_policy_changed_after_admission_orders_by_the_pinned_policy(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    for changed in (replace(tasks.route, selection=SelectionPolicy(**{**POLICY, 'recency_bucket_days': 7})),
                    replace(tasks.route, selection=None)):
        assert AcquisitionTasks(tasks.db, route=changed, authority=tasks.authority).read(task_id, HUMAN)['scope']['selection_policy'] == POLICY
    done = work(tasks, evidence, task_id)
    assert done['outcome'] in {'usable_update', 'partial_update'}
    assert {row['selection_policy']['policy_digest'] for _, row in emitted(tasks, task_id)} == {POLICY_DIGEST}


@pytest.fixture
def installed_entry(monkeypatch):
    """Trusted test composition: simulate an upgrade that changes one installed registry entry."""
    def change(route, **changes):
        monkeypatch.setitem(capabilities._BY_ID, route, capabilities.replace_entry(capabilities.entry(route), **changes))
    return change


def counts(tasks):
    with tasks.db.connect() as connection:
        return tuple(connection.execute(sql.SQL('SELECT count(*) AS n FROM {}').format(sql.Identifier(table))).fetchone()['n']
                     for table in ('ingestion_runs', 'source_observations', 'cost_operations', 'acquisition_attempts'))


def test_r68_r59_changed_capability_before_first_dispatch_fails_without_effects(stack, tmp_path, installed_entry):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    before = counts(tasks)
    installed_entry('offline-keyword-json', fields=('caption',))
    source = Interrupting(tasks.read(task_id, HUMAN), tmp_path / 'unused', lambda path: None)
    failed = work(tasks, evidence, task_id, collector=source)
    assert failed['outcome'] == 'failure'
    assert failed['failure'] == {'phase': 'collection', 'code': 'source_capability_changed'}
    assert source.calls == 0
    assert counts(tasks) == before
    assert failed['attempts'] == [] and failed['status'] == 'failed'
    assert failed['scope']['route'] == 'offline-keyword-json'


def test_r50_label_only_change_is_not_material(stack, tmp_path, installed_entry):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    installed_entry('offline-keyword-json', label='Renamed offline keyword fixture')
    done = work(tasks, evidence, task_id)
    assert done['outcome'] in {'usable_update', 'partial_update'}
    assert done['failure'] is None or done['failure']['code'] != 'source_capability_changed'


@pytest.mark.parametrize('change', [{'operations': ('reference_lookup',)}, {'limits': (('max_corpus_records', 99),)},
                                    {'native_namespace': 'fixture:public'}, {'time_semantics': (('published_at', 'returned'),)}])
def test_r68_each_material_field_change_is_refused(stack, tmp_path, installed_entry, change):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    installed_entry('offline-keyword-json', **change)
    assert work(tasks, evidence, task_id)['failure']['code'] == 'source_capability_changed'


def test_r83_capability_change_after_first_dispatch_finishes_under_the_pin(stack, tmp_path, installed_entry):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    calls = []

    def interrupt(phase):
        calls.append(phase)
        if calls.count('evidence') == 2:
            raise RuntimeError('interrupt after the second evidence commit')
    with pytest.raises(RuntimeError):
        work(tasks, evidence, task_id, before_commit=interrupt)
    installed_entry('offline-keyword-json', fields=('caption',))
    done = work(tasks, evidence, task_id)
    assert done['outcome'] in {'usable_update', 'partial_update'}
    assert [row['source_position'] for _, row in emitted(tasks, task_id)] == [2, 1, 8, 3, 4, 7]


def tamper(tasks, task_id, path, value):
    """Fault setup only: write one stored JSON value with SQL, as a damaged row would hold it."""
    with tasks.db.connect() as connection:
        connection.execute("UPDATE acquisition_tasks SET scope=jsonb_set(scope, %s, %s::jsonb) WHERE id=%s",
                           (path, value, task_id))


TAMPERS = {'int5000': '9' * 5000, 'neg5000': '-' + '9' * 5000, 'int4300': '9' * 4300, 'neg4300': '-' + '9' * 4300,
           'e400': '1' + '0' * 400, 'neg_e400': '-1' + '0' * 400, 'float1e400': '1e400', 'depth10000': '[' * 10_000 + ']' * 10_000,
           'depth5000': '[' * 5000 + ']' * 5000, 'utc_high': '"9999-12-31T23:59:59-05:00"', 'utc_low': '"0001-01-01T00:00:00+05:00"',
           'boolean': 'true', 'string': '"1"'}


@pytest.mark.parametrize('name', list(TAMPERS))
def test_r32_tampered_selection_policy_reads_unreadable_and_fails_the_digest(stack, tmp_path, name):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    tamper(tasks, task_id, '{selection_policy}', TAMPERS[name])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    failed = work(tasks, evidence, task_id)
    assert failed['failure'] == {'phase': 'collection', 'code': 'task_configuration_changed'}


@pytest.mark.parametrize('name', list(TAMPERS))
def test_r35_tampered_capability_fails_the_digest_before_the_capability_check(stack, tmp_path, name):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    tamper(tasks, task_id, '{capability}', TAMPERS[name])
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    failed = work(tasks, evidence, task_id)
    assert failed['failure'] == {'phase': 'collection', 'code': 'task_configuration_changed'}
    assert counts(tasks)[1] == 0


@pytest.mark.parametrize('name', ['int5000', 'depth10000', 'boolean'])
def test_r84_tampered_pin_on_a_dispatched_task_is_a_configuration_change(stack, tmp_path, name):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    calls = []

    def interrupt(phase):
        calls.append(phase)
        if calls.count('evidence') == 1:
            raise RuntimeError('interrupt after the first evidence commit')
    with pytest.raises(RuntimeError):
        work(tasks, evidence, task_id, before_commit=interrupt)
    tamper(tasks, task_id, '{capability,entry_digest}', TAMPERS[name])
    assert work(tasks, evidence, task_id)['failure']['code'] == 'task_configuration_changed'


@pytest.mark.parametrize('name', list(TAMPERS))
def test_r33_tampered_checkpoint_selection_reads_unreadable_and_resume_refuses(stack, tmp_path, name):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    calls = []

    def interrupt(phase):
        calls.append(phase)
        if calls.count('evidence') == 1:
            raise RuntimeError('interrupt after the first evidence commit')
    with pytest.raises(RuntimeError):
        work(tasks, evidence, task_id, before_commit=interrupt)
    run_id = tasks.read(task_id, HUMAN)['attempts'][0]['run_id']
    with tasks.db.connect() as connection:
        connection.execute("UPDATE ingestion_runs SET checkpoint=jsonb_set(checkpoint, '{selection}', %s::jsonb) WHERE id=%s",
                           (TAMPERS[name], run_id))
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    failed = work(tasks, evidence, task_id)
    assert failed['failure']['code'] == 'invalid_discovery_checkpoint'


@pytest.mark.parametrize('name', list(TAMPERS))
def test_r34_tampered_rank_inputs_read_returns(stack, tmp_path, name):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    observation_id = emitted(tasks, task_id)[0][0]
    with tasks.db.connect() as connection:
        connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, '{discovery,rank_inputs}', %s::jsonb) WHERE id=%s",
                           (TAMPERS[name], observation_id))
    result = IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True)
    assert result == {observation_id: 'legacy_unrecorded'}
    for member in ('published_at', 'recency_bucket', 'engagement', 'unknowns'):
        with tasks.db.connect() as connection:
            connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, '{discovery,rank_inputs}', %s::jsonb) WHERE id=%s",
                               (json.dumps({'published_at': None, 'recency_bucket': None, 'engagement': None, 'unknowns': []}), observation_id))
            connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, %s, %s::jsonb) WHERE id=%s",
                               ('{discovery,rank_inputs,' + member + '}', TAMPERS[name], observation_id))
        projected = IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True)[observation_id]
        # S11-GATE-P4: one unreadable member is null and the object stays readable.
        assert projected[member] is None
        assert projected['trend'] == 'unknown_no_supported_baseline'


def test_r46_unknown_stored_omission_reason_is_shown_unrecognized(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    with tasks.db.connect() as connection:
        connection.execute("UPDATE ingestion_runs SET checkpoint=jsonb_set(checkpoint, '{selection,omitted,0,1}', '\"future_reason\"') WHERE id=%s",
                           (done['attempts'][0]['run_id'],))
    assert tasks.read(task_id, HUMAN)['selection']['omissions'] == [{'source_position': 5, 'reason': 'unrecognized'},
                                                                   {'source_position': 6, 'reason': 'outside_query_scope'}]


def test_r54_rank_inputs_of_unranked_observations_are_legacy_unrecorded(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100, policy=None)
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    identities = [identity for identity, _ in emitted(tasks, task_id)]
    assert identities
    assert set(IngestedEvidence(tasks.db).rank_inputs(identities, HUMAN, include_synthetic=True).values()) == {'legacy_unrecorded'}


def test_ac8_rank_inputs_are_unavailable_when_display_is_withdrawn_and_reject_synthetic_without_flag(stack, tmp_path):
    from smi_ingestion.evidence import EvidenceError

    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    identity = emitted(tasks, task_id)[0][0]
    with pytest.raises(EvidenceError) as error:
        IngestedEvidence(tasks.db).rank_inputs([identity], HUMAN)
    assert error.value.code == 'synthetic_evidence_excluded'
    with tasks.db.connect() as connection:
        connection.execute("UPDATE source_observations SET policy=jsonb_set(policy, '{can_display}', 'false') WHERE id=%s", (identity,))
    assert IngestedEvidence(tasks.db).rank_inputs([identity], HUMAN, include_synthetic=True) == {identity: 'unavailable'}


def scheduled_owner(stack, tmp_path, policy):
    from smi_tasks import TaskAuthority
    from smi_tasks.schedules import ScheduledDiscovery
    from test_schedules import Clock

    tasks, evidence, _ = discovery_setup(stack, tmp_path)
    route = replace(tasks.route, selection=SelectionPolicy(**policy) if policy else None)
    authority = TaskAuthority(schedule_operators=frozenset({HUMAN.actor_id}), schedule_automations=frozenset({WORKER.actor_id}))
    clock = Clock()
    owner = ScheduledDiscovery(AcquisitionTasks(tasks.db, route=route, authority=authority), clock=clock)
    owner.migrate()
    owner.test_clock = clock
    return owner, evidence


def test_r55_offline_scheduled_admission_pins_capability_and_policy_under_the_digest(stack, tmp_path):
    from smi_tasks.contracts import execution_configuration_digest
    from test_schedules import config as schedule_config

    owner, _ = scheduled_owner(stack, tmp_path, POLICY)
    owner.configure(schedule_config(), HUMAN, expected_version=0)
    created = owner.tick(WORKER)['created_occurrences']
    assert created
    task = owner.tasks.read(created[0]['task_id'], HUMAN)
    assert task['scope']['capability'] == capabilities.pin('offline-keyword-json')
    assert task['scope']['selection_policy'] == POLICY
    with owner.tasks.db.connect() as connection:
        manifest_path = connection.execute('SELECT manifest_path FROM acquisition_tasks WHERE id=%s', (task['task_id'],)).fetchone()['manifest_path']
    scope = dict(task['scope'])
    digest = scope.pop('execution_digest')
    assert digest == execution_configuration_digest(scope, task['limits'], manifest_path)
    tampered = {**scope, 'selection_policy': {**POLICY, 'recency_bucket_days': 2}}
    assert digest != execution_configuration_digest(tampered, task['limits'], manifest_path)


def test_r77_offline_schedule_ticks_take_the_current_configuration(stack, tmp_path):
    from test_schedules import config as schedule_config

    owner, _ = scheduled_owner(stack, tmp_path, POLICY)
    owner.configure(schedule_config(), HUMAN, expected_version=0)
    first = owner.tick(WORKER)['created_occurrences'][0]['task_id']
    owner.tasks.route = replace(owner.tasks.route, selection=SelectionPolicy(**{**POLICY, 'recency_bucket_days': 7}))
    from datetime import timedelta
    owner.test_clock.at += timedelta(days=1)
    second = owner.tick(WORKER)['created_occurrences'][0]['task_id']
    assert owner.tasks.read(first, HUMAN)['scope']['selection_policy']['recency_bucket_days'] == 1
    assert owner.tasks.read(second, HUMAN)['scope']['selection_policy']['recency_bucket_days'] == 7


def test_r37_windowed_fixture_json_proposal_is_refused_and_windowless_is_saved(stack, tmp_path):
    from smi_ingestion.evidence import EvidenceError
    from test_tasks import setup_task

    tasks, _, _, _ = setup_task(stack, tmp_path)
    with pytest.raises(EvidenceError) as error:
        tasks.save_proposal(proposal(), WORKER, request_id='windowed')
    assert error.value.code == 'keyword_discovery_unavailable_supplied_reference_route'
    from smi_tasks import EnrichmentProposal
    saved = tasks.save_proposal(EnrichmentProposal('Fill subject gaps', 'fill', search_queries=('new topic',)), WORKER, request_id='plain')
    assert 'capability' not in tasks.read_proposal(saved['proposal_id'], HUMAN)['scope']


@pytest.mark.parametrize('adapter', ['brightdata-tiktok', 'tiktok-oembed', 'tiktok-web'])
def test_r36_non_task_manifests_keep_unsupported_task_route(stack, tmp_path, adapter):
    from smi_ingestion.evidence import EvidenceError
    from test_tasks import setup_task

    tasks, _, _, manifest = setup_task(stack, tmp_path)
    manifest.write_text(json.dumps({'adapter': adapter, 'synthetic': False, 'items': []}))
    with pytest.raises(EvidenceError) as error:
        tasks.save_proposal(proposal(), WORKER, request_id='other-route')
    assert error.value.code == 'unsupported_task_route'


def test_r49_task_read_round_trips_failure_codes(stack, tmp_path, installed_entry):
    from smi_tasks.lineage import TASK_FAILURE_CODES

    assert 'source_capability_changed' in TASK_FAILURE_CODES
    from smi_tasks.runnable import RETRYABLE_WAIT_CODES
    assert 'source_capability_changed' not in RETRYABLE_WAIT_CODES
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    installed_entry('offline-keyword-json', fields=('caption',))
    work(tasks, evidence, task_id)
    assert tasks.read(task_id, HUMAN)['failure']['code'] == 'source_capability_changed'


def test_r53_pre_s11_run_in_progress_continues_in_source_order(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100, policy=None)
    task_id = admit(tasks)
    calls = []

    def interrupt(phase):
        calls.append(phase)
        if calls.count('evidence') == 2:
            raise RuntimeError('interrupt after the second evidence commit')
    with pytest.raises(RuntimeError):
        work(tasks, evidence, task_id, before_commit=interrupt)
    # The base commit stored no pin: remove it as the upgrade path leaves an older row.
    with tasks.db.connect() as connection:
        row = connection.execute('SELECT scope,limits,manifest_path FROM acquisition_tasks WHERE id=%s', (task_id,)).fetchone()
        scope = dict(row['scope'])
        scope.pop('capability')
        scope.pop('execution_digest')
        from smi_tasks.contracts import execution_configuration_digest
        scope['execution_digest'] = execution_configuration_digest(scope, row['limits'], row['manifest_path'])
        connection.execute('UPDATE acquisition_tasks SET scope=%s WHERE id=%s', (Jsonb(scope), task_id))
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'legacy_unrecorded'}
    configured = AcquisitionTasks(tasks.db, route=replace(tasks.route, selection=SelectionPolicy(**POLICY)), authority=tasks.authority)
    done = OfflineTaskWorker(configured.db, evidence.root).run_one(task_id, WORKER)
    assert done['outcome'] in {'usable_update', 'partial_update'}
    assert [row['source_position'] for _, row in emitted(tasks, task_id)] == [1, 2, 3, 4, 7, 8]
    assert done['selection'] == {'status': 'legacy_unrecorded'}


def test_r2_order_restart_and_resume_are_deterministic(stack, tmp_path):
    orders = []
    for attempt in range(3):
        directory = tmp_path / f'run{attempt}'
        directory.mkdir()
        tasks, evidence, _ = setup(stack, directory, standard(), max_records=100)
        task_id = admit(tasks, request_id=f'repeat-{attempt}')
        work(tasks, evidence, task_id)
        orders.append([row['source_position'] for _, row in emitted(tasks, task_id)])
    assert orders == [[2, 1, 8, 3, 4, 7]] * 3


def test_r62_near_miss_a_lexicographic_recency_order_would_differ():
    # Control: pure recency-then-engagement (no buckets) gives another order, so R2's literal tests the bucket rule.
    published = {1: '2026-10-30T10:00:00', 2: '2026-10-30T09:00:00', 3: '2026-10-10T00:00:00', 8: '2026-10-29T00:00:00'}
    lexicographic = sorted(published, key=lambda p: datetime.fromisoformat(published[p]).replace(tzinfo=UTC), reverse=True)
    assert lexicographic + [4, 7] != [2, 1, 8, 3, 4, 7]


def test_r29_extreme_offset_publication_time_ends_terminally(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, [*standard(), record('r9', '0001-01-01T00:00:00+14:00', 7, caption=None)],
                               max_records=100)
    task_id = admit(tasks)
    for _ in range(2):
        done = work(tasks, evidence, task_id)
        assert done['status'] == 'completed'
        assert done['failure']['code'] == 'discovery_selection_unassessable'


@pytest.mark.parametrize('legacy_schema', [False, True])
def test_c6_every_supplied_reference_task_reads_not_applicable(stack, tmp_path, legacy_schema):
    from test_tasks import setup_task, submit

    tasks, campaign, evidence, _ = setup_task(stack, tmp_path, legacy_schema=legacy_schema)
    task_id = submit(tasks, campaign)['task_id']
    if legacy_schema:
        tasks.migrate()
    with tasks.db.connect() as connection:
        scope = connection.execute('SELECT scope FROM acquisition_tasks WHERE id=%s', (task_id,)).fetchone()['scope']
    assert scope['route'] == 'fixture-json' and 'capability' not in scope and 'selection_policy' not in scope
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'not_applicable'}
    done = OfflineTaskWorker(tasks.db, evidence.root).run_one(task_id, WORKER)
    assert done['outcome'] == 'usable_update'
    assert done['selection'] == {'status': 'not_applicable'}
