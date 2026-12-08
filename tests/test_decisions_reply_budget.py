"""The S12 reply budget (S12-R3-B1, B2, B3, C1, C2): every S12 reply of every admitted input is at most 1 MiB, never a 500.

``test_every_s12_route_has_a_reply_shape_or_an_admission_check`` holds the one
registration path. ``test_every_s12_reply_fits_for_every_admitted_input`` is the
property: Hypothesis makes admitted command sequences through the real routes, then
reads every S12 GET route (taken from ``DecisionWorkspace.routes()``) at the smallest,
default and largest ``limit`` and follows every ``next_cursor``. Each accepted
reproduction of review rounds 1 to 3 is an explicit example (IMPLEM-001). Expected
values are literals: 1,048,576 bytes, the limit bounds and the reason codes.
"""

from __future__ import annotations

import dataclasses
import json
import re
import uuid
from dataclasses import dataclass

import pytest
from hypothesis import HealthCheck, Phase, example, given, settings
from hypothesis import strategies as st

from psycopg import sql as psql

from decisions_support import (BRAND_B1, F12_CATALOG_ID, PRODUCT_P1, api, build_f12, completed_offer, criterion, interpretation_options, make_app, publish_post, sql,
                               start)

MIB = 1_048_576
MAX_LIMIT = {'candidates': 23, 'selected': 23, 'briefs': 50, 'shortlists': 50, 'interpretations': 50, 'comparisons': 50}
READ_PATTERNS = {'/briefs/(?P<brief_id>[^/]+)', '/campaigns/(?P<campaign_id>[^/]+)/briefs', '/campaigns/(?P<campaign_id>[^/]+)/shortlists',
                 '/interpretations/(?P<interpretation_id>[^/]+)', '/regeneration-offers/(?P<event_id>[^/]+)',
                 '/regenerations/(?P<request_id>[^/]+)', '/briefs/(?P<brief_id>[^/]+)/interpretations',
                 '/comparisons/(?P<comparison_id>[^/]+)', '/shortlists/(?P<shortlist_id>[^/]+)', '/brief-options',
                 '/campaigns/(?P<campaign_id>[^/]+)/comparisons'}
COMMAND_REFUSALS = {'invalid_briepsql.SQL(', 'invalid_selection'}
BIG_LIST = psql.SQL("(SELECT jsonb_agg(repeat('x', 35) || g) FROM generate_series(1, 40000) g)")


def _workspace_routes():
    from smi_review.decisions import DecisionWorkspace
    return DecisionWorkspace(None, None, None, None, None, reviewer=lambda: None, automation=None).routes()


def test_every_s12_route_has_a_reply_shape_or_an_admission_check():
    from smi_review.decisions import reply
    routes = _workspace_routes()
    reads = [route for route in routes if route.method == 'GET']
    commands = [route for route in routes if route.method == 'POST']
    assert {route.pattern for route in reads} == READ_PATTERNS and len(commands) == 8
    assert all(route.reasons for route in routes)
    # A GET route without a reply shape, or a command parser without the admission check, fails here.
    assert [route.pattern for route in reads if not isinstance(route.execute, reply.Bounded)] == []
    assert [route.pattern for route in commands if not isinstance(route.parse, reply.Admitted)] == []
    assert {route.execute.shape.page for route in reads} == {None, *MAX_LIMIT}


