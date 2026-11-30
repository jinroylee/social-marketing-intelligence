"""S11 gate fix 1 regressions: checkpoint omissions (HG1), pin values (HG2), member-level rank inputs (GATE-P4) and amended rows."""

import json

from psycopg.types.json import Jsonb
import pytest

from smi_ingestion.adapters import capabilities
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.support import IngestedEvidence
from test_source_selection_tasks import Interrupting, TAMPERS, admit, emitted, setup, standard, work
from test_tasks import HUMAN


def checkpoint_selection(tasks, task_id):
    run_id = tasks.read(task_id, HUMAN)['attempts'][0]['run_id']
    with tasks.db.connect() as connection:
        return connection.execute("SELECT checkpoint->'selection' AS s FROM ingestion_runs WHERE id=%s", (run_id,)).fetchone()['s']


def test_hg1_r2_limit_omissions_are_in_the_checkpoint_itself(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    saved = checkpoint_selection(tasks, task_id)
    assert saved['omitted'] == [[5, 'outside_query_scope'], [6, 'outside_query_scope'], [3, 'not_collected_run_limit'],
                                [4, 'not_collected_run_limit'], [7, 'not_collected_run_limit']]
    assert [[o['source_position'], o['reason']] for o in done['selection']['omissions']] == saved['omitted']


def test_hg1_r85_failed_run_writes_its_omissions_at_the_end(stack, tmp_path):
    tasks, evidence, response = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    source = Interrupting(tasks.read(task_id, HUMAN), response, lambda path: path.write_text(path.read_text() + ' '))
    failed = work(tasks, evidence, task_id, collector=source)
    assert failed['failure']['code'] == 'discovery_response_changed'
    saved = checkpoint_selection(tasks, task_id)
    assert [o for o in saved['omitted'] if o[1] == 'not_collected_run_failed'] == [[8, 'not_collected_run_failed'], [3, 'not_collected_run_failed'],
                                                                                  [4, 'not_collected_run_failed'], [7, 'not_collected_run_failed']]


def test_hg1_r86_oversized_record_failure_is_in_the_checkpoint(stack, tmp_path):
    records = standard()
    records[0]['video']['caption'] = 'Night serum routine ' + 'x' * 2000
    tasks, evidence, _ = setup(stack, tmp_path, records, max_records=100, max_bytes=1500)
    task_id = admit(tasks)
    assert work(tasks, evidence, task_id)['failure']['code'] == 'byte_limit_reached'
    saved = checkpoint_selection(tasks, task_id)
    assert [o[0] for o in saved['omitted'] if o[1] == 'not_collected_run_failed'] == [1, 8, 3, 4, 7]


def test_hg1_r90_run_limit_and_run_failure_give_distinct_reasons(stack, tmp_path):
    limit_dir, failure_dir = tmp_path / 'limit', tmp_path / 'failure'
    limit_dir.mkdir()
    failure_dir.mkdir()
    limited, evidence, _ = setup(stack, limit_dir, standard(), max_records=3)
    limited_id = admit(limited, request_id='limit')
    work(limited, evidence, limited_id)
    failing, evidence2, response = setup(stack, failure_dir, standard(), max_records=100)
    failing_id = admit(failing, request_id='failure')
    work(failing, evidence2, failing_id, collector=Interrupting(failing.read(failing_id, HUMAN), response,
                                                                 lambda path: path.write_text(path.read_text() + ' ')))
    limit_reasons = {o[1] for o in checkpoint_selection(limited, limited_id)['omitted']} - {'outside_query_scope'}
    failure_reasons = {o[1] for o in checkpoint_selection(failing, failing_id)['omitted']} - {'outside_query_scope'}
    assert limit_reasons == {'not_collected_run_limit'}
    assert failure_reasons == {'not_collected_run_failed'}


def test_hg1_completed_run_records_no_not_collected_omission_and_recovery_does_not_duplicate(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=3)
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    first = checkpoint_selection(tasks, task_id)
    work(tasks, evidence, task_id)
    assert checkpoint_selection(tasks, task_id) == first
    (tmp_path / 'full').mkdir()
    full, evidence2, _ = setup(stack, tmp_path / 'full', standard(), max_records=100)
    full_id = admit(full, request_id='full')
    work(full, evidence2, full_id)
    assert {o[1] for o in checkpoint_selection(full, full_id)['omitted']} == {'outside_query_scope'}


def test_hg7_ranked_count_is_the_number_ranked_not_admitted(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=3)
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    assert len(emitted(tasks, task_id)) == 3
    assert done['selection']['ranked_count'] == 6 == len(checkpoint_selection(tasks, task_id)['ranked'])


def set_pin(tasks, task_id, member, value):
    with tasks.db.connect() as connection:
        connection.execute("UPDATE acquisition_tasks SET scope=jsonb_set(scope, %s, %s) WHERE id=%s",
                           ('{capability,' + member + '}', Jsonb(value), task_id))


@pytest.mark.parametrize('member,value', [
    ('registry_version', '2026-10-01T00:00:00Z'), ('registry_version', ''), ('registry_version', 'source-capabilities-v2'),
    ('route', 'brightdata-tiktok-keyword'), ('route', ''),
    ('entry_digest', capabilities.BASELINE_DIGESTS['offline-keyword-json'].upper()),
    ('entry_digest', capabilities.BASELINE_DIGESTS['offline-keyword-json'][:63]),
    ('entry_digest', capabilities.BASELINE_DIGESTS['offline-keyword-json'] + 'a'),
    ('entry_digest', ''), ('entry_digest', '2026-10-01T00:00:00Z'), ('entry_digest', 'g' * 64),
])
def test_hg2_r91_pin_member_values_read_unreadable_and_dispatch_keeps_the_digest_code(stack, tmp_path, member, value):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    set_pin(tasks, task_id, member, value)
    assert tasks.read(task_id, HUMAN)['selection'] == {'status': 'unreadable'}
    assert work(tasks, evidence, task_id)['failure']['code'] == 'task_configuration_changed'


def test_hg2_near_miss_the_installed_pin_reads_as_recorded_or_not_started(stack, tmp_path):
    tasks, _, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    assert tasks.read(task_id, HUMAN)['selection']['status'] == 'not_started'


MEMBERS = ('published_at', 'recency_bucket', 'engagement', 'unknowns')


@pytest.mark.parametrize('name', ['depth10000', 'int5000', 'neg5000', 'float1e400', 'boolean'])
@pytest.mark.parametrize('member', MEMBERS)
def test_gate_p4_r34_one_undecodable_member_keeps_the_others(stack, tmp_path, name, member):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    observation_id = emitted(tasks, task_id)[0][0]
    stored = {'published_at': '2026-10-30T09:00:00+00:00', 'recency_bucket': 20756,
              'engagement': {'metric': 'synthetic.views.v1', 'value': 900}, 'trend': 'unknown_no_supported_baseline',
              'unknowns': []}
    text = json.dumps(stored).replace(json.dumps(member) + ': ' + json.dumps(stored[member]), json.dumps(member) + ': ' + TAMPERS[name])
    with tasks.db.connect() as connection:
        connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, '{discovery,rank_inputs}', %s::jsonb) WHERE id=%s",
                           (text, observation_id))
    projected = IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True)[observation_id]
    assert isinstance(projected, dict)
    assert projected[member] is None
    for other in MEMBERS:
        if other != member:
            assert projected[other] == stored[other]


