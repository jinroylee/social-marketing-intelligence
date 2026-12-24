"""S26 test support: the S1 routes of a real ``ReviewApp`` over real PostgreSQL (no stub of the cost owner).

``S1(db, ...)`` builds the application with the trusted definitions and the spending operator flag; ``get`` and ``post``
send one request through the real router (CSRF, Origin-free in-process transport, body parse) and return the status and
the decoded envelope.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import uuid
from pathlib import Path

from psycopg import sql

from smi_costs import CostScope
from smi_review.app import ReviewApp

from s26_ledger import END, SCOPES, START

MODEL = CostScope('model-usd', 'synthetic-local', 'model-meter', 'metered', 'USD', START, END, unit='request',
                  rate_version='synthetic-v1', unit_rate='0.125')
DEFINITIONS = (('MODEL', MODEL), ('fixture', SCOPES['fixture-oct']))


def digest(scope: CostScope) -> str:
    """The definition digest, computed here by its rule (not by the code under test)."""
    return hashlib.sha256(json.dumps(scope.document(), sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def body(definition: str, definition_digest: str, request_id: str | None = None) -> dict:
    return {'request_id': request_id or str(uuid.uuid4()), 'payload': {'definition': definition, 'definition_digest': definition_digest}}


class S1:
    """One application with its S1 routes."""

    def __init__(self, db, *, operator: bool = True, definitions=DEFINITIONS, actor_id: str = 'local-marketer'):
        self.db = db
        self.app = ReviewApp(db, actor_id, spending_operator=operator, cost_scopes=tuple(definitions))

    def send(self, method: str, path: str, raw: bytes = b'', csrf=None) -> tuple[int, dict]:
        tokens = (self.app.csrf,) if csrf is None else csrf
        response = self.app.api.handle(method, '/api/v1' + path, body=raw, csrf_tokens=tokens)
        return response.status, json.loads(response.body)

    def get(self, path: str) -> tuple[int, dict]:
        return self.send('GET', path)

    def post(self, document, csrf=None) -> tuple[int, dict]:
        raw = document if isinstance(document, bytes) else json.dumps(document).encode()
        return self.send('POST', '/spending/scopes', raw, csrf)

    def configure(self, definition: str = 'MODEL', scope: CostScope = MODEL, request_id: str | None = None) -> tuple[int, dict]:
        return self.post(body(definition, digest(scope), request_id))


def rows(db, table: str) -> list[dict]:
    """Every row of one cost table as server JSON text (no driver decoding of a damaged value), for byte-identity checks.

    Each item has ``request_id`` or ``scope_id`` when the table has it, and ``text``, the row as PostgreSQL JSON text.
    """
    with db.connect() as connection:
        found = connection.execute(sql.SQL("SELECT row_to_json(t)::text AS text, to_jsonb(t) ->> 'request_id' AS request_id, "
                                           "to_jsonb(t) ->> 'scope_id' AS scope_id, to_jsonb(t) ->> 'operator_id' AS operator_id "
                                           'FROM {} t ORDER BY 1').format(sql.Identifier(table))).fetchall()
    return [dict(row) for row in found]


def reason(envelope: dict):
    return envelope['error'].get('reason', 'absent')


ROOT = Path(__file__).parents[1]
NODE = shutil.which('node') or 'node'


def render(view: str, identifier: str | None, routes: dict, locale: str = 'en') -> dict:
    """One S1 view rendered by the real client module from real response bodies (``tests/client/spending-render.mjs``).

    ``routes`` maps each path after ``/api/v1`` to its envelope. The result has ``title``, ``text`` (each element text),
    ``notes``, ``fields``, ``rows`` (``[key, value text]``), ``links`` (``[href, text]``) and ``reads``.
    """
    process = subprocess.run([NODE, 'tests/client/spending-render.mjs'], cwd=ROOT, capture_output=True, text=True, timeout=60,
                             input=json.dumps({'view': view, 'id': identifier, 'locale': locale, 'routes': routes}))
    assert process.returncode == 0, process.stderr[-2000:]
    return json.loads(process.stdout)


def api_get(url: str, path: str) -> tuple[int, dict]:
    """One S1 read over the real HTTP server: the status and the decoded envelope."""
    from test_review import request

    status, _, text = request(url, path='/api/v1' + path)
    return status, json.loads(text)
