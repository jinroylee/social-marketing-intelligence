"""S30-D1, S30-D2: the P1 paths LR3, LR5, LC2 and LC3 and each packet operation ask `KnowledgeQueries.read` for the ordered
lock of E179; another read makes no more validity calls than before. S30-D3: a read shares the interpretation rows, so two
readers never wait for each other, and a purge still waits for a reader.

One saved query pins several publications, so the member order of its interpretations is not their ID order. Real owners
write every row over real PostgreSQL.
"""

from __future__ import annotations

import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import psycopg
import pytest

from smi_assistant import KnowledgeAssistant
from smi_campaigns import reads as campaign_reads
from smi_campaigns.planning import CampaignPlanning
from smi_ingestion.evidence import EvidenceError
from smi_ingestion.support import IngestedEvidence
from smi_knowledge import KnowledgePublications, KnowledgeQueries, KnowledgeStore, QueryScope
from smi_knowledge.graph import GraphScope, GraphTraversal, KnowledgeGraph
from smi_monitoring.context import AlertInvestigations
from smi_review.quality import OperationalReviews

from conversation_support import Journey
from s30_support import HUMAN, note_body, packet_body, recommend, revoke
from test_assistant import configured
from test_campaigns import campaigns as campaigns_fixture
from test_operational_reviews import review
from test_quantitative_alerts import alerts, collect_pair
from test_recent_monitoring import OPERATOR, READER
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


def members_of(case):
    with case['db'].connect() as connection:
        rows = connection.execute('SELECT observation_id,derivation_id,interpretation_ids FROM knowledge_query_members WHERE result_id=%s', (case['result_id'],)).fetchall()
    return [(row['observation_id'], row['derivation_id'], row['interpretation_ids']) for row in rows]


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


def beside(case, monkeypatch, path, read, rounds=20, stop=r'FOR (UPDATE|SHARE) OF a\b'):
    """Run ``path`` and ``read`` at the same time: ``path`` stops after its first interpretation lock (the first statement
    that matches ``stop``) until ``read`` ends or waits for a lock. Yields for each round the result of ``path``, the status of ``read`` and whether ``read`` ended while
    ``path`` held its locks."""
    barrier, execute, marked = Barrier(), psycopg.Cursor.execute, threading.local()

    def stopping(cursor, query, *args, **options):
        result = execute(cursor, query, *args, **options)
        if getattr(marked, 'on', False) and re.search(stop, str(query)):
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
            deadline = time.monotonic() + 60
            while not two.done() and not lock_wait(case['db'], 0.1):
                assert time.monotonic() < deadline, 'the P1 read neither ended nor waited for a lock'
            free = two.done()
            barrier.release()
            yield one.result(120), two.result(120)[0], free


@pytest.mark.parametrize('read', [lr3, lr5])
@pytest.mark.parametrize('path', PACKET_PATHS)
def test_e179_a_packet_operation_and_a_p1_read_do_not_deadlock(saved, path, read, monkeypatch):
    operation, good = PACKET_PATHS[path]
    saved['review'] = review(OperationalReviews(saved['db']).read(saved['packet_id'], HUMAN))
    for number, answers in enumerate(beside(saved, monkeypatch, operation, read), 1):
        assert answers == (good, 200, True), f'round {number}'


def comparison_id(case):
    return case['store'].read_shortlist(case['shortlist_id'], HUMAN)['comparison_id']


def comparison(case):
    identity = comparison_id(case)
    return lambda: case['store'].read_comparison(identity, HUMAN)['candidates']


def comparison_page(case):
    identity = comparison_id(case)
    return lambda: campaign_reads.read_comparison_page(case['store'], identity, HUMAN)


def answer(case):
    answer_packet(case)
    with case['db'].connect() as connection:
        identity = str(connection.execute('SELECT id FROM knowledge_answers').fetchone()['id'])
    return lambda: KnowledgeAssistant(case['db']).read(identity, HUMAN)['findings']


def graph(case, member_limit=100):
    owner = KnowledgeGraph(case['db'])
    owner.migrate()
    return owner, owner.search(GraphScope(member_limit=member_limit), HUMAN, request_id='graph')['search_id']


def graph_read(case):
    owner, search = graph(case)
    return lambda: owner.read(search, HUMAN)['entities']


def graph_seed_page(case):
    owner, search = graph(case)
    return lambda: owner.page(search, HUMAN)['nodes']


