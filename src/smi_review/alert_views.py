"""Escaped configured sample comparisons and governed original alert support."""

import json

from . import recent_views
from .views import e


def detail(record):
    """Render numbers only when the alert owner makes current comparison available."""
    content = '<p><a href="/monitoring/assessments">← Assessment history</a> · <a href="/inbox">Inbox</a></p><h1>Quantitative X assessment</h1>'
    content += f'<p>Historical outcome: {e(record["outcome"])} · current support: {e(record["current_support"])}</p>'
    if record['comparison']:
        comparison = record['comparison']
        bound = 'at least ' if comparison.get('detection_count_bound') == 'lower_bound' else ''
        content += (f'<p>Scoped sample: {comparison["baseline_posts"]} → {bound}{comparison["detection_posts"]} distinct X posts; '
                    f'increase {bound}{comparison["increase_posts"]}; ratio {bound}{comparison["ratio"]}.</p>')
    else:
        content += '<p>No current quantitative claim. Evidence or comparison is unavailable or insufficient.</p>'
    content += '<p>Limitations: ' + e(', '.join(record['limitations']) or 'None for this configured sample comparison') + '</p>'
    content += '<pre>' + e(json.dumps(record['method'], indent=2)) + '</pre>'
    content += f'<p>Recorded by {e(record["recorded_by"])} ({e(record["actor_kind"])}) at {e(record["recorded_at"])}.</p>'
    if record['alert_id']:
        content += f'<p>Retained alert: <a href="/monitoring/alerts/{e(record["alert_id"])}">{e(record["alert_id"])}</a> · local notification {e(record["notification_id"])}</p>'
    for name, window in record['windows'].items():
        content += f'<h2>{e(name.title())} window</h2>'
        content += recent_views.window(window) if window else '<p>Baseline missing.</p>'
    return content