@pytest.mark.parametrize('value', ['[1]', '"text"', '7', 'null', '[' * 10_000 + ']' * 10_000])
def test_gate_p4_non_object_rank_inputs_stay_legacy_unrecorded(stack, tmp_path, value):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    observation_id = emitted(tasks, task_id)[0][0]
    with tasks.db.connect() as connection:
        connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, '{discovery,rank_inputs}', %s::jsonb) WHERE id=%s",
                           (value, observation_id))
    assert IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True) == {observation_id: 'legacy_unrecorded'}


def test_class_check_undecodable_other_checkpoint_key_keeps_the_selection_readable(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    with tasks.db.connect() as connection:
        connection.execute("UPDATE ingestion_runs SET checkpoint=jsonb_set(checkpoint, '{extra}', %s::jsonb) WHERE id=%s",
                           (TAMPERS['depth10000'], done['attempts'][0]['run_id']))
    assert tasks.read(task_id, HUMAN)['selection']['status'] == 'recorded'


def test_hg8_r92_rank_inputs_of_offline_keyword_results_need_the_synthetic_opt_in(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    observation_id = emitted(tasks, task_id)[0][0]
    with pytest.raises(EvidenceError) as error:
        IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN)
    assert error.value.code == 'synthetic_evidence_excluded'
    assert IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True)[observation_id]['recency_bucket'] == 20756


def test_hg4_r70_direct_facet_call_with_live_discovery_off():
    from smi_review.configuration import PilotConfig
    from smi_review.configuration.sources import source_facets

    config = PilotConfig.from_document({'version': 1, 'routes': {'brightdata_keyword': {
        'mode': 'provider', 'enabled': True, 'operation_authorized': True, 'source_use_authorized': True}}})
    projection = {'routes': {'x_recent': {'state': 'disabled', 'missing_prerequisites': []},
                             'brightdata_profile': {'state': 'disabled', 'missing_prerequisites': []},
                             'brightdata_keyword': {'state': 'local_prerequisites_satisfied', 'missing_prerequisites': []}}}
    facets = source_facets(config, projection, {'brightdata_keyword': False})['brightdata-tiktok-keyword']
    assert facets == {'installed': True, 'configuration': 'local_prerequisites_satisfied', 'missing_prerequisites': [],
                      'manifest_check': 'not_applicable', 'permission': 'recorded', 'access': 'unknown', 'activation': 'not_activated'}
    assert source_facets(config, projection, {'brightdata_keyword': True})['brightdata-tiktok-keyword']['activation'] == 'activated'


