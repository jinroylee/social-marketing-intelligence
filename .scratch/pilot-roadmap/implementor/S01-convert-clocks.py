"""Repeat the pinned S01 fixture conversions without editing production code."""

import ast
from pathlib import Path


def imports_and_marker(text, *, base=False, delta=False):
    additions = []
    tree = ast.parse(text)
    if base and 'from support.clock import BASE' not in text:
        additions.append('from support.clock import BASE')
    has_delta = any(isinstance(node, ast.ImportFrom) and node.module == 'datetime'
                    and any(alias.name == 'timedelta' for alias in node.names) for node in tree.body)
    if delta and not has_delta:
        additions.append('from datetime import timedelta')
    if '\nimport pytest\n' not in text:
        additions.append('import pytest')
    if 'pytestmark = pytest.mark.clock_sensitive' not in text:
        additions.append('\npytestmark = pytest.mark.clock_sensitive')
    if not additions:
        return text
    at = max(node.end_lineno for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom)))
    lines = text.splitlines(keepends=True)
    lines[at:at] = ['\n' + '\n'.join(additions) + '\n']
    return ''.join(lines)


for filename in ('test_supplementation', 'test_costs', 'test_live_discovery', 'test_monitoring_promotion',
                 'test_criteria_interpretation', 'test_alert_investigations', 'test_live_recent', 'test_ranked_recommendations'):
    path = Path('tests') / (filename + '.py')
    original = path.read_text()
    if 'datetime.now(timezone.utc)' in original:
        text = original.replace('datetime.now(timezone.utc)', 'BASE')
        path.write_text(imports_and_marker(text, base=True))

for filename in ('test_assistant', 'test_assistant_enrichment', 'test_semantic_alerts', 'test_cost_admission', 'test_cost_reconciliation'):
    path = Path('tests') / (filename + '.py')
    text = path.read_text()
    if filename in {'test_assistant', 'test_semantic_alerts'}:
        text = text.replace("start, end = '2020-01-01T00:00:00Z', '2100-01-01T00:00:00Z'",
                            "start, end = (BASE - timedelta(days=1)).isoformat(), (BASE + timedelta(days=1)).isoformat()")
    if filename in {'test_cost_admission', 'test_cost_reconciliation'}:
        replacements = {
            "'2026-10-02T00:00:00Z'": '(BASE - timedelta(days=26)).isoformat()',
            "'2026-11-02T00:00:00Z'": '(BASE + timedelta(days=5)).isoformat()',
            "'2000-01-01T00:00:00Z', '2000-02-01T00:00:00Z'":
                '(BASE - timedelta(days=2)).isoformat(), (BASE - timedelta(days=1)).isoformat()',
            "'2026-11-04T12:00:00Z'": '(BASE + timedelta(days=7)).isoformat()',
            "'2026-11-05T12:00:00Z'": '(BASE + timedelta(days=8)).isoformat()',
            "'2026-10-19T12:00:00Z'": '(BASE - timedelta(days=9)).isoformat()',
            "'2026-10-22T12:00:00Z'": '(BASE - timedelta(days=6)).isoformat()',
            "'2026-10-20T13:00:00Z'": '(BASE - timedelta(days=8) + timedelta(hours=1)).isoformat()',
            "'2026-11-03T00:00:00Z'": '(BASE + timedelta(days=6)).isoformat()',
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
    path.write_text(imports_and_marker(text, base=filename != 'test_assistant_enrichment', delta=filename != 'test_assistant_enrichment'))

path = Path('tests/test_costs.py')
text = path.read_text().replace("START = '2026-10-01T00:00:00+00:00'", 'START = (BASE - timedelta(days=27)).isoformat()')
text = text.replace("MEASURED = '2026-10-20T12:00:00+00:00'", 'MEASURED = (BASE - timedelta(days=8)).isoformat()')
text = text.replace('# Shared admission uses real time; every scope/ceiling in this process pins the\n# same future boundary while the historical measurement dates remain fixed.\n', '')
path.write_text(text)

for filename in ('test_criteria_interpretation', 'test_ranked_recommendations'):
    path = Path('tests') / (filename + '.py')
    text = path.read_text().replace("'2020-01-01T00:00:00Z'", '(BASE - timedelta(days=1)).isoformat()')
    text = text.replace("'2100-01-01T00:00:00Z'", '(BASE + timedelta(days=1)).isoformat()')
    path.write_text(imports_and_marker(text, base=True, delta=True))
