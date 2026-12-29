"""S28 detail route: the capability entry, the policy, the one bounded request and the mapper. No database, no live provider."""

from email.message import Message
import http.client
import io
import json
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlsplit

import pytest

from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.bright_data import (BrightDataDetailCollector, BrightDataDetailMapper, BrightDataNicknameMapper,
                                                BrightDataTransport, UNRESOLVED_REASONS)
from smi_ingestion.contracts import ExternalKey, RunLimits
from smi_ingestion.evidence import EvidenceError
from smi_tasks import ProfileSupplement, SupplementationPolicy
from smi_tasks.plans import codes
from smi_tasks.supplementation import policy as policies
from s28_support import (AT, MANIFEST, METRICS, POST_METRICS, POSTS, ROUTE, CREDENTIAL, UNSUPPORTED, URL, VERSION, Raw, detail_batch, mapped,
                         metrics_row, observed, post_row, posts)

ACCOUNT = ExternalKey('tiktok', 'tiktok:public', 'account', '9876')
BASE_DIGESTS = {
    'fixture-json': '946b2b74eb799f8ee61540403b05f173d32853fe16d2b5584c71daab403d5e5d',
    'fixture-html': '3d727d369f2efa63c8e0a5d4d9a7d3c96ca6b90c8961212554424ed77903c7fc',
    'snapshot-json': 'a399d3986ef9d1af0fbd61336232b49c0c46a89bca4774a278b1d6a4ab6f3b5a',
    'offline-keyword-json': 'c7703b10edb2dde2385630f5924711dfc1190e8e589b8db43af89fe2df7ec795',
    'brightdata-tiktok-keyword': 'b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982',
    'brightdata-tiktok': '8bd7459f8a432d67d90f9ad9b73980bcb4a364f9bd488c9b6d86b33bb21b6f4c',
    'brightdata-tiktok-profile': '15d61100984d39f23e6388554a8d742796566e5dbe219f95fcb9322d41fb6013',
    'tiktok-oembed': '7f649b9ff3fd7b54798618676d86d36aa99d5327b39b13761f4e537f056da2c5',
    'tiktok-web': '7edbce93cd4b61d81e62dbd58ec1ff4318d5f8a1903691ce4ac4e6c5ff8da89b',
    'x-recent-search': '3f3f9ab6834a5fbc12bae03a0291c653c2f870b6cd6ace2cb9621cb190b91913',
    'monitoring-x': '944c657857eb4b7f3b2e2fd70493448303e8dd1bb3a4ec013a2726668bb3f1c3'}


# --- AC1: the capability entry ---

def test_e1_the_entry_has_the_literal_values_and_the_digest():
    document = capabilities.entry(ROUTE).document()
    assert {key: value for key, value in document.items() if key != 'label'} == {
        'route_id': ROUTE, 'registry_version': 'source-capabilities-v1', 'operations': ['profile_field_supplement'], 'platform': 'tiktok',
        'native_namespace': 'tiktok:public', 'fields': ['author_account', 'post_url', 'published_at'], 'unavailable_fields': UNSUPPORTED,
        'metrics': ['brightdata.collect_count.v1', 'brightdata.comment_count.v1', 'brightdata.digg_count.v1', 'brightdata.followers.v1',
                    'brightdata.following.v1', 'brightdata.likes.v1', 'brightdata.play_count.v1', 'brightdata.share_count.v1',
                    'brightdata.videos_count.v1'],
        'time_semantics': {'published_at': 'returned', 'captured_at': 'unknown', 'measured_at': 'unknown'},
        'limits': {'max_requests': 1, 'max_records': 10, 'max_response_bytes': 262144}, 'policy_basis': 'manifest',
        'task_integration': 'task_supplementation', 'acquires_task_records': True,
        'supplement': {'field': 'profile_metrics|post_history', 'subject': 'account',
                       'billing': 'shared_cost_scope_with:brightdata-tiktok-keyword', 'parent_scope': 'original_run_remaining',
                       'policy_version': VERSION},
        'entry_digest': '5c56354655c164e6a252cbc3d1ad74969a1e86990c9344d29b3bc0824d004160'}
    assert capabilities.BASELINE_DIGESTS[ROUTE] == document['entry_digest']
    order = [entry['route_id'] for entry in capabilities.entries()]
    assert len(order) == 12 and order[order.index('brightdata-tiktok-profile') + 1] == ROUTE


def test_e4_e5_the_other_entries_and_the_version_do_not_change():
    assert capabilities.REGISTRY_VERSION == 'source-capabilities-v1'
    assert {entry['route_id']: entry['entry_digest'] for entry in capabilities.entries() if entry['route_id'] != ROUTE} == BASE_DIGESTS
    assert [capabilities.entry(route).task_integration for route in ('tiktok-web', 'tiktok-oembed', 'brightdata-tiktok')] == (
        ['not_task_integrated'] * 3)


