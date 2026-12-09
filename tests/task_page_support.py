"""The S13 replacement of the retired task pages for the existing HTTP tests (S13-Q3).

The retired pages ``GET /tasks/{id}`` and ``GET /tasks/{id}/lineage`` were escaped HTML. Their facts
are now in TR2 and TR4 (``/api/v1/tasks/{id}`` and ``/api/v1/tasks/{id}/lineage``) and the task
screen T1 with the shared inspector renders them. ``task_page`` runs the real bundled client
(``tests/client/tasks-http.mjs``) over loopback HTTP and returns the rendered regions as escaped
markup: one ``<tag attributes>own text</tag>`` for each element in document order, every text and
attribute value escaped as the browser serializes a text node. An existing assertion on the retired
page reads this markup through the same kind of call (an HTTP read of a server URL).
"""

from __future__ import annotations

import html
import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from test_review import request

ROOT = Path(__file__).parents[1]
# A missing Node fails the test: tests/client/AGENTS.md forbids a skip of a missing prerequisite.
NODE = shutil.which('node') or 'node'
SCRIPT = ROOT / 'tests/client/tasks-http.mjs'


def markup(report: dict, region: str | None = None) -> str:
    """Serialize the elements of a ``tasks-http.mjs`` report (or of its ``region`` only) as escaped markup."""
    parts = []
    for node in report['elements'] if region is None else report['regions'][region]:
        attributes = ''.join(f' {name}="{html.escape(str(value), quote=True)}"' for name, value in node['attrs'].items())
        parts.append(f'<{node["tag"]}{attributes}>{html.escape(node["own"], quote=True)}</{node["tag"]}>')
    return '\n'.join(parts)


def screen(url: str, page: str, steps: list | tuple = ()) -> dict:
    """Run T1 and the inspector on ``page`` against the server at ``url``; return the harness report."""
    process = subprocess.run([NODE, str(SCRIPT), url, page, json.dumps(list(steps))], capture_output=True, text=True, timeout=120,
                             stdin=subprocess.DEVNULL)
    assert process.returncode == 0, process.stdout + process.stderr
    return json.loads(process.stdout.strip().splitlines()[-1].removeprefix('REPORT '))


def task_page(url: str, page: str, *, region: str | None = None) -> tuple[int, dict, str]:
    """Open the T1 screen URL ``page`` as a person does: ``(status, headers, markup)``.

    ``page`` is ``/tasks/{id}``, optionally with the inspector query ``lineage={id}`` and
    ``synthetic=true`` (the retired ``include_synthetic=yes``). ``status`` and ``headers`` are those of
    the read that the screen makes: TR2, or TR4 when ``lineage`` is in the query. A 200 read gives the
    T1 and inspector markup; another status gives the raw JSON error body. ``region``
    (``data-tasks`` or ``data-evidence-inspector``) keeps only the markup of that region: the
    inspector region holds what the retired lineage page showed of the publications.
    """
    parts = urlsplit(page)
    task_id = parts.path.removeprefix('/tasks/')
    query = parse_qs(parts.query)
    path = f'/api/v1/tasks/{task_id}'
    if 'lineage' in query:
        path = f'/api/v1/tasks/{query["lineage"][0]}/lineage?synthetic={query.get("synthetic", ["false"])[0]}'
    status, headers, body = request(url, path=path)
    if status != 200:
        return status, headers, body
    return status, headers, markup(screen(url, page), region)