# Every capped list in an S12 read header (S12-gate8): the route, the path of the list, its identity keys, its count and truncated keys.
CAPPED_LISTS = {
    ('/briefs/(?P<brief_id>[^/]+)', ('interpretations',), frozenset({'interpretation_id'}), 'interpretation_count', 'interpretations_truncated'),
    ('/regeneration-offers/(?P<event_id>[^/]+)', ('campaign', 'interpretations'), frozenset({'interpretation_id'}), 'interpretation_count',
     'interpretations_truncated'),
    ('/regeneration-offers/(?P<event_id>[^/]+)', ('actions',), frozenset({'request_id'}), 'action_count', 'actions_truncated'),
    ('/brief-options', ('catalogs',), frozenset({'catalog_id'}), 'catalog_count', 'catalogs_truncated'),
    ('/brief-options', ('brands',), frozenset({'brand_id'}), 'brand_count', 'brands_truncated'),
    ('/brief-options', ('products',), frozenset({'product_id', 'brand_id'}), 'product_count', 'products_truncated'),
    ('/brief-options', ('topics',), frozenset({'topic_id'}), 'topic_count', 'topics_truncated'),
    ('/brief-options', ('markers',), frozenset({'marker'}), 'marker_count', 'markers_truncated'),
    ('/campaigns/(?P<campaign_id>[^/]+)/comparisons', ('ranking_assessments',), frozenset({'assessment_id', 'comparison_id', 'shortlist_id'}),
     'ranking_assessment_count', 'ranking_assessments_truncated'),
}


def test_every_capped_header_list_is_declared_in_its_reply_shape():
    declared = {(route.pattern, capped.path, capped.identity, capped.count, capped.truncated)
                for route in _workspace_routes() if route.method == 'GET' for capped in route.execute.shape.lists}
    assert declared == CAPPED_LISTS


def _holder(data: dict, path: tuple[str, ...]) -> dict:
    for key in path[:-1]:
        data = data[key]
    return data


def _capped_read(shape, identity_bytes: int, value_bytes: int, count: int) -> dict:
    """``data`` with 20 items in each capped list of ``shape``; the identity values and one other value of each item have the given sizes."""
    data: dict = {'note': 'header'}
    if shape.page is not None:
        data.update({shape.page: [{'comparison_id': str(uuid.UUID(int=1))}], 'next_cursor': None})
    for index, capped in enumerate(shape.lists):
        holder = data
        for key in capped.path[:-1]:
            holder = holder.setdefault(key, {'campaign_id': str(uuid.UUID(int=2))})
        holder[capped.path[-1]] = [{**{key: f'{index}-{item:02d}-' + 'i' * identity_bytes for key in sorted(capped.identity)},
                                    'status': 'blocked', 'configuration': {'ranking_profile': 'x' * value_bytes}} for item in range(20)]
        holder[capped.count], holder[capped.truncated] = count, count > 20
    return data


def _check_lists(shape, before: dict, after: dict) -> list[int]:
    """Each capped list stays a list of items in their order with unchanged identity values; truncated is ``len < count``. Returns the lengths."""
    lengths = []
    for capped in shape.lists:
        items, original = _holder(after, capped.path)[capped.path[-1]], _holder(before, capped.path)[capped.path[-1]]
        assert isinstance(items, list) and 1 <= len(items) <= 20, (capped.path, items if not isinstance(items, list) else len(items))
        for item, source in zip(items, original[:len(items)], strict=True):
            assert {key: item[key] for key in capped.identity} == {key: source[key] for key in capped.identity}
            assert item['configuration'] in (source['configuration'], {'state': 'unreadable', 'code': shape.code})
        holder = _holder(after, capped.path)
        assert holder[capped.count] == _holder(before, capped.path)[capped.count]
        assert holder[capped.truncated] is (len(items) < holder[capped.count])
        lengths.append(len(items))
    return lengths