# --- AC2: the policy ---

@pytest.mark.parametrize('field', ['caption', 'Profile_Metrics', 'profile_metrics ', '', None, ['post_history'], 5])
def test_e6_a_field_outside_the_closed_set_is_refused(field):
    with pytest.raises(EvidenceError, match='^invalid_supplementation_policy$'):
        SupplementationPolicy(version=VERSION, field=field, route=ROUTE).validate()


@pytest.mark.parametrize('values', [{'field': 'profile_metrics', 'version': 'missing-nickname-v1'}, {'field': 'profile_metrics'},
                                    {'field': 'post_history', 'version': 'supplementary-detail-v2'}, {'field': 'post_history', 'version': ['x']}])
def test_e7_a_new_kind_needs_a_registered_version(values):
    with pytest.raises(EvidenceError, match='^invalid_supplementation_policy$'):
        SupplementationPolicy(**values).validate()


@pytest.mark.parametrize('field', ['profile_metrics', 'post_history'])
def test_ac2_a_new_kind_with_its_version_is_valid(field):
    SupplementationPolicy(version=VERSION, field=field, route=ROUTE).validate()


@pytest.mark.parametrize('version', [VERSION, 'x', 'y' * 100])
def test_e196_nickname_accepts_each_version_text(version):
    SupplementationPolicy(version=version).validate()


def test_ac2_the_owner_constants_have_the_contract_values():
    assert policies.DETAIL_NAMES == {VERSION: {'profile_metrics': METRICS, 'post_history': POSTS}}
    assert set(policies.INSTALLED_DETAILS) == {('missing-nickname-v1', 'nickname', 'brightdata-tiktok-profile'),
                                               (VERSION, 'profile_metrics', ROUTE), (VERSION, 'post_history', ROUTE)}
    assert codes.DETAIL_FIELDS == ('nickname', 'profile_metrics', 'post_history')
    assert codes.DETAIL_ROUTES == ('brightdata-tiktok-profile', ROUTE)
    assert codes.FIELD_SUPPORT_STATES == ('recorded', 'no_rows_returned', 'legacy_unrecorded')
    assert tuple(codes.UNRESOLVED_REASONS) == tuple(UNRESOLVED_REASONS) == (
        'provider_error_row', 'missing_or_invalid_profile_url', 'profile_reference_mismatch', 'profile_not_corroborated', 'missing_stable_id',
        'conflicting_author_ids', 'author_identity_mismatch', 'ambiguous_stable_id')
    assert set(codes.SUPPORT_NAMES) == {'nickname', *METRICS, *POSTS}
    assert set(codes.UNSUPPORTED_NAMES) == {*UNSUPPORTED, 'profile_metrics'}


@pytest.mark.parametrize('url', ['https://www.tiktok.com/@example/../@other', URL + '?lang=en', 'https://www.tiktok.com:443/@example',
                                 URL + '/video', 'https://m.tiktok.com/@example'])
def test_e26_the_target_rule_does_not_change(url):
    with pytest.raises(EvidenceError, match='^invalid_profile_supplement_scope$'):
        ProfileSupplement(url, '9876').validate()


# --- AC4: one bounded request ---

@pytest.mark.parametrize(('kind', 'records', 'dataset', 'body'), [
    ('profile_metrics', 1, 'gd_l1villgoiiidt09ci', {'input': [{'url': URL}], 'limit_per_input': 1,
        'custom_output_fields': 'id|account_id|url|followers|following|likes|videos_count'}),
    ('post_history', 10, 'gd_m7n5v2gq296pex2f5m', {'input': [{'url': URL, 'num_of_posts': 10}], 'limit_per_input': 10, 'custom_output_fields':
        'post_id|profile_id|profile_url|url|create_time|play_count|digg_count|comment_count|share_count|collect_count'}),
    ('post_history', 3, 'gd_m7n5v2gq296pex2f5m', {'input': [{'url': URL, 'num_of_posts': 3}], 'limit_per_input': 3, 'custom_output_fields':
        'post_id|profile_id|profile_url|url|create_time|play_count|digg_count|comment_count|share_count|collect_count'})])
def test_e20_e21_the_request_is_literal(monkeypatch, kind, records, dataset, body):
    _, calls = detail_batch(monkeypatch, kind, [], records=records)
    request, = calls
    parts = urlsplit(request.full_url)
    assert (request.get_method(), parts.scheme, parts.netloc, parts.path) == ('POST', 'https', 'api.brightdata.com', '/datasets/v3/scrape')
    assert parse_qsl(parts.query) == [('dataset_id', dataset), ('format', 'json'), ('include_errors', 'true')]
    assert json.loads(request.data) == body
    assert [value for name, value in request.header_items() if name.casefold() == 'authorization'] == [f'Bearer {CREDENTIAL}']
    assert CREDENTIAL.encode() not in request.data and request.timeout_used == 65


