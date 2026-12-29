"""L1 AC1, AC3 and AC4: the handle of a returned keyword row, the row shapes and the declared fields of the route."""

import json

import pytest

from l1_support import DISPLAY_NAME, ROW, V2, Keyword, derivations, failed, padded, published, query, reply, row
from s27_support import result
from s28_support import PM, Detail, ph
from smi_ingestion.adapters import capabilities
from smi_ingestion.adapters.tiktok_keyword import FORMAT, LiveDiscoveryConfig, TikTokKeywordCollector, TikTokKeywordMapper
from test_live_discovery import enabled
from test_source_capability_receipts import CLOCK, LIMITS, compare, observed

pytestmark = pytest.mark.clock_sensitive

ROUTE = 'brightdata-tiktok-keyword'
CONFLICT = 'discovery_identity_conflict'
AUTHOR = {'platform': 'tiktok', 'namespace': 'brightdata:tiktok-posts', 'kind': 'account', 'native_id': '9876'}
OTHER_ASSERTIONS = {'author_account': ('observed', AUTHOR, '$[0].profile_id'),
                    'caption': ('observed', 'Daily sunscreen review', '$[0].description'),
                    'published_at': ('observed', '2026-10-03T00:00:00Z', '$[0].create_time')}
E1 = {'handle': ('observed', 'example', '$[0].account_id'), **OTHER_ASSERTIONS}


@pytest.fixture
def keyword(stack, tmp_path, monkeypatch):
    return lambda *replies, **options: Keyword(stack, tmp_path, monkeypatch, *replies, **options)


def video(handle, kind='video', number='1234'):
    return f'https://www.tiktok.com/@{handle}/{kind}/{number}'


# --- AC1: the handle ---

SAME_AS_E1 = {
    'E1 row R': {}, 'E2 display name equal to the handle': {'profile_username': 'example'}, 'E3 absent': {'profile_username': ...},
    'E3 null': {'profile_username': None}, 'E3 empty': {'profile_username': ''}, 'E3 number': {'profile_username': 7},
    'E3 other': {'profile_username': 'other'}, 'E10 other profile address': {'profile_url': 'https://www.tiktok.com/@other'},
    'E10 no profile address': {'profile_url': ...}, 'E11 images with a video address': {'post_type': 'images'},
    'E12 images with a photo address': {'post_type': 'images', 'url': video('example', 'photo')}}


@pytest.mark.parametrize('changes', SAME_AS_E1.values(), ids=SAME_AS_E1)
def test_e1_e2_e3_e10_e11_e12_a_post_is_published_with_the_handle_of_account_id(keyword, changes):
    owner = keyword(reply(**changes))
    assert published(owner, owner.run()) == E1
    assert derivations(owner) == [V2] and len(owner.calls) == 1


@pytest.mark.parametrize('value', [..., None], ids=['absent', 'null'])
def test_e4_a_row_without_account_id_is_published_without_a_handle(keyword, value):
    owner = keyword(reply(account_id=value))
    assert published(owner, owner.run()) == {'handle': ('not_returned', None, '$[0].account_id'), **OTHER_ASSERTIONS}


CONFLICTS = {
    **{f'E5 {value!r}': {'account_id': value} for value in ('', 5, True, ['example'], {})},
    **{f'E6 {value[:12]!r}': {'account_id': value} for value in ('other', '@example', ' example', 'example\n', 'a' * 65)},
    **{f'E7 {value}': {'account_id': value} for value in ('試験', 'ｅｘａｍｐｌｅ')},
    'E8 letter case': {'account_id': 'Example'},
    'E13 live': {'url': video('example', 'live')}, 'E13 another post': {'url': video('example', number='5555')},
    'E13 photo with a query': {'url': video('example', 'photo') + '?x=1'}, 'E13 http': {'url': video('example').replace('https', 'http')}}


@pytest.mark.parametrize('changes', CONFLICTS.values(), ids=CONFLICTS)
def test_e5_e6_e7_e8_e13_a_row_that_disagrees_is_a_conflict(keyword, changes):
    owner = keyword(reply(**changes))
    failed(owner.run(), CONFLICT)
    assert derivations(owner) == []


@pytest.mark.parametrize('handle', ['Example', 'a' * 64, 'a.b_1'], ids=['E8', 'E9 64 letters', 'E9 marks'])
def test_e8_e9_an_equal_handle_of_the_form_is_published(keyword, handle):
    owner = keyword(reply(account_id=handle, url=video(handle)))
    assert published(owner, owner.run())['handle'] == ('observed', handle, '$[0].account_id')


@pytest.mark.parametrize('changes', [{'play_count': True}, {'digg_count': '5'}], ids=str)
def test_e14_an_invalid_count_is_refused(keyword, changes):
    owner = keyword(reply(**changes))
    failed(owner.run(), 'invalid_discovery_metric')


