"""S30-D1, S30-D2: the P1 paths LR3, LR5, LC2 and LC3 and each packet operation ask `KnowledgeQueries.read` for the ordered
lock of E179; another read makes no more validity calls than before.

One saved query pins several publications, so the member order of its interpretations is not their ID order. Real owners
write every row over real PostgreSQL.
"""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import psycopg
import pytest

from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgeQueries
from smi_review.quality import OperationalReviews

from s30_support import HUMAN, note_body, packet_body
from test_assistant import configured
from test_campaigns import campaigns as campaigns_fixture
from test_operational_reviews import review
from test_s30_gate import Barrier, export, interpreted, lc2, lc3, lock_wait, lr3

campaigns = campaigns_fixture


@pytest.fixture
def saved(campaigns, stack):
    """A shortlist over several publications with one note and one packet, and the interpretation IDs in member order."""
    case = interpreted(campaigns, stack, separate=True)
    status, body = lc2(case, note_body(case['shortlist_id'], 'First note'))
    assert status == 200, body
    case['packet_id'] = export(case)
    with case['db'].connect() as connection:
        case['result_id'] = str(connection.execute('SELECT id FROM knowledge_query_results').fetchone()['id'])
    return case


def member_order(case, result_id):
    """The interpretation IDs of one saved query in the order in which a plain read locks them."""
    with case['db'].connect() as connection:
        rows = connection.execute('SELECT interpretation_ids FROM knowledge_query_members WHERE result_id=%s AND cardinality(interpretation_ids)>0 '
                                  'ORDER BY position', (result_id,)).fetchall()
    assert len(rows) >= 3
    return [str(i) for row in rows for i in sorted(row['interpretation_ids'])]


def answer_packet(case):
    """Export a packet of a new answer; the packet then replaces that of the recommendation. Returns the saved query of the answer."""
    assistant = configured(case['db'])[0]
    # The facts of several publications need more bytes than the default simulated route permits.
    assistant.model_route = replace(assistant.model_route, max_request_bytes=131072)
    answer = assistant.ask('What is known?', HUMAN, request_id='answer')
    assert answer['status'] == 'succeeded', answer['reason']
    status, body = case['p1'].post('/learning/packets', packet_body(answer['answer_id'], 'answer'))
    assert status == 200, body
    case['packet_id'] = body['data']['packet_id']
    return answer['knowledge_query']['result_id']


def recommendation(case):
    return case['result_id']


def lr5(case):
    return case['p1'].get(f'/learning/packets/{case["packet_id"]}')


P1_PATHS = {
    'LR3': (recommendation, lr3),
    'LR5 recommendation': (recommendation, lr5),
    'LR5 answer': (answer_packet, lr5),
    'LC2': (recommendation, lambda case: lc2(case, note_body(case['shortlist_id'], 'Second note', head=1))),
}


@pytest.mark.parametrize('path', P1_PATHS)
def test_a_p1_path_that_waits_for_one_claim_holds_no_claim_with_a_higher_id(saved, path):
    prepare, send = P1_PATHS[path]
    order = member_order(saved, prepare(saved))
    # `held` comes after `early` in member order and before it in ID order: a read in member order locks `early` first.
    held, early = next((later, first) for i, first in enumerate(order) for later in order[i + 1:] if later < first)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with saved['db'].connect() as blocker:
            blocker.execute('SELECT id FROM knowledge_assertions WHERE id=%s FOR UPDATE', (held,))
            call = pool.submit(send, saved)
            assert lock_wait(saved['db']), f'{path} did not wait for the held claim'
            with saved['db'].connect() as probe:
                free = probe.execute('SELECT id FROM knowledge_assertions WHERE id=%s FOR UPDATE SKIP LOCKED', (early,)).fetchall()
        status, body = call.result(120)
    assert [str(row['id']) for row in free] == [early], f'{path} holds a claim with a higher ID while it waits'
    assert status == 200, body


def attempt(call):
    """The result of an owner call, or the name of the database error that stopped it."""
    try:
        return call()
    except psycopg.Error as error:
        return type(error).__name__


def lc3_new(case):
    status, body = lc3(case, packet_body(case['shortlist_id'], request_id=str(uuid.uuid4())))
    return body['data'].get('status') if status == 200 else status


# Each packet operation gives its good result; the P1 read runs beside it.
PACKET_PATHS = {
    'export': (lambda case: attempt(lambda: OperationalReviews(case['db']).export('recommendation', case['shortlist_id'], HUMAN,
                                                                                  request_id=str(uuid.uuid4()))['recording_status']), 'pending'),
    'LC3': (lc3_new, 'exported'),
    'read': (lambda case: attempt(lambda: OperationalReviews(case['db']).read(case['packet_id'], HUMAN)['recording_status']), 'pending'),
    'record': (lambda case: attempt(lambda: OperationalReviews(case['db']).record(case['packet_id'], case['review'], HUMAN,
                                                                                  request_id=str(uuid.uuid4()))['recording_status']), 'recorded'),
}


def beside(case, monkeypatch, path, read, rounds=20):
    """Run ``path`` and ``read`` at the same time: ``path`` stops after its first interpretation lock until ``read`` waits
    for a lock or 3 seconds pass. Yields the result of ``path`` and the status of ``read`` of each round."""
    barrier, execute, marked = Barrier(), psycopg.Cursor.execute, threading.local()

    def stopping(cursor, query, *args, **options):
        result = execute(cursor, query, *args, **options)
        if getattr(marked, 'on', False) and 'FOR UPDATE OF a' in str(query):
            barrier.reached()
        return result
    monkeypatch.setattr(psycopg.Cursor, 'execute', stopping)

    def first():
        marked.on = True
        return path(case)
    for _ in range(rounds):
        barrier.arm()
        with ThreadPoolExecutor(max_workers=2) as pool:
            one = pool.submit(first)
            assert barrier.held.wait(60), 'the path took no interpretation lock'
            two = pool.submit(read, case)
            lock_wait(case['db'], 3)
            barrier.release()
            yield one.result(120), two.result(120)[0]


@pytest.mark.parametrize('read', [lr3, lr5])
@pytest.mark.parametrize('path', PACKET_PATHS)
def test_e179_a_packet_operation_and_a_p1_read_do_not_deadlock(saved, path, read, monkeypatch):
    operation, good = PACKET_PATHS[path]
    saved['review'] = review(OperationalReviews(saved['db']).read(saved['packet_id'], HUMAN))
    for number, answers in enumerate(beside(saved, monkeypatch, operation, read), 1):
        assert answers == (good, 200), f'round {number}'


OTHER_READS = {
    'knowledge query': lambda case: KnowledgeQueries(case['db']).read(case['result_id'], HUMAN)['members'],
    'shortlist': lambda case: case['store'].read_shortlist(case['shortlist_id'], HUMAN)['selected'],
}


@pytest.mark.parametrize('name', OTHER_READS)
def test_a_read_that_does_not_ask_makes_no_support_validity_call(saved, name, monkeypatch):
    calls, validity = [], IngestedEvidence.validity

    def spy(self, references, actor, **options):
        calls.append(references)
        return validity(self, references, actor, **options)
    monkeypatch.setattr(IngestedEvidence, 'validity', spy)
    assert OTHER_READS[name](saved), 'the read shows no member'
    assert len(calls) == 0