def graph_branch(case):
    """A branch page over several pinned results: each seed page holds one publication."""
    owner, search = graph(case, member_limit=1)
    page = owner.page(search, HUMAN)
    root = page['nodes'][0]['entity_id']
    while page['cursor']:
        page = owner.page(search, HUMAN, cursor=page['cursor'])
    with case['db'].connect() as connection:
        assert connection.execute('SELECT count(*) AS n FROM knowledge_graph_seed_pages').fetchone()['n'] >= 3
    return lambda: owner.page(search, HUMAN, root_id=root, traversal=GraphTraversal(max_hops=3))['nodes']


def conversation_log(case):
    """A conversation whose answers cover different posts, so one read opens several saved results."""
    journey = Journey(case['stack'])
    journey.assistant.model_route = replace(journey.assistant.model_route, max_request_bytes=131072)
    journey.restart()
    identity = journey.conversation()
    for head, text in enumerate(('hera', 'wakemake', 'aprilskin')):
        journey.answered(identity, text, head)
    return lambda: journey.log(identity)['turns']


def alert_investigation(case):
    recent, baseline, detection = collect_pair(case['stack'], case['directory'])
    alert = alerts(recent).detect(detection, baseline, OPERATOR, request_id='volume')
    owner = AlertInvestigations(recent)
    owner.migrate()
    identity = owner.investigate('quantitative', alert['alert_id'], READER, request_id='explain')['investigation_id']
    return lambda: owner.read(identity, READER)['explanation']


def search(case):
    return lambda: KnowledgeQueries(case['db']).search(QueryScope(limit=20), HUMAN, request_id=str(uuid.uuid4()))['members']


def recommendation_again(case):
    with case['db'].connect() as connection:
        brief = str(connection.execute('SELECT id FROM campaign_briefs').fetchone()['id'])
    campaign = {'campaign_id': case['campaign_id'], 'brief_id': brief, 'brief_version': 1}

    def call():
        with case['db'].connect() as connection:
            head = connection.execute('SELECT shortlist_version AS v FROM campaigns').fetchone()['v']
        return recommend(case['store'], campaign, str(uuid.uuid4()), head)
    return call


def publication(case):
    with case['db'].connect() as connection:
        identity = str(connection.execute('SELECT publication_id FROM knowledge_query_members WHERE cardinality(interpretation_ids)>1 '
                                          'ORDER BY position').fetchone()['publication_id'])
    return lambda: KnowledgePublications(case['db']).read(identity, HUMAN)['members']


# Each reader of the interpretation rows. ``prepare(case)`` returns the call, which gives a non-empty result.
READERS = {
    'plain query': lambda case: lambda: KnowledgeQueries(case['db']).read(case['result_id'], HUMAN)['members'],
    'comparison': comparison,
    'shortlist': lambda case: lambda: case['store'].read_shortlist(case['shortlist_id'], HUMAN)['selected'],
    'R13 comparison page': comparison_page,
    'R14 shortlist view': lambda case: lambda: campaign_reads.read_shortlist_view(case['store'], case['shortlist_id'], HUMAN),
    'planning': lambda case: lambda: CampaignPlanning(case['db']).read(case['campaign_id'], HUMAN)['notes'],
    'answer': answer,
    'graph': graph_read,
    'graph seed page': graph_seed_page,
    'graph branch': graph_branch,
    'alert investigation': alert_investigation,
    'conversation log': conversation_log,
    'publication': publication,
}
# A search selects support: it locks its nominated rows for update, in one statement in ID order. A P1 read can wait for it.
SELECTORS = {'search': search, 'recommend': recommendation_again}


@pytest.mark.parametrize('read', [lr3, lr5])
@pytest.mark.parametrize('name', [*READERS, *SELECTORS])
def test_another_reader_and_a_p1_read_do_not_deadlock(saved, name, read, monkeypatch, tmp_path):
    saved['directory'] = tmp_path
    p1_packet = saved['packet_id']
    call = {**READERS, **SELECTORS}[name](saved)
    saved['packet_id'] = p1_packet
    for number, (result, status, free) in enumerate(beside(saved, monkeypatch, lambda case: attempt(call), read, rounds=5), 1):
        assert result and not isinstance(result, str) or name == 'recommend', f'round {number}: {result}'
        assert status == 200 and (free or name in SELECTORS), f'round {number}: {status}, ended beside the reader: {free}'