@pytest.mark.parametrize(('remaining', 'read'), [(300_000, 262_144), (262_144, 262_144), (5_000, 5_000), (20, 20), (1, 1)])
def test_e24_the_read_limit_is_the_smaller_bound(monkeypatch, remaining, read):
    batch, calls = detail_batch(monkeypatch, 'profile_metrics', [metrics_row()], limit=remaining)
    assert calls[0].response_read_limits == [read]
    assert batch.next_checkpoint == {'profile_result': 'returned' if remaining >= 5_000 else 'response_byte_bound_reached'}
    assert batch.complete and batch.request_attempts == (0 if batch.items else 1)


@pytest.mark.parametrize(('extra', 'outcome'), [(-1, 'returned'), (0, 'response_byte_bound_reached'), (1, 'response_byte_bound_reached')])
def test_e25_a_body_at_the_bound_is_not_read_as_complete(monkeypatch, extra, outcome):
    body = Raw(json.dumps([metrics_row()]).encode())
    batch, _ = detail_batch(monkeypatch, 'profile_metrics', (200, body), limit=len(body) - extra)
    assert batch.next_checkpoint['profile_result'] == outcome and bool(batch.items) is (outcome == 'returned')


@pytest.mark.parametrize(('reply', 'outcome'), [
    ((202, {'snapshot_id': 'sd_safe123'}), 'provider_pending_unresumed'),
    *[((status, {'error': 'x'}), 'source_http_failure') for status in (400, 401, 402, 429, 500, 301, 302, 307, 201, 206)],
    ((204, Raw(b'')), 'source_http_failure'),
    ((202, Raw(b'x' * 500)), 'response_byte_bound_reached'), ((500, Raw(b'x' * 500)), 'response_byte_bound_reached'),
    *[(error, 'provider_operation_ambiguous') for error in (
        TimeoutError(), URLError('x'), ConnectionResetError(), http.client.IncompleteRead(b''), http.client.BadStatusLine('x'), ssl.SSLError(),
        UnicodeEncodeError('ascii', 'x', 0, 1, 'x'), RecursionError(), ValueError(), KeyError('x'), RuntimeError('x'))],
    ((200, [metrics_row()], {'Content-Type': 'text/html'}), 'provider_operation_ambiguous')])
def test_e90_e91_e92_e189_e190_each_failed_reply_has_one_outcome(monkeypatch, reply, outcome):
    batch, calls = detail_batch(monkeypatch, 'profile_metrics', reply, limit=500)
    assert batch.items == () and batch.complete and batch.waiting is None and batch.request_attempts == 1
    assert batch.next_checkpoint == {'profile_result': outcome} and len(calls) == 1


def test_e190_an_http_error_with_a_body_at_the_bound_is_a_byte_stop(monkeypatch):
    """The real opener raises ``HTTPError`` for a status of 300 or more; the byte bound still comes before the status."""
    for size, outcome in ((499, 'source_http_failure'), (500, 'response_byte_bound_reached'), (501, 'response_byte_bound_reached')):
        with monkeypatch.context() as patch:
            batch, _ = detail_batch(patch, 'profile_metrics', HTTPError(URL, 500, 'x', Message(), io.BytesIO(b'x' * size)), limit=500)
        assert batch.next_checkpoint == {'profile_result': outcome}


@pytest.mark.parametrize(('kind', 'item'), [('profile_metrics', [metrics_row()]), ('post_history', posts(10))])
def test_ac4_the_draft_has_the_contract_members(monkeypatch, kind, item):
    batch, _ = detail_batch(monkeypatch, kind, item)
    draft, = batch.items
    assert (draft.adapter_id, draft.provider_id, draft.format_version) == (ROUTE, 'brightdata', 'brightdata-tiktok-detail-v1')
    assert draft.payload == json.dumps(item).encode() and draft.captured_at is None and draft.source_as_of is None
    assert (draft.policy.context_id, draft.policy.can_process, draft.policy.can_retain, draft.policy.can_display) == (
        'test-authorized-source', True, True, True)
    expected = {'retrieved_at': AT.isoformat(), 'capture_time': 'unknown', 'returned_records': 1, 'returned_records_known': True,
                'eligible_records': 1, 'expected_native_id': '9876', 'supplementary_field': kind, 'unavailable_fields': [
                    'account_equivalence_unestablished', 'biography', 'comparison_grade_post_history', 'nickname']}
    assert {key: draft.coverage[key] for key in expected} == expected
    assert CREDENTIAL not in json.dumps(draft.coverage)


@pytest.mark.parametrize('body', [Raw(b'{}'), Raw(b'null'), Raw(b'"x"'), Raw(b'not json'), Raw(b''), Raw(b'[' * 10_000 + b']' * 10_000),
                                  Raw(b'[{"id": "9876", "followers": ' + b'1' * 5000 + b'}]')])
