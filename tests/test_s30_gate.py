"""S30 gate fix 1: the packet manifest read per key (S30-GF1, E85) and the lock orders of LR3 with LC2 (E179) and of LC2 with
LC3 on one request ID (S30-GF2, E159, G25).

Real owners write every row over real PostgreSQL; requests go through the real router. A barrier stops one command at a
known point while the other runs into a lock wait (seen in ``pg_locks``), so each concurrent order is the same in every run.
"""

from __future__ import annotations

import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

import psycopg
import pytest

from smi_campaigns import CampaignStore
from smi_campaigns.planning import CampaignPlanning

from s30_support import HUMAN, P1, build, counts, note_body, packet_body, reason, recommend, reviews
from test_campaigns import AUTOMATION, BRIEF
from test_campaigns import campaigns as campaigns_fixture

campaigns = campaigns_fixture
DEEP = '[' * 10000 + ']' * 10000
OWNER_MARKER = {'state': 'unreadable', 'code': 'operational_review_state_unreadable'}


@pytest.fixture
def case(stack):
    return build(stack)


def lc2(case, body):
    return case['p1'].post(f'/learning/campaigns/{case["campaign_id"]}/notes', body)


def lc3(case, body):
    return case['p1'].post('/learning/packets', body)


def lr3(case):
    return case['p1'].get(f'/learning/campaigns/{case["campaign_id"]}/notes?limit=20')


def export(case):
    status, body = lc3(case, packet_body(case['shortlist_id']))
    assert status == 200, body
    return body['data']['packet_id']