def first_claim(case):
    with case['db'].connect() as connection:
        row = connection.execute('SELECT id,observation_id FROM knowledge_assertions WHERE id=%s', (member_order(case, case['result_id'])[0],)).fetchone()
    return str(row['id']), str(row['observation_id'])


def stored(case, claim):
    with case['db'].connect() as connection:
        return connection.execute('SELECT support_state,excerpt FROM knowledge_assertions WHERE id=%s', (claim,)).fetchone()


def test_a_purge_waits_for_a_reader_and_then_removes_the_copy(saved):
    claim, observation = first_claim(saved)
    owner = KnowledgeStore(saved['db'])

    def purge():
        # The purge statements of the owner alone: the source locks of a full retention loss would hide the row lock.
        with saved['db'].connect() as connection:
            return owner._purge_withdrawn(connection, [observation])
    with ThreadPoolExecutor(max_workers=1) as pool:
        with saved['db'].connect() as reader:
            before = owner.read_interpretations((claim,), HUMAN, connection=reader)
            assert before[0]['state'] == 'supported' and before[0]['span']['text']
            running = pool.submit(purge)
            assert lock_wait(saved['db']), 'the purge did not wait for the reader'
            assert not running.done() and owner.read_interpretations((claim,), HUMAN, connection=reader) == before
        assert running.result(60) >= 1
    assert stored(saved, claim) == {'support_state': 'withdrawn', 'excerpt': None}


def test_a_reader_waits_for_a_running_purge_and_shows_no_purged_text(saved):
    claim, observation = first_claim(saved)
    owner = KnowledgeStore(saved['db'])
    with ThreadPoolExecutor(max_workers=1) as pool:
        with saved['db'].connect() as purging:
            assert owner._purge_withdrawn(purging, [observation]) >= 1
            running = pool.submit(owner.read_interpretations, (claim,), HUMAN)
            assert lock_wait(saved['db']), 'the reader did not wait for the purge'
        found = running.result(60)[0]
    assert found['state'] == 'unavailable' and 'span' not in found


def test_a_retention_loss_waits_for_a_reader_of_a_saved_query(saved):
    claim, observation = first_claim(saved)
    queries = KnowledgeQueries(saved['db'])

    def lose():
        revoke(saved['db'], observation, can_retain=False)
        return queries.read(saved['result_id'], HUMAN)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with saved['db'].connect() as connection:
            before = queries.read(saved['result_id'], HUMAN, connection=connection, ordered_locks=True)
            running = pool.submit(lose)
            assert lock_wait(saved['db']), 'the retention loss did not wait for the reader'
            assert stored(saved, claim)['excerpt'] is not None
            assert queries.read(saved['result_id'], HUMAN, connection=connection)['interpretations'] == before['interpretations']
        after = running.result(60)
    assert next(c for c in after['interpretations'] if c['id'] == claim)['state'] == 'unavailable'
    assert stored(saved, claim) == {'support_state': 'withdrawn', 'excerpt': None}


# S30-F2: after a source of the saved query lost retention, no read takes an update lock on a row that it shares.

def lose_retention(case, observations):
    for observation in observations:
        revoke(case['db'], observation, can_retain=False)


def copies(case, observations):
    """The support states and the kept excerpts of every interpretation copy of the observations."""
    with case['db'].connect() as connection:
        rows = connection.execute('SELECT support_state,excerpt FROM knowledge_assertions WHERE observation_id=ANY(%s::uuid[])', (observations,)).fetchall()
    assert rows
    return {(row['support_state'], row['excerpt'] is not None) for row in rows}


def after_loss(call):
    """The result of an owner call, or the code of its refusal, or the name of its database error."""
    try:
        return attempt(call)
    except EvidenceError as error:
        return error.code


def status(send):
    return lambda case: send(case)[0]


LOSS_PATHS = {
    'LR3': (status(lr3), 200),
    'LR5': (status(lr5), 200),
    'LC2': (status(lambda case: lc2(case, note_body(case['shortlist_id'], 'Second note', head=1))), 409),
    'LC3': (lc3_new, 409),
    'export': (lambda case: after_loss(lambda: OperationalReviews(case['db']).export('recommendation', case['shortlist_id'], HUMAN,
                                                                                     request_id=str(uuid.uuid4()))['recording_status']), 'support_unavailable'),
    'read': (lambda case: after_loss(lambda: OperationalReviews(case['db']).read(case['packet_id'], HUMAN)['recording_status']), 'support_unavailable'),
    'record': (lambda case: after_loss(lambda: OperationalReviews(case['db']).record(case['packet_id'], case['review'], HUMAN,
                                                                                     request_id=str(uuid.uuid4()))['recording_status']), 'support_unavailable'),
}
P1_READS = {'LR3': lr3, 'LR5': lr5}
LOSS_PAIRS = [('LR3', 'LR3'), ('LR3', 'LR5'), ('LR5', 'LR5'), *((path, 'LR3') for path in ('LC2', 'LC3', 'export', 'read', 'record'))]


