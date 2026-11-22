"""Ingestion wait-code registry: the collection waits that adapters may report, defined once.

``provider_pending`` promises that resuming the checkpoint is safe.
``provider_operation_ambiguous`` blocks automatic resumption.
"""

from typing import Literal

PROVIDER_PENDING = 'provider_pending'
PROVIDER_OPERATION_AMBIGUOUS = 'provider_operation_ambiguous'

WAIT_CODES = frozenset({PROVIDER_PENDING, PROVIDER_OPERATION_AMBIGUOUS})

# The only Literal type of this set; its arguments equal WAIT_CODES.
WaitCode = Literal['provider_pending', 'provider_operation_ambiguous']