@pytest.mark.parametrize('kind', ['profile_metrics', 'post_history'])
def test_e48_a_body_that_is_not_a_bounded_list_is_refused(monkeypatch, kind, body):
    body = Raw(body.replace(b'followers', b'play_count')) if kind == 'post_history' else body
    batch, _ = detail_batch(monkeypatch, kind, (200, body))
    draft, = batch.items
    assert (draft.coverage['returned_records'], draft.coverage['returned_records_known'], draft.coverage['eligible_records']) == (0, False, 0)
    with pytest.raises(ValueError):
        BrightDataDetailMapper().normalize(observed(draft), draft.payload)


FIRST = {'profile_metrics': metrics_row(), 'post_history': posts(1)[0]}
LONG, DEEP = '1' * 5000, '[' * 100 + ']' * 100


def with_text(kind, name, *values):
    """The first valid row of a kind with one more key ``name`` for each raw JSON text in ``values``."""
    return Raw(('[' + json.dumps(FIRST[kind])[:-1] + ''.join(f', "{name}": {value}' for value in values) + '}]').encode())


@pytest.mark.parametrize('value', [LONG, DEEP, '{"a": ' * 100 + LONG + '}' * 100, '[' * 100_000 + ']' * 100_000],
                         ids=['long integer', 'deep list', 'long integer in a deep object', 'very deep list'])
@pytest.mark.parametrize('kind', ['profile_metrics', 'post_history'])
def test_ac4_an_unrequested_value_that_is_not_readable_causes_no_refusal(monkeypatch, kind, value):
    body = with_text(kind, 'validator_extra', value)
    batch, _ = detail_batch(monkeypatch, kind, (200, body))
    draft, = batch.items
    assert (draft.coverage['returned_records'], draft.coverage['returned_records_known'], draft.coverage['eligible_records']) == (1, True, 1)
    assert draft.payload == bytes(body)
    found = BrightDataDetailMapper().normalize(observed(draft), draft.payload)
    assert found == mapped(monkeypatch, kind, [FIRST[kind]]) and len(found.metrics) == {'profile_metrics': 4, 'post_history': 5}[kind]


@pytest.mark.parametrize('value', [LONG, DEEP], ids=['long integer', 'deep list'])
@pytest.mark.parametrize(('kind', 'name'), [
    *[('profile_metrics', name) for name in ('id', 'account_id', 'url', 'followers', 'videos_count', 'error', 'error_code', 'status')],
    *[('post_history', name) for name in ('post_id', 'profile_id', 'author_id', 'profile_url', 'url', 'create_time', 'play_count', 'collect_count',
                                          'error', 'error_code', 'status')]])
def test_ac4_e48_a_value_that_the_reader_uses_must_be_readable(monkeypatch, kind, name, value):
    batch, _ = detail_batch(monkeypatch, kind, (200, with_text(kind, name, value)))
    draft, = batch.items
    assert (draft.coverage['returned_records'], draft.coverage['returned_records_known'], draft.coverage['eligible_records']) == (0, False, 0)
    with pytest.raises(ValueError):
        BrightDataDetailMapper().normalize(observed(draft), draft.payload)


@pytest.mark.parametrize(('kind', 'name'), [('profile_metrics', 'author_id'), ('profile_metrics', 'play_count'), ('post_history', 'followers')])
def test_ac4_a_key_of_the_other_kind_is_a_key_that_was_not_requested(monkeypatch, kind, name):
    assert mapped(monkeypatch, kind, with_text(kind, name, LONG)) == mapped(monkeypatch, kind, [FIRST[kind]])


@pytest.mark.parametrize('value', ['NaN', 'Infinity', '-Infinity', '[' * 100 + 'NaN' + ']' * 100, '[' * 100 + 'x' + ']' * 100, '[' * 100 + ']' * 99 + '}',
                                   '[' * 100 + ']' * 99, '[' * 99 + ']' * 100, '[' * 100 + '"' + ']' * 100])
@pytest.mark.parametrize('kind', ['profile_metrics', 'post_history'])
def test_e48_text_that_is_not_json_is_refused_under_each_key_and_at_each_depth(monkeypatch, kind, value):
    batch, _ = detail_batch(monkeypatch, kind, (200, with_text(kind, 'validator_extra', value)))
    draft, = batch.items
    assert (draft.coverage['returned_records'], draft.coverage['returned_records_known'], draft.coverage['eligible_records']) == (0, False, 0)
    with pytest.raises(ValueError):
        BrightDataDetailMapper().normalize(observed(draft), draft.payload)


@pytest.mark.parametrize('text', ['NaN', '[[[ NaN Infinity', '\\"NaN['])
def test_ac4_a_text_can_hold_brackets_and_the_name_of_a_constant(monkeypatch, text):
    assert mapped(monkeypatch, 'profile_metrics', with_text('profile_metrics', 'validator_extra', json.dumps(text), DEEP)).entities == (ACCOUNT,)