@pytest.mark.parametrize('pattern', sorted({entry[0] for entry in CAPPED_LISTS}))
def test_every_capped_header_list_stays_a_list_under_the_reply_budget(pattern):
    """S12-gate8: values of the items become unreadable, largest first; an item leaves the list only when its identity keys cannot fit."""
    from smi_review.api.contracts import ApiRead, encoded, read_data_budget
    from smi_review.decisions import reply
    [shape] = [route.execute.shape for route in _workspace_routes() if route.method == 'GET' and route.pattern == pattern]
    marker = {'state': 'unreadable', 'code': shape.code}
    # 20 items of 200 kB in each list: every item stays, the largest values become unreadable, truncated stays false.
    before = _capped_read(shape, 0, 200_000, 20)
    data = reply.bounded(ApiRead(json.loads(json.dumps(before))), shape).data
    assert len(encoded(data)) <= read_data_budget(None, ())
    assert set(_check_lists(shape, before, data)) == {20}
    values = [item['configuration'] for capped in shape.lists for item in _holder(data, capped.path)[capped.path[-1]]]
    assert marker in values and {'ranking_profile': 'x' * 200_000} in values
    # A count above 20 with small items: unchanged, truncated true.
    before = _capped_read(shape, 0, 10, 25)
    assert reply.bounded(ApiRead(json.loads(json.dumps(before))), shape).data == before
    # Identity values of 100 kB: the list holds fewer items, newest first, and truncated is true with the count unchanged.
    before = _capped_read(shape, 100_000, 10, 20)
    data = reply.bounded(ApiRead(json.loads(json.dumps(before))), shape).data
    assert len(encoded(data)) <= read_data_budget(None, ())
    assert all(length < 20 for length in _check_lists(shape, before, data))
    if shape.page is not None:
        assert data[shape.page] == before[shape.page]


@dataclass(frozen=True)
class Case:
    """One admitted command sequence: the text character and fill of each brief part, the counts, and an optional stored tamper."""

    char: str = 'a'
    criteria_fill: float = 0.1
    text_fill: float = 0.1
    criteria: int = 3
    accounts: int = 0
    versions: int = 1
    additions: int = 0
    date_digits: int | None = None
    repeat: int = 1
    tamper: str | None = None
    frozen: bool = False


CASES = st.builds(Case, char=st.sampled_from(['a', '\x01', '"', '😀', '가']), criteria_fill=st.sampled_from([0.01, 0.5, 1.0]),
                  text_fill=st.sampled_from([0.01, 0.5, 1.0]), criteria=st.integers(1, 50), accounts=st.integers(0, 100),
                  versions=st.integers(1, 3), additions=st.integers(0, 20), date_digits=st.sampled_from([None, 6, 3_000]),
                  repeat=st.sampled_from([1, 2]), tamper=st.sampled_from([None, None, 'observations', 'acknowledged', 'assessments']))


def _text(char: str, bound: int, fill: float) -> str:
    return char * max(1, int(bound * fill))


def _brief(case: Case) -> dict:
    c = case.char
    criteria = [criterion(_text(c, 98, case.criteria_fill) + f'{index:02d}', _text(c, 500, case.criteria_fill),
                          'brand_mention' if index == 0 else 'custom', BRAND_B1 if index == 0 else _text(c, 500, case.criteria_fill))
                for index in range(case.criteria)]
    brief = {'catalog_id': F12_CATALOG_ID, 'brand_id': BRAND_B1, 'product_ids': [PRODUCT_P1],
             'objective': _text(c, 2_000, case.text_fill), 'target_market': _text(c, 2_000, case.text_fill),
             'platforms': ['tiktok', *(_text(c, 48, case.text_fill) + f'{index}' for index in range(9 if case.text_fill == 1.0 else 0))],
             'criteria': criteria,
             'known_accounts': [{'platform': 'tiktok', 'namespace': _text(c, 100, case.text_fill), 'kind': 'account',
                                 'native_id': _text(c, 90, case.text_fill) + f'{index:03d}'} for index in range(case.accounts)],
             'context': {key: _text(c, 2_000, case.text_fill) for key in ('campaign_dates', 'budget', 'currency', 'audience_detail')},
             'original_input': _text(c, 20_000, case.text_fill) if case.additions == 0 else 'Add optional constraints.'}
    if case.date_digits is not None:
        brief['publication_from'] = '2025-01-01T00:00:00.' + '1' * case.date_digits + '+00:00'
        brief['publication_to'] = '2030-01-01T00:00:00.' + '1' * case.date_digits + '+00:00'
    return brief