def lock_wait(db, timeout=10.0) -> bool:
    """Wait until a session of this database waits for a lock; False when none waits within ``timeout`` seconds."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with db.connect() as connection:
            waiting = connection.execute('SELECT count(*) AS n FROM pg_locks l JOIN pg_stat_activity a ON a.pid=l.pid '
                                         'WHERE NOT l.granted AND a.datname=current_database()').fetchone()['n']
        if waiting:
            return True
        time.sleep(0.02)
    return False


class Barrier:
    """Stop the first caller that reaches a point until ``release``; ``arm`` opens it again for the next run."""

    def __init__(self):
        self.held, self.go = threading.Event(), threading.Event()
        self.armed = False

    def arm(self):
        self.held.clear()
        self.go.clear()
        self.armed = True

    def reached(self):
        if self.armed:
            self.armed = False
            self.held.set()
            assert self.go.wait(60), 'the barrier was not released'

    def release(self):
        self.go.set()


# S30-GF1 (E85): each manifest key is read alone.

@pytest.mark.parametrize('key', ['input_support_ids', 'versions'])
def test_gf1_a_deep_manifest_key_is_unreadable_at_that_key_only(case, key):
    packet_id = export(case)
    before = case['p1'].get(f'/learning/packets/{packet_id}')[1]['data']
    owner = reviews(case['stack'])
    stored = owner.read(packet_id, HUMAN)
    with case['db'].connect() as connection:
        connection.execute('UPDATE operational_review_packets SET manifest=jsonb_set(manifest,%s::text[],%s::jsonb) WHERE id=%s',
                           ([key], DEEP, packet_id))
    status, body = case['p1'].get(f'/learning/packets/{packet_id}')
    assert status == 200, body
    assert body['data'] == before
    read = owner.read(packet_id, HUMAN)
    assert read[key] == OWNER_MARKER
    for other in ('membership', 'input_support_ids', 'dependencies', 'versions', 'result_context'):
        if other != key:
            assert read[other] == stored[other], other
    assert read['result_context']['campaign_id'] == case['campaign_id']


def test_gf1_a_deep_membership_keeps_the_other_manifest_keys(case):
    packet_id = export(case)
    owner = reviews(case['stack'])
    stored = owner.read(packet_id, HUMAN)
    with case['db'].connect() as connection:
        connection.execute("UPDATE operational_review_packets SET manifest=jsonb_set(manifest,'{membership}',%s::jsonb) WHERE id=%s",
                           (DEEP, packet_id))
    status, body = case['p1'].get(f'/learning/packets/{packet_id}')
    assert status == 200, body
    marker = {'state': 'unreadable', 'code': 'learning_value_unreadable'}
    assert body['data']['membership'] == marker and body['data']['membership_count'] == marker
    read = owner.read(packet_id, HUMAN)
    assert read['membership'] == OWNER_MARKER
    assert [read[key] for key in ('input_support_ids', 'dependencies', 'versions', 'result_context')] == \
        [stored[key] for key in ('input_support_ids', 'dependencies', 'versions', 'result_context')]


# E179: LR3 and LC2 take the knowledge_assertions rows in one order (sorted by ID).

def interpreted(campaigns, stack, *, separate=False):
    """A generated current-knowledge shortlist whose support holds knowledge interpretations: the frozen dataset of
    ``campaigns`` is published with its supported caption interpretations, then ``recommend`` selects over it.

    With ``separate`` each observation has its own publication, so one saved query pins several publications whose
    interpretation IDs have no common order."""
    from dataclasses import replace

    from smi_ingestion.support import IngestedEvidence
    from smi_knowledge import KnowledgePublications

    from test_evidence_sets import DATASET

    store, _, knowledge_run = campaigns
    source = store.evidence.read(DATASET, HUMAN)
    claims = [c for c in store.knowledge.read(knowledge_run, HUMAN)['interpretations'] if c['state'] == 'supported']
    publications = KnowledgePublications(store.db)
    publications.migrate()
    support = IngestedEvidence(store.db).select_run(source['run_id'], HUMAN)
    for index, group in enumerate([(reference,) for reference in support] if separate else [support]):
        observations = {reference.observation_id for reference in group}
        publications.publish(tuple(group), AUTOMATION, request_id=f's30-gate-{index}',
                             interpretation_ids=tuple(c['id'] for c in claims if c['observation_id'] in observations))
    campaign = store.start(replace(BRIEF, known_accounts=()), HUMAN, request_id='s30-gate-campaign')
    shortlist_id = recommend(store, campaign, 's30-gate')
    reviews(stack)
    case = {'stack': stack, 'db': stack[0], 'store': store, 'campaign_id': campaign['campaign_id'], 'shortlist_id': shortlist_id,
            'p1': P1(stack[0])}
    dependencies = store.shortlist_support(shortlist_id, HUMAN)['dependencies']
    assert len({d['interpretation_id'] for d in dependencies if d['interpretation_id']}) >= 2, dependencies
    return case


def test_e179_lr3_and_lc2_on_the_same_support_do_not_deadlock(campaigns, stack, monkeypatch):
    case = interpreted(campaigns, stack)
    status, body = lc2(case, note_body(case['shortlist_id'], 'First note'))
    assert status == 200, body
    # The support rows of `shortlist_support` have no defined order: give them the order opposite to the ID order.
    support = CampaignStore.shortlist_support

    def unordered(self, *args, **options):
        found = support(self, *args, **options)
        return {**found, 'dependencies': sorted(found['dependencies'], key=lambda d: d['interpretation_id'] or '', reverse=True)}
    monkeypatch.setattr(CampaignStore, 'shortlist_support', unordered)
    barrier = Barrier()
    execute = psycopg.Cursor.execute

    def stopping(cursor, query, *args, **options):
        result = execute(cursor, query, *args, **options)
        if 'INSERT INTO decision_note_support' in str(query):
            barrier.reached()
        return result
    monkeypatch.setattr(psycopg.Cursor, 'execute', stopping)
    for head in range(1, 21):
        barrier.arm()
        with ThreadPoolExecutor(max_workers=2) as pool:
            write = pool.submit(lc2, case, note_body(case['shortlist_id'], f'Note {head}', head=head))
            assert barrier.held.wait(60), 'LC2 did not reach its first support row'
            read = pool.submit(lr3, case)
            lock_wait(case['db'])
            barrier.release()
            (written, receipt), (shown, page) = write.result(120), read.result(120)
        assert (written, shown) == (200, 200), (head, receipt, page)
        assert page['content_state'] == 'governed'
        # One consistent state: the count is that before or after the concurrent note, and the page (limit 20) shows its newest notes.
        count = page['data']['note_count']
        assert count in (head, head + 1) and [note['version'] for note in page['data']['notes']] == list(range(count, max(count - 20, 0), -1))
    assert counts(case['db'])['decision_note_revisions'] == 21


def test_e179_two_lr3_reads_lc2_and_lr5_over_several_publications_do_not_deadlock(campaigns, stack, monkeypatch):
    case = interpreted(campaigns, stack, separate=True)
    status, body = lc2(case, note_body(case['shortlist_id'], 'First note'))
    assert status == 200, body
    packet_id = export(case)
    with case['db'].connect() as connection:
        pinned = connection.execute('SELECT publication_id,interpretation_ids FROM knowledge_query_members WHERE cardinality(interpretation_ids)>0 '
                                    'ORDER BY position').fetchall()
    in_order = [str(i) for row in pinned for i in sorted(row['interpretation_ids'])]
    assert len({row['publication_id'] for row in pinned}) >= 3 and in_order != sorted(in_order), 'the publications hold the IDs in one order'
    barrier = Barrier()
    execute = psycopg.Cursor.execute

    def stopping(cursor, query, *args, **options):
        result = execute(cursor, query, *args, **options)
        if 'INSERT INTO decision_note_support' in str(query):
            barrier.reached()
        return result
    monkeypatch.setattr(psycopg.Cursor, 'execute', stopping)
    for head in range(1, 21):
        barrier.arm()
        with ThreadPoolExecutor(max_workers=4) as pool:
            write = pool.submit(lc2, case, note_body(case['shortlist_id'], f'Note {head}', head=head))
            assert barrier.held.wait(60), 'LC2 did not reach its first support row'
            reads = [pool.submit(lr3, case), pool.submit(lr3, case), pool.submit(case['p1'].get, f'/learning/packets/{packet_id}')]
            lock_wait(case['db'])
            barrier.release()
            answers = [write.result(120), *(read.result(120) for read in reads)]
        assert [status for status, _ in answers] == [200] * 4, (head, [(status, reason(body)) for status, body in answers])
        assert [body['content_state'] for _, body in answers[1:]] == ['governed'] * 3
        for _, page in answers[1:3]:
            assert page['data']['note_count'] in (head, head + 1)
    assert counts(case['db'])['decision_note_revisions'] == 21


# S30-GF2 (E159, G25): LC3 takes the request lock before the source locks of `_view`.

def test_gf2_lc2_and_lc3_with_one_request_id_write_one_row(campaigns, stack, monkeypatch):
    case = interpreted(campaigns, stack)
    holder = CampaignPlanning.request_holder
    barrier = Barrier()

    def stopping(self, *args, **options):
        found = holder(self, *args, **options)
        barrier.reached()
        return found
    monkeypatch.setattr(CampaignPlanning, 'request_holder', stopping)
    tables = ('decision_note_revisions', 'operational_review_packets')
    for _ in range(20):
        before = counts(case['db'])
        request_id = str(uuid.uuid4())
        barrier.arm()
        with ThreadPoolExecutor(max_workers=2) as pool:
            note_call = pool.submit(lc2, case, note_body(case['shortlist_id'], head=before['decision_note_revisions'], request_id=request_id))
            assert barrier.held.wait(60), 'LC2 did not take the request lock'
            export_call = pool.submit(lc3, case, packet_body(case['shortlist_id'], request_id=request_id))
            lock_wait(case['db'])
            barrier.release()
            answers = [note_call.result(120), export_call.result(120)]
        assert sorted(status for status, _ in answers) == [200, 409], [(status, reason(body)) for status, body in answers]
        assert [reason(body) for status, body in answers if status == 409] == ['learning_request_conflict']
        after = counts(case['db'])
        assert sum(after[table] - before[table] for table in tables) == 1
