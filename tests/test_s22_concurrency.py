"""S22 concurrent M2 reads and commands over real PostgreSQL: one row for one request, the limit, and no deadlock (E64-E67, E140)."""

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest

from s20_support import copy_rows
from s22_support import OPERATOR, kb_account, promotion_case, rows, volume_case
from test_recent_monitoring import no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive
no_external_io = recent_no_external_io


def together(*calls, timeout=60):
    """Start each call in its own thread behind one barrier and return their results in order."""
    barrier = threading.Barrier(len(calls))

    def run(call):
        barrier.wait(timeout)
        return call()
    with ThreadPoolExecutor(len(calls)) as pool:
        futures = [pool.submit(run, call) for call in calls]
        return [future.result(timeout) for future in futures]


def post(m2, path, payload, request_id):
    return lambda: m2.post(path, payload, request_id=request_id)


def get(m2, path):
    return lambda: m2.send('GET', path)


def test_e64_two_investigations_with_one_request_id(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e64')
    request, path = str(uuid.uuid4()), f'/alerts/volume/{alert["alert_id"]}/investigations'
    answers = together(post(m2, path, {'include_synthetic': False}, request), post(m2, path, {'include_synthetic': False}, request))
    assert [status for status, _ in answers] == [200, 200]
    assert sorted(body['data']['status'] for _, body in answers) == ['duplicate', 'recorded']
    assert len({body['data']['investigation_id'] for _, body in answers}) == 1
    assert rows(m2.db, 'SELECT count(*) AS n FROM monitoring_alert_investigations')[0]['n'] == 1


def test_e65_two_promotions_with_one_request_id_then_one_capture(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    first = window['observations'][0]['observation_id']
    request, path = str(uuid.uuid4()), f'/windows/{window["window_id"]}/promotions'
    answers = together(post(m2, path, {'observation_ids': [first]}, request), post(m2, path, {'observation_ids': [first]}, request))
    assert sorted(body['data']['status'] for _, body in answers) == ['duplicate', 'recorded']
    assert rows(m2.db, 'SELECT count(*) AS n FROM monitoring_promotions')[0]['n'] == 1
    second = window['observations'][1]['observation_id']
    answers = together(post(m2, path, {'observation_ids': [second]}, str(uuid.uuid4())), post(m2, path, {'observation_ids': [second]}, str(uuid.uuid4())))
    assert [status for status, _ in answers] == [200, 200]
    states = sorted(m2.data('/promotions/' + body['data']['promotion_id'])['items'][0]['state'] for _, body in answers)
    assert states == ['publication_reused', 'published']
    assert rows(m2.db, 'SELECT count(*) AS n FROM monitoring_promoted_captures')[0]['n'] == 2


def test_e67_the_limit_under_concurrency(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    m2.investigate('volume', alert['alert_id'])
    copy_rows(m2.db, 'monitoring_alert_investigations', 4998, "jsonb_build_object('id',gen_random_uuid(),'request_id','bulk-'||n)")
    path = f'/alerts/volume/{alert["alert_id"]}/investigations'
    answers = together(post(m2, path, {'include_synthetic': False}, str(uuid.uuid4())), post(m2, path, {'include_synthetic': False}, str(uuid.uuid4())))
    assert sorted((status, body.get('error', {}).get('reason')) for status, body in answers) == [(200, None), (409, 'alert_investigation_limit')]
    assert rows(m2.db, 'SELECT count(*) AS n FROM monitoring_alert_investigations')[0]['n'] == 5000


def test_e66_e140_reads_and_commands_together_complete(stack, tmp_path):
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'e140')
    investigations = f'/alerts/volume/{alert["alert_id"]}/investigations'
    promotions = f'/windows/{detection}/promotions'
    saved = m2.investigate('volume', alert['alert_id'])['investigation_id']
    recorded = []
    for _ in range(20):
        pairs = [(get(m2, '/alert-investigations/' + saved), post(m2, investigations, {'include_synthetic': False}, str(uuid.uuid4()))),
                 (get(m2, investigations), post(m2, investigations, {'include_synthetic': False}, str(uuid.uuid4()))),
                 (get(m2, investigations), post(m2, promotions, {'observation_ids': [str(uuid.uuid4())]}, str(uuid.uuid4()))),
                 (get(m2, promotions), post(m2, investigations, {'include_synthetic': False}, str(uuid.uuid4()))),
                 (get(m2, promotions), post(m2, promotions, {'observation_ids': [str(uuid.uuid4())]}, str(uuid.uuid4()))),
                 (post(m2, investigations, {'include_synthetic': False}, str(uuid.uuid4())),
                  post(m2, promotions, {'observation_ids': [str(uuid.uuid4())]}, str(uuid.uuid4()))),
                 (post(m2, investigations, {'include_synthetic': False}, str(uuid.uuid4())),
                  post(m2, '/assessments/volume', {'detection_window_id': detection, 'baseline_window_id': baseline}, str(uuid.uuid4())))]
        for pair in pairs:
            for status, body in together(*pair):
                assert status == 200, body
                recorded.append(body.get('receipt'))
    ids = {receipt.get('investigation_id') for receipt in recorded if receipt and receipt.get('status') == 'recorded'} - {None}
    promoted = {receipt.get('promotion_id') for receipt in recorded if receipt and receipt.get('status') == 'recorded'} - {None}
    assert ids <= {row['id'] for row in rows(m2.db, 'SELECT id::text AS id FROM monitoring_alert_investigations')}
    assert promoted <= {row['id'] for row in rows(m2.db, 'SELECT id::text AS id FROM monitoring_promotions')}
    assert len(ids) == 100 and len(promoted) == 60


def test_e66_ir2_with_ic2_of_the_same_window(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    path = f'/windows/{window["window_id"]}/promotions'
    first, second = [row['observation_id'] for row in window['observations']]
    for index in range(20):
        answers = together(get(m2, path), post(m2, path, {'observation_ids': [first if index % 2 else second]}, str(uuid.uuid4())),
                           get(m2, f'/windows/{window["window_id"]}'))
        assert [status for status, _ in answers] == [200, 200, 200]
    assert rows(m2.db, 'SELECT count(*) AS n FROM monitoring_promotions')[0]['n'] == 20
    assert OPERATOR
