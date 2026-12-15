"""The owner codes of the conversation owner, each spelled once (S15 contract, K1 reasons).

``K1_REASONS`` of ``smi_review.conversation_reads`` lists the public ones in contract order.
"""

CONVERSATION_NOT_FOUND = 'conversation_not_found'
CONVERSATION_TURN_NOT_FOUND = 'conversation_turn_not_found'
KNOWLEDGE_ANSWER_NOT_FOUND = 'knowledge_answer_not_found'

CONVERSATION_REQUEST_CONFLICT = 'conversation_request_conflict'
CONVERSATION_HEAD_CONFLICT = 'conversation_head_conflict'
CONVERSATION_DRAFT_CONFLICT = 'conversation_draft_conflict'
CONVERSATION_DELETED = 'conversation_deleted'
CONVERSATION_EXPIRED = 'conversation_expired'
CONVERSATION_TURN_LIMIT_REACHED = 'conversation_turn_limit_reached'
CONVERSATION_TURN_CANCELLED = 'conversation_turn_cancelled'
CONVERSATION_TURN_PREPARING = 'conversation_turn_preparing'

CONVERSATION_STATE_UNREADABLE = 'conversation_state_unreadable'

INVALID_CONVERSATION_REQUEST = 'invalid_conversation_request'
INVALID_CONVERSATION_INPUT = 'invalid_conversation_input'
INVALID_CONVERSATION_TITLE = 'invalid_conversation_title'
INVALID_CONVERSATION_DRAFT = 'invalid_conversation_draft'
INVALID_CONVERSATION_HEAD = 'invalid_conversation_head'
INVALID_CONVERSATION_CURSOR = 'invalid_conversation_cursor'
DELETION_CONFIRMATION_REQUIRED = 'deletion_confirmation_required'
SYNTHETIC_EVIDENCE_EXCLUDED = 'synthetic_evidence_excluded'

CONVERSATION_PERSISTENCE_DISABLED = 'conversation_persistence_disabled'
HUMAN_ACTION_REQUIRED = 'human_action_required'

# Not public K1 reasons: the operator limit (CLI ``invalid_arguments``) and the unreadable value marker.
INVALID_EXPIRY_LIMIT = 'invalid_expiry_limit'
K1_VALUE_UNREADABLE = 'k1_value_unreadable'
