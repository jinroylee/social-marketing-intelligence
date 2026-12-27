/** Recorded real answers of the semantic shift views (S24 E98): MR8, MR10 and IR1 of the alert of E1, MR8 of the second case of
 * E11, and MR8, MR10 and IR1 after E59.
 *
 * `tests/test_s24_client_values.py` made these envelopes from real PostgreSQL rows through the routes of `ReviewApp`. It makes them
 * again in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
export const SHIFT = {
 "assessment": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "1d15b5fd-5fc7-4fe6-9555-2841f1b635bb",
  "data": {
   "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
   "method": "semantic_shift",
   "alert_id": "acdf8073-f949-4fe8-86a5-adc28d3ebb56",
   "notification_id": "f83be75d-21ec-4611-b777-ff678983b90e",
   "outcome": "possible_semantic_shift",
   "current_support": "available",
   "limitations": [
    "language_and_usefulness_not_human_validated",
    "not_complete_market_coverage",
    "provisional_automated_interpretation",
    "semantic_entailment_not_verified",
    "source_claims_not_independent_verification"
   ],
   "method_document": {
    "name": "coded_negative_share_shift",
    "version": "coded-negative-share-shift-live-page-v1",
    "vocabulary": "post-attitude-codes-v1",
    "schema_version": "post-attitude-coding-v1",
    "prompt_version": "post-attitude-prompt-v1",
    "prompt_digest": "a1a344325d495ab027ab9779cd06c3b3f87f8ad7187ef8b7baabda15a9805d1e",
    "validator_version": "shift-output-validator-v1",
    "definition": {
     "minimum_resolved_posts": 5,
     "maximum_unresolved_percent": 25,
     "minimum_change_points": 20,
     "maximum_language_difference_points": 10
    },
    "unresolved_limit_counts": "ambiguous and unresolved posts",
    "significance": "configured_threshold_signal",
    "uncertainty": "provisional_coding_not_public_opinion",
    "input_limit": 20,
    "context_byte_limit": 131072
   },
   "windows": {
    "detection": {
     "window_id": "dc452fc7-4c9b-478c-940d-596a22a6b99b",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 60,
      "max_records": 100,
      "retention_hours": 720,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T06:00:00+00:00",
     "window_end": "2026-10-28T07:00:00+00:00",
     "coverage": {
      "collection_status": "complete",
      "market_coverage": "unknown",
      "scanned_records": 10,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 10,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T06:00:00+00:00",
      "publication_before": "2026-10-28T07:00:00+00:00",
      "baseline": null,
      "limits": "limits_offline_fixture"
     },
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "b4ad8ff3ceac17e76b25398ef2d356979311a13fe40bdfee1361879f88311fda",
      "requests": 1,
      "bytes_read": 2488,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 100,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "sample_kind": "synthetic_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T07:00:01+00:00",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "retrieval_bound_seconds": null,
     "sample_class": "not_live",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 10
    },
    "baseline": {
     "window_id": "a478ad84-8b4c-4080-9894-74539955b412",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 60,
      "max_records": 100,
      "retention_hours": 720,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T05:00:00+00:00",
     "window_end": "2026-10-28T06:00:00+00:00",
     "coverage": {
      "collection_status": "complete",
      "market_coverage": "unknown",
      "scanned_records": 10,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 10,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T05:00:00+00:00",
      "publication_before": "2026-10-28T06:00:00+00:00",
      "baseline": null,
      "limits": "limits_offline_fixture"
     },
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "88ff63ca0b37c32d47e9c1c115654d8c4929acb807668024eb1c12da3078cdf6",
      "requests": 1,
      "bytes_read": 2431,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 100,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "sample_kind": "synthetic_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T06:00:01+00:00",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "retrieval_bound_seconds": null,
     "sample_class": "not_live",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 10
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T07:00:01+00:00",
   "status": "succeeded",
   "reason": null,
   "usable": true,
   "support_purged": false,
   "validation": {
    "checks": {
     "spans": "passed",
     "bounds": "passed",
     "baseline": "passed",
     "coverage": "passed",
     "membership": "passed"
    },
    "version": "shift-output-validator-v1"
   },
   "judgments": [
    {
     "observation_id": "1e6f61e7-e464-4649-9e00-d07efd22c1c5",
     "window": "baseline",
     "native_id": "9",
     "code": "ambiguous",
     "language": "ko",
     "start": 0,
     "end": 14,
     "excerpt": "cushion note 9"
    },
    {
     "observation_id": "265d1385-e9fd-4e98-bf18-bae4b9d8f8dd",
     "window": "baseline",
     "native_id": "2",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 14,
     "excerpt": "cushion note 2"
    },
    {
     "observation_id": "40dbbac8-0983-4e67-bc21-222ffa5db26f",
     "window": "baseline",
     "native_id": "10",
     "code": "unresolved",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "46173572-e02f-46e2-82f3-bc5d41c82f32",
     "window": "detection",
     "native_id": "108",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "70e232fa-03bf-4a92-9ff5-cbb21370b94e",
     "window": "baseline",
     "native_id": "8",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "72d1ae5b-e90f-4485-b222-e5969d1b8f50",
     "window": "detection",
     "native_id": "104",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 104"
    },
    {
     "observation_id": "87508a3a-dd00-4621-99c0-e45d89b3b8ec",
     "window": "detection",
     "native_id": "107",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 107"
    },
    {
     "observation_id": "88b085c3-53c6-40c5-bc67-4b85fad317e3",
     "window": "baseline",
     "native_id": "3",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 14,
     "excerpt": "cushion note 3"
    },
    {
     "observation_id": "8fbb8238-bcd3-41b3-8a8e-5b91e7bf1f5a",
     "window": "detection",
     "native_id": "109",
     "code": "ambiguous",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 109"
    },
    {
     "observation_id": "9ac64954-c987-4dac-b891-183087de402d",
     "window": "detection",
     "native_id": "103",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 103"
    },
    {
     "observation_id": "a8749ffd-d248-4b0a-9cf8-50007150e511",
     "window": "detection",
     "native_id": "106",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 106"
    },
    {
     "observation_id": "b208a715-0316-4216-ad27-14071bc321c1",
     "window": "detection",
     "native_id": "101",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 101"
    },
    {
     "observation_id": "b3c33ec2-d46a-4cd8-8e88-2cb4a2859cb8",
     "window": "detection",
     "native_id": "110",
     "code": "unresolved",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "b57c51bc-d580-4f94-a868-31a8c5afe661",
     "window": "detection",
     "native_id": "102",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 102"
    },
    {
     "observation_id": "bea06764-d0c9-4a8f-a527-514689cd1794",
     "window": "baseline",
     "native_id": "4",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 14,
     "excerpt": "cushion note 4"
    },
    {
     "observation_id": "c0312373-7ba1-4a89-b3aa-be2d9f842dd3",
     "window": "baseline",
     "native_id": "7",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "c5d01f1f-fc43-46ab-9780-287d7678ddb1",
     "window": "baseline",
     "native_id": "6",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "c83c5e2c-17c0-4fd3-a7e9-341588d8b68f",
     "window": "baseline",
     "native_id": "5",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 14,
     "excerpt": "cushion note 5"
    },
    {
     "observation_id": "ea365ac4-4a37-4673-adb1-1b4c24115a3f",
     "window": "detection",
     "native_id": "105",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 105"
    },
    {
     "observation_id": "f9ee15b7-1ffb-4db3-a1e2-8d2b39cec8b2",
     "window": "baseline",
     "native_id": "1",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 14,
     "excerpt": "cushion note 1"
    }
   ],
   "judgment_count": 20,
   "judgments_truncated": false,
   "coding": {
    "detection": {
     "negative": 5,
     "positive": 2,
     "neutral": 1,
     "ambiguous": 1,
     "unresolved": 1,
     "resolved": 8,
     "coded": 10,
     "negative_share": 62.5,
     "languages": {
      "ko": 10,
      "ja": 0,
      "en": 0,
      "other": 0,
      "undetermined": 0
     }
    },
    "baseline": {
     "negative": 2,
     "positive": 3,
     "neutral": 3,
     "ambiguous": 1,
     "unresolved": 1,
     "resolved": 8,
     "coded": 10,
     "negative_share": 25,
     "languages": {
      "ko": 10,
      "ja": 0,
      "en": 0,
      "other": 0,
      "undetermined": 0
     }
    }
   },
   "comparison": {
    "state": "assessed",
    "baseline_window_id": "a478ad84-8b4c-4080-9894-74539955b412",
    "change_points": 37.5,
    "direction": "increase"
   },
   "configuration": {
    "model": "synthetic-responses-model-v1",
    "model_version": "synthetic-model-revision-v1",
    "scope_id": "shift-model",
    "rate_version": "synthetic-rates-v1",
    "input_weight": "1",
    "cached_weight": "0.5",
    "cache_write_weight": "1.5",
    "output_weight": "2",
    "measurement_policy": "synthetic-transport-input-bound-v1",
    "execution_mode": "simulated",
    "max_input_tokens": 200000,
    "max_output_tokens": 10000,
    "max_request_bytes": 1000000,
    "max_response_bytes": 1000000,
    "timeout_seconds": 2,
    "model_contract_version": null
   },
   "input_observation_ids": {
    "baseline": [
     "1e6f61e7-e464-4649-9e00-d07efd22c1c5",
     "265d1385-e9fd-4e98-bf18-bae4b9d8f8dd",
     "40dbbac8-0983-4e67-bc21-222ffa5db26f",
     "70e232fa-03bf-4a92-9ff5-cbb21370b94e",
     "88b085c3-53c6-40c5-bc67-4b85fad317e3",
     "bea06764-d0c9-4a8f-a527-514689cd1794",
     "c0312373-7ba1-4a89-b3aa-be2d9f842dd3",
     "c5d01f1f-fc43-46ab-9780-287d7678ddb1",
     "c83c5e2c-17c0-4fd3-a7e9-341588d8b68f",
     "f9ee15b7-1ffb-4db3-a1e2-8d2b39cec8b2"
    ],
    "detection": [
     "46173572-e02f-46e2-82f3-bc5d41c82f32",
     "72d1ae5b-e90f-4485-b222-e5969d1b8f50",
     "87508a3a-dd00-4621-99c0-e45d89b3b8ec",
     "8fbb8238-bcd3-41b3-8a8e-5b91e7bf1f5a",
     "9ac64954-c987-4dac-b891-183087de402d",
     "a8749ffd-d248-4b0a-9cf8-50007150e511",
     "b208a715-0316-4216-ad27-14071bc321c1",
     "b3c33ec2-d46a-4cd8-8e88-2cb4a2859cb8",
     "b57c51bc-d580-4f94-a868-31a8c5afe661",
     "ea365ac4-4a37-4673-adb1-1b4c24115a3f"
    ]
   },
   "input_digest": "42ac4a37723ab6fe264bde14124a740aa1434ca98f57619c8ef542ec94d96a55",
   "generated_by": {
    "actor_id": "monitoring-shift-model",
    "kind": "automation"
   },
   "operation_id": "71943b73-a239-4c72-bec9-3d807474a381",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T07:00:01+00:00",
   "result_statement": {
    "decision": {
     "code": "possible_semantic_shift",
     "data": {
      "outcome": "possible_semantic_shift"
     }
    },
    "population": {
     "code": "distinct_x_posts_coded",
     "data": {
      "topic_key": "cushion"
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "not_live",
     "data": {
      "sample_kind": "synthetic_sample",
      "collection_status": "complete",
      "baseline_sample_class": "not_live"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T05:00:00+00:00",
      "baseline_end": "2026-10-28T06:00:00+00:00",
      "start": "2026-10-28T06:00:00+00:00",
      "end": "2026-10-28T07:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "coded-negative-share-shift-live-page-v1"
     }
    },
    "evidence": {
     "code": "coded_counts",
     "data": {
      "baseline_negative": 2,
      "baseline_resolved": 8,
      "baseline_coded": 10,
      "detection_negative": 5,
      "detection_resolved": 8,
      "detection_coded": 10
     }
    },
    "uncertainty": {
     "code": "provisional_coding_not_public_opinion",
     "data": {}
    },
    "freshness": {
     "code": "receipt_not_recorded",
     "data": {
      "metrics_retrieved_at": null,
      "retrieval_bound_seconds": null,
      "recorded_at": "2026-10-28T07:00:01+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "language_and_usefulness_not_human_validated",
       "not_complete_market_coverage",
       "provisional_automated_interpretation",
       "semantic_entailment_not_verified",
       "source_claims_not_independent_verification"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:00:01+00:00",
  "frontier": {
   "recent_x": "651455116e0aa966776c757e3a013b1521647d686c19bd2ea0d9a132fc90c544"
  },
  "display_valid_until": "2026-10-28T07:00:31+00:00",
  "content_state": "governed"
 },
 "history": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "8096f1c7-a2a7-4f79-a643-5f5afe5d1965",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "coded_negative_share",
    "version": "coded-negative-share-shift-live-page-v1",
    "unit": "percent",
    "state": "available",
    "reason": null
   },
   "metrics": [
    {
     "metric_key": "posts",
     "version": "window-distinct-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "matched_age_likes",
     "version": null,
     "unit": "likes",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "coded_negative_share",
     "version": "coded-negative-share-shift-live-page-v1",
     "unit": "percent",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 12,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "dc452fc7-4c9b-478c-940d-596a22a6b99b",
   "latest_window_end": "2026-10-28T07:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T07:00:00+00:00",
   "intervals": [
    {
     "interval_key": "window:dc452fc7-4c9b-478c-940d-596a22a6b99b",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "dc452fc7-4c9b-478c-940d-596a22a6b99b",
     "topic_version": 1,
     "activation_id": null,
     "sample_kind": "synthetic_sample",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": true,
     "point": {
      "value": 62.5,
      "unit": "percent",
      "bound": "exact",
      "numerator": 5,
      "denominator": 8,
      "support_ids": [
       "46173572-e02f-46e2-82f3-bc5d41c82f32",
       "72d1ae5b-e90f-4485-b222-e5969d1b8f50",
       "87508a3a-dd00-4621-99c0-e45d89b3b8ec",
       "8fbb8238-bcd3-41b3-8a8e-5b91e7bf1f5a",
       "9ac64954-c987-4dac-b891-183087de402d",
       "a8749ffd-d248-4b0a-9cf8-50007150e511",
       "b208a715-0316-4216-ad27-14071bc321c1",
       "b3c33ec2-d46a-4cd8-8e88-2cb4a2859cb8",
       "b57c51bc-d580-4f94-a868-31a8c5afe661",
       "ea365ac4-4a37-4673-adb1-1b4c24115a3f"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
      "comparison": {
       "state": "available",
       "outcome": "possible_semantic_shift",
       "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
       "baseline_window_id": "a478ad84-8b4c-4080-9894-74539955b412"
      },
      "method_version": "coded-negative-share-shift-live-page-v1"
     }
    },
    {
     "interval_key": "window:a478ad84-8b4c-4080-9894-74539955b412",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "a478ad84-8b4c-4080-9894-74539955b412",
     "topic_version": 1,
     "activation_id": null,
     "sample_kind": "synthetic_sample",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "percent",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "not_assessed",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "coded-negative-share-shift-live-page-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:00:01+00:00",
  "frontier": {
   "recent_x": "651455116e0aa966776c757e3a013b1521647d686c19bd2ea0d9a132fc90c544"
  },
  "display_valid_until": "2026-10-28T07:00:31+00:00",
  "content_state": "governed"
 },
 "investigations": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "15a85f02-32d2-4806-b21b-e1ebe7b9e654",
  "data": {
   "alert": {
    "method": "semantic_shift",
    "alert_id": "acdf8073-f949-4fe8-86a5-adc28d3ebb56",
    "notification_id": "f83be75d-21ec-4611-b777-ff678983b90e",
    "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
    "outcome": "possible_semantic_shift",
    "current_support": "available",
    "usable": true,
    "recorded_at": "2026-10-28T07:00:01+00:00",
    "topic_key": "cushion",
    "query": "cushion",
    "detection_window_id": "dc452fc7-4c9b-478c-940d-596a22a6b99b",
    "baseline_window_id": "a478ad84-8b4c-4080-9894-74539955b412"
   },
   "investigations": [],
   "investigation_count": 0,
   "next_cursor": null
  },
  "allowed_actions": [
   "investigate_alert"
  ],
  "checked_at": "2026-10-28T07:00:01+00:00",
  "frontier": {
   "recent_x": "651455116e0aa966776c757e3a013b1521647d686c19bd2ea0d9a132fc90c544"
  },
  "display_valid_until": "2026-10-28T07:00:31+00:00",
  "content_state": "governed"
 },
 "incomparable": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "2188ee7f-82f4-467b-b4ad-8fe61f0b3691",
  "data": {
   "assessment_id": "46afd28c-64bf-4a7c-8bfb-2ff02c45fbd9",
   "method": "semantic_shift",
   "alert_id": null,
   "notification_id": null,
   "outcome": "not_assessable",
   "current_support": "available",
   "limitations": [
    "language_and_usefulness_not_human_validated",
    "language_mix_incomparable",
    "not_complete_market_coverage",
    "provisional_automated_interpretation",
    "semantic_entailment_not_verified",
    "source_claims_not_independent_verification"
   ],
   "method_document": {
    "name": "coded_negative_share_shift",
    "version": "coded-negative-share-shift-live-page-v1",
    "vocabulary": "post-attitude-codes-v1",
    "schema_version": "post-attitude-coding-v1",
    "prompt_version": "post-attitude-prompt-v1",
    "prompt_digest": "a1a344325d495ab027ab9779cd06c3b3f87f8ad7187ef8b7baabda15a9805d1e",
    "validator_version": "shift-output-validator-v1",
    "definition": {
     "minimum_resolved_posts": 5,
     "maximum_unresolved_percent": 25,
     "minimum_change_points": 20,
     "maximum_language_difference_points": 10
    },
    "unresolved_limit_counts": "ambiguous and unresolved posts",
    "significance": "configured_threshold_signal",
    "uncertainty": "provisional_coding_not_public_opinion",
    "input_limit": 20,
    "context_byte_limit": 131072
   },
   "windows": {
    "detection": {
     "window_id": "caf80bbb-f45d-4b3c-8ada-c76e39df89d9",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 60,
      "max_records": 100,
      "retention_hours": 720,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T08:00:00+00:00",
     "window_end": "2026-10-28T09:00:00+00:00",
     "coverage": {
      "collection_status": "complete",
      "market_coverage": "unknown",
      "scanned_records": 10,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 10,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T08:00:00+00:00",
      "publication_before": "2026-10-28T09:00:00+00:00",
      "baseline": null,
      "limits": "limits_offline_fixture"
     },
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "273a292246de4a9c8e8fd8757891dffcb78140d720ab79aa5d3dc5aa4394b882",
      "requests": 1,
      "bytes_read": 2488,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 100,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "sample_kind": "synthetic_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T09:00:01+00:00",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "retrieval_bound_seconds": null,
     "sample_class": "not_live",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 10
    },
    "baseline": {
     "window_id": "135ecfc1-f0c0-4ebc-b299-d87da31903db",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 60,
      "max_records": 100,
      "retention_hours": 720,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T07:00:00+00:00",
     "window_end": "2026-10-28T08:00:00+00:00",
     "coverage": {
      "collection_status": "complete",
      "market_coverage": "unknown",
      "scanned_records": 10,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 10,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T07:00:00+00:00",
      "publication_before": "2026-10-28T08:00:00+00:00",
      "baseline": null,
      "limits": "limits_offline_fixture"
     },
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "2133ccb4a8148343451ebebd9e18f68c2429ad442c7989fde10f668476c196ab",
      "requests": 1,
      "bytes_read": 2488,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 100,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "sample_kind": "synthetic_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T08:00:01+00:00",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "retrieval_bound_seconds": null,
     "sample_class": "not_live",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 10
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T09:00:01+00:00",
   "status": "succeeded",
   "reason": null,
   "usable": true,
   "support_purged": false,
   "validation": {
    "checks": {
     "spans": "passed",
     "bounds": "passed",
     "baseline": "passed",
     "coverage": "passed",
     "membership": "passed"
    },
    "version": "shift-output-validator-v1"
   },
   "judgments": [
    {
     "observation_id": "091bbdc9-33b4-4e65-b120-78907cd61fd1",
     "window": "baseline",
     "native_id": "208",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "0a945167-ec56-4ba5-bb6c-a03c8e4e8eda",
     "window": "detection",
     "native_id": "305",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 305"
    },
    {
     "observation_id": "0e6fcf15-a8a5-4594-9873-e23f314c219d",
     "window": "detection",
     "native_id": "309",
     "code": "ambiguous",
     "language": "en",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 309"
    },
    {
     "observation_id": "14e6301e-0f2d-4ce8-9a9b-038379686c00",
     "window": "detection",
     "native_id": "303",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 303"
    },
    {
     "observation_id": "34117bfb-2cad-491f-8fd0-0a4e4bf23fff",
     "window": "detection",
     "native_id": "304",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 304"
    },
    {
     "observation_id": "35a1ee8d-b347-4d31-be21-33e6e02abaf9",
     "window": "baseline",
     "native_id": "203",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 203"
    },
    {
     "observation_id": "4653aeaf-f0ac-44e6-a5d2-3989e41b4656",
     "window": "baseline",
     "native_id": "210",
     "code": "unresolved",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "4aca21a1-15c9-4fe5-ba97-648c75d8fd16",
     "window": "detection",
     "native_id": "306",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 306"
    },
    {
     "observation_id": "6964ca04-735f-4637-97a5-770eed7093e5",
     "window": "baseline",
     "native_id": "207",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "6d748f9a-5ff4-44bb-b322-7ce6ff3b45f2",
     "window": "detection",
     "native_id": "302",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 302"
    },
    {
     "observation_id": "81139429-ae29-46b3-a065-f3972a1c89fd",
     "window": "baseline",
     "native_id": "202",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 202"
    },
    {
     "observation_id": "85eca257-d189-4ce9-95d3-1a5643e3d37f",
     "window": "baseline",
     "native_id": "201",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 201"
    },
    {
     "observation_id": "8e933ceb-dc0f-4d42-a32d-589ab4440936",
     "window": "baseline",
     "native_id": "206",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "9d286267-71ba-4522-92f2-fd394d71ae9c",
     "window": "baseline",
     "native_id": "205",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 205"
    },
    {
     "observation_id": "a13c149c-3213-43c5-88fc-39a430cc4aba",
     "window": "detection",
     "native_id": "301",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 301"
    },
    {
     "observation_id": "b2deb26b-d4b7-4cc3-846c-e21b7734f1bd",
     "window": "detection",
     "native_id": "310",
     "code": "unresolved",
     "language": "en",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "bb06193f-57d5-4301-8e5f-6d2924a549a9",
     "window": "baseline",
     "native_id": "209",
     "code": "ambiguous",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 209"
    },
    {
     "observation_id": "c6c2b251-693d-4cc0-8d6b-5c6aa01784df",
     "window": "baseline",
     "native_id": "204",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 204"
    },
    {
     "observation_id": "e7c2a5e5-71e0-4a5a-91c7-73b7e8b951ff",
     "window": "detection",
     "native_id": "307",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion note 307"
    },
    {
     "observation_id": "ec021e1c-ac02-4e08-8b55-d98a537b6fc5",
     "window": "detection",
     "native_id": "308",
     "code": "neutral",
     "language": "ko",
     "start": null,
     "end": null,
     "excerpt": null
    }
   ],
   "judgment_count": 20,
   "judgments_truncated": false,
   "coding": {
    "detection": {
     "negative": 5,
     "positive": 2,
     "neutral": 1,
     "ambiguous": 1,
     "unresolved": 1,
     "resolved": 8,
     "coded": 10,
     "negative_share": 62.5,
     "languages": {
      "ko": 8,
      "ja": 0,
      "en": 2,
      "other": 0,
      "undetermined": 0
     }
    },
    "baseline": {
     "negative": 2,
     "positive": 3,
     "neutral": 3,
     "ambiguous": 1,
     "unresolved": 1,
     "resolved": 8,
     "coded": 10,
     "negative_share": 25,
     "languages": {
      "ko": 10,
      "ja": 0,
      "en": 0,
      "other": 0,
      "undetermined": 0
     }
    }
   },
   "comparison": {
    "state": "not_assessable",
    "baseline_window_id": "135ecfc1-f0c0-4ebc-b299-d87da31903db",
    "change_points": null,
    "direction": null
   },
   "configuration": {
    "model": "synthetic-responses-model-v1",
    "model_version": "synthetic-model-revision-v1",
    "scope_id": "shift-model",
    "rate_version": "synthetic-rates-v1",
    "input_weight": "1",
    "cached_weight": "0.5",
    "cache_write_weight": "1.5",
    "output_weight": "2",
    "measurement_policy": "synthetic-transport-input-bound-v1",
    "execution_mode": "simulated",
    "max_input_tokens": 200000,
    "max_output_tokens": 10000,
    "max_request_bytes": 1000000,
    "max_response_bytes": 1000000,
    "timeout_seconds": 2,
    "model_contract_version": null
   },
   "input_observation_ids": {
    "baseline": [
     "091bbdc9-33b4-4e65-b120-78907cd61fd1",
     "35a1ee8d-b347-4d31-be21-33e6e02abaf9",
     "4653aeaf-f0ac-44e6-a5d2-3989e41b4656",
     "6964ca04-735f-4637-97a5-770eed7093e5",
     "81139429-ae29-46b3-a065-f3972a1c89fd",
     "85eca257-d189-4ce9-95d3-1a5643e3d37f",
     "8e933ceb-dc0f-4d42-a32d-589ab4440936",
     "9d286267-71ba-4522-92f2-fd394d71ae9c",
     "bb06193f-57d5-4301-8e5f-6d2924a549a9",
     "c6c2b251-693d-4cc0-8d6b-5c6aa01784df"
    ],
    "detection": [
     "0a945167-ec56-4ba5-bb6c-a03c8e4e8eda",
     "0e6fcf15-a8a5-4594-9873-e23f314c219d",
     "14e6301e-0f2d-4ce8-9a9b-038379686c00",
     "34117bfb-2cad-491f-8fd0-0a4e4bf23fff",
     "4aca21a1-15c9-4fe5-ba97-648c75d8fd16",
     "6d748f9a-5ff4-44bb-b322-7ce6ff3b45f2",
     "a13c149c-3213-43c5-88fc-39a430cc4aba",
     "b2deb26b-d4b7-4cc3-846c-e21b7734f1bd",
     "e7c2a5e5-71e0-4a5a-91c7-73b7e8b951ff",
     "ec021e1c-ac02-4e08-8b55-d98a537b6fc5"
    ]
   },
   "input_digest": "b81ef1df910416f4a8d562833db8d73269a580f6207129aba23be45ebe2eae50",
   "generated_by": {
    "actor_id": "monitoring-shift-model",
    "kind": "automation"
   },
   "operation_id": "644c5ee5-771a-4837-b5a6-527131292bdb",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T09:00:01+00:00",
   "result_statement": {
    "decision": {
     "code": "not_assessable",
     "data": {
      "outcome": "not_assessable"
     }
    },
    "population": {
     "code": "distinct_x_posts_coded",
     "data": {
      "topic_key": "cushion"
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "not_live",
     "data": {
      "sample_kind": "synthetic_sample",
      "collection_status": "complete",
      "baseline_sample_class": "not_live"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T07:00:00+00:00",
      "baseline_end": "2026-10-28T08:00:00+00:00",
      "start": "2026-10-28T08:00:00+00:00",
      "end": "2026-10-28T09:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "coded-negative-share-shift-live-page-v1"
     }
    },
    "evidence": {
     "code": "coded_counts",
     "data": {
      "baseline_negative": 2,
      "baseline_resolved": 8,
      "baseline_coded": 10,
      "detection_negative": 5,
      "detection_resolved": 8,
      "detection_coded": 10
     }
    },
    "uncertainty": {
     "code": "provisional_coding_not_public_opinion",
     "data": {}
    },
    "freshness": {
     "code": "receipt_not_recorded",
     "data": {
      "metrics_retrieved_at": null,
      "retrieval_bound_seconds": null,
      "recorded_at": "2026-10-28T09:00:01+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "language_and_usefulness_not_human_validated",
       "language_mix_incomparable",
       "not_complete_market_coverage",
       "provisional_automated_interpretation",
       "semantic_entailment_not_verified",
       "source_claims_not_independent_verification"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T09:00:01+00:00",
  "frontier": {
   "recent_x": "f91bbfaac1aee8324b03ec15af678c7839947ef9a0a2e6c8a14eac42601d058c"
  },
  "display_valid_until": "2026-10-28T09:00:31+00:00",
  "content_state": "governed"
 },
 "lost": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "34d52719-9d1b-4851-93b2-c997bf0190c2",
  "data": {
   "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
   "method": "semantic_shift",
   "alert_id": "acdf8073-f949-4fe8-86a5-adc28d3ebb56",
   "notification_id": "f83be75d-21ec-4611-b777-ff678983b90e",
   "outcome": "possible_semantic_shift",
   "current_support": "unavailable",
   "limitations": [
    "language_and_usefulness_not_human_validated",
    "not_complete_market_coverage",
    "provisional_automated_interpretation",
    "semantic_entailment_not_verified",
    "semantic_input_support_unavailable",
    "source_claims_not_independent_verification"
   ],
   "method_document": {
    "name": "coded_negative_share_shift",
    "version": "coded-negative-share-shift-live-page-v1",
    "vocabulary": "post-attitude-codes-v1",
    "schema_version": "post-attitude-coding-v1",
    "prompt_version": "post-attitude-prompt-v1",
    "prompt_digest": "a1a344325d495ab027ab9779cd06c3b3f87f8ad7187ef8b7baabda15a9805d1e",
    "validator_version": "shift-output-validator-v1",
    "definition": {
     "minimum_resolved_posts": 5,
     "maximum_unresolved_percent": 25,
     "minimum_change_points": 20,
     "maximum_language_difference_points": 10
    },
    "unresolved_limit_counts": "ambiguous and unresolved posts",
    "significance": "configured_threshold_signal",
    "uncertainty": "provisional_coding_not_public_opinion",
    "input_limit": 20,
    "context_byte_limit": 131072
   },
   "windows": {
    "detection": {
     "window_id": "dc452fc7-4c9b-478c-940d-596a22a6b99b",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 60,
      "max_records": 100,
      "retention_hours": 720,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T06:00:00+00:00",
     "window_end": "2026-10-28T07:00:00+00:00",
     "coverage": {
      "collection_status": "complete",
      "market_coverage": "unknown",
      "scanned_records": 10,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 10,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T06:00:00+00:00",
      "publication_before": "2026-10-28T07:00:00+00:00",
      "baseline": null,
      "limits": "limits_offline_fixture"
     },
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "b4ad8ff3ceac17e76b25398ef2d356979311a13fe40bdfee1361879f88311fda",
      "requests": 1,
      "bytes_read": 2488,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 100,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "sample_kind": "synthetic_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T07:00:01+00:00",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "retrieval_bound_seconds": null,
     "sample_class": "not_live",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 10
    },
    "baseline": {
     "window_id": "a478ad84-8b4c-4080-9894-74539955b412",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 60,
      "max_records": 100,
      "retention_hours": 720,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T05:00:00+00:00",
     "window_end": "2026-10-28T06:00:00+00:00",
     "coverage": {
      "collection_status": "complete",
      "market_coverage": "unknown",
      "scanned_records": 10,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 10,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T05:00:00+00:00",
      "publication_before": "2026-10-28T06:00:00+00:00",
      "baseline": null,
      "limits": "limits_offline_fixture"
     },
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "88ff63ca0b37c32d47e9c1c115654d8c4929acb807668024eb1c12da3078cdf6",
      "requests": 1,
      "bytes_read": 2431,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 100,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "sample_kind": "synthetic_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T06:00:01+00:00",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "retrieval_bound_seconds": null,
     "sample_class": "not_live",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 10
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T07:00:01+00:00",
   "status": "succeeded",
   "reason": null,
   "usable": false,
   "support_purged": true,
   "validation": {
    "checks": {
     "spans": "passed",
     "bounds": "passed",
     "baseline": "passed",
     "coverage": "passed",
     "membership": "passed"
    },
    "version": "shift-output-validator-v1"
   },
   "judgments": [],
   "judgment_count": 0,
   "judgments_truncated": false,
   "coding": {
    "baseline": null,
    "detection": null
   },
   "comparison": {
    "state": "withheld",
    "baseline_window_id": "a478ad84-8b4c-4080-9894-74539955b412",
    "change_points": null,
    "direction": null
   },
   "configuration": {
    "model": "synthetic-responses-model-v1",
    "model_version": "synthetic-model-revision-v1",
    "scope_id": "shift-model",
    "rate_version": "synthetic-rates-v1",
    "input_weight": "1",
    "cached_weight": "0.5",
    "cache_write_weight": "1.5",
    "output_weight": "2",
    "measurement_policy": "synthetic-transport-input-bound-v1",
    "execution_mode": "simulated",
    "max_input_tokens": 200000,
    "max_output_tokens": 10000,
    "max_request_bytes": 1000000,
    "max_response_bytes": 1000000,
    "timeout_seconds": 2,
    "model_contract_version": null
   },
   "input_observation_ids": {
    "baseline": [
     "1e6f61e7-e464-4649-9e00-d07efd22c1c5",
     "265d1385-e9fd-4e98-bf18-bae4b9d8f8dd",
     "40dbbac8-0983-4e67-bc21-222ffa5db26f",
     "70e232fa-03bf-4a92-9ff5-cbb21370b94e",
     "88b085c3-53c6-40c5-bc67-4b85fad317e3",
     "bea06764-d0c9-4a8f-a527-514689cd1794",
     "c0312373-7ba1-4a89-b3aa-be2d9f842dd3",
     "c5d01f1f-fc43-46ab-9780-287d7678ddb1",
     "c83c5e2c-17c0-4fd3-a7e9-341588d8b68f",
     "f9ee15b7-1ffb-4db3-a1e2-8d2b39cec8b2"
    ],
    "detection": [
     "46173572-e02f-46e2-82f3-bc5d41c82f32",
     "72d1ae5b-e90f-4485-b222-e5969d1b8f50",
     "87508a3a-dd00-4621-99c0-e45d89b3b8ec",
     "8fbb8238-bcd3-41b3-8a8e-5b91e7bf1f5a",
     "9ac64954-c987-4dac-b891-183087de402d",
     "a8749ffd-d248-4b0a-9cf8-50007150e511",
     "b208a715-0316-4216-ad27-14071bc321c1",
     "b3c33ec2-d46a-4cd8-8e88-2cb4a2859cb8",
     "b57c51bc-d580-4f94-a868-31a8c5afe661",
     "ea365ac4-4a37-4673-adb1-1b4c24115a3f"
    ]
   },
   "input_digest": "42ac4a37723ab6fe264bde14124a740aa1434ca98f57619c8ef542ec94d96a55",
   "generated_by": {
    "actor_id": "monitoring-shift-model",
    "kind": "automation"
   },
   "operation_id": "71943b73-a239-4c72-bec9-3d807474a381",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T07:00:01+00:00",
   "result_statement": {
    "decision": {
     "code": "support_unavailable",
     "data": {
      "outcome": "possible_semantic_shift"
     }
    },
    "population": {
     "code": "distinct_x_posts_coded",
     "data": {
      "topic_key": "cushion"
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "not_live",
     "data": {
      "sample_kind": "synthetic_sample",
      "collection_status": "complete",
      "baseline_sample_class": "not_live"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T05:00:00+00:00",
      "baseline_end": "2026-10-28T06:00:00+00:00",
      "start": "2026-10-28T06:00:00+00:00",
      "end": "2026-10-28T07:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "coded-negative-share-shift-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_unavailable",
     "data": {
      "baseline_negative": null,
      "baseline_resolved": null,
      "baseline_coded": null,
      "detection_negative": null,
      "detection_resolved": null,
      "detection_coded": null
     }
    },
    "uncertainty": {
     "code": "provisional_coding_not_public_opinion",
     "data": {}
    },
    "freshness": {
     "code": "receipt_not_recorded",
     "data": {
      "metrics_retrieved_at": null,
      "retrieval_bound_seconds": null,
      "recorded_at": "2026-10-28T07:00:01+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "language_and_usefulness_not_human_validated",
       "not_complete_market_coverage",
       "provisional_automated_interpretation",
       "semantic_entailment_not_verified",
       "semantic_input_support_unavailable",
       "source_claims_not_independent_verification"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T09:00:01+00:00",
  "frontier": {
   "recent_x": "1299e366ad7c73759b944f042827c0f946957c675f50af44c5617800960e6daf"
  },
  "display_valid_until": "2026-10-28T09:00:31+00:00",
  "content_state": "governed"
 },
 "lostHistory": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "0caf3a3e-8266-4b5a-a49d-949282631167",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "coded_negative_share",
    "version": "coded-negative-share-shift-live-page-v1",
    "unit": "percent",
    "state": "available",
    "reason": null
   },
   "metrics": [
    {
     "metric_key": "posts",
     "version": "window-distinct-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "matched_age_likes",
     "version": null,
     "unit": "likes",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "coded_negative_share",
     "version": "coded-negative-share-shift-live-page-v1",
     "unit": "percent",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 12,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "caf80bbb-f45d-4b3c-8ada-c76e39df89d9",
   "latest_window_end": "2026-10-28T09:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T09:00:00+00:00",
   "intervals": [
    {
     "interval_key": "window:caf80bbb-f45d-4b3c-8ada-c76e39df89d9",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "caf80bbb-f45d-4b3c-8ada-c76e39df89d9",
     "topic_version": 1,
     "activation_id": null,
     "sample_kind": "synthetic_sample",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": true,
     "point": {
      "value": 62.5,
      "unit": "percent",
      "bound": "exact",
      "numerator": 5,
      "denominator": 8,
      "support_ids": [
       "0a945167-ec56-4ba5-bb6c-a03c8e4e8eda",
       "0e6fcf15-a8a5-4594-9873-e23f314c219d",
       "14e6301e-0f2d-4ce8-9a9b-038379686c00",
       "34117bfb-2cad-491f-8fd0-0a4e4bf23fff",
       "4aca21a1-15c9-4fe5-ba97-648c75d8fd16",
       "6d748f9a-5ff4-44bb-b322-7ce6ff3b45f2",
       "a13c149c-3213-43c5-88fc-39a430cc4aba",
       "b2deb26b-d4b7-4cc3-846c-e21b7734f1bd",
       "e7c2a5e5-71e0-4a5a-91c7-73b7e8b951ff",
       "ec021e1c-ac02-4e08-8b55-d98a537b6fc5"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": "46afd28c-64bf-4a7c-8bfb-2ff02c45fbd9",
      "comparison": {
       "state": "not_assessable",
       "outcome": "not_assessable",
       "assessment_id": "46afd28c-64bf-4a7c-8bfb-2ff02c45fbd9",
       "baseline_window_id": "135ecfc1-f0c0-4ebc-b299-d87da31903db"
      },
      "method_version": "coded-negative-share-shift-live-page-v1"
     }
    },
    {
     "interval_key": "window:135ecfc1-f0c0-4ebc-b299-d87da31903db",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "135ecfc1-f0c0-4ebc-b299-d87da31903db",
     "topic_version": 1,
     "activation_id": null,
     "sample_kind": "synthetic_sample",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "percent",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "not_assessed",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "coded-negative-share-shift-live-page-v1"
     }
    },
    {
     "interval_key": "window:dc452fc7-4c9b-478c-940d-596a22a6b99b",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "unavailable",
     "reason": "support_unavailable",
     "window_id": "dc452fc7-4c9b-478c-940d-596a22a6b99b",
     "topic_version": 1,
     "activation_id": null,
     "sample_kind": "synthetic_sample",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "percent",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "support_unavailable",
      "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
      "comparison": {
       "state": "withheld",
       "outcome": null,
       "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
       "baseline_window_id": "a478ad84-8b4c-4080-9894-74539955b412"
      },
      "method_version": "coded-negative-share-shift-live-page-v1"
     }
    },
    {
     "interval_key": "window:a478ad84-8b4c-4080-9894-74539955b412",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "a478ad84-8b4c-4080-9894-74539955b412",
     "topic_version": 1,
     "activation_id": null,
     "sample_kind": "synthetic_sample",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "percent",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "not_assessed",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "coded-negative-share-shift-live-page-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T09:00:01+00:00",
  "frontier": {
   "recent_x": "039a68b1f84e09c8f3bfddd1a91a0d0abc67fa2b877651dc85b92e5f5b129738"
  },
  "display_valid_until": "2026-10-28T09:00:31+00:00",
  "content_state": "governed"
 },
 "lostInvestigations": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "43cd084e-c8ac-4f09-96a8-2d99a1a3942a",
  "data": {
   "alert": {
    "method": "semantic_shift",
    "alert_id": "acdf8073-f949-4fe8-86a5-adc28d3ebb56",
    "notification_id": "f83be75d-21ec-4611-b777-ff678983b90e",
    "assessment_id": "7649b584-1f6e-4953-9f58-994f62203774",
    "outcome": "possible_semantic_shift",
    "current_support": "unavailable",
    "usable": false,
    "recorded_at": "2026-10-28T07:00:01+00:00",
    "topic_key": "cushion",
    "query": "cushion",
    "detection_window_id": "dc452fc7-4c9b-478c-940d-596a22a6b99b",
    "baseline_window_id": "a478ad84-8b4c-4080-9894-74539955b412"
   },
   "investigations": [],
   "investigation_count": 0,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T09:00:01+00:00",
  "frontier": {
   "recent_x": "1299e366ad7c73759b944f042827c0f946957c675f50af44c5617800960e6daf"
  },
  "display_valid_until": "2026-10-28T09:00:31+00:00",
  "content_state": "governed"
 }
};
