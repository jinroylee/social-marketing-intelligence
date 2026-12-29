"""Record what the code before M2 stores and shows for the five model features with a file that names no model variable.

Run it with the source of the ticket base in front of the current source, through the database wrapper:

    git archive 5510b8e7 src | tar -x -C DIRECTORY
    PYTHONPATH=DIRECTORY/src python -m pytest -p no:cacheprovider tests/fixtures/m2/make_base.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))

from conftest import *  # noqa: E402, F403
from m2_support import EndpointConnection, Features, file_f  # noqa: E402
from smi_campaigns.responses import ResponsesRoute  # noqa: E402


def test_record(stack, tmp_path):
    assert not hasattr(ResponsesRoute, 'configuration'), 'This is not the source of the ticket base'
    features = Features(stack, tmp_path)
    found = features.record(features.app(file_f(features.db), EndpointConnection(features.answer)))
    (HERE / 'base-features.json').write_text(json.dumps(found, indent=1, sort_keys=True) + '\n')
