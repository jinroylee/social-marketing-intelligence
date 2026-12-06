import json, uuid
E='😀'
U=lambda: str(uuid.uuid4())
T='2026-12-07T10:00:00.123456+00:00'
def crit(i):
    return {"criterion_id": E*100, "label": E*500, "kind": "product_mention", "value": E*500, "required": True,
            "operator": "include", "unknown_handling": "acknowledge", "importance": "requirement"}
def cand(p):
    return {"candidate_id": U(), "position": p, "origin": "retrieved", "support_state": "review_required",
            "assessment": "excluded_on_required_evidence",
            "account_key": {"platform": E*100, "namespace": E*100, "kind": E*100, "native_id": E*100},
            "account_id": U(), "truncated_fields": ["account_key.platform","account_key.namespace","account_key.kind","account_key.native_id"],
            "judgments": [{"criterion_id": E*100, "state": "not_satisfied_on_evidence", "review_status": "not_assessable",
                           "support_ids": [U(),U(),U()]} for _ in range(50)],
            "unknowns": ["audience_geography","fees","availability","sales_effectiveness","recent_post_history","contracts",
                         "capture_date_unknown","freshness_unknown","metric_unavailable","profile_incomplete",
                         "caption_language_unknown","engagement_unavailable","handle_unavailable","publication_date_unknown","source_as_of_unknown"],
            "observation_ids": [U(),U(),U()],
            "source_dates": [{"observation_id": U(), "captured_at": T, "source_as_of": T, "ingested_at": T} for _ in range(3)]}
def page(n):
    retrieval = {k: 2147483647 for k in ["scan_bound","metadata_inspections","candidate_inspections","publications_scanned",
                 "publication_limit","member_limit","account_limit","per_account_evidence_limit","distinct_accounts_considered"]}
    retrieval.update({k: True for k in ["publication_limit_reached","result_limit_reached","account_limit_reached"]})
    retrieval.update({"diagnostics": ["diagnostic_code_of_forty_characters_long"]*20, "scope_digest": "f"*64, "publication_frontier": "f"*64})
    data = {"comparison_id": U(), "campaign_id": U(), "brief_id": U(), "brief_version": 2147483647, "source_mode": "current_knowledge",
            "method_version": "current-kb-caption-comparison-v1", "prepared_by": "x"*100, "actor_kind": "automation", "prepared_at": T,
            "criteria_interpretation_id": U(), "criteria_profile_version": "structured-caption-criteria-v1",
            "criteria": [crit(i) for i in range(50)],
            "coverage": {"retrieval": retrieval, "candidate_count": 100, "candidate_limit": 100, "candidate_limit_reached": True,
                         "discovery_seed_count": 100, "ordering": "pinned_query_account_support_order", "ranking": "unranked"},
            "candidates": [cand(p) for p in range(n)],
            "page": {"limit": n, "cursor": "99", "next_cursor": "99", "candidate_count": 100},
            "result_statement": {"decision": {"comparison_id": U(), "method_version": "current-kb-caption-comparison-v1", "ranking": "unranked"},
                "population": {"candidate_count": 100, "selected_count": None, "excluded_count": 100, "deferred_count": 0, "empty_reason": None},
                "market_coverage": {"target_market": E*2000, "platforms": [E*50]*10},
                "source_coverage": retrieval,
                "time_window": {"publication_from": T, "publication_to": T, "max_age_seconds": 2147483647},
                "method_versions": {"method_version": "x"*40, "criteria_profile_version": "x"*40, "criteria_interpretation_id": U(), "scope_compiler": "x"*40, "coverage_profile": "x"*40, "ranking_profile": "x"*40},
                "evidence": {"observation_count": 300, "assertion_count": 300, "interpretation_count": 15000},
                "uncertainty": ["unknown_code_of_thirty_chars_xx"]*40,
                "freshness": {"fresh_candidates": 100, "stale_candidates": 0, "unknown_capture_candidates": 0, "checked_at": T},
                "limits": ["bounded_current_knowledge","no_audience_fee_or_sales_evidence","no_creator_availability","no_campaign_effectiveness","unranked_order"]},
            "truncated_fields": ["market_coverage"]}
    env = {"api_version": "v1", "kind": "read", "correlation_id": U(), "data": data,
           "allowed_actions": ["inspect_candidate","recommend","open_brief","open_comparison_page"], "checked_at": T,
           "frontier": {"campaigns": "f"*64, "ingestion": "f"*64, "knowledge": "f"*64}, "display_valid_until": T, "content_state": "governed"}
    return len(json.dumps(env, ensure_ascii=False, separators=(',', ':')).encode())
cap = 1_048_576
one, zero = page(1), page(0)
print('fixed part (0 candidates):', zero, 'one candidate:', one - zero)
best = max(n for n in range(0, 101) if page(n) <= cap)
for n in (20, best, best + 1, 50):
    print(n, page(n), page(n) <= cap)
print('max page size:', best)
