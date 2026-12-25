"""The recorded M2 answers `tests/fixtures/s22/m2.json` and their check against the live routes (E92).

`answers` builds one volume alert, one KB member, one investigation and one promotion with the real owners
and reads IR1-IR4, IC1, IC2, MR5 and MR8 through the live routes. Write the file again with
`S22_WRITE_FIXTURE=1 uv run --locked pytest tests/test_s22_fixture.py` (through the database wrapper).
The check compares key sets and list shapes only; IDs, times and digests change from one build to the next.
"""

import json
import os
import uuid
from pathlib import Path

import pytest

from s22_support import kb_account, promotion_case, volume_case
from test_recent_monitoring import no_external_io as recent_no_external_io

pytestmark = pytest.mark.clock_sensitive
no_external_io = recent_no_external_io
FIXTURE = Path(__file__).parent / 'fixtures' / 's22' / 'm2.json'


def shape(value):
    """The key sets and list shapes of one JSON value: an object gives its keys, a list the shape of its first item."""
    if isinstance(value, dict):
        return {key: shape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [shape(value[0])] if value else []
    return type(value).__name__ if value is not None else None


def answers(stack, tmp_path):
    """The real envelope of each M2 route, of MR5 and of MR8 for one fixture build."""
    m2, alert, baseline, detection = volume_case(stack, tmp_path)
    kb_account(stack, 'm2-fixture')
    ic1 = m2.post(f'/alerts/volume/{alert["alert_id"]}/investigations', {'include_synthetic': False})[1]
    investigation_id = ic1['data']['investigation_id']
    # The volume windows are at the S19 clock, before the ingestion policy time; a selection that is not in the window saves its row.
    ic2 = m2.post(f'/windows/{detection}/promotions', {'observation_ids': [str(uuid.uuid4())]})[1]
    promotion_id = ic2['data']['promotion_id']
    return {'IR1': m2.get(f'/alerts/volume/{alert["alert_id"]}/investigations'), 'IR2': m2.get('/alert-investigations/' + investigation_id),
            'IR3': m2.get(f'/windows/{detection}/promotions'), 'IR4': m2.get('/promotions/' + promotion_id), 'IC1': ic1, 'IC2': ic2,
            'MR5': m2.get('/windows/' + detection), 'MR8': m2.get('/assessments/volume/' + alert['assessment_id'])}


def test_e92_the_recorded_answers_have_the_live_shapes(stack, tmp_path):
    live = answers(stack, tmp_path)
    if os.environ.get('S22_WRITE_FIXTURE') == '1':
        FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        FIXTURE.write_text(json.dumps(live, indent=1, ensure_ascii=False, sort_keys=True) + '\n', encoding='utf-8')
    recorded = json.loads(FIXTURE.read_text(encoding='utf-8'))
    assert set(recorded) == {'IR1', 'IR2', 'IR3', 'IR4', 'IC1', 'IC2', 'MR5', 'MR8'}
    for name in recorded:
        assert shape(recorded[name]) == shape(live[name]), name
    assert recorded['IR2']['data']['knowledge']['member_count'] == 1 and recorded['IR2']['data']['explanation_state'] == 'shown'
    assert recorded['IC1']['data']['status'] == 'recorded' and recorded['IC2']['data']['status'] == 'recorded'


def test_e92_a_promotion_with_a_published_item_has_the_recorded_item_keys(stack, tmp_path):
    m2, window = promotion_case(stack, tmp_path)
    saved = m2.promote(window['window_id'], [window['observations'][0]['observation_id']])
    recorded = json.loads(FIXTURE.read_text(encoding='utf-8'))
    item = m2.data('/promotions/' + saved['promotion_id'])['items'][0]
    assert set(item) == set(recorded['IR4']['data']['items'][0]) and item['state'] == 'published'
