"""Shift registry: the versions, codes and owner sets of `smi_monitoring.semantic.shift` (S24 AC15).

The method reuses the installed controversy statuses (`CONTROVERSY_STATUSES`) and stored reasons
(`CONTROVERSY_REASONS`), the installed semantic refusals and the pair limitations of the shared
comparability rule of the volume owner. This module defines only the new strings and takes each
reused string from its owner registry. The two version literals live in `semantic/codes.py`.
Constants are plain `str` values; an ordered set is a tuple, another set a `frozenset`. A stored
value never changes.
"""

from smi_monitoring.alerts import codes as volume_codes
from smi_monitoring.recent import codes as recent_codes
from smi_monitoring.semantic import codes as semantic_codes

# Versions (AC1, Definitions). An omitted `method_version` gives V1; the product passes LIVE_PAGE.
V1 = semantic_codes.SHIFT_METHOD_VERSION
LIVE_PAGE = semantic_codes.SHIFT_LIVE_PAGE_VERSION
METHOD_VERSIONS = (V1, LIVE_PAGE)
PRODUCT_METHOD_VERSION = LIVE_PAGE

# The pinned parts of the method document (AC7).
METHOD_NAME = 'coded_negative_share_shift'
VOCABULARY = 'post-attitude-codes-v1'
SCHEMA_VERSION = 'post-attitude-coding-v1'
PROMPT_VERSION = 'post-attitude-prompt-v1'
VALIDATOR_VERSION = 'shift-output-validator-v1'

# Outcomes (Definitions). `not_assessable` is the installed outcome of the semantic owner.
POSSIBLE_SEMANTIC_SHIFT = 'possible_semantic_shift'
NO_SHIFT_SIGNAL = 'no_shift_signal'
SNAPSHOT_ONLY = 'snapshot_only'
NOT_ASSESSABLE = semantic_codes.NOT_ASSESSABLE
SHIFT_OUTCOMES = frozenset({POSSIBLE_SEMANTIC_SHIFT, NO_SHIFT_SIGNAL, SNAPSHOT_ONLY, NOT_ASSESSABLE})

# The attitude to the literal topic (vocabulary `post-attitude-codes-v1`); the order is that of the output schema.
NEGATIVE = 'negative'
POSITIVE = 'positive'
NEUTRAL = 'neutral'
AMBIGUOUS = 'ambiguous'
UNRESOLVED = 'unresolved'
ATTITUDE_CODES = (NEGATIVE, POSITIVE, NEUTRAL, AMBIGUOUS, UNRESOLVED)
RESOLVED_CODES = (NEGATIVE, POSITIVE, NEUTRAL)
# The codes that need an exact span and quote.
SPAN_CODES = (NEGATIVE, POSITIVE, AMBIGUOUS)

# The provisional language of one capture (a closed set); the order is that of the output schema.
POST_LANGUAGES = ('ko', 'ja', 'en', 'other', 'undetermined')

# The validator codes of AC6, in the order of the checks.
CODING_OUTPUT_BOUNDS_INVALID = 'coding_output_bounds_invalid'
CODING_MEMBER_UNKNOWN = 'coding_member_unknown'
CODING_MEMBER_MISSING = 'coding_member_missing'
CODING_POST_CONFLICT = 'coding_post_conflict'
CODING_SPAN_INVALID = 'coding_span_invalid'
VALIDATOR_CODES = (CODING_OUTPUT_BOUNDS_INVALID, CODING_MEMBER_UNKNOWN, CODING_MEMBER_MISSING, CODING_POST_CONFLICT, CODING_SPAN_INVALID)

# The checks of the stored validation (AC6) and their states. `baseline` is the check of the owner.
VALIDATION_CHECKS = ('bounds', 'membership', 'coverage', 'spans', 'baseline')
OUTPUT_CHECKS = VALIDATION_CHECKS[:4]
PASSED = 'passed'
FAILED = 'failed'
NOT_RUN = 'not_run'
CHECK_STATES = (PASSED, FAILED, NOT_RUN)