class World:
    """One F12-tiktok database for every example: a completed offer with one regeneration action and one succeeded interpretation."""

    def __init__(self, stack, tmp_path):
        from smi_ingestion.evidence_sets import SnapshotImporter
        from smi_knowledge import Catalog
        from test_campaigns import CATALOG_PATH
        from test_evidence_sets import HUMAN as IMPORTER, MANIFEST, POLICY
        self.fixture = build_f12(stack, tmp_path, platform='tiktok')
        options = interpretation_options(self.fixture.db, [])
        self.simulated = simulated = options['model_transport']

        class Wide:
            def create(self, request, *, credential, timeout_seconds, max_response_bytes):
                return json.dumps({'model': 'synthetic-responses-model-v1', 'status': 'completed',
                                   'output': [{'type': 'message', 'role': 'assistant', 'status': 'completed',
                                               'content': [{'type': 'output_text', 'text': json.dumps(simulated.output)}]}],
                                   'usage': simulated.usage}).encode()
        route = dataclasses.replace(options['model_route'], max_output_tokens=10_000, max_response_bytes=1_000_000)
        self.app = make_app(self.fixture, **{**options, 'model_route': route, 'model_transport': Wide()})
        self.client = api(self.app)
        # The same database with no model route: a ranked R5 records a blocked assessment (S12-gate8).
        self.blocked = api(make_app(self.fixture))
        self.reads: set[str] = set()
        offer = completed_offer(self.app, self.fixture, self.client)
        brief = self.fixture.brief(original_input='Orbelle skincare with a glow routine')
        status, revised = self.client.command(f"/campaigns/{offer['campaign_id']}/briefs", expected_head=1, payload={'brief': brief})
        assert status == 200, revised
        self.offer_brief = revised['receipt']['brief_id']
        simulated.output = {'criteria': [criterion('c-glow', 'Glow routine', 'custom', 'glow routine')]}
        status, result = self.command(f"/campaigns/{offer['campaign_id']}/interpretations", target=self.offer_brief, expected_head=2)
        self.offer_interpretation = result['receipt']['interpretation_id']
        status, accepted = self.command(f"/regeneration-offers/{offer['event_id']}/accept", target=self.offer_brief,
                                        expected_head={'brief_version': 2, 'shortlist_version': 1}, payload={'interpretation_id': None})
        assert accepted['receipt']['status'] == 'generated', accepted
        self.shared = {'event_id': [offer['event_id']], 'request_id': [accepted['receipt']['regeneration_request_id']]}
        # F12-large after the offer: 19 more matching accounts, so a comparison has more than 20 candidates.
        for index in range(19):
            publish_post(stack, f'large-{index}', f'large-creator-{index}', f'Daily skincare note {index}', captured_days=1,
                         published_days=1, platform='tiktok')
        SnapshotImporter(self.fixture.evidence).import_snapshot(MANIFEST, IMPORTER, POLICY)
        self.app.knowledge.register_catalog(Catalog.load(CATALOG_PATH), IMPORTER)

    def command(self, path: str, **parts) -> tuple[int, dict]:
        """One S12 command: 200, or a 4xx with a closed reason; never a 5xx, never above 1 MiB."""
        response = self.app.api.handle('POST', '/api/v1' + path, csrf_tokens=(self.app.csrf,),
                                       body=json.dumps({'request_id': str(uuid.uuid4()), 'target': parts.get('target'),
                                                        'expected_head': parts.get('expected_head'),
                                                        'payload': parts.get('payload', {})}, ensure_ascii=False).encode())
        assert response.status < 500 and len(response.body) <= MIB, (path, response.status, response.body[:300])
        return response.status, json.loads(response.body)

    def read_all(self, ids: dict[str, list[str]]) -> None:
        """Every S12 GET route over every object of ``ids``: each page 200 and at most 1 MiB; a paged read holds each item once."""
        for route in _workspace_routes():
            if route.method != 'GET':
                continue
            names = re.findall(r'\(\?P<(\w+)>', route.pattern)
            # R18 has no path ID: it is read one time.
            for value in ids.get(names[0], ()) if names else ('',):
                path = re.sub(r'\(\?P<\w+>\[\^/\]\+\)', value, route.pattern)
                self.reads.add(route.pattern)
                first = self.page(path)
                self.check_lists(route, first)
                # A paged read has ``next_cursor`` beside its one list of items.
                key = next((name for name in MAX_LIMIT if isinstance(first.get(name), list)), None) if 'next_cursor' in first else None
                if key is None:
                    continue
                walks = [self.walk(path, key, limit) for limit in (1, None, MAX_LIMIT[key])]
                assert walks[0] == walks[1] == walks[2], path
                assert len(set(map(json.dumps, walks[0]))) == len(walks[0]), path

    @staticmethod
    def check_lists(route, data: dict) -> None:
        """Each ``*_truncated`` key of the header is a declared capped list: a list, with ``truncated`` true exactly when it holds fewer than the count."""
        declared = {(capped.path, capped.truncated): capped for capped in route.execute.shape.lists}
        found = 0

        def walk(value: dict, prefix: tuple[str, ...]) -> None:
            nonlocal found
            for key, child in value.items():
                if key.endswith('_truncated') and not isinstance(child, list) and key != 'truncated_fields':
                    [capped] = [c for (path, name), c in declared.items() if name == key and path[:-1] == prefix]
                    items = value[capped.path[-1]]
                    assert isinstance(items, list), (route.pattern, capped.path, items)
                    assert child is (len(items) < value[capped.count]), (route.pattern, capped.path, len(items), value[capped.count])
                    assert all(isinstance(item, dict) and set(capped.identity) <= set(item) for item in items), (route.pattern, capped.path)
                    found += 1
                elif isinstance(child, dict) and key != route.execute.shape.page:
                    walk(child, prefix + (key,))
        walk(data, ())
        assert found == len(declared), (route.pattern, found)

    def page(self, path: str) -> dict:
        response = self.app.api.handle('GET', '/api/v1' + path)
        assert response.status == 200 and len(response.body) <= MIB, (path, response.status, len(response.body), response.body[:300])
        return json.loads(response.body)['data']

    def walk(self, path: str, key: str, limit: int | None) -> list:
        """Follow ``next_cursor`` from the first page; return the identity of each item (an unreadable item keeps its identity keys)."""
        identities, cursor = [], None
        while True:
            query = '&'.join([*((f'limit={limit}',) if limit else ()), *((f'cursor={cursor}',) if cursor is not None else ())])
            data = self.page(path + (f'?{query}' if query else ''))
            assert 1 <= len(data[key]) <= (limit or 20) or (cursor is None and data[key] == []), (path, limit, len(data[key]))
            identities += [[item.get(name) for name in ('candidate_id', 'position', 'brief_id', 'shortlist_id', 'version', 'interpretation_id', 'comparison_id')]
                           for item in data[key]]
            cursor = data['next_cursor']
            if cursor is None:
                break
        if key in {'candidates', 'selected'} and identities and identities[0][1] is not None:
            assert [item[1] for item in identities] == list(range(len(identities))), path
        return identities

    def run(self, case: Case) -> None:
        if case.frozen:
            return self.run_frozen(case)
        brief = _brief(case)
        status, started = self.command('/campaigns', payload={'brief': brief})
        if status != 200:
            assert (status, started['error']['reason']) == (400, 'invalid_brief'), started['error']
            return
        receipt = started['receipt']
        campaign, brief_ids = receipt['campaign_id'], [receipt['brief_id']]
        for version in range(1, case.versions):
            status, revised = self.command(f'/campaigns/{campaign}/briefs', expected_head=version, payload={'brief': brief})
            assert status == 200, revised
            brief_ids.append(revised['receipt']['brief_id'])
        current = brief_ids[-1]
        ids = {**self.shared, 'brief_id': brief_ids[:1] + brief_ids[-1:], 'campaign_id': [campaign], 'interpretation_id': [self.offer_interpretation]}
        interpretation = None
        if case.additions:
            self.simulated.output = {'criteria': [criterion(f'{index:02d}' + _text(case.char, 498, case.criteria_fill), _text(case.char, 500, case.criteria_fill),
                                                            'custom', _text(case.char, 500, case.criteria_fill)) for index in range(case.additions)]}
            status, interpreted = self.command(f'/campaigns/{campaign}/interpretations', target=current, expected_head=case.versions)
            ids['interpretation_id'].append(interpreted['receipt']['interpretation_id'])
            if interpreted['receipt']['status'] == 'succeeded':
                interpretation = interpreted['receipt']['interpretation_id']
        status, compared = self.command(f'/campaigns/{campaign}/comparisons', target=current, expected_head=case.versions,
                                        payload={'interpretation_id': interpretation})
        ids['comparison_id'] = [compared['receipt']['comparison_id']]
        if case.tamper == 'assessments':
            for _ in range(20):
                status, ranked = self.blocked.command(f'/campaigns/{campaign}/recommendations', target=current,
                                                      expected_head={'brief_version': case.versions, 'shortlist_version': 0},
                                                      payload={'method': 'ranked', 'interpretation_id': interpretation})
                assert status == 200 and ranked['receipt']['status'] == 'blocked', ranked
        status, recommended = self.command(f'/campaigns/{campaign}/recommendations', target=current,
                                           expected_head={'brief_version': case.versions, 'shortlist_version': 0},
                                           payload={'method': 'deterministic', 'interpretation_id': interpretation})
        generated = recommended['receipt']['shortlist_id']
        ids['shortlist_id'] = [generated]
        self.command(f'/shortlists/{generated}/discovery-admission')
        chosen = self.page(f'/shortlists/{generated}?limit=1')
        if chosen['selected'] and chosen['selected'][0]['reason_state'] == 'available' and chosen['selected'][0]['support_ids']:
            item = chosen['selected'][0]
            gaps = [*item['gaps'], *(f"criterion:{j['criterion_id']}" for j in item['rationale'] if j['state'] == 'unknown')]
            selection = {'candidate_id': item['candidate_id'], 'reason': _text(case.char, 2_000, case.text_fill),
                         'support_ids': item['support_ids'] * case.repeat, 'acknowledged_unknowns': gaps}
            status, curated = self.command(f'/shortlists/{generated}/curations', expected_head=1,
                                           payload={'selections': [selection], 'confirmed': True})
            if case.repeat > 1:
                assert (status, curated['error']['reason']) == (400, 'invalid_selection'), curated
            else:
                assert status == 200, curated
                ids['shortlist_id'].append(curated['receipt']['shortlist_id'])
        self.tamper(case.tamper, ids)
        self.read_all(ids)

    def run_frozen(self, case: Case) -> None:
        from test_campaigns import BRIEF_PATH
        from test_evidence_sets import DATASET
        brief = json.loads(BRIEF_PATH.read_text())
        brief['known_accounts'] = [{'platform': 'tiktok', 'namespace': 'web:public', 'kind': 'account', 'native_id': f'{900_000 + index}'}
                                   for index in range(case.accounts)]
        campaign = start(self.client, brief)
        run = self.app.knowledge.prepare(DATASET, brief['catalog_id'], self.app.worker, request_id=f'review:{uuid.uuid4()}')
        prepared = self.app.campaigns.prepare_comparison(campaign['campaign_id'], campaign['brief_id'], run['run_id'], self.app.worker,
                                                         request_id=str(uuid.uuid4()))
        self.read_all({'brief_id': [campaign['brief_id']], 'campaign_id': [campaign['campaign_id']],
                       'comparison_id': [prepared['comparison_id']]})

    def tamper(self, kind: str | None, ids: dict) -> None:
        """A stored value that only SQL can make (review round 3 C7 and C9); the reads stay 200 and at most 1 MiB (S12-R3-B1, B3)."""
        db = self.fixture.db
        if kind == 'observations':
            sql(db, psql.SQL("UPDATE comparison_candidates SET body=jsonb_set(body,'{{observations}}',{}) WHERE comparison_id=%s "
                             'AND body IS NOT NULL').format(BIG_LIST), (ids['comparison_id'][0],))
        elif kind == 'acknowledged':
            sql(db, psql.SQL('UPDATE shortlist_selections SET acknowledged_unknowns={} WHERE revision_id=%s').format(BIG_LIST), (ids['shortlist_id'][-1],))
            sql(db, psql.SQL("UPDATE shortlist_revisions SET coverage_assessment=jsonb_set(coverage_assessment,'{{inputs,candidate_ids}}',{}) "
                    'WHERE id=%s AND coverage_assessment IS NOT NULL').format(BIG_LIST), (ids['shortlist_id'][0],))
        elif kind == 'assessments':
            # S12-gate8: 20 ranking profiles of about 200 kB each; R19 keeps a list of 20 items.
            sql(db, "UPDATE campaign_ranking_assessments SET configuration=jsonb_set(configuration, '{ranking_profile}', "
                    "(SELECT jsonb_object_agg('k' || g, repeat('x', 2000)) FROM generate_series(1, 100) AS g)) WHERE campaign_id=%s",
                (ids['campaign_id'][0],))
        elif kind == 'interpretations':
            sql(db, 'INSERT INTO campaign_criteria_interpretations (id,campaign_id,brief_id,request_id,request_digest,requested_by,status,'
                    'reason,configuration,operation_id,usage,executable_profile,recorded_at,finished_at) '
                    "SELECT gen_random_uuid(),campaign_id,brief_id,request_id||'-'||g,request_digest,requested_by,status,reason,configuration,"
                    "NULL,usage,executable_profile,recorded_at+g*interval '1 second',finished_at FROM campaign_criteria_interpretations, "
                    'generate_series(1,10000) g WHERE id=%s', (self.offer_interpretation,))


