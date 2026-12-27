"""S22 AC7 over every independent reader: inherited denial of promoted copies (E99, E100, E102).

Two captures are promoted through IC2. Before the change, each reader of AC7 holds a value of the copies: the
publication read, a new KB search, a saved KB result, the graph read of a saved graph search and the campaign read
(R13) of a comparison over current knowledge. The change is a native withdrawal, `revoked` true, `can_retain` false or
the policy end (E99), or the clock that passes `retain_until` of the originals (E100). Then each reader denies the
copies while every method of the promotion owner fails, so no promotion call comes before the reads.

E102 note: the comparison over current knowledge selects in account mode, and the query owner pins no member
without a stable account (`smi_knowledge/queries/selection.py`, `_accounts`). The promotion owner records the author
account of each copy as unavailable, so no installed producer pins a copy in a comparison. The comparison here matches
both copies (its coverage counts them as `unresolved_account_members`) and pins the one account; R13 must keep that
candidate and name no copy before and after the change.
"""

import json
import time
from datetime import UTC, datetime, timedelta

import pytest

from decisions_support import CATALOG_K, HUMAN, Api, migrate, publish_post, register_catalog, w1
from s22_support import M2, OPERATOR, READER
from smi_campaigns import Brief, CampaignStore
from smi_knowledge import KnowledgePublications, KnowledgeQueries, QueryScope
from smi_knowledge.graph import GraphScope, KnowledgeGraph
from smi_monitoring.promotion import MonitoringPromotion
from smi_monitoring.recent import OfflineXRoute, RecentMonitoring
from smi_review.app import ReviewApp
from support.clock import BASE, Clock
from test_campaigns import AUTOMATION
from test_recent_monitoring import POLICY, no_external_io as recent_no_external_io

no_external_io = recent_no_external_io
# The rows that mix the bound Python clock with PostgreSQL now() are not in the shifted subset: a shift of
# SMI_TEST_CLOCK_SHIFT_DAYS moves only the Python clock, so their governed reads see two clocks that disagree.
CAPTIONS = ('Orbelle skincare cushion first copy', 'Orbelle skincare cushion second copy')
ACCOUNT = {'kind': 'account', 'platform': 'x', 'namespace': 'public', 'native_id': 'e102-creator'}
CHANGES = {'withdrawal': None, 'revoked': {'revoked': True}, 'retention': {'can_retain': False},
           'policy_end': {'expires_at': '2020-01-01T00:00:00+00:00'}}


def database_now(db):
    with db.connect() as connection:
        return connection.execute('SELECT now() AS now').fetchone()['now']