def test_e15_the_scope_check_comes_before_the_handle_check(keyword):
    done = keyword(reply(create_time='2026-09-01T00:00:00Z', account_id='other')).run()
    assert (done['outcome'], done['coverage']['eligible_records'], done['coverage']['failed_records']) == ('no_usable_update', 0, 0)


def test_e16_the_response_bound_stays(keyword):
    owner = keyword(padded(20_000), padded(65_536))
    assert published(owner, owner.run()) == E1
    waiting = owner.run('large')
    assert (waiting['outcome'], waiting['progress']['code'], len(owner.calls)) == (None, 'provider_operation_ambiguous', 2)


# --- AC1: the detail step reads the stored handle ---

@pytest.mark.parametrize(('kind', 'body'), [('profile_metrics', PM), ('post_history', ph(2))])
def test_e23_a_detail_step_starts_after_the_real_row_shape(stack, tmp_path, monkeypatch, kind, body):
    owner = Detail(stack, tmp_path, monkeypatch, reply(), body, kind=kind)
    assert result(owner.run(), 2) == ('completed', 'field_observed', None) and len(owner.calls) == 2


@pytest.mark.parametrize(('changes', 'handle'), [({'account_id': ...}, 'example'), ({}, 'Example')], ids=['E24', 'E25'])
def test_e24_e25_a_missing_or_different_handle_does_not_discover_the_profile(stack, tmp_path, monkeypatch, changes, handle):
    owner = Detail(stack, tmp_path, monkeypatch, reply(**changes))
    done = owner.run(profile_url=f'https://www.tiktok.com/@{handle}')
    assert result(done, 2) == ('stopped', 'approved_profile_not_discovered', 'policy_denied')
    assert len(owner.calls) == 1 and published(owner, done)['caption'] == OTHER_ASSERTIONS['caption']


# --- AC4: the declared fields, the digest and the format ---

def test_e26_the_capability_entry_and_the_format_do_not_change():
    assert capabilities.entry(ROUTE).digest() == 'b616c9b39f800d53097f3510cfe7fc1b5e93544d87962c7f886b0606d7f6e982'
    assert (capabilities.REGISTRY_VERSION, FORMAT) == ('source-capabilities-v1', 'tiktok-posts-2026-10-23')


def receipt(monkeypatch, **changes):
    """Collect and map one row with no database; return the draft and the batch."""
    from s28_support import scripted
    scripted(monkeypatch, [reply(**changes)])
    scope = {'query': 'sunscreen review', 'subject_ids': ['product:sunscreen'], 'published_from': '2026-10-01T00:00:00+00:00',
             'published_before': '2026-10-10T00:00:00+00:00'}
    manifest = {'policy': {'context_id': 'c', 'can_process': True, 'can_retain': True, 'can_display': True}}
    [draft] = TikTokKeywordCollector(scope, enabled(), cost_configured=True, clock=lambda: CLOCK).collect(manifest, {}, LIMITS).items
    return draft, TikTokKeywordMapper().normalize(observed(draft), draft.payload)


def test_e27_no_other_field_and_no_other_metric_is_written(monkeypatch):
    draft, batch = receipt(monkeypatch)
    compare(ROUTE, [draft], [batch])
    assert {field.field for field in batch.fields} == {'author_account', 'caption', 'handle', 'published_at'}
    assert [(metric.definition, metric.value) for metric in batch.metrics] == [
        ('brightdata.tiktok.play_count.v1', 42), ('brightdata.tiktok.digg_count.v1', 5), ('brightdata.tiktok.comment_count.v1', 2),
        ('brightdata.tiktok.collect_count.v1', 1)]
    assert draft.coverage['unavailable_fields'] == []
    written = json.dumps([field.value for field in batch.fields] + [draft.coverage], ensure_ascii=False)
    assert DISPLAY_NAME not in written and '1200' not in written and DISPLAY_NAME in json.dumps(ROW, ensure_ascii=False)
    assert isinstance(enabled(), LiveDiscoveryConfig) and row()['profile_followers'] == 1200


def test_e28_the_missing_display_name_and_the_missing_handle_show_in_their_places(keyword, monkeypatch):
    assert receipt(monkeypatch, profile_username=...)[0].coverage['unavailable_fields'] == ['profile_username']
    assert receipt(monkeypatch, account_id=...)[0].coverage['unavailable_fields'] == []
    owner = keyword(reply(account_id=...))
    done = owner.run()
    assert done['coverage']['missing_fields'] == [{'field': 'handle', 'state': 'not_returned', 'count': 1}]
    assert done['coverage']['source_missing_fields'] == []
    assert query(owner, 'SELECT coverage FROM source_observations')[0]['coverage']['unavailable_fields'] == []