def test_every_s12_reply_fits_for_every_admitted_input(stack, tmp_path):
    world = World(stack, tmp_path)

    @settings(max_examples=10, deadline=None, derandomize=True, database=None, suppress_health_check=list(HealthCheck),
              phases=(Phase.explicit, Phase.reuse, Phase.generate))
    @given(CASES)
    # Round 1 C8 and E15: every AC8 bound at its maximum in 4-byte characters.
    @example(Case(char='😀', criteria_fill=1.0, text_fill=1.0, criteria=50, accounts=100))
    # Round 2 C2: 50 criteria in 6-byte characters.
    @example(Case(char='\x01', criteria_fill=1.0, text_fill=0.01, criteria=50))
    # Round 2 C3 and E81: a maximal selected interpretation over 6-byte criteria.
    @example(Case(char='\x01', criteria_fill=1.0, text_fill=0.01, criteria=50, additions=20))
    # Round 1 C7 and round 2 C1: long publication dates.
    @example(Case(date_digits=3_000))
    @example(Case(date_digits=180_000))
    # Round 3 C1: R6 with the support IDs repeated 18,000 times.
    @example(Case(repeat=18_000))
    # Round 3 C2: every AC8 bound at its maximum in 6-byte characters (R1 refuses it).
    @example(Case(char='\x01', criteria_fill=1.0, text_fill=1.0, criteria=50, accounts=100))
    # Round 3 C3: 50 brief versions with 6-byte text.
    @example(Case(char='\x01', text_fill=1.0, versions=50))
    # Round 3 C5: a frozen comparison of more than 100 candidates.
    @example(Case(frozen=True, accounts=100))
    # Round 3 C7 and C9: stored values that only SQL can make.
    @example(Case(tamper='observations'))
    @example(Case(tamper='acknowledged'))
    @example(Case(tamper='interpretations'))
    # S12-gate8: 20 ranking assessments of about 200 kB each.
    @example(Case(tamper='assessments'))
    def check(case: Case) -> None:
        world.run(case)
    check()
    assert world.reads == READ_PATTERNS
