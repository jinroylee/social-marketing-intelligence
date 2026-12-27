"""S23 AC15: the volume M1 answers stay equal to the record of the ticket base (row E92).

`tests/s23_volume_record.py` builds the fixed state and records the bodies. This test records
them again and compares them with the committed base record as JSON. Only the values that AC15
names may differ: `correlation_id`, `checked_at`, `display_valid_until`, the values inside
`frontier`, and the IDs and times of the rows that MC5 creates.
"""

import json

import s23_volume_record as recorder
from test_recent_monitoring import no_external_io as recent_no_external_io

no_external_io = recent_no_external_io


def test_e92_volume_answers_equal_the_base_record(stack, tmp_path, monkeypatch):
    base = json.loads(recorder.RECORD.read_text(encoding='utf-8'))
    answers = recorder.record(stack, tmp_path, monkeypatch)
    assert recorder.comparable(answers) == recorder.comparable(base)
    # Positive controls: the record holds the bodies that the comparison must cover.
    assert answers['mc5']['data']['status'] == 'assessed'
    assert answers['mc5']['data']['outcome'] == 'significant_change'
    assert len(answers['mr7']['data']['assessments']) == 2
    assert answers['mr8_saved']['data']['limitations'] == ['baseline_missing']
    assert [row['point']['value'] for row in answers['mr10_posts']['data']['intervals']] == [1, 8, 2]


def test_e92_comparison_detects_a_changed_value():
    """A changed value outside the listed keys makes the records unequal (a mutation of the comparison)."""
    base = json.loads(recorder.RECORD.read_text(encoding='utf-8'))
    changed = json.loads(json.dumps(base))
    changed['mr8_saved']['data']['outcome'] = 'no_change'
    assert recorder.comparable(changed) != recorder.comparable(base)
    moved = json.loads(json.dumps(base))
    moved['mc5']['correlation_id'] = 'another'
    assert recorder.comparable(moved) == recorder.comparable(base)
