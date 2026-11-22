"""Version-1 API error vocabulary: error codes, retry kinds and next actions, defined once.

The browser client reads the same values from the generated
``static/client/registry.mjs`` (``tools/generate_client_registry.py``).
"""

INVALID_REQUEST = 'invalid_request'
NOT_FOUND = 'not_found'
CSRF_REQUIRED = 'csrf_required'
UNAVAILABLE = 'unavailable'
CONFLICT = 'conflict'
CONFIGURATION_REQUIRED = 'configuration_required'
RESPONSE_TOO_LARGE = 'response_too_large'

RETRY_SAME_READ = 'same-read'
RETRY_EXACT_LOCAL_RESUME = 'exact-local-resume'
RETRY_NEW_HUMAN_REQUEST = 'new-human-request'
RETRY_OPERATOR_RECONCILIATION = 'operator-reconciliation'
RETRY_CONFIGURATION_REQUIRED = 'configuration-required'
RETRY_UNKNOWN_EXTERNAL_RESPONSE = 'unknown-external-response'

NEXT_RETRY_READ = 'retry-read'
NEXT_RESUME_LOCAL = 'resume-local'
NEXT_NEW_REQUEST = 'new-request'
NEXT_RECONCILE = 'reconcile'
NEXT_CONFIGURE = 'configure'
NEXT_INSPECT = 'inspect'

# Tuples keep the client's published order; the frozensets are the registry sets.
ERROR_CODE_ORDER = (INVALID_REQUEST, NOT_FOUND, CSRF_REQUIRED, UNAVAILABLE, CONFLICT,
                    CONFIGURATION_REQUIRED, RESPONSE_TOO_LARGE)
RETRY_KIND_ORDER = (RETRY_SAME_READ, RETRY_EXACT_LOCAL_RESUME, RETRY_NEW_HUMAN_REQUEST,
                    RETRY_OPERATOR_RECONCILIATION, RETRY_CONFIGURATION_REQUIRED, RETRY_UNKNOWN_EXTERNAL_RESPONSE)
ERROR_CODES = frozenset(ERROR_CODE_ORDER)
RETRY_KINDS = frozenset(RETRY_KIND_ORDER)
NEXT_ACTION = {RETRY_SAME_READ: NEXT_RETRY_READ, RETRY_EXACT_LOCAL_RESUME: NEXT_RESUME_LOCAL,
               RETRY_NEW_HUMAN_REQUEST: NEXT_NEW_REQUEST, RETRY_OPERATOR_RECONCILIATION: NEXT_RECONCILE,
               RETRY_CONFIGURATION_REQUIRED: NEXT_CONFIGURE, RETRY_UNKNOWN_EXTERNAL_RESPONSE: NEXT_INSPECT}
NEXT_ACTIONS = frozenset(NEXT_ACTION.values())