# The result limitations of AC7 and the limitations of the method itself, on every assessment.
CODED_SAMPLE_BELOW_MINIMUM = 'coded_sample_below_minimum'
CODING_UNRESOLVED_LIMIT_EXCEEDED = 'coding_unresolved_limit_exceeded'
LANGUAGE_MIX_INCOMPARABLE = 'language_mix_incomparable'
RESULT_LIMITATIONS = frozenset({CODED_SAMPLE_BELOW_MINIMUM, CODING_UNRESOLVED_LIMIT_EXCEEDED, LANGUAGE_MIX_INCOMPARABLE})
METHOD_LIMITATIONS = (
    'provisional_automated_interpretation', 'semantic_entailment_not_verified', 'not_complete_market_coverage',
    'source_claims_not_independent_verification', 'language_and_usefulness_not_human_validated')
# The window and pair limitations of AC4, with their installed meaning.
WINDOW_LIMITATIONS = frozenset({
    semantic_codes.SOURCE_SUPPORT_UNAVAILABLE, semantic_codes.COLLECTION_INCOMPLETE, semantic_codes.NO_RECENT_TEXT,
    semantic_codes.MODEL_INPUT_CAPTURE_LIMIT_EXCEEDED, semantic_codes.COLLECTION_SATURATED})
PAIR_LIMITATIONS = frozenset({
    volume_codes.BASELINE_MISSING, volume_codes.NATIVE_PUBLICATION_INCOMPARABLE, volume_codes.TOPIC_INCOMPARABLE,
    volume_codes.WINDOWS_INCOMPARABLE, *volume_codes.CONFIGURATION_INCOMPARABLE.values(),
    *volume_codes.ACQUISITION_INCOMPARABLE.values(), *volume_codes.ACQUISITION_UNRECORDED.values()})
# Each code that the stored or the read `limitations` can hold.
SHIFT_LIMITATIONS = frozenset({
    *METHOD_LIMITATIONS, *RESULT_LIMITATIONS, *VALIDATOR_CODES, *WINDOW_LIMITATIONS, *PAIR_LIMITATIONS,
    semantic_codes.SEMANTIC_INPUT_SUPPORT_UNAVAILABLE, semantic_codes.METHOD_VERSION_UNSUPPORTED})

# The states of `comparison.state` (AC7) and the directions of the change rule.
NOT_ASSESSED = 'not_assessed'
ASSESSED = 'assessed'
WITHHELD = 'withheld'
SHIFT_STATES = (NOT_ASSESSED, ASSESSED, NOT_ASSESSABLE, WITHHELD)
INCREASE = 'increase'
DECREASE = 'decrease'
NONE = 'none'
SHIFT_DIRECTIONS = (INCREASE, DECREASE, NONE)

# The two window roles of a judgment and of the windows of a result.
BASELINE = 'baseline'
DETECTION = 'detection'
WINDOW_ROLES = (BASELINE, DETECTION)

# Refusals. The one new M1 reason is `semantic_shift_definition_unconfigured`; the others are installed codes.
SEMANTIC_SHIFT_DEFINITION_UNCONFIGURED = 'semantic_shift_definition_unconfigured'
INVALID_SEMANTIC_SHIFT_DEFINITION = 'invalid_semantic_shift_definition'
UNSUPPORTED_SEMANTIC_SHIFT_METHOD_VERSION = 'unsupported_semantic_shift_method_version'
SHIFT_CODES = frozenset({
    SEMANTIC_SHIFT_DEFINITION_UNCONFIGURED, INVALID_SEMANTIC_SHIFT_DEFINITION, UNSUPPORTED_SEMANTIC_SHIFT_METHOD_VERSION,
    recent_codes.MONITORING_OPERATOR_REQUIRED, recent_codes.MONITORING_WINDOW_NOT_FOUND,
    semantic_codes.INVALID_SEMANTIC_REQUEST, semantic_codes.INVALID_MONITORING_WINDOW_ID, semantic_codes.SEMANTIC_REQUEST_CONFLICT,
    semantic_codes.MONITORING_SEMANTIC_ASSESSMENT_LIMIT, semantic_codes.MONITORING_SEMANTIC_REQUEST_LIMIT,
    semantic_codes.MONITORING_SEMANTIC_ASSESSMENT_NOT_FOUND, semantic_codes.MONITORING_SEMANTIC_ALERT_NOT_FOUND,
    semantic_codes.MODEL_ROUTE_UNAVAILABLE, semantic_codes.MODEL_CREDENTIAL_UNAVAILABLE,
    semantic_codes.MODEL_TRANSPORT_CLASSIFICATION_MISMATCH, semantic_codes.MODEL_LIVE_DISABLED})