@pytest.mark.parametrize(('path', 'read'), LOSS_PAIRS)
def test_e179_two_p1_reads_after_a_retention_loss_do_not_deadlock(saved, path, read, monkeypatch):
    saved['review'] = review(OperationalReviews(saved['db']).read(saved['packet_id'], HUMAN))
    _, observation = first_claim(saved)
    lose_retention(saved, [observation])
    assert (lr3(saved)[0], lr5(saved)[0]) == (200, 200)
    assert copies(saved, [observation]) == {('withdrawn', False)}
    operation, good = LOSS_PATHS[path]
    assert operation(saved) == good, 'the operation alone gives another answer'
    for number, answers in enumerate(beside(saved, monkeypatch, operation, P1_READS[read], stop=r'FOR SHARE OF a\b'), 1):
        assert answers == (good, 200, True), f'round {number}'


@pytest.mark.parametrize(('path', 'read'), LOSS_PAIRS[:3])
def test_e179_the_first_purge_of_the_copies_beside_a_p1_read_does_not_deadlock(saved, path, read, monkeypatch):
    """Another owner read already purged the source, and the interpretation copies are still active."""
    _, observation = first_claim(saved)
    lose_retention(saved, [observation])
    with saved['db'].connect() as connection:
        row = connection.execute('SELECT derivation_id FROM knowledge_query_members WHERE observation_id=%s', (observation,)).fetchone()
    IngestedEvidence(saved['db']).validity(((observation, str(row['derivation_id'])),), HUMAN)
    assert copies(saved, [observation]) == {('active', True)}
    (first, second, _), = beside(saved, monkeypatch, LOSS_PATHS[path][0], P1_READS[read], rounds=1, stop=r'FOR SHARE OF a\b')
    assert (first, second) == (200, 200)
    assert copies(saved, [observation]) == {('withdrawn', False)}


def crossed_observations(case):
    """Two observations of the saved query whose member order is not the ID order of their interpretations."""
    with case['db'].connect() as connection:
        rows = connection.execute('SELECT observation_id,interpretation_ids FROM knowledge_query_members WHERE result_id=%s '
                                  'AND cardinality(interpretation_ids)>0 ORDER BY position', (case['result_id'],)).fetchall()
    lowest = [(str(row['observation_id']), min(str(i) for i in row['interpretation_ids'])) for row in rows]
    return next([early, late] for i, (early, first) in enumerate(lowest) for late, second in lowest[i + 1:] if second < first)


def test_e179_a_plain_read_beside_a_p1_read_after_two_lost_sources_does_not_deadlock(saved, monkeypatch):
    lost = crossed_observations(saved)
    lose_retention(saved, lost)
    assert (lr3(saved)[0], lr5(saved)[0]) == (200, 200)
    assert copies(saved, lost) == {('withdrawn', False)}
    # The plain read stops after the purge statement of the first lost source.
    for number, (result, status_code, free) in enumerate(beside(saved, monkeypatch, lambda case: attempt(READERS['plain query'](case)), lr3,
                                                                stop=r'FOR UPDATE OF a\b'), 1):
        assert isinstance(result, list) and (status_code, free) == (200, True), f'round {number}: {result if isinstance(result, str) else "read"}, {status_code}'


def test_a_read_purges_no_copy_of_a_source_with_an_unreadable_policy(saved):
    claim, observation = first_claim(saved)
    before = stored(saved, claim)
    with saved['db'].connect() as connection:
        connection.execute("UPDATE source_observations SET policy=policy-'can_retain' WHERE id=%s", (observation,))
    rows = [{'observation_id': o, 'derivation_id': d, 'interpretation_ids': i} for o, d, i in members_of(saved)]
    with saved['db'].connect() as connection:
        KnowledgeQueries(saved['db'])._lock_support(rows, HUMAN, include_synthetic=False, connection=connection)
    assert stored(saved, claim) == before and before['support_state'] == 'active'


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
