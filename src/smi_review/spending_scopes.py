"""The S1 scope selection: one path for the operator command ``configure-cost-scope`` and the S1 command SC1.

This module holds no SQL and imports no configuration parser or CLI adapter, so ``ReviewApp`` can call it:
the review application must not import a configuration parser (import contract I10). ``configuration.operator`` names
``apply_cost_definition`` and ``CostDefinitionRefusal`` for the CLI.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from smi_costs import CostScope
from smi_costs.ledger import is_unreadable

COST_DEFINITION_NOT_FOUND = 'cost_definition_not_found'
COST_DEFINITION_CHANGED = 'cost_definition_changed'
COST_SCOPE_REQUEST_CONFLICT = 'cost_scope_request_conflict'


def canonical(value: Any) -> bytes:
    """The canonical JSON of ``value`` in UTF-8."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def definition_digest(scope: CostScope) -> str:
    """The lowercase hex SHA-256 of the canonical JSON of ``scope.document()``."""
    return hashlib.sha256(canonical(scope.document())).hexdigest()


class CostDefinitionRefusal(Exception):
    """A refusal of the scope selection: a reason code and, for a changed definition, its current digest."""

    def __init__(self, reason: str, current_digest: str | None = None):
        super().__init__(reason)
        self.reason, self.current_digest = reason, current_digest


def apply_cost_definition(config, costs, actor, definition: str, request: tuple[str, str, str] | None = None) -> dict:
    """Apply one named trusted cost definition.

    ``config`` has ``cost_scopes`` (the ``(NAME, CostScope)`` pairs of the trusted file) or is those pairs. Without
    ``request`` (the CLI) it calls ``configure_scope`` as at the base and returns ``{'status': 'configured'}``; a missing
    name raises ``CostDefinitionRefusal('cost_definition_not_found')``, which the CLI prints as before. With ``request``
    ``(owner request ID, request digest, definition digest)`` it checks, in this order, the saved claim of the request ID
    (an equal request digest gives ``duplicate``; another digest, or a claim that cannot be read, raises
    ``cost_scope_request_conflict`` and writes nothing), the definition name, the definition digest, then calls
    ``configure_scope_request``. The result is the receipt ``{status, definition, scope_id, definition_digest, recorded_at}``.
    Owner errors (``EvidenceError``, database errors) pass through.
    """
    definitions = dict(getattr(config, 'cost_scopes', config))
    if request is None:
        scope = definitions.get(definition)
        if scope is None:
            raise CostDefinitionRefusal(COST_DEFINITION_NOT_FOUND)
        costs.configure_scope(scope, actor)
        return {'status': 'configured'}
    owner_id, request_digest, sent_digest = request
    saved = costs.scope_request(owner_id, actor)
    if saved is not None:
        return _replayed(saved, request_digest)
    scope = definitions.get(definition)
    if scope is None:
        raise CostDefinitionRefusal(COST_DEFINITION_NOT_FOUND)
    current = definition_digest(scope)
    if sent_digest != current:
        raise CostDefinitionRefusal(COST_DEFINITION_CHANGED, current)
    result = costs.configure_scope_request(scope, actor, request_id=owner_id, request_digest=request_digest,
                                           definition=definition, definition_digest=current)
    if result['outcome'] == 'held':
        return _replayed(result['claim'], request_digest)
    return _receipt(result['outcome'], result['claim'])


def _replayed(claim, request_digest: str) -> dict:
    if is_unreadable(claim) or claim['request_digest'] != request_digest:
        raise CostDefinitionRefusal(COST_SCOPE_REQUEST_CONFLICT)
    return _receipt('duplicate', claim)


def _receipt(status: str, claim: dict) -> dict:
    return {'status': status, 'definition': claim['definition'], 'scope_id': claim['scope_id'],
            'definition_digest': claim['definition_digest'], 'recorded_at': claim['recorded_at']}