@pytest.mark.parametrize('first', ['5', 'null', LONG, DEEP], ids=['number', 'null', 'long integer', 'deep list'])
def test_d9_the_last_value_of_a_duplicate_key_counts(monkeypatch, first):
    found = mapped(monkeypatch, 'profile_metrics', with_text('profile_metrics', 'followers', first, '7'))
    assert [metric.value for metric in found.metrics if metric.definition == METRICS[0]] == [7]


@pytest.mark.parametrize(('ids', 'eligible'), [(('"5555"', '"9876"'), 1), (('"9876"', '"5555"'), 0)])
@pytest.mark.parametrize(('kind', 'name'), [('profile_metrics', 'id'), ('post_history', 'profile_id')])
def test_d9_the_last_identity_of_a_duplicate_key_counts(monkeypatch, kind, name, ids, eligible):
    batch, _ = detail_batch(monkeypatch, kind, (200, with_text(kind, name, *ids)))
    assert batch.items[0].coverage['eligible_records'] == eligible


def test_e27_no_text_form_of_the_collector_holds_the_token(monkeypatch):
    collector = BrightDataDetailCollector({'profile_url': URL, 'native_id': '9876'}, 'profile_metrics', 1, CREDENTIAL, clock=lambda: AT)
    transport = BrightDataTransport()
    for value in (collector, transport):
        assert CREDENTIAL not in repr(value) + str(value) + repr(vars(value)) + str(vars(value))
    batch, _ = detail_batch(monkeypatch, 'profile_metrics', (202, {'snapshot_id': 'sd_safe123'}))
    assert 'sd_safe123' not in repr(batch)


@pytest.mark.parametrize('kind', ['nickname', 'caption', '', None])
def test_ac4_the_transport_refuses_another_kind_before_a_request(kind):
    with pytest.raises(EvidenceError):
        BrightDataTransport().fetch_detail(kind, URL, 1, CREDENTIAL, 100)


# --- AC5 and AC6: the mapper ---

def states(batch):
    return {(field.subject.native_id, field.field): field.state for field in batch.fields}


def reasons(batch):
    return [(item.locator, item.reason) for item in batch.unresolved]


def refused(monkeypatch, kind, body, **options):
    batch, _ = detail_batch(monkeypatch, kind, body, **options)
    draft, = batch.items
    with pytest.raises(ValueError):
        BrightDataDetailMapper().normalize(observed(draft), draft.payload)
    assert (draft.coverage['returned_records'], draft.coverage['eligible_records']) == (1, 0)


def test_e2_profile_metrics_map_four_metrics_of_the_account_and_nothing_else(monkeypatch):
    batch = mapped(monkeypatch, 'profile_metrics', [metrics_row(nickname='Example', description='d', biography='b', video_url='v')])
    assert batch.entities == (ACCOUNT,) and batch.fields == () and batch.unresolved == ()
    assert [(m.subject, m.definition, m.native_name, m.value, m.raw_display, m.unit, m.measured_at) for m in batch.metrics] == [
        (ACCOUNT, 'brightdata.followers.v1', 'followers', 100, '100', 'count', None),
        (ACCOUNT, 'brightdata.following.v1', 'following', 3, '3', 'count', None),
        (ACCOUNT, 'brightdata.likes.v1', 'likes', 20, '20', 'count', None),
        (ACCOUNT, 'brightdata.videos_count.v1', 'videos_count', 2, '2', 'count', None)]


def test_e3_post_history_maps_each_post_with_its_author(monkeypatch):
    batch = mapped(monkeypatch, 'post_history', posts(10, {'nickname': 'x', 'description': 'd', 'biography': 'b', 'video_url': 'v'}))
    contents = [key for key in batch.entities if key.kind == 'content']
    assert [key.native_id for key in contents] == [f'800{n}' for n in range(1, 11)]
    assert {key for key in batch.entities if key.kind == 'account'} == {ACCOUNT}
    assert {key.namespace for key in batch.entities} == {'tiktok:public'}
    assert len(batch.metrics) == 50 and {m.measured_at for m in batch.metrics} == {None}
    first = {field.field: field.value for field in batch.fields if field.subject.native_id == '8001'}
    assert first == {'author_account': {'platform': 'tiktok', 'namespace': 'tiktok:public', 'kind': 'account', 'native_id': '9876'},
                     'post_url': URL + '/video/8001', 'published_at': '2026-09-01T12:00:00+00:00'}