def test_hg6_snapshot_receipt_capture_time_equals_the_record(stack):
    from test_evidence_sets import DATA, DATASET, MANIFEST, POLICY
    from smi_ingestion.evidence_sets import SnapshotImporter
    from smi_ingestion.evidence_sets.snapshot import timestamp

    db, evidence, _, _ = stack
    SnapshotImporter(evidence).import_snapshot(MANIFEST, HUMAN, POLICY)
    with db.connect() as connection:
        rows = connection.execute("SELECT native_id_hint AS post, captured_at FROM source_observations WHERE adapter_id='snapshot-json'").fetchall()
    assert rows and DATASET
    expected = {record['post_id']: timestamp(record['captured_at']) for record in DATA['records']}
    assert {row['post']: row['captured_at'] for row in rows} == expected


def test_hg6_snapshot_record_without_capture_time_has_no_receipt(stack, tmp_path):
    from test_evidence_sets import altered_snapshot, POLICY, table_count
    from smi_ingestion.evidence_sets import SnapshotImporter

    path = altered_snapshot(tmp_path, lambda data: data['records'][0].pop('captured_at'))
    before = table_count(stack[0], 'source_observations')
    with pytest.raises(EvidenceError) as error:
        SnapshotImporter(stack[1]).import_snapshot(path, HUMAN, POLICY)
    assert error.value.code == 'invalid_snapshot_timestamp'
    assert table_count(stack[0], 'source_observations') == before


@pytest.mark.parametrize('published, views', [('1969-06-01T00:00:00+00:00', 10 ** 19), ('0001-01-01T00:00:00+00:00', 0),
                                              ('9999-12-31T23:59:59.999999+00:00', 10 ** 18 + 1)])
def test_rank_inputs_read_round_trips_every_written_value(stack, tmp_path, published, views):
    from datetime import datetime
    from smi_ingestion.adapters import selection
    from test_selection_policy import POLICY

    written = selection.rank_inputs(selection.Candidate(1, True, datetime.fromisoformat(published), views), POLICY, 'synthetic.views.v1')
    tasks, evidence, _ = setup(stack, tmp_path, standard())
    task_id = admit(tasks)
    work(tasks, evidence, task_id)
    observation_id = emitted(tasks, task_id)[0][0]
    with tasks.db.connect() as connection:
        connection.execute("UPDATE source_observations SET coverage=jsonb_set(coverage, '{discovery,rank_inputs}', %s) WHERE id=%s",
                           (Jsonb(written), observation_id))
    assert IngestedEvidence(tasks.db).rank_inputs([observation_id], HUMAN, include_synthetic=True)[observation_id] == written


RANKED = [2, 1, 8, 3, 4, 7]
OUTSIDE = [[5, 'outside_query_scope'], [6, 'outside_query_scope']]


def test_r86_oversized_rank_one_record_omits_every_ranked_candidate_not_collected_run_failed(stack, tmp_path):
    records = standard()
    records[1]['video']['caption'] = 'Night serum routine ' + 'x' * 2000
    tasks, evidence, _ = setup(stack, tmp_path, records, max_records=100, max_bytes=1500)
    task_id = admit(tasks)
    done = work(tasks, evidence, task_id)
    assert done['failure']['code'] == 'byte_limit_reached'
    saved = checkpoint_selection(tasks, task_id)
    assert saved['ranked'] == RANKED
    assert saved['omitted'] == OUTSIDE + [[p, 'not_collected_run_failed'] for p in RANKED]
    assert done['selection']['status'] == 'recorded' and done['selection']['ranked_count'] == 6


def test_first_evidence_save_failure_keeps_the_ranked_selection(stack, tmp_path):
    from smi_tasks import OfflineTaskWorker
    from test_tasks import WORKER

    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    done = OfflineTaskWorker(tasks.db, None).run_one(task_id, WORKER)
    assert done['failure']['code'] == 'payload_storage_unconfigured'
    assert checkpoint_selection(tasks, task_id)['omitted'] == OUTSIDE + [[p, 'not_collected_run_failed'] for p in RANKED]
    assert done['selection']['status'] == 'recorded'


def test_worker_raised_input_changed_after_a_partial_run_omits_the_remaining_ranks(stack, tmp_path):
    tasks, evidence, _ = setup(stack, tmp_path, standard(), max_records=100)
    task_id = admit(tasks)
    calls = []

    def interrupt(phase):
        calls.append(phase)
        if calls.count('evidence') == 2:
            raise RuntimeError('interrupt at the second evidence commit')
    with pytest.raises(RuntimeError):
        work(tasks, evidence, task_id, before_commit=interrupt)
    manifest = tasks.route.manifest_path
    manifest.write_text(manifest.read_text() + ' ')
    done = work(tasks, evidence, task_id)
    assert done['failure']['code'] == 'input_changed'
    with tasks.db.connect() as connection:
        position = connection.execute("SELECT checkpoint->'position' AS p FROM ingestion_runs WHERE id=%s",
                                      (done['attempts'][0]['run_id'],)).fetchone()['p']
    assert position == 1
    added = [[p, 'not_collected_run_failed'] for p in RANKED[position:]]
    assert checkpoint_selection(tasks, task_id)['omitted'] == OUTSIDE + added
    assert [[o['source_position'], o['reason']] for o in done['selection']['omissions']] == OUTSIDE + added
