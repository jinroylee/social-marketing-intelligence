"""The AC3 map from a campaign or task owner code to a fixed API error with a closed ``reason``.

Each S12 error carries ``error.reason``: a code of ``REASONS`` or null. The error code
registry does not change; only the reason names the owner refusal.
"""

from __future__ import annotations

from smi_ingestion.evidence import EvidenceError

from ..api import codes as api_codes
from ..api.contracts import ApiFault

NOT_FOUND_REASONS = ('brief_brand_not_found', 'campaign_not_found', 'campaign_brief_not_found', 'criteria_interpretation_not_found',
                     'comparison_not_found', 'shortlist_not_found', 'ranking_assessment_not_found',
                     'campaign_discovery_completion_not_found', 'campaign_regeneration_not_found', 'completion_event_not_found')
CONFLICT_REASONS = ('brief_version_conflict', 'shortlist_version_conflict', 'campaign_request_conflict',
                    'criteria_interpretation_request_conflict', 'comparison_request_conflict', 'shortlist_request_conflict',
                    'ranking_request_conflict', 'campaign_regeneration_request_conflict', 'campaign_regeneration_unavailable',
                    'comparison_support_changed')
RESUME_REASONS = ('ranking_in_progress_or_uncertain',)
# Brief bounds that the API checks before an owner call (AC8) and the owner's own brief codes.
BRIEF_REASONS = ('invalid_brief', 'invalid_brief.catalog_id', 'invalid_brief.brand_id', 'invalid_brief.objective',
                 'invalid_brief.target_market', 'invalid_brief.product_ids', 'invalid_brief.platforms', 'invalid_brief.criteria',
                 'invalid_brief.criterion', 'invalid_brief.criterion_id', 'invalid_brief.criterion_label',
                 'invalid_brief.criterion_kind', 'invalid_brief.criterion_value', 'invalid_brief.criterion_policy',
                 'invalid_brief.known_accounts', 'invalid_brief.known_account', 'invalid_brief.known_account_platform',
                 'invalid_brief.known_account_namespace', 'invalid_brief.known_account_kind', 'invalid_brief.known_account_native_id',
                 'invalid_brief.context', 'invalid_brief.original_input', 'invalid_brief.window_order', 'invalid_brief_window')
INVALID_REASONS = (*BRIEF_REASONS, 'invalid_campaign_request_id', 'invalid_expected_brief_version', 'invalid_shortlist_version',
                   'invalid_selection', 'invalid_selection_support', 'invalid_selection_unknowns', 'invalid_selection_order',
                   'invalid_recommendation_method', 'invalid_regeneration_request_id', 'invalid_interpretation_cursor', 'invalid_comparison_cursor',
                   'brief_window_requires_timezone', 'brief_product_scope_invalid', 'duplicate_brief_criterion',
                   'duplicate_known_account', 'duplicate_selected_account', 'selection_not_in_comparison',
                   'selection_reason_or_support_unavailable', 'selection_requires_relevance_support',
                   'selection_unknowns_not_acknowledged', 'selection_requirement_not_met', 'selection_support_not_permitted',
                   'criteria_interpretation_not_executable', 'human_review_acknowledgement_required')
CONFIGURATION_REASONS = ('human_action_required', 'automation_action_required', 'campaign_task_authority_required')
# The finite reason list of every S12 error; the client reason map has one key for each.
REASONS = (*NOT_FOUND_REASONS, *CONFLICT_REASONS, *RESUME_REASONS, *INVALID_REASONS, *CONFIGURATION_REASONS)
HEAD_CONFLICTS = {'brief_version_conflict': 'brief_version', 'shortlist_version_conflict': 'shortlist_version'}


def invalid(reason: str | None = None) -> ApiFault:
    """400 ``invalid_request`` with a closed reason, or null for a malformed envelope, path or query."""
    return ApiFault(detail={'reason': reason})


def campaign_fault(error: EvidenceError) -> ApiFault:
    """Map one owner code by the AC3 table; the reason is always a code of ``REASONS`` or null.

    A code that ends in ``not_found`` is 404 ``not_found``, with reason null when it is
    not in ``NOT_FOUND_REASONS``. Any other code outside the lists is 503 ``unavailable``
    with reason null.
    """
    code = error.code
    if code.endswith('not_found'):
        # Every not-found code is 404; only a listed code is the reason (S12-R1-C9).
        return ApiFault(api_codes.NOT_FOUND, 404, api_codes.RETRY_SAME_READ, detail={'reason': code if code in NOT_FOUND_REASONS else None})
    if code in CONFLICT_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST, detail={'reason': code})
    if code in RESUME_REASONS:
        return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_EXACT_LOCAL_RESUME, detail={'reason': code})
    if code.startswith('invalid_') or code in INVALID_REASONS:
        return invalid(code if code in INVALID_REASONS else None)
    if code in CONFIGURATION_REASONS:
        return ApiFault(api_codes.CONFIGURATION_REQUIRED, 503, api_codes.RETRY_CONFIGURATION_REQUIRED, detail={'reason': code})
    return unavailable()


def unavailable() -> ApiFault:
    """503 ``unavailable`` with reason null: a database error or an unlisted owner code."""
    return ApiFault(api_codes.UNAVAILABLE, 503, api_codes.RETRY_SAME_READ, detail={'reason': None})


def head_conflict(code: str, expected: int, current: int) -> ApiFault:
    """409 head conflict; both heads are the integers of the head that ``code`` names."""
    return ApiFault(api_codes.CONFLICT, 409, api_codes.RETRY_NEW_HUMAN_REQUEST,
                    detail={'reason': code, 'expected_head': expected, 'current_head': current})
