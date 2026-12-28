"""Response value shared by HTML, bundled assets and versioned JSON adapters."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Response:
    """Bytes and fixed HTTP metadata; every transport response receives shared guards."""

    status: int
    body: bytes = b""
    content_type: str = "text/html; charset=utf-8"
    location: str | None = None


BUNDLED_ASSETS = {'/static/review.css': ('review.css', 'text/css'),
                  **{'/static/client/' + name: ('client/' + name, 'text/javascript')
                     for name in ('api.mjs', 'catalogs.mjs', 'i18n.mjs', 'freshness.mjs', 'shell.mjs', 'entry.mjs', 'registry.mjs',
                                   'workspace.mjs', 'decisions.mjs', 'decision-ui.mjs', 'decision-text.mjs', 'decision-briefs.mjs',
                                   'decision-results.mjs', 'tasks.mjs', 'research.mjs',
                                   'conversations.mjs', 'composer.mjs', 'discovery.mjs', 'schedule-form.mjs', 'graph.mjs',
                                   'graph-state.mjs', 'graph-layout.mjs', 'graph-display.mjs', 'monitoring.mjs', 'monitoring-form.mjs',
                                   'monitoring-display.mjs', 'monitoring-history.mjs', 'monitoring-history-view.mjs',
                                   'monitoring-history-display.mjs', 'spending.mjs', 'spending-form.mjs', 'spending-display.mjs',
                                   'learning.mjs', 'learning-form.mjs', 'learning-display.mjs', 'investigation-form.mjs',
                                   'investigation.mjs', 'investigation-display.mjs',
                                   'inbox.mjs', 'inbox-form.mjs', 'inbox-display.mjs')}}


def asset_response(path: str) -> Response:
    """Serve only exact bundled assets; supplied paths never become filesystem paths."""
    name, mime = BUNDLED_ASSETS[path]
    return Response(200, (Path(__file__).parent / 'static' / name).read_bytes(), mime + '; charset=utf-8')
