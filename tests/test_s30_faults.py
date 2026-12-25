"""S30 adapter units: the P1 reason table, the owner code map (E132, E199) and the route registration (AC3-AC13).

The expected table below is a literal copy of the contract "P1 reasons" table, so the test does not read the values
that the code under test computes.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import cast

import pytest
from psycopg import errors

from smi_campaigns.planning import CampaignPlanning
from smi_ingestion.evidence import EvidenceError
from smi_review.api import codes as api_codes
from smi_review.api.contracts import ApiFault
from smi_review.decisions import reply
from smi_review.learning_reads import P1_REASONS, SHAPES, LearningReads, owner_call, p1_fault
from smi_review.quality import OperationalReviews

from s30_support import HUMAN

ROOT = Path(__file__).parents[1]
NOT_FOUND, CONFLICT, INVALID, CONFIG = (404, 'not_found', 'same-read'), (409, 'conflict', 'new-human-request'), \
    (400, 'invalid_request', 'new-human-request'), (503, 'configuration_required', 'configuration-required')
RECONCILE = (409, 'conflict', 'operator-reconciliation')
# The contract table, in its order: reason -> (HTTP, code, retry kind).
TABLE = {
    'campaign_not_found': NOT_FOUND, 'campaign_brief_not_found': NOT_FOUND, 'shortlist_not_found': NOT_FOUND,
    'operational_review_not_found': NOT_FOUND, 'knowledge_answer_not_found': NOT_FOUND, 'monitoring_semantic_alert_not_found': NOT_FOUND,
    'planning_request_conflict': CONFLICT, 'learning_request_conflict': CONFLICT, 'review_request_conflict': CONFLICT,
    'measurement_plan_version_conflict': CONFLICT, 'decision_note_version_conflict': CONFLICT, 'brief_version_conflict': CONFLICT,
    'planning_reference_mismatch': CONFLICT, 'decision_note_support_unavailable': CONFLICT, 'review_support_unavailable': CONFLICT,
    'review_requires_current_kb_recommendation': CONFLICT, 'review_result_support_unavailable_or_empty': CONFLICT,
    'learning_state_unreadable': RECONCILE, 'operational_review_packet_limit': RECONCILE,
    'measurement_product_scope_invalid': INVALID, 'measurement_plan_requires_gaps': INVALID, 'invalid_measurement_plan': INVALID,
    'invalid_decision_note': INVALID, 'invalid_decision_note_support': INVALID, 'invalid_learning_payload': INVALID,
    'invalid_learning_cursor': INVALID, 'synthetic_evidence_excluded': NOT_FOUND, 'human_action_required': CONFIG,
}
# Owner codes that name another reason.
RENAMED = {'planning_state_unreadable': 'learning_state_unreadable', 'operational_review_state_unreadable': 'learning_state_unreadable'}


def answer(fault: ApiFault) -> tuple:
    return fault.status, fault.code, fault.retry_kind, fault.detail['reason']


def test_e130_reason_tuple_is_the_contract_table_in_order():
    assert tuple(TABLE) == P1_REASONS
    assert {retry for _, _, retry in TABLE.values()} <= set(api_codes.RETRY_KINDS)


@pytest.mark.parametrize('code', list(TABLE))
def test_each_reason_maps_by_the_table(code):
    for post in (False, True):
        status, error_code, retry = TABLE[code]
        assert answer(p1_fault(code, post=post)) == (status, error_code, retry, code)


@pytest.mark.parametrize(('code', 'expected'), [
    ('campaign_brief_not_found', (*NOT_FOUND, 'campaign_brief_not_found')),
    ('measurement_plan_requires_gaps', (*INVALID, 'measurement_plan_requires_gaps')),
    ('invalid_measurement_plan.objective', (*INVALID, 'invalid_measurement_plan')),
    ('invalid_decision_note', (*INVALID, 'invalid_decision_note')),
])
def test_e199_safety_codes_from_a_stub_owner(code, expected):
    def owner(*args, **options):
        raise EvidenceError(code)
    with pytest.raises(ApiFault) as raised:
        owner_call(owner, post=True)
    assert answer(raised.value) == expected


def test_unlisted_codes_and_database_failures_are_503_reason_null():
    for code in ('record_not_found', 'invalid_other', 'something_else', 'knowledge_catalog_not_found'):
        assert answer(p1_fault(code, post=False)) == (503, 'unavailable', 'same-read', None)
        assert answer(p1_fault(code, post=True)) == (503, 'unavailable', 'unknown-external-response', None)
    for failure in (errors.UndefinedTable('missing'), errors.OperationalError('down')):
        def owner(*args, failure=failure, **options):
            raise failure
        with pytest.raises(ApiFault) as raised:
            owner_call(owner)
        assert answer(raised.value) == (503, 'unavailable', 'same-read', None)


SOURCES = {
    'src/smi_campaigns/planning/store.py': None, 'src/smi_review/quality/store.py': None, 'src/smi_review/quality/records.py': None,
    'src/smi_campaigns/store.py': ('    def shortlist_support', '    def read_shortlist('), 'src/smi_campaigns/reads.py': ('def read_shortlist_view',),
    'src/smi_knowledge/catalog.py': None,
}
CODE = re.compile(r'''(?:require\([^\n]*?,\s*|EvidenceError\()\s*f?["']([a-z][a-z0-9_.]*)["']''')


def owner_codes() -> list[str]:
    """Each owner code of the owners that LC1-LC3 reach (E132: the git grep of ``require(`` and ``EvidenceError(``)."""
    found = set()
    for name, functions in SOURCES.items():
        text = (ROOT / name).read_text()
        if functions is not None:
            parts = []
            for function in functions:
                start = text.index(function)
                end = text.find('\n' + function[:len(function) - len(function.lstrip())] + 'def ', start + 1)
                parts.append(text[start:end if end != -1 else None])
            text = '\n'.join(parts)
        found |= set(CODE.findall(text))
    return sorted(found | set(RENAMED))


@pytest.mark.parametrize('code', owner_codes())
def test_e132_each_owner_code_maps_to_its_reason_or_503(code):
    reason = RENAMED.get(code, 'invalid_measurement_plan' if code.startswith('invalid_measurement_plan.') else code)
    expected = (*TABLE[reason], reason) if reason in TABLE else (503, 'unavailable', 'unknown-external-response', None)
    assert answer(p1_fault(code, post=True)) == expected


def test_e132_scan_finds_the_known_owner_codes():
    codes = set(owner_codes())
    assert {'planning_request_conflict', 'review_request_conflict', 'operational_review_packet_limit', 'planning_state_unreadable',
            'invalid_decision_note_support', 'measurement_product_scope_invalid'} <= codes


def test_route_registration_uses_the_reply_path_and_declares_the_capped_lists():
    routes = LearningReads(cast(CampaignPlanning, None), cast(OperationalReviews, None), lambda: HUMAN).routes()
    assert [(route.method, route.pattern) for route in routes] == [
        ('GET', '/learning/campaigns/(?P<campaign_id>[^/]+)'), ('GET', '/learning/campaigns/(?P<campaign_id>[^/]+)/plans'),
        ('GET', '/learning/campaigns/(?P<campaign_id>[^/]+)/notes'), ('GET', '/learning/packets'),
        ('GET', '/learning/packets/(?P<packet_id>[^/]+)'), ('POST', '/learning/campaigns/(?P<campaign_id>[^/]+)/plans'),
        ('POST', '/learning/campaigns/(?P<campaign_id>[^/]+)/notes'), ('POST', '/learning/packets')]
    assert all(route.reasons for route in routes)
    assert all(isinstance(route.execute, reply.Bounded) for route in routes if route.method == 'GET')
    assert all(isinstance(route.parse, reply.Admitted) and route.parse.reason == 'invalid_learning_payload' for route in routes if route.method == 'POST')
    assert [capped.path for capped in SHAPES['campaign'].lists] == [('shortlists',)]
    assert [capped.path for capped in SHAPES['packet'].lists] == [('membership',), ('records',), ('review_items',), ('sources',)]
    assert [(capped.count, capped.truncated) for capped in SHAPES['packet'].lists] == [
        ('membership_count', 'membership_truncated'), ('record_count', 'records_truncated'),
        ('review_item_count', 'review_items_truncated'), ('source_count', 'sources_truncated')]


def test_adapter_holds_no_sql():
    text = (ROOT / 'src/smi_review/learning_reads.py').read_text()
    assert not re.search(r'\b(SELECT|INSERT|UPDATE|DELETE)\b', text) and '.execute(' not in text
