"""S22 sign-off: facts of the retired pages that existing tests asserted on the server HTML and that the M2 views now show.

The edited tests of the S22 contract table (entries 4, 7, 11) read these values from IR2 and MR5 as data. These tests prove the same
facts in the views: a source value with markup characters shows as text, and the uncertainty text denies a cause.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'


@pytest.fixture(scope='module')
def shown():
    process = subprocess.run([NODE, 'tests/client/investigation-lost-checks.mjs'], cwd=ROOT, capture_output=True, text=True, timeout=60,
                             stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout)


def test_the_investigation_view_shows_a_native_id_with_markup_as_text(shown):
    """Entry 4 (`test_alert_investigations.py`): the old saved page showed `cushion-&lt;unsafe&gt;` and never `cushion-<unsafe>` as markup."""
    assert [text for text in shown['investigation']['texts'] if 'unsafe' in text] == ['cushion-<unsafe>']
    assert 'UNSAFE' not in shown['investigation']['tags']


def test_the_window_view_shows_a_capture_text_with_markup_as_text(shown):
    """Entries 7 and 11 (`test_quantitative_alerts.py`, `test_recent_monitoring.py`): the old window page showed `A cushion &lt;sample&gt;`."""
    assert shown['window']['captures'] == shown['window']['recorded'] == ['A cushion <sample>'] * 4
    assert 'SAMPLE' not in shown['window']['tags']


def test_the_uncertainty_text_denies_a_cause_in_both_languages(shown):
    """Entry 4: the old saved page said that co-occurrence establishes no causation (`'causation' in page`)."""
    assert 'It does not prove a cause of the alert' in shown['uncertainty']['en']
    assert '알림의 원인' in shown['uncertainty']['ko'] and shown['uncertainty']['ko'].endswith('증명하지 않습니다.')
