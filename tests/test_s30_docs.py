"""S30 rows E148 and E103: the documents state the preview cut and the conflict recovery as the product does them."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[1] / 'docs'
CUT = '`original_text`, `translation`, `error` and `correction` above 2,000 code points'


@pytest.mark.parametrize('name', ['adr/0027-p1-packet-preview-without-browser-review-records.md', 'user-guide.md', 'evaluation.md'])
def test_e148_the_preview_cut_names_its_four_fields(name):
    text = (DOCS / name).read_text(encoding='utf-8')
    assert CUT in text
    assert not re.search(r'(?i)\ba text above 2,000 code points', text)


def test_e103_the_conflict_recovery_discards_before_the_new_save():
    steps = re.findall(r'(?m)^7\. If the status shows a conflict.*$', (DOCS / 'user-guide.md').read_text(encoding='utf-8'))
    assert len(steps) == 1 and 'Read the current history, then save again' not in steps[0]
    parts = [steps[0].find(part) for part in ('Copy the text', 'select **Discard**', 'read the campaign again', 'Write the text again', 'then save')]
    assert -1 not in parts and parts == sorted(parts)
    assert 'removes the drafts of both forms' in steps[0]
