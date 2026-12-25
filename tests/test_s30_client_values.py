"""S30 AC22: the recorded client values hold the shape of real P1 responses (E133, E134, E135).

`tests/client/learning-values.mjs` holds one recorded response of each P1 read and command (each status and each reason
that the screen handles). This test makes the same responses from real PostgreSQL rows, written by the real producers,
and compares each key, each list shape and each JSON type. Values that change by run (UUIDs, times, correlation IDs,
frontiers) have one type, so only the type is compared. A difference writes the new recording to the temporary folder.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import uuid
from pathlib import Path

import psycopg
import pytest

from smi_ingestion.evidence_sets import ActorContext

from s30_support import HUMAN, P1, build, note_body, packet_body, plan_body, reviews, revoke
from test_operational_reviews import review

ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'
HEADER = '''/** One recorded real response of each P1 read and command, each status and each reason that the screen handles (S30 AC22).
 *
 * `tests/test_s30_client_values.py` made these envelopes from real PostgreSQL rows that the real producers wrote. It makes
 * them again in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
'''
FIXED_REQUEST = 'b7d4e9f1-6c2a-4e3b-8f10-000000000001'


def record(stack, monkeypatch) -> dict:
    """The named envelopes of one P1 journey over real owners."""
    out: dict = {}
    case = build(stack, {'first': ('Aster cushion review', '쿠션 리필만 샀어요'), 'second': ('ケースだけ買い替えた',)})
    p1, cid, sid, bid = case['p1'], case['campaign_id'], case['shortlist_id'], case['brief_id']

    def keep(name, reply, status):
        got, out[name] = reply
        assert got == status, (name, out[name].get('error'))
        return out[name]

    keep('campaignsList', p1.get('/campaigns?limit=20'), 200)
    keep('campaign', p1.get(f'/learning/campaigns/{cid}'), 200)
    keep('plansEmpty', p1.get(f'/learning/campaigns/{cid}/plans'), 200)
    keep('notesEmpty', p1.get(f'/learning/campaigns/{cid}/notes'), 200)
    keep('packetsEmpty', p1.get('/learning/packets'), 200)
    plan = plan_body(bid, sid, request_id=FIXED_REQUEST, product_ids=['aprilskin-hero-cushion'], currency='JPY')
    keep('planProposed', p1.post(f'/learning/campaigns/{cid}/plans', plan), 200)
    keep('planDuplicate', p1.post(f'/learning/campaigns/{cid}/plans', plan), 200)
    keep('planVersionConflict', p1.post(f'/learning/campaigns/{cid}/plans', plan_body(bid, sid)), 409)
    keep('planRequestConflict', p1.post(f'/learning/campaigns/{cid}/plans', {**plan, 'expected_head': 1}), 409)
    keep('planInvalid', p1.post(f'/learning/campaigns/{cid}/plans', plan_body(bid, sid, head=1, gaps=[])), 400)
    keep('productScope', p1.post(f'/learning/campaigns/{cid}/plans', plan_body(bid, sid, head=1, product_ids=['x'])), 400)
    keep('referenceMismatch', p1.post(f'/learning/campaigns/{cid}/plans', plan_body(str(uuid.uuid4()), sid, head=1)), 409)
    keep('shortlistNotFound', p1.post(f'/learning/campaigns/{cid}/notes', note_body(str(uuid.uuid4()))), 404)
    p1.post(f'/learning/campaigns/{cid}/plans', plan_body(bid, sid, head=1, objective='Second objective'))
    keep('plans', p1.get(f'/learning/campaigns/{cid}/plans'), 200)
    first = keep('plansFirst', p1.get(f'/learning/campaigns/{cid}/plans?limit=1'), 200)
    keep('plansNext', p1.get(f'/learning/campaigns/{cid}/plans?limit=1&cursor={first["data"]["next_cursor"]}'), 200)
    note = note_body(sid, 'Aster는 좋음', request_id='b7d4e9f1-6c2a-4e3b-8f10-000000000002')
    keep('noteRecorded', p1.post(f'/learning/campaigns/{cid}/notes', note), 200)
    keep('noteDuplicate', p1.post(f'/learning/campaigns/{cid}/notes', note), 200)
    keep('noteVersionConflict', p1.post(f'/learning/campaigns/{cid}/notes', note_body(sid)), 409)
    keep('learningRequestConflict', p1.post(f'/learning/campaigns/{cid}/notes', note_body(sid, head=1, request_id=FIXED_REQUEST)), 409)
    p1.post(f'/learning/campaigns/{cid}/notes', note_body(sid, 'not verified sales lift', head=1))
    keep('notes', p1.get(f'/learning/campaigns/{cid}/notes'), 200)
    exported = keep('packetExported', p1.post('/learning/packets', packet_body(sid, request_id='b7d4e9f1-6c2a-4e3b-8f10-000000000003')), 200)
    keep('packetDuplicate', p1.post('/learning/packets', packet_body(sid, request_id='b7d4e9f1-6c2a-4e3b-8f10-000000000003')), 200)
    packet_id = exported['data']['packet_id']
    keep('packetPending', p1.get(f'/learning/packets/{packet_id}'), 200)
    owner = reviews(stack)
    body = review(owner.read(packet_id, HUMAN))
    body['items'][0]['label'] = 'unsupported'
    owner.record(packet_id, body, HUMAN, request_id='review')
    keep('packet', p1.get(f'/learning/packets/{packet_id}'), 200)
    keep('campaignAfter', p1.get(f'/learning/campaigns/{cid}'), 200)
    keep('packets', p1.get('/learning/packets'), 200)
    keep('packetsCampaign', p1.get(f'/learning/packets?campaign={cid}'), 200)
    keep('campaignNotFound', p1.get(f'/learning/campaigns/{uuid.uuid4()}'), 404)
    keep('packetNotFound', p1.get(f'/learning/packets/{uuid.uuid4()}'), 404)
    keep('invalidCursor', p1.get(f'/learning/campaigns/{cid}/plans?cursor=0'), 400)
    keep('routerRefused', p1.post(f'/learning/campaigns/{cid}/plans', b'{'), 400)
    keep('csrfRequired', p1.post(f'/learning/campaigns/{cid}/plans', plan_body(bid, sid, head=2), csrf=()), 403)
    keep('resultNotCurrent', p1.post('/learning/packets', packet_body(str(uuid.uuid4()))), 404)
    revoke(case['db'], case['observations']['first'].id, can_display=False)
    keep('supportUnavailable', p1.post(f'/learning/campaigns/{cid}/notes', note_body(sid, 'Withheld text', head=2)), 409)
    keep('notesWithdrawn', p1.get(f'/learning/campaigns/{cid}/notes'), 200)
    keep('packetWithdrawn', p1.get(f'/learning/packets/{packet_id}'), 200)
    from smi_campaigns import reads
    monkeypatch.setattr(reads, 'shortlist_owners', lambda *args, **options: {'campaigns': {'checked_at': None, 'frontier': '', 'expiries': []}})
    keep('notesWithheld', p1.get(f'/learning/campaigns/{cid}/notes'), 200)
    monkeypatch.setattr('smi_review.quality.store.OperationalReviews._owners', lambda *args, **options: {'support': {'checked_at': None}})
    keep('packetWithheld', p1.get(f'/learning/packets/{packet_id}'), 200)
    automation = P1(stack[0])
    automation.app.actor = ActorContext('local', 'local-marketer', 'automation')
    keep('humanActionRequired', automation.post('/learning/packets', packet_body(sid)), 503)

    def broken(*args, **kwargs):
        raise psycopg.OperationalError('simulated outage')
    monkeypatch.setattr('smi_campaigns.planning.CampaignPlanning.context', broken)
    keep('unavailable', p1.get(f'/learning/campaigns/{cid}'), 503)
    return out


UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')


def shape(value):
    """The JSON shape of a value: the keys of an object, the shape of each list item one time, and the type of a leaf.

    A UUID inside a key (the LR3 frontier key ``shortlist:<id>``) changes by run, so it becomes ``<id>``.
    """
    if isinstance(value, dict):
        return {UUID.sub('<id>', name): shape(item) for name, item in sorted(value.items())}
    if isinstance(value, list):
        return sorted({json.dumps(shape(item), sort_keys=True) for item in value})
    return 'number' if type(value) in (int, float) else type(value).__name__


def recorded():
    script = "import('./tests/client/learning-values.mjs').then(m => process.stdout.write(JSON.stringify(m.RECORDED)))"
    process = subprocess.run([NODE, '-e', script], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


@pytest.fixture
def real(stack, monkeypatch):
    return record(stack, monkeypatch)


def test_e133_the_recorded_values_have_the_real_shape(real, tmp_path):
    document = json.dumps(real, indent=1, ensure_ascii=False)
    (tmp_path / 'learning-values.mjs').write_text(f'{HEADER}export const RECORDED = {document};\n', encoding='utf-8')
    stored = recorded()
    assert list(stored) == list(real), f'write the new recording from {tmp_path}'
    different = [name for name in real if shape(stored[name]) != shape(real[name])]
    assert different == [], f'write the new recording from {tmp_path}'


def test_e135_each_list_of_the_recording_is_not_empty_where_the_journey_writes_rows(real):
    assert len(real['plans']['data']['plans']) == 2 and len(real['notes']['data']['notes']) == 2
    assert len(real['packets']['data']['packets']) == 1 and len(real['campaign']['data']['shortlists']) == 1
    packet = real['packet']['data']
    assert len(packet['sources']) == 2 and len(packet['records']) == 1 and len(packet['review_items']) == 2
    assert {t['original_text'] for s in packet['sources'] for t in s['texts']} >= {'쿠션 리필만 샀어요', 'ケースだけ買い替えた'}
    assert real['notesWithheld']['content_state'] == 'withheld' and real['packetWithheld']['content_state'] == 'withheld'
    reasons = {real[name]['error']['reason'] for name in real if 'error' in real[name]}
    assert reasons >= {'measurement_plan_version_conflict', 'planning_request_conflict', 'invalid_learning_payload',
                       'measurement_product_scope_invalid', 'planning_reference_mismatch', 'shortlist_not_found', 'decision_note_version_conflict',
                       'learning_request_conflict', 'campaign_not_found', 'operational_review_not_found', 'invalid_learning_cursor',
                       'decision_note_support_unavailable', 'human_action_required', None}


def test_e157_the_shape_sees_a_removed_key_and_another_list_type():
    base = {'a': [{'b': 1}, {'b': 2}], 'c': None}
    assert shape(base) == shape({'a': [{'b': 7}], 'c': None})
    for changed in ({'a': [{'b': 1}]}, {'a': [{'b': '1'}], 'c': None}, {'a': {'b': 1}, 'c': None}, {'a': [{'b': True}], 'c': None}):
        assert shape(base) != shape(changed)
