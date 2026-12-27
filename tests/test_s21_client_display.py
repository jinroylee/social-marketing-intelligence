"""S21 AC11: each code map of the history panel holds the codes that its owner can write, and its schema the keys of MR10 (E65, E68, E169)."""

import json
import shutil
import subprocess
from pathlib import Path

import h3_registry_scan
from s21_support import DATA_KEYS, NO_COMPARISON, POINT_KEYS, ROW_KEYS
from smi_monitoring import engagement
from smi_monitoring.alerts.codes import VOLUME_OUTCOMES
from smi_monitoring.history import MonitoringHistory, codes
from smi_monitoring.semantic.method import METHOD_VERSIONS
from smi_monitoring.semantic.shift import PRODUCT_METHOD_VERSION as SHIFT_VERSION

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'
CLIENT = 'src/smi_review/static/client/'
MODULES = [CLIENT + name for name in ('monitoring-history.mjs', 'monitoring-history-view.mjs', 'monitoring-history-display.mjs')]


def client():
    process = subprocess.run([NODE, 'tests/client/monitoring-history-maps.mjs'], cwd=ROOT, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


def test_e65_each_map_equals_its_owner_set():
    metrics = MonitoringHistory(None, None, None, None).metrics()
    keys, versions = {item['metric_key'] for item in metrics}, ({item['version'] for item in metrics} - {None}) | {engagement.PRODUCT_METHOD_VERSION, SHIFT_VERSION}
    expected = {'status': codes.HISTORY_STATUSES, 'reason': codes.HISTORY_REASONS, 'pointReason': codes.POINT_REASONS, 'comparison': codes.COMPARISON_STATES, 'metric': keys,
                'metricState': codes.METRIC_STATES, 'metricReason': {codes.METHOD_NOT_INSTALLED}, 'unit': codes.UNITS, 'version': versions, 'bound': codes.BOUNDS,
                'sampleKind': codes.SAMPLE_KINDS, 'definition': keys}
    maps = client()['maps']
    assert len(keys) == 4 and len(versions) == 4 and all(expected.values())
    assert {name: set(maps[name]) for name in expected} == {name: set(value) for name, value in expected.items()}
    # These two maps of M1 also hold the codes of its other views.
    assert VOLUME_OUTCOMES and set(maps['outcome']) >= VOLUME_OUTCOMES
    assert METHOD_VERSIONS and set(maps['methodVersion']) >= set(METHOD_VERSIONS)
    assert set(maps) == {*expected, 'outcome', 'methodVersion'}


def test_e68_the_schema_has_the_keys_of_the_answer():
    schema = {name: set(keys) for name, keys in client()['schema'].items()}
    assert schema == {'data': DATA_KEYS, 'metric': {'metric_key', 'version', 'unit', 'state', 'reason'}, 'row': ROW_KEYS, 'point': POINT_KEYS, 'comparison': set(NO_COMPARISON)}


def test_the_page_sizes_are_in_the_range_of_the_read():
    from smi_monitoring.history.store import DEFAULT_LIMIT, MAX_LIMIT
    sizes = client()['sizes']
    assert sizes == [6, 12, 24] and DEFAULT_LIMIT in sizes and max(sizes) <= MAX_LIMIT


def test_e169_the_new_modules_hold_no_literal_of_the_api_registry():
    assert set(MODULES) <= set(h3_registry_scan.client_files())
    findings = [str(finding) for finding in h3_registry_scan.client_literals()]
    assert [finding for finding in findings if any(module in finding for module in MODULES)] == []
    assert [entry for entry in h3_registry_scan.load_exceptions() if 'monitoring-history' in entry['file'] or 'smi_monitoring/history' in entry['file']] == []