@pytest.mark.parametrize(('value', 'number'), [(0, 0), ('250', 250), ('00100', 100), (Raw(b'-0'), 0), (9223372036854775807, 9223372036854775807)])
def test_e40_a_valid_count_is_observed(monkeypatch, value, number):
    body = json.dumps([metrics_row(followers='@')]).encode().replace(b'"@"', value if isinstance(value, Raw) else json.dumps(value).encode())
    batch = mapped(monkeypatch, 'profile_metrics', (200, Raw(body)))
    found, = [m for m in batch.metrics if m.definition == 'brightdata.followers.v1']
    assert (found.value, found.raw_display) == (number, str(number)) and batch.fields == ()


@pytest.mark.parametrize(('value', 'state'), [*[(value, 'unavailable') for value in (
    -1, 1.5, True, None, '1,000', '1e3', '１００', 9223372036854775808, 10**30)], (..., 'not_returned')])
def test_e40_another_count_is_never_a_number(monkeypatch, value, state):
    batch = mapped(monkeypatch, 'profile_metrics', [metrics_row(followers=value)])
    assert [m.definition for m in batch.metrics] == list(METRICS[1:])
    assert [(field.field, field.state, field.value) for field in batch.fields] == [('metric:followers', state, None)]


@pytest.mark.parametrize(('changes', 'state', 'post_url'), [
    ({'create_time': ...}, 'not_returned', 'observed'), ({'create_time': None}, 'unavailable', 'observed'),
    ({'create_time': 'yesterday'}, 'unavailable', 'observed'), ({'create_time': 1756728000}, 'unavailable', 'observed'),
    ({'create_time': '2026-09-01T12:00:00'}, 'unavailable', 'observed'),
    ({'create_time': '9999-12-31T23:59:59-05:00'}, 'observed', 'observed'),
    ({'url': ...}, 'observed', 'not_returned'), ({'url': 'x'}, 'observed', 'unavailable'), ({'url': None}, 'observed', 'unavailable'),
    ({'url': 'https://www.tiktok.com/@other/video/8001'}, 'observed', 'unavailable'),
    ({'url': URL + '/video/9999'}, 'observed', 'unavailable'), ({'url': 'https://www.tiktok.com/@Example/video/8001'}, 'observed', 'unavailable'),
    ({'url': URL + '/video/8001\x00'}, 'observed', 'unavailable')])
def test_e50_e52_e181_the_state_of_the_time_and_of_the_address(monkeypatch, changes, state, post_url):
    batch = mapped(monkeypatch, 'post_history', posts(1, changes))
    found = {field.field: field for field in batch.fields}
    assert (found['published_at'].state, found['post_url'].state, found['author_account'].state) == (state, post_url, 'observed')
    if changes.get('create_time') == '9999-12-31T23:59:59-05:00':
        assert found['published_at'].value == '9999-12-31T23:59:59-05:00'
    assert all(field.value is None for field in batch.fields if field.state != 'observed') and len(batch.metrics) == 5


@pytest.mark.parametrize(('changes', 'reason'), [
    ({'profile_id': '09876'}, 'author_identity_mismatch'), ({'profile_id': '9876 '}, 'missing_stable_id'),
    ({'profile_id': '９８７６'}, 'missing_stable_id'), ({'profile_id': 9876}, None),
    ({'profile_id': '5555'}, 'author_identity_mismatch'), ({'profile_id': '5555', 'author_id': '9876'}, 'conflicting_author_ids'),
    ({'profile_id': ...}, 'missing_stable_id'), ({'profile_id': ..., 'author_id': '9876'}, None),
    ({'profile_url': 'https://www.tiktok.com/@other'}, 'profile_reference_mismatch'),
    ({'profile_url': 'https://www.tiktok.com/@Example'}, 'profile_reference_mismatch'),
    ({'profile_url': ...}, None), ({'profile_url': None}, None),
    ({'profile_url': ..., 'url': 'https://www.tiktok.com/@other/video/8001'}, 'profile_not_corroborated'),
    ({'profile_url': ..., 'url': 'https://www.tiktok.com/@Example/video/8001'}, 'profile_not_corroborated'),
    ({'profile_url': 'x'}, 'missing_or_invalid_profile_url'), ({'profile_url': 5}, 'missing_or_invalid_profile_url'),
    ({'profile_url': 'http://www.tiktok.com/@example'}, 'missing_or_invalid_profile_url'),
    ({'profile_url': URL + '\ud800'}, 'missing_or_invalid_profile_url'), ({'profile_url': URL + '/'}, None),
    ({'profile_url': URL + '?lang=en'}, None), ({'profile_url': 'https://m.tiktok.com/@example'}, None),
    ({'post_id': '8001', 'profile_id': '5555', 'profile_url': 'https://www.tiktok.com/@other'}, 'profile_reference_mismatch'),
    ({'post_id': ..., 'profile_id': '5555'}, 'missing_stable_id'), ({'post_id': True}, 'missing_stable_id'),
    ({'post_id': 8001.0}, 'missing_stable_id'), ({'post_id': '8' * 31}, 'missing_stable_id'), ({'post_id': 8001}, None),
    ({'error': 'x'}, 'provider_error_row'), ({'error_code': 'x'}, 'provider_error_row'), ({'status': 'error'}, 'provider_error_row')])