class World:
    """One workspace with a campaign, one published X account and a recent topic whose clock is `clock`."""

    def __init__(self, stack, tmp_path, clock, *, retention_hours=24):
        self.db, self.clock, self.path = stack[0], clock, tmp_path / 'recent.json'
        self.recent = RecentMonitoring(self.db, route=OfflineXRoute(self.path), operators=frozenset({OPERATOR.actor_id}), clock=clock)
        self.recent.migrate()
        self.recent.set_policy(POLICY, OPERATOR, expected_version=0)
        self.recent.configure('cushion', {'query': 'cushion', 'cadence_minutes': 60, 'window_minutes': 120, 'max_records': 10,
                                          'retention_hours': retention_hours, 'source_policy_id': 'offline-x'}, OPERATOR, expected_version=0, request_id='topic')
        self.m2 = M2(self.recent)
        migrate(self.db)
        register_catalog(self.db, CATALOG_K)
        self.account = publish_post(stack, 'e102', ACCOUNT['native_id'], 'Orbelle skincare daily routine', captured_days=2, published_days=5, platform='x')
        self.graph = KnowledgeGraph(self.db)
        self.graph.migrate()
        self.campaigns = CampaignStore(self.db)
        self.campaign = self.campaigns.start(Brief.from_document(w1('x')), HUMAN, request_id='e102')
        self.client = Api(ReviewApp(self.db, display_max_age_seconds=30, revalidation_interval_seconds=15))

    def promote(self, captured_at):
        """Poll one window of two captures (captured at `captured_at`), promote both through IC2 and save each reader's selection."""
        end = self.clock().replace(minute=0, second=0, microsecond=0)
        published = min(captured_at, end) - timedelta(minutes=1)
        records = [{'capture_id': f'e99-{n}', 'native_id': str(11 + n), 'text': caption, 'published_at': published.isoformat(),
                    'captured_at': captured_at.isoformat(), 'metric_measured_at': captured_at.isoformat(), 'metrics': {'like_count': 3}}
                   for n, caption in enumerate(CAPTIONS)]
        self.path.write_text(json.dumps({'coverage': 'complete', 'records': records}))
        self.window = self.recent.poll('cushion', end.isoformat(), OPERATOR)['window_id']
        self.captures = self.m2.data('/windows/' + self.window)['members']
        promotion = self.m2.promote(self.window, [capture['observation_id'] for capture in self.captures])
        items = self.m2.data('/promotions/' + promotion['promotion_id'])['items']
        assert [item['state'] for item in items] == ['published', 'published']
        self.copies = [item['observation_id'] for item in items]
        self.publications = [item['publication_id'] for item in items]
        self.result = KnowledgeQueries(self.db).search(QueryScope(text='cushion'), READER, request_id='e99-before', include_synthetic=True)
        self.search = self.graph.search(GraphScope(text='cushion'), READER, request_id='e99-graph', include_synthetic=True)
        self.comparison = self.campaigns.prepare_current_comparison(self.campaign['campaign_id'], self.campaign['brief_id'], AUTOMATION,
                                                                    request_id='e102-comparison', include_synthetic=True)

    def r13(self):
        status, body = self.client.get(f'/comparisons/{self.comparison["comparison_id"]}?synthetic=true')
        assert status == 200, body
        return body

    def assert_held(self):
        """Before the change: each reader holds the copies (the positive control of each denial)."""
        for publication, caption in zip(self.publications, CAPTIONS, strict=True):
            [member] = KnowledgePublications(self.db).read(publication, READER, include_synthetic=True)['members']
            assert member['availability'] == 'available'
            assert [a['value'] for a in member['assertions'] if a['field'] == 'caption'] == [caption]
        assert sorted(m['observation_id'] for m in self.result['members']) == sorted(self.copies)
        assert {m['availability'] for m in KnowledgeQueries(self.db).read(self.result['result_id'], READER, include_synthetic=True)['members']} == {'available'}
        read = self.graph.read(self.search['search_id'], READER, include_synthetic=True)
        assert sorted(e['identity']['native_id'] for e in read['entities']) == ['11', '12']
        assert all(caption in json.dumps(read) for caption in CAPTIONS)
        # The comparison matched both copies; account mode pins no member without a stable account (module note).
        assert self.comparison['coverage']['retrieval']['unresolved_account_members'] == 2
        self.assert_campaign()

    def assert_campaign(self):
        """R13 answers 200 with the one account candidate; no candidate names a copy (E102)."""
        candidates = self.r13()['data']['candidates']
        assert [candidate['account_key'] for candidate in candidates] == [ACCOUNT]
        assert candidates[0]['support_state'] == 'available' and candidates[0]['observation_ids'] == [self.account['observation_id']]
        text = json.dumps(candidates)
        assert not any(copy in text for copy in self.copies + self.publications) and not any(caption in text for caption in CAPTIONS)

    def assert_denied(self):
        """After the change: each reader of AC7 denies the copies."""
        for publication in self.publications:
            [member] = KnowledgePublications(self.db).read(publication, READER, include_synthetic=True)['members']
            assert member['availability'] == 'unavailable' and 'assertions' not in member
        assert KnowledgeQueries(self.db).search(QueryScope(text='cushion'), READER, request_id='e99-after', include_synthetic=True)['members'] == []
        pinned = KnowledgeQueries(self.db).read(self.result['result_id'], READER, include_synthetic=True)['members']
        assert len(pinned) == 2 and {m['availability'] for m in pinned} == {'unavailable'}
        node = self.search['entities'][0]['entity_id']
        read = self.graph.read(self.search['search_id'], READER, include_synthetic=True, entity_id=node)
        assert (read['entities'], read['relationships'], read['neighbors'], read['selected'], read['selection_status']) == ([], [], [], None, 'unavailable')
        assert read['current_coverage']['permitted_members'] == 0
        assert not any(caption in json.dumps(read) for caption in CAPTIONS)
        self.assert_campaign()


def forbid_promotion_owner(monkeypatch):
    """Make each public method of the promotion owner fail, so a reader that calls it fails."""
    def forbidden(*args, **kwargs):
        raise AssertionError('a reader called the promotion owner')
    for name in ('promote', 'promote_with_disposition', 'read', 'record', 'page'):
        monkeypatch.setattr(MonitoringPromotion, name, forbidden)


@pytest.mark.parametrize('change', list(CHANGES))
def test_e99_e102_each_reader_denies_the_copies(stack, tmp_path, monkeypatch, change):
    now = BASE.replace(minute=0, second=0, microsecond=0)
    world = World(stack, tmp_path, Clock(now))
    world.promote(now - timedelta(hours=1))
    world.assert_held()
    if CHANGES[change] is None:
        for capture in world.captures:
            world.recent.withdraw(capture['native_id'], OPERATOR)
    else:
        world.recent.set_policy({**POLICY, **CHANGES[change]}, OPERATOR, expected_version=1)
    forbid_promotion_owner(monkeypatch)
    world.assert_denied()


# The real clock moves in this test: the readers of the production modules use it, and so does the database.
@pytest.mark.unbound_clock
def test_e100_the_clock_passes_the_retention_end_of_the_originals(stack, tmp_path, monkeypatch):
    lead = timedelta(seconds=10)
    clock = Clock(database_now(stack[0]))
    world = World(stack, tmp_path, clock, retention_hours=1)
    # The recent clock stays at the start: the recent owner keeps the originals; only the readers see the time pass.
    clock.at = max(database_now(world.db), datetime.now(UTC))
    world.promote(clock.at - timedelta(hours=1) + lead)
    retain_until = datetime.fromisoformat(world.captures[0]['retain_until'])
    assert retain_until == clock.at + lead and {capture['retain_until'] for capture in world.captures} == {world.captures[0]['retain_until']}
    assert datetime.now(UTC) < retain_until, 'the promotion and the saved reads took longer than the lead time'
    world.assert_held()
    deadline = time.monotonic() + lead.total_seconds() + 30
    while database_now(world.db) <= retain_until or datetime.now(UTC) <= retain_until:
        assert time.monotonic() < deadline, 'the clock did not pass retain_until'
        time.sleep(0.2)
    assert database_now(world.db) > retain_until
    forbid_promotion_owner(monkeypatch)
    world.assert_denied()
    assert {member['state'] for member in world.m2.data('/windows/' + world.window)['members']} == {'available'}
