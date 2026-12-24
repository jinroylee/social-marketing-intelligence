"""S20 review round 1: the runtime takes the volume refusal codes from the registry of the alert owner (S20-R1 C7)."""

import ast
from pathlib import Path

from smi_monitoring.alerts import codes as volume_codes
from smi_runtime import codes as runtime_codes

ROOT = Path(__file__).parents[1]


def test_runtime_alert_refusals_come_from_the_volume_registry():
    refusals = {'detection_request_conflict', 'monitoring_assessment_limit', 'monitoring_detection_request_limit', 'invalid_detection_request',
                'invalid_monitoring_window_id', 'monitoring_assessment_not_found', 'volume_threshold_unconfigured'}
    assert refusals == runtime_codes.ALERT_DETECT_REFUSAL_CODES and refusals <= volume_codes.VOLUME_CODES
    assert 'volume_threshold_unconfigured' in runtime_codes.OWNER_REFUSAL_CODES and refusals <= runtime_codes.STORED_REASONS
    # The alert owner defines each code; the runtime registry repeats none of them as a literal.
    source = (ROOT / 'src/smi_runtime/codes.py').read_text(encoding='utf-8')
    literals = {node.value for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    assert literals & volume_codes.VOLUME_CODES == set()
    assert 'the alert owner has no registry module' not in source