def test_e43_e44_e45_e180_e183_each_row_gets_the_first_reason(monkeypatch, changes, reason):
    batch = mapped(monkeypatch, 'post_history', posts(2, changes))
    assert reasons(batch) == ([('$[0]', reason)] if reason else [])
    assert [key.native_id for key in batch.entities if key.kind == 'content'] == (['8002'] if reason else ['8001', '8002'])
    assert all(reason in codes.UNRESOLVED_REASONS for _, reason in reasons(batch))


POST = 'https://www.tiktok.com/@example/video/8001'


@pytest.mark.parametrize(('url', 'accepted'), [
    ('https://m.tiktok.com/@example/video/8001', True), (POST + '?lang=en', True), (POST + '#comments', False),
    ('http://www.tiktok.com/@example/video/8001', False)], ids=['mobile host', 'query', 'fragment', 'http'])
def test_d3_the_installed_permalink_rule_decides_each_address_form(monkeypatch, url, accepted):
    batch = mapped(monkeypatch, 'post_history', posts(2, {'profile_url': ..., 'url': url}))
    assert reasons(batch) == ([] if accepted else [('$[0]', 'profile_not_corroborated')])
    if accepted:
        assert [field.value for field in batch.fields if (field.subject.native_id, field.field) == ('8001', 'post_url')] == [POST]
    else:
        refused(monkeypatch, 'post_history', posts(1, {'profile_url': ..., 'url': url}))
    # With an agreeing profile address, the row is mapped and the same rule gives only the state of the address.
    batch = mapped(monkeypatch, 'post_history', posts(2, {'url': url}))
    assert reasons(batch) == [] and states(batch)['8001', 'post_url'] == ('observed' if accepted else 'unavailable')


NO_ERROR = [{'error': None}, {'error': ''}, {'error': False}, {'error': 0}, {'error': []}, {'error_code': None}, {'error_code': ''}, {'error_code': False},
            {'status': None}, {'status': ''}, {'status': 'ok'}, {'status': 'Error'}, {'status': True}, {'errors': []}, {'errors': ['provider failed']}]
ERROR = [{'error': 'provider failed'}, {'error': True}, {'error': 1}, {'error': {'code': 5}}, {'error_code': 'x'}, {'error_code': 404}, {'status': 'error'}]


@pytest.mark.parametrize('changes', NO_ERROR, ids=json.dumps)
def test_d4_a_value_that_is_not_true_is_no_provider_error(monkeypatch, changes):
    assert len(mapped(monkeypatch, 'profile_metrics', [metrics_row(**changes)]).metrics) == 4
    batch = mapped(monkeypatch, 'post_history', posts(2, changes))
    assert reasons(batch) == [] and len(batch.metrics) == 10


@pytest.mark.parametrize('changes', ERROR, ids=json.dumps)
def test_d4_a_true_value_or_the_error_status_is_a_provider_error(monkeypatch, changes):
    refused(monkeypatch, 'profile_metrics', [metrics_row(**changes)])
    batch = mapped(monkeypatch, 'post_history', posts(2, changes))
    assert reasons(batch) == [('$[0]', 'provider_error_row')] and len(batch.metrics) == 5


@pytest.mark.parametrize('absent', [..., None], ids=['absent', 'null'])
@pytest.mark.parametrize(('changes', 'reason'), [({}, None), ({'url': 'https://www.tiktok.com/@other/video/8001'}, 'profile_not_corroborated'),
                                                 ({'url': None}, 'profile_not_corroborated')])
def test_d5_an_absent_or_null_profile_address_goes_to_the_permalink_rule(monkeypatch, absent, changes, reason):
    batch = mapped(monkeypatch, 'post_history', posts(2, {'profile_url': absent, **changes}))
    assert reasons(batch) == ([('$[0]', reason)] if reason else [])


@pytest.mark.parametrize(('rows', 'content', 'expected'), [
    (posts(3, {'post_id': 8001}, {'post_id': '8001'}), ['8003'], ['ambiguous_stable_id'] * 2),
    (posts(3, {}, {'post_id': '8001', 'url': URL + '/video/8001'}), ['8003'], ['ambiguous_stable_id'] * 2),
    (posts(3, {'play_count': 1}, {'post_id': '8001', 'play_count': 2}), ['8003'], ['ambiguous_stable_id'] * 2),
    (posts(3, {}, {'post_id': '8001', 'profile_id': '5555'}), ['8001', '8003'], ['author_identity_mismatch']),
    (posts(3, {'post_id': '08001'}), ['08001', '8002', '8003'], [])])
