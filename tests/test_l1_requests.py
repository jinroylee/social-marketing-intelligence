"""L1 AC5: the delay before each request, the Retry-After header, the commitments and the request limit."""

import pytest

from l1_support import SNAPSHOT, Keyword, building, progress, published, query, reply, started
from s27_legacy import restore
from s27_support import work
from s28_support import scripted

pytestmark = pytest.mark.clock_sensitive

PENDING, AMBIGUOUS = 'provider_pending', 'provider_operation_ambiguous'


@pytest.fixture
def keyword(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Keyword(stack, tmp_path, monkeypatch, *replies, **options)


def test_e29_e34_each_request_has_its_delay_and_its_commitment(keyword):
    owner = keyword(started(), progress('running'), progress('ready'), reply(), max_requests=4)
    task_id = owner.submit()
    for number, delay in enumerate((30, 30, 0), 1):
        waiting = owner.work(task_id)
        assert (waiting['outcome'], waiting['progress']['code'], owner.delay()) == (None, PENDING, delay)
        assert (len(owner.calls), owner.operations(task_id), owner.outstanding()) == (number, number, str(number))
        owner.wait(delay)
    published(owner, owner.work(task_id))
    assert (len(owner.calls), owner.operations(task_id), owner.outstanding()) == (4, 4, '4')
    assert [call.get_method() for call in owner.calls] == ['POST', 'GET', 'GET', 'GET']


@pytest.mark.parametrize(('before', 'delay'), [([started()], 30), ([started(), progress('ready'), building()], 10)], ids=['progress', 'download'])
def test_e30_a_request_goes_out_at_its_time_and_not_one_second_before(keyword, before, delay):
    owner = keyword(*before, progress('running') if len(before) == 1 else reply())
    task_id = owner.submit()
    for index in range(len(before)):
        owner.work(task_id)
        if index == 0 and len(before) > 1:
            owner.wait(30)
    sent = len(before)
    owner.wait(delay - 1)
    early = owner.work(task_id)
    assert (early['progress']['reason'], len(owner.calls), owner.operations(task_id)) == ('provider_retry_not_due', sent, sent)
    owner.wait(1)
    owner.work(task_id)
    assert (len(owner.calls), owner.operations(task_id)) == (sent + 1, sent + 1)


def with_header(name, value):
    headers = {'Retry-After': value}
    return {'start': [started(**headers)], 'starting': [started(), progress('starting', headers)],
            'running': [started(), progress('running', headers)], 'download': [started(), progress('ready'), building(headers)]}[name]


@pytest.mark.parametrize('name', ['start', 'starting', 'running', 'download'])
@pytest.mark.parametrize(('value', 'delay'), [('1', 1), ('3600', 3600), ('0', None), ('3601', None), ('soon', None), ('', None)])
def test_e31_a_present_header_is_used_or_refused(keyword, name, value, delay):
    owner = keyword(*with_header(name, value))
    task_id, count = owner.submit(), len(owner.replies)
    for _ in range(count):
        waiting = owner.work(task_id)
        if len(owner.calls) < count:
            owner.wait(owner.delay())
    assert len(owner.calls) == count and waiting['outcome'] is None
    if delay is not None:
        assert (waiting['progress']['code'], owner.delay()) == (PENDING, delay)
        return
    assert (waiting['progress']['code'], waiting['progress']['resumable']) == (AMBIGUOUS, False)
    owner.wait(7200)
    assert owner.work(task_id)['outcome'] is None and len(owner.calls) == count


def test_e32_a_saved_delay_from_before_the_upgrade_is_used_as_it_is(stack, tmp_path, monkeypatch, verification_clock):
    from datetime import datetime, timedelta
    tasks, evidence, task_id, _ = restore('waiting-snapshot', stack, tmp_path, verification_clock)
    [found] = query(tasks, "SELECT checkpoint->>'not_before' AS due,checkpoint->>'snapshot_id' AS snapshot FROM ingestion_runs")
    due = datetime.fromisoformat(found['due'])
    calls = scripted(monkeypatch, [(200, {**progress('running')[1], 'snapshot_id': found['snapshot']})])
    early = work(tasks, evidence, task_id, clock=lambda: due - timedelta(seconds=1))
    assert (early['progress']['reason'], calls) == ('provider_retry_not_due', [])
    assert work(tasks, evidence, task_id, clock=lambda: due)['progress']['code'] == PENDING and len(calls) == 1
    [after] = query(tasks, "SELECT checkpoint->>'not_before' AS due FROM ingestion_runs")
    assert datetime.fromisoformat(after['due']) == due + timedelta(seconds=30)


def test_e33_a_task_with_no_request_left_ends_and_keeps_its_commitments(keyword):
    owner = keyword(started(), progress('running'), progress('ready'), max_requests=3)
    task_id = owner.submit()
    for _ in range(3):
        waiting = owner.work(task_id)
        owner.wait(owner.delay())
    assert (waiting['status'], waiting['progress']['code'], len(owner.calls)) == ('waiting', PENDING, 3)
    ended = owner.work(task_id)
    assert (ended['outcome'], ended['failure']['code'], ended['publication_ids']) == ('failure', 'request_limit_reached', [])
    owner.wait(3600)
    assert owner.work(task_id) == ended
    assert (len(owner.calls), owner.operations(task_id), owner.outstanding()) == (3, 3, '3')
    assert not any('/snapshot/' in call.full_url for call in owner.calls)


@pytest.mark.parametrize('value', [None, '0', '', 'Wed, 21 Oct 2026 07:28:00 GMT', '60', '3601'])
def test_e40_a_ready_reply_permits_the_download_with_each_header(keyword, value):
    owner = keyword(started(), progress('ready', {} if value is None else {'Retry-After': value}), reply())
    task_id = owner.submit()
    owner.work(task_id)
    owner.wait(30)
    waiting = owner.work(task_id)
    assert (waiting['progress']['code'], owner.delay()) == (PENDING, 0)
    assert query(owner, "SELECT checkpoint->>'phase' AS phase FROM ingestion_runs") == [{'phase': 'download'}]
    published(owner, owner.work(task_id))
    assert owner.calls[-1].full_url == f'https://api.brightdata.com/datasets/v3/snapshot/{SNAPSHOT}?format=json'