def test_e46_e184_only_rows_that_pass_the_other_rules_are_duplicates(monkeypatch, rows, content, expected):
    batch = mapped(monkeypatch, 'post_history', rows)
    assert [key.native_id for key in batch.entities if key.kind == 'content'] == content
    assert [reason for _, reason in reasons(batch)] == expected
    if content[0] == '08001':
        assert states(batch)['08001', 'post_url'] == 'unavailable'


def test_e49_the_error_rows_stay_unresolved(monkeypatch):
    batch = mapped(monkeypatch, 'post_history', [{'error': 'x'}, *posts(3)[1:]])
    assert reasons(batch) == [('$[0]', 'provider_error_row')] and len(batch.metrics) == 10


@pytest.mark.parametrize(('kind', 'rows'), [
    ('post_history', posts(11)), ('profile_metrics', [metrics_row(), metrics_row()]), ('profile_metrics', []), ('profile_metrics', [1]),
    ('post_history', [1]), ('post_history', [{'error': 'x'}] * 3), ('post_history', posts(1, {'profile_url': 'https://www.tiktok.com/@Example'})),
    ('profile_metrics', [metrics_row(error='x')]), ('profile_metrics', [metrics_row(url='https://www.tiktok.com/@Example')]),
    ('profile_metrics', [metrics_row(url='http://www.tiktok.com/@example')]), ('profile_metrics', [metrics_row(url=...)]),
    ('profile_metrics', [metrics_row(account_id='other_name')]), ('profile_metrics', [metrics_row(id='5555')]),
    ('profile_metrics', [metrics_row(id=...)])])
def test_e47_e48_e180_e182_a_response_with_no_mapped_record_is_refused(monkeypatch, kind, rows):
    refused(monkeypatch, kind, rows)


@pytest.mark.parametrize('changes', [{'id': ..., 'account_id': '9876'}, {'id': 9876}, {'url': URL + '/'}, {'url': URL + '?lang=en'},
                                     {'url': 'https://m.tiktok.com/@example'}])
def test_e180_e182_an_equal_identity_is_mapped(monkeypatch, changes):
    assert mapped(monkeypatch, 'profile_metrics', [metrics_row(**changes)]).entities == (ACCOUNT,)


def test_e182_a_numeric_handle_is_not_an_identity(monkeypatch):
    url = 'https://www.tiktok.com/@9876'
    row = metrics_row(url=url, account_id='9876')
    assert mapped(monkeypatch, 'profile_metrics', [row], url=url).entities == (ACCOUNT,)
    refused(monkeypatch, 'profile_metrics', [{key: value for key, value in row.items() if key != 'id'}], url=url)


def test_e47_the_record_bound_of_the_request_limits_the_rows(monkeypatch):
    assert len(mapped(monkeypatch, 'post_history', posts(3), records=3).metrics) == 15
    refused(monkeypatch, 'post_history', posts(4), records=3)


def test_e185_an_empty_history_has_no_draft(monkeypatch):
    batch, _ = detail_batch(monkeypatch, 'post_history', [])
    assert batch.items == () and batch.next_checkpoint == {'profile_result': 'no_rows_returned'} and batch.complete
    assert (batch.request_attempts, batch.response_bytes) == (1, 2)


def test_e197_the_names_of_the_policy_version_bound_the_request_and_the_facts(monkeypatch):
    batch, calls = detail_batch(monkeypatch, 'profile_metrics', [metrics_row()], names=METRICS[:3])
    assert json.loads(calls[0].data)['custom_output_fields'] == 'id|account_id|url|followers|following|likes'
    draft, = batch.items
    assert [m.definition for m in BrightDataDetailMapper().normalize(observed(draft), draft.payload).metrics] == list(METRICS[:3])


def test_e54_the_two_mappers_refuse_the_format_of_the_other(monkeypatch):
    batch, _ = detail_batch(monkeypatch, 'profile_metrics', [metrics_row()])
    draft, = batch.items
    with pytest.raises(ValueError):
        BrightDataNicknameMapper().normalize(observed(draft), draft.payload)
    assert (BrightDataDetailMapper.version, BrightDataDetailMapper().version, len(POST_METRICS)) == ('detail-v1', 'detail-v1', 5)


def test_e133_no_entity_of_the_broad_namespace_is_written(monkeypatch):
    batch = mapped(monkeypatch, 'post_history', [post_row(1)])
    assert {subject.namespace for subject in (*batch.entities, *(f.subject for f in batch.fields), *(m.subject for m in batch.metrics))} == {
        'tiktok:public'}


def test_ac4_the_collector_makes_no_second_request(monkeypatch):
    batch, calls = detail_batch(monkeypatch, 'post_history', posts(2))
    assert len(calls) == 1 and batch.complete and batch.waiting is None
    assert MANIFEST['policy']['can_process'] is True and RunLimits().max_requests == 10
