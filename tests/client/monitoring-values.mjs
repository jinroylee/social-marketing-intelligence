/** One recorded real response of each M1 read and command, and some states that the screen tests need (S20 AC19).
 *
 * `tests/test_s20_client_values.py` made these envelopes from real PostgreSQL rows. It makes them again in each run and
 * compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
export const RECORDED = {
 "topicsEmptyHistory": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "213e68ce-2bca-4fc0-8a02-7c35a610af1f",
  "data": {
   "topics": [
    {
     "topic_key": "cushion",
     "version": 1,
     "query": "cushion",
     "polling_state": "not_activated",
     "last_collection": null
    }
   ],
   "topic_count": 1,
   "topics_truncated": false,
   "defaults": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 50,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "policies": [
    {
     "context_id": "offline-x",
     "version": 1,
     "can_process": true,
     "can_display": true,
     "can_retain": true,
     "revoked": false,
     "expires_at": null
    }
   ],
   "policy_count": 1,
   "policies_truncated": false,
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": null,
     "state": "unconfigured",
     "reason": "engagement_definition_unconfigured"
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": null,
     "model_ready": false
    }
   },
   "monitoring_operator": true,
   "offline_route": true,
   "campaign_required": false
  },
  "allowed_actions": [
   "configure_topic"
  ],
  "checked_at": "2026-12-23T19:55:55.960226+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "topicNew": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "eacceb5e-9ae1-4b41-a7b6-b136b0f4b121",
  "data": {
   "topic_key": "cushion",
   "version": 1,
   "current": {
    "version": 1,
    "settings": {
     "query": "cushion",
     "cadence_minutes": 60,
     "window_minutes": 120,
     "max_records": 10,
     "retention_hours": 24,
     "source_policy_id": "offline-x"
    },
    "request_id": "topic-1",
    "recorded_by": "monitoring-operator",
    "recorded_at": "2026-10-28T12:00:00+00:00"
   },
   "revisions": [
    {
     "version": 1,
     "settings": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "request_id": "topic-1",
     "recorded_by": "monitoring-operator",
     "recorded_at": "2026-10-28T12:00:00+00:00"
    }
   ],
   "revision_count": 1,
   "revisions_truncated": false,
   "policy": {
    "context_id": "offline-x",
    "version": 1,
    "can_process": true,
    "can_display": true,
    "can_retain": true,
    "revoked": false,
    "expires_at": null
   },
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": null,
     "state": "unconfigured",
     "reason": "engagement_definition_unconfigured"
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": null,
     "model_ready": false
    }
   },
   "polling_state": "not_activated",
   "stalled_reason": null,
   "activations": [],
   "activation_count": 0,
   "activations_truncated": false,
   "attempts": [],
   "attempt_count": 0,
   "attempts_truncated": false,
   "blocking_attempt": null,
   "last_collection": null,
   "suggested_first_window_end": "2026-10-28T11:00:00+00:00",
   "activation_blockers": [],
   "window_count": 0
  },
  "allowed_actions": [
   "configure_topic",
   "activate_topic",
   "collect_offline",
   "assess_volume",
   "assess_controversy"
  ],
  "checked_at": "2026-12-23T19:55:55.979719+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "configured": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "d72bd56f-25ef-4850-880e-c176c7e4c9a2",
  "data": {
   "status": "configured",
   "topic_key": "serum",
   "version": 1,
   "activation_id": null,
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:55.988271+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "ea199ac6-9591-4070-b8ab-e7fb6d24b408",
  "receipt": {
   "status": "configured",
   "topic_key": "serum",
   "version": 1,
   "activation_id": null,
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  }
 },
 "versionConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "9dc8601f-7957-43fa-9e3d-b3a18b6cbbbb",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:55.996030+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "ba028cfa-ceac-4227-af96-6cf6b5939eab",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "monitoring_topic_version_conflict",
   "expected_head": 0,
   "current_head": 1
  }
 },
 "activated": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "52f1a98d-96a7-4d07-b96b-54e9d2d5f06c",
  "data": {
   "status": "activated",
   "topic_key": "cushion",
   "version": 1,
   "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.083464+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "3e72b881-9276-4719-89cd-6b3f8bb74186",
  "receipt": {
   "status": "activated",
   "topic_key": "cushion",
   "version": 1,
   "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  }
 },
 "topicActive": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "7fd57c8a-8b29-49c5-94ac-8e2955971ed1",
  "data": {
   "topic_key": "cushion",
   "version": 1,
   "current": {
    "version": 1,
    "settings": {
     "query": "cushion",
     "cadence_minutes": 60,
     "window_minutes": 120,
     "max_records": 10,
     "retention_hours": 24,
     "source_policy_id": "offline-x"
    },
    "request_id": "topic-1",
    "recorded_by": "monitoring-operator",
    "recorded_at": "2026-10-28T12:00:00+00:00"
   },
   "revisions": [
    {
     "version": 1,
     "settings": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "request_id": "topic-1",
     "recorded_by": "monitoring-operator",
     "recorded_at": "2026-10-28T12:00:00+00:00"
    }
   ],
   "revision_count": 1,
   "revisions_truncated": false,
   "policy": {
    "context_id": "offline-x",
    "version": 1,
    "can_process": true,
    "can_display": true,
    "can_retain": true,
    "revoked": false,
    "expires_at": null
   },
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": null,
     "state": "unconfigured",
     "reason": "engagement_definition_unconfigured"
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": null,
     "model_ready": false
    }
   },
   "polling_state": "interval_blocked",
   "stalled_reason": null,
   "activations": [
    {
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "topic_version": 1,
     "request_id": "m1:activation:3e72b881-9276-4719-89cd-6b3f8bb74186",
     "next_window_end": "2026-10-28T13:00:00+00:00",
     "activated_by": "monitoring-operator",
     "activated_at": "2026-10-28T10:01:00+00:00",
     "enabled": true,
     "checked_at": "2026-12-23T19:55:56.323774+00:00"
    }
   ],
   "activation_count": 1,
   "activations_truncated": false,
   "attempts": [
    {
     "occurrence_id": "7be1358c-820b-4230-b7da-ee5e16576e26",
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "operation_id": "f6a2be5d-31cb-444a-be08-c100bdca3cdf",
     "window_id": null,
     "window_end": "2026-10-28T13:00:00+00:00",
     "topic_version": 1,
     "state": "uncertain",
     "reason": "live_x_pending_or_http_uncertain",
     "recorded_at": "2026-10-28T13:01:00+00:00",
     "requests": 1,
     "bytes_read": 2,
     "response_status": 500,
     "cooldown_seconds": 0
    },
    {
     "occurrence_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
     "window_id": "35a6558d-23ab-4e50-ab9c-942e2c15d2aa",
     "window_end": "2026-10-28T12:00:00+00:00",
     "topic_version": 1,
     "state": "collected",
     "reason": null,
     "recorded_at": "2026-10-28T12:01:00+00:00",
     "requests": 1,
     "bytes_read": 510,
     "response_status": 200,
     "cooldown_seconds": 0
    },
    {
     "occurrence_id": "2aa259cf-d23c-4f07-b5df-609223c4654c",
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "operation_id": "f74802e9-be2a-4b1b-a0f1-55b183042570",
     "window_id": "718717ec-c62f-458e-9267-460c050567c6",
     "window_end": "2026-10-28T11:00:00+00:00",
     "topic_version": 1,
     "state": "collected",
     "reason": null,
     "recorded_at": "2026-10-28T11:01:00+00:00",
     "requests": 1,
     "bytes_read": 510,
     "response_status": 200,
     "cooldown_seconds": 0
    }
   ],
   "attempt_count": 3,
   "attempts_truncated": false,
   "blocking_attempt": {
    "occurrence_id": "7be1358c-820b-4230-b7da-ee5e16576e26",
    "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
    "operation_id": "f6a2be5d-31cb-444a-be08-c100bdca3cdf",
    "window_id": null,
    "window_end": "2026-10-28T13:00:00+00:00",
    "topic_version": 1,
    "state": "uncertain",
    "reason": "live_x_pending_or_http_uncertain",
    "recorded_at": "2026-10-28T13:01:00+00:00",
    "requests": 1,
    "bytes_read": 2,
    "response_status": 500,
    "cooldown_seconds": 0
   },
   "last_collection": {
    "window_id": "35a6558d-23ab-4e50-ab9c-942e2c15d2aa",
    "window_end": "2026-10-28T12:00:00+00:00",
    "imported_at": "2026-10-28T12:01:00+00:00",
    "metrics_retrieved_at": "2026-10-28T12:01:00+00:00",
    "collection_saturated": false,
    "sample_kind": "live_page_sample"
   },
   "suggested_first_window_end": "2026-10-28T14:00:00+00:00",
   "activation_blockers": [
    "monitoring_poll_already_active"
   ],
   "window_count": 4
  },
  "allowed_actions": [
   "configure_topic",
   "pause_topic",
   "collect_offline",
   "assess_volume",
   "assess_controversy"
  ],
  "checked_at": "2026-12-23T19:55:56.424895+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "paused": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "6f333b4e-3736-45d3-8dd7-7988a7f29752",
  "data": {
   "status": "paused",
   "topic_key": "cushion",
   "version": null,
   "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.433102+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "f74d4e62-cdd2-4c85-b325-ec5737d45b44",
  "receipt": {
   "status": "paused",
   "topic_key": "cushion",
   "version": null,
   "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  }
 },
 "pausedAgain": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "babad747-1610-4e9f-bc9f-62cd5c10850a",
  "data": {
   "status": "duplicate",
   "topic_key": "cushion",
   "version": null,
   "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.440119+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "a50fc4d1-756d-4cae-91a4-08fd586532f0",
  "receipt": {
   "status": "duplicate",
   "topic_key": "cushion",
   "version": null,
   "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
   "window_id": null,
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  }
 },
 "collected": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "47291563-30d9-475a-b4a4-f0bba903daa5",
  "data": {
   "status": "duplicate",
   "topic_key": "cushion",
   "version": null,
   "activation_id": null,
   "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.472625+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "ea586b17-fda7-4fd0-b04e-c83f18455555",
  "receipt": {
   "status": "duplicate",
   "topic_key": "cushion",
   "version": null,
   "activation_id": null,
   "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
   "assessment_id": null,
   "alert_id": null,
   "outcome": null
  }
 },
 "assessedVolume": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "ff011e86-fdbd-4f80-9f1f-0750e21af4d1",
  "data": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
   "assessment_id": "1cb7870e-61fb-4da1-823e-0c4db80411d3",
   "alert_id": "7f6b417c-d3a2-47ce-88ed-4c153ac81628",
   "outcome": "significant_change"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.494901+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "4d9e9c40-c7e9-42d3-aeda-cb9daae84541",
  "receipt": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
   "assessment_id": "1cb7870e-61fb-4da1-823e-0c4db80411d3",
   "alert_id": "7f6b417c-d3a2-47ce-88ed-4c153ac81628",
   "outcome": "significant_change"
  }
 },
 "assessedVolumeAlone": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "b70e29f4-0933-4e25-b50e-9b0212e15d63",
  "data": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
   "assessment_id": "4d6e1f05-17c3-49c3-87bc-b9d1d5169647",
   "alert_id": null,
   "outcome": "not_assessable"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.509888+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "c1360a4f-506e-4f1d-8d0d-6c911c6a1db6",
  "receipt": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
   "assessment_id": "4d6e1f05-17c3-49c3-87bc-b9d1d5169647",
   "alert_id": null,
   "outcome": "not_assessable"
  }
 },
 "assessedControversy": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "ddfd431a-e137-47e2-8a99-40fd4b87749c",
  "data": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
   "assessment_id": "8a0be210-a69a-4833-b981-6771d3af8a97",
   "alert_id": "847a33c2-7319-4a88-a046-404f1409d8bc",
   "outcome": "possible_controversy"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.660843+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "ee9fe314-7b39-431a-b0ab-67529ffb0343",
  "receipt": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
   "assessment_id": "8a0be210-a69a-4833-b981-6771d3af8a97",
   "alert_id": "847a33c2-7319-4a88-a046-404f1409d8bc",
   "outcome": "possible_controversy"
  }
 },
 "refused": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "6269b4d6-3d5f-4131-86c7-1599c7ea5e58",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.674644+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "242da7d4-c58f-469e-88f1-ee4ea8f0233c",
  "error": {
   "code": "invalid_request",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "invalid_recent_x_window"
  }
 },
 "topics": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "1272ee44-339a-4f32-86a4-e2b745672681",
  "data": {
   "topics": [
    {
     "topic_key": "cushion",
     "version": 1,
     "query": "cushion",
     "polling_state": "paused",
     "last_collection": {
      "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
      "window_end": "2026-10-28T09:00:00+00:00",
      "imported_at": "2026-10-28T13:01:00+00:00",
      "metrics_retrieved_at": null,
      "collection_saturated": null,
      "sample_kind": "synthetic_sample"
     }
    },
    {
     "topic_key": "serum",
     "version": 1,
     "query": "serum",
     "polling_state": "not_activated",
     "last_collection": null
    }
   ],
   "topic_count": 2,
   "topics_truncated": false,
   "defaults": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 50,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "policies": [
    {
     "context_id": "offline-x",
     "version": 1,
     "can_process": true,
     "can_display": true,
     "can_retain": true,
     "revoked": false,
     "expires_at": null
    }
   ],
   "policy_count": 1,
   "policies_truncated": false,
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": null,
     "state": "unconfigured",
     "reason": "engagement_definition_unconfigured"
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": null,
     "model_ready": false
    }
   },
   "monitoring_operator": true,
   "offline_route": true,
   "campaign_required": false
  },
  "allowed_actions": [
   "configure_topic"
  ],
  "checked_at": "2026-12-23T19:55:56.689299+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "topic": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "08cfc17a-dd15-485a-99d3-2abe83e2d218",
  "data": {
   "topic_key": "cushion",
   "version": 1,
   "current": {
    "version": 1,
    "settings": {
     "query": "cushion",
     "cadence_minutes": 60,
     "window_minutes": 120,
     "max_records": 10,
     "retention_hours": 24,
     "source_policy_id": "offline-x"
    },
    "request_id": "topic-1",
    "recorded_by": "monitoring-operator",
    "recorded_at": "2026-10-28T12:00:00+00:00"
   },
   "revisions": [
    {
     "version": 1,
     "settings": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "request_id": "topic-1",
     "recorded_by": "monitoring-operator",
     "recorded_at": "2026-10-28T12:00:00+00:00"
    }
   ],
   "revision_count": 1,
   "revisions_truncated": false,
   "policy": {
    "context_id": "offline-x",
    "version": 1,
    "can_process": true,
    "can_display": true,
    "can_retain": true,
    "revoked": false,
    "expires_at": null
   },
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": null,
     "state": "unconfigured",
     "reason": "engagement_definition_unconfigured"
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": null,
     "model_ready": false
    }
   },
   "polling_state": "paused",
   "stalled_reason": null,
   "activations": [
    {
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "topic_version": 1,
     "request_id": "m1:activation:3e72b881-9276-4719-89cd-6b3f8bb74186",
     "next_window_end": "2026-10-28T13:00:00+00:00",
     "activated_by": "monitoring-operator",
     "activated_at": "2026-10-28T10:01:00+00:00",
     "enabled": false,
     "checked_at": "2026-12-23T19:55:56.323774+00:00"
    }
   ],
   "activation_count": 1,
   "activations_truncated": false,
   "attempts": [
    {
     "occurrence_id": "7be1358c-820b-4230-b7da-ee5e16576e26",
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "operation_id": "f6a2be5d-31cb-444a-be08-c100bdca3cdf",
     "window_id": null,
     "window_end": "2026-10-28T13:00:00+00:00",
     "topic_version": 1,
     "state": "uncertain",
     "reason": "live_x_pending_or_http_uncertain",
     "recorded_at": "2026-10-28T13:01:00+00:00",
     "requests": 1,
     "bytes_read": 2,
     "response_status": 500,
     "cooldown_seconds": 0
    },
    {
     "occurrence_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
     "window_id": "35a6558d-23ab-4e50-ab9c-942e2c15d2aa",
     "window_end": "2026-10-28T12:00:00+00:00",
     "topic_version": 1,
     "state": "collected",
     "reason": null,
     "recorded_at": "2026-10-28T12:01:00+00:00",
     "requests": 1,
     "bytes_read": 510,
     "response_status": 200,
     "cooldown_seconds": 0
    },
    {
     "occurrence_id": "2aa259cf-d23c-4f07-b5df-609223c4654c",
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "operation_id": "f74802e9-be2a-4b1b-a0f1-55b183042570",
     "window_id": "718717ec-c62f-458e-9267-460c050567c6",
     "window_end": "2026-10-28T11:00:00+00:00",
     "topic_version": 1,
     "state": "collected",
     "reason": null,
     "recorded_at": "2026-10-28T11:01:00+00:00",
     "requests": 1,
     "bytes_read": 510,
     "response_status": 200,
     "cooldown_seconds": 0
    }
   ],
   "attempt_count": 3,
   "attempts_truncated": false,
   "blocking_attempt": null,
   "last_collection": {
    "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
    "window_end": "2026-10-28T09:00:00+00:00",
    "imported_at": "2026-10-28T13:01:00+00:00",
    "metrics_retrieved_at": null,
    "collection_saturated": null,
    "sample_kind": "synthetic_sample"
   },
   "suggested_first_window_end": "2026-10-28T14:00:00+00:00",
   "activation_blockers": [],
   "window_count": 5
  },
  "allowed_actions": [
   "configure_topic",
   "activate_topic",
   "collect_offline",
   "assess_volume",
   "assess_controversy"
  ],
  "checked_at": "2026-12-23T19:55:56.708909+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "windows": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "62740516-28e7-4c05-959b-fee0bfcd43d0",
  "data": {
   "topic_key": "cushion",
   "windows": [
    {
     "window_id": "35a6558d-23ab-4e50-ab9c-942e2c15d2aa",
     "topic_version": 1,
     "window_start": "2026-10-28T10:00:00+00:00",
     "window_end": "2026-10-28T12:00:00+00:00",
     "imported_at": "2026-10-28T12:01:00+00:00",
     "collected_by": "x-worker",
     "collection_status": "partial",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:01:00+00:00",
     "retrieval_bound_seconds": 0.004173416993580759,
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "baseline_state": "available",
     "baseline_window_id": "718717ec-c62f-458e-9267-460c050567c6"
    },
    {
     "window_id": "718717ec-c62f-458e-9267-460c050567c6",
     "topic_version": 1,
     "window_start": "2026-10-28T09:00:00+00:00",
     "window_end": "2026-10-28T11:00:00+00:00",
     "imported_at": "2026-10-28T11:01:00+00:00",
     "collected_by": "x-worker",
     "collection_status": "partial",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T11:01:00+00:00",
     "retrieval_bound_seconds": 0.007866083004046232,
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "baseline_state": "unavailable",
     "baseline_window_id": null
    },
    {
     "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
     "topic_version": 1,
     "window_start": "2026-10-28T08:00:00+00:00",
     "window_end": "2026-10-28T10:00:00+00:00",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collected_by": "monitoring-operator",
     "collection_status": "partial",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "activation_id": null,
     "baseline_state": "not_periodic",
     "baseline_window_id": null
    },
    {
     "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
     "topic_version": 1,
     "window_start": "2026-10-28T07:00:00+00:00",
     "window_end": "2026-10-28T09:00:00+00:00",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collected_by": "monitoring-operator",
     "collection_status": "complete",
     "sample_kind": "synthetic_sample",
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "retrieval_bound_seconds": null,
     "activation_id": null,
     "baseline_state": "not_periodic",
     "baseline_window_id": null
    },
    {
     "window_id": "20fa8963-4bfc-4892-8a4d-37c55084ae21",
     "topic_version": 1,
     "window_start": "2026-10-28T06:00:00+00:00",
     "window_end": "2026-10-28T08:00:00+00:00",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collected_by": "monitoring-operator",
     "collection_status": "partial",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "activation_id": null,
     "baseline_state": "not_periodic",
     "baseline_window_id": null
    }
   ],
   "window_count": 5,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.723680+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "windowsPage": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "68a462cb-2185-40dc-8c95-5c02201c318d",
  "data": {
   "topic_key": "cushion",
   "windows": [
    {
     "window_id": "35a6558d-23ab-4e50-ab9c-942e2c15d2aa",
     "topic_version": 1,
     "window_start": "2026-10-28T10:00:00+00:00",
     "window_end": "2026-10-28T12:00:00+00:00",
     "imported_at": "2026-10-28T12:01:00+00:00",
     "collected_by": "x-worker",
     "collection_status": "partial",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:01:00+00:00",
     "retrieval_bound_seconds": 0.004173416993580759,
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "baseline_state": "available",
     "baseline_window_id": "718717ec-c62f-458e-9267-460c050567c6"
    },
    {
     "window_id": "718717ec-c62f-458e-9267-460c050567c6",
     "topic_version": 1,
     "window_start": "2026-10-28T09:00:00+00:00",
     "window_end": "2026-10-28T11:00:00+00:00",
     "imported_at": "2026-10-28T11:01:00+00:00",
     "collected_by": "x-worker",
     "collection_status": "partial",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T11:01:00+00:00",
     "retrieval_bound_seconds": 0.007866083004046232,
     "activation_id": "675e4856-edc4-4c52-8dfa-d6b21d71a832",
     "baseline_state": "unavailable",
     "baseline_window_id": null
    }
   ],
   "window_count": 5,
   "next_cursor": "1793185200000000"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.733414+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "captures": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "02578132-b8e9-4270-a3f7-6ced0917fd9a",
  "data": {
   "topic_key": "cushion",
   "captures": [
    {
     "observation_id": "5e4ed29b-2186-486f-896f-5d7a13866d7b",
     "native_id": "900",
     "capture_id": "offline-900",
     "source_reference": "https://x.com/i/status/900",
     "state": "available",
     "body": {
      "text": "cushion offline 900",
      "metrics": {}
     },
     "captured_at": "2026-10-28T08:35:00+00:00",
     "published_at": "2026-10-28T08:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T13:01:00+00:00",
     "retain_until": "2026-10-29T08:35:00+00:00",
     "missing_fields": [
      "metric_measured_at",
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "0bbe09292ab3231dac596f2a3b901e19491dfdf82756eedd527d40f1fdf3751e",
      "requests": 1,
      "bytes_read": 465,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "9619c749-89bf-4f1e-a0a5-62bc98dfe79c",
     "native_id": "901",
     "capture_id": "offline-901",
     "source_reference": "https://x.com/i/status/901",
     "state": "available",
     "body": {
      "text": "cushion offline 901",
      "metrics": {}
     },
     "captured_at": "2026-10-28T08:35:00+00:00",
     "published_at": "2026-10-28T08:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T13:01:00+00:00",
     "retain_until": "2026-10-29T08:35:00+00:00",
     "missing_fields": [
      "metric_measured_at",
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "0bbe09292ab3231dac596f2a3b901e19491dfdf82756eedd527d40f1fdf3751e",
      "requests": 1,
      "bytes_read": 465,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "01e3587a-f246-46dd-90a0-c00a1721d829",
     "native_id": "402",
     "capture_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1:402",
     "source_reference": "https://x.com/i/status/402",
     "state": "available",
     "body": {
      "text": "cushion sample 402",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:01:00+00:00",
     "retain_until": "2026-10-29T12:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
      "response_sha256": "fd2055d8a46dbee08ec848e5f1ca13e453101056504a8d5604f30bf6d751adff",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.004173416993580759,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:01:00+00:00",
      "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "3dc48014-6725-4ea0-bc5b-ebfb2e62c463",
     "native_id": "105",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:105",
     "source_reference": "https://x.com/i/status/105",
     "state": "available",
     "body": {
      "text": "cushion sample 105",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "58d1b319-f0da-423e-98e9-345fd988567c",
     "native_id": "102",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:102",
     "source_reference": "https://x.com/i/status/102",
     "state": "available",
     "body": {
      "text": "cushion sample 102",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "5c74035a-492e-4062-b90b-02faab72893c",
     "native_id": "100",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:100",
     "source_reference": "https://x.com/i/status/100",
     "state": "available",
     "body": {
      "text": "cushion sample 100",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "6c6bb2a0-ac0c-44ad-a374-caedd8756612",
     "native_id": "302",
     "capture_id": "2aa259cf-d23c-4f07-b5df-609223c4654c:302",
     "source_reference": "https://x.com/i/status/302",
     "state": "available",
     "body": {
      "text": "cushion sample 302",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T10:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T11:01:00+00:00",
     "retain_until": "2026-10-29T11:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "2aa259cf-d23c-4f07-b5df-609223c4654c",
      "response_sha256": "c0237d904b376089d2f81383842e9d8cdd219824dff7023fe7966490ec668a24",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007866083004046232,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T11:01:00+00:00",
      "operation_id": "f74802e9-be2a-4b1b-a0f1-55b183042570",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "7e5873f7-86de-4c8c-be82-11cdd391ad7d",
     "native_id": "301",
     "capture_id": "2aa259cf-d23c-4f07-b5df-609223c4654c:301",
     "source_reference": "https://x.com/i/status/301",
     "state": "available",
     "body": {
      "text": "cushion sample 301",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T10:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T11:01:00+00:00",
     "retain_until": "2026-10-29T11:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "2aa259cf-d23c-4f07-b5df-609223c4654c",
      "response_sha256": "c0237d904b376089d2f81383842e9d8cdd219824dff7023fe7966490ec668a24",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007866083004046232,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T11:01:00+00:00",
      "operation_id": "f74802e9-be2a-4b1b-a0f1-55b183042570",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "82e87865-bc8c-419c-b64a-63019381db46",
     "native_id": "400",
     "capture_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1:400",
     "source_reference": "https://x.com/i/status/400",
     "state": "available",
     "body": {
      "text": "cushion sample 400",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:01:00+00:00",
     "retain_until": "2026-10-29T12:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
      "response_sha256": "fd2055d8a46dbee08ec848e5f1ca13e453101056504a8d5604f30bf6d751adff",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.004173416993580759,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:01:00+00:00",
      "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "975e912c-14ee-466d-94d1-ac6736db54e4",
     "native_id": "104",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:104",
     "source_reference": "https://x.com/i/status/104",
     "state": "available",
     "body": {
      "text": "cushion sample 104",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "a4630f60-43a1-4f75-b773-fead6283bbaa",
     "native_id": "401",
     "capture_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1:401",
     "source_reference": "https://x.com/i/status/401",
     "state": "available",
     "body": {
      "text": "cushion sample 401",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:01:00+00:00",
     "retain_until": "2026-10-29T12:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
      "response_sha256": "fd2055d8a46dbee08ec848e5f1ca13e453101056504a8d5604f30bf6d751adff",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.004173416993580759,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:01:00+00:00",
      "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "a8608695-bbbc-4329-bd2a-598b219650c6",
     "native_id": "106",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:106",
     "source_reference": "https://x.com/i/status/106",
     "state": "available",
     "body": {
      "text": "cushion sample 106",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "aaea498e-3861-4f2a-a538-86a320c7a61d",
     "native_id": "101",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:101",
     "source_reference": "https://x.com/i/status/101",
     "state": "available",
     "body": {
      "text": "cushion sample 101",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "b8e482d6-d8eb-4ef3-9e04-5a4b965f5ef3",
     "native_id": "107",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:107",
     "source_reference": "https://x.com/i/status/107",
     "state": "available",
     "body": {
      "text": "cushion sample 107",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "c343d036-3dd5-4aec-a98d-416ea989bac1",
     "native_id": "103",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:103",
     "source_reference": "https://x.com/i/status/103",
     "state": "available",
     "body": {
      "text": "cushion sample 103",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "d0de1910-5fd2-4ef7-ab3e-de610a9dc28f",
     "native_id": "109",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:109",
     "source_reference": "https://x.com/i/status/109",
     "state": "available",
     "body": {
      "text": "cushion sample 109",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "d8c6d0a3-1c78-4524-8cb2-a2df736dd8c2",
     "native_id": "108",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:108",
     "source_reference": "https://x.com/i/status/108",
     "state": "available",
     "body": {
      "text": "cushion sample 108",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "e1ae6ca1-564a-41f9-99e7-a947024ea39f",
     "native_id": "2",
     "capture_id": "c85bd403-2db4-43da-bde8-1380f5f156ba:2",
     "source_reference": "https://x.com/i/status/2",
     "state": "available",
     "body": {
      "text": "cushion sample 2",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T07:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "c85bd403-2db4-43da-bde8-1380f5f156ba",
      "response_sha256": "229c34f206df47f5b3b81b55e8d8e9c05223190ea67ca552ce1bd9672a4ab9e5",
      "requests": 1,
      "bytes_read": 345,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 2,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "ec5a00d0-c263-4666-a71d-81d236651cc9",
     "native_id": "1",
     "capture_id": "c85bd403-2db4-43da-bde8-1380f5f156ba:1",
     "source_reference": "https://x.com/i/status/1",
     "state": "available",
     "body": {
      "text": "cushion sample 1",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T07:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "c85bd403-2db4-43da-bde8-1380f5f156ba",
      "response_sha256": "229c34f206df47f5b3b81b55e8d8e9c05223190ea67ca552ce1bd9672a4ab9e5",
      "requests": 1,
      "bytes_read": 345,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 2,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "fc70f8e5-734d-4176-9478-49ed130bec0d",
     "native_id": "300",
     "capture_id": "2aa259cf-d23c-4f07-b5df-609223c4654c:300",
     "source_reference": "https://x.com/i/status/300",
     "state": "available",
     "body": {
      "text": "cushion sample 300",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T10:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T11:01:00+00:00",
     "retain_until": "2026-10-29T11:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "2aa259cf-d23c-4f07-b5df-609223c4654c",
      "response_sha256": "c0237d904b376089d2f81383842e9d8cdd219824dff7023fe7966490ec668a24",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007866083004046232,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T11:01:00+00:00",
      "operation_id": "f74802e9-be2a-4b1b-a0f1-55b183042570",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "e45d98cfdb0a506e3b1e12fea77692edf87e4d9680b1ddd7cbadd36eaaced333"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "window": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "9bb3a832-49d2-441b-a797-9bb89a22eb24",
  "data": {
   "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
   "topic_key": "cushion",
   "topic_version": 1,
   "configuration": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 10,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "window_start": "2026-10-28T08:00:00+00:00",
   "window_end": "2026-10-28T10:00:00+00:00",
   "coverage": {
    "collection_status": "partial",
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
    "publication_before": "2026-10-28T10:00:00+00:00",
    "baseline": null,
    "limits": "limits_live_page"
   },
   "acquisition": {
    "route": "x-recent-search",
    "version": "x-recent-search-v1",
    "synthetic": false,
    "declared_coverage": "partial",
    "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
    "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
    "requests": 1,
    "bytes_read": 1651,
    "request_bytes": 222,
    "response_status": 200,
    "cooldown_seconds": 0,
    "elapsed_seconds": 0.25,
    "returned_records": 10,
    "pagination_remaining": true,
    "retrieved_at": "2026-10-28T10:01:00+00:00",
    "policy_context_id": "offline-x",
    "policy_version": 1,
    "max_records": 10,
    "sampling": {
     "method": "literal-query-recent-page-v1",
     "record_schema": "x-api-v2-recent-v1",
     "file_record_limit": 10,
     "file_byte_limit": 65536,
     "max_seconds": 20
    },
    "bounds": {
     "max_requests": 1,
     "max_records": 10,
     "max_response_bytes": 65536,
     "max_request_bytes": 2048,
     "minimum_interval_seconds": 2,
     "max_elapsed_seconds": 20,
     "socket_timeout_seconds": 15
    }
   },
   "sample_kind": "live_page_sample",
   "collected_by": "monitoring-operator",
   "imported_at": "2026-10-28T10:01:00+00:00",
   "collection_saturated": true,
   "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
   "retrieval_bound_seconds": 0.25,
   "sample_class": "saturated_sample",
   "current_permissions": {
    "process": true,
    "display": true,
    "retain": true
   },
   "support_permitted": true,
   "member_count": 10,
   "members": [
    {
     "observation_id": "5c74035a-492e-4062-b90b-02faab72893c",
     "native_id": "100",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:100",
     "source_reference": "https://x.com/i/status/100",
     "state": "available",
     "body": {
      "text": "cushion sample 100",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "aaea498e-3861-4f2a-a538-86a320c7a61d",
     "native_id": "101",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:101",
     "source_reference": "https://x.com/i/status/101",
     "state": "available",
     "body": {
      "text": "cushion sample 101",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "58d1b319-f0da-423e-98e9-345fd988567c",
     "native_id": "102",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:102",
     "source_reference": "https://x.com/i/status/102",
     "state": "available",
     "body": {
      "text": "cushion sample 102",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "c343d036-3dd5-4aec-a98d-416ea989bac1",
     "native_id": "103",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:103",
     "source_reference": "https://x.com/i/status/103",
     "state": "available",
     "body": {
      "text": "cushion sample 103",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "975e912c-14ee-466d-94d1-ac6736db54e4",
     "native_id": "104",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:104",
     "source_reference": "https://x.com/i/status/104",
     "state": "available",
     "body": {
      "text": "cushion sample 104",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "3dc48014-6725-4ea0-bc5b-ebfb2e62c463",
     "native_id": "105",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:105",
     "source_reference": "https://x.com/i/status/105",
     "state": "available",
     "body": {
      "text": "cushion sample 105",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "a8608695-bbbc-4329-bd2a-598b219650c6",
     "native_id": "106",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:106",
     "source_reference": "https://x.com/i/status/106",
     "state": "available",
     "body": {
      "text": "cushion sample 106",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "b8e482d6-d8eb-4ef3-9e04-5a4b965f5ef3",
     "native_id": "107",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:107",
     "source_reference": "https://x.com/i/status/107",
     "state": "available",
     "body": {
      "text": "cushion sample 107",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "d8c6d0a3-1c78-4524-8cb2-a2df736dd8c2",
     "native_id": "108",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:108",
     "source_reference": "https://x.com/i/status/108",
     "state": "available",
     "body": {
      "text": "cushion sample 108",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "d0de1910-5fd2-4ef7-ab3e-de610a9dc28f",
     "native_id": "109",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:109",
     "source_reference": "https://x.com/i/status/109",
     "state": "available",
     "body": {
      "text": "cushion sample 109",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "cb7a8b2f46caac1f204204a2e643461f5b8918f6655f95b54f91d343459a0672"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "windowOffline": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "3c624c5e-f19b-4c9f-85a4-9285691f39fb",
  "data": {
   "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
   "topic_key": "cushion",
   "topic_version": 1,
   "configuration": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 10,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "window_start": "2026-10-28T07:00:00+00:00",
   "window_end": "2026-10-28T09:00:00+00:00",
   "coverage": {
    "collection_status": "complete",
    "market_coverage": "unknown",
    "scanned_records": 2,
    "unassessable_records": 0,
    "duplicate_records": 0,
    "withdrawn_records": 0,
    "record_limit_reached": false,
    "selected_records": 2,
    "query": "cushion",
    "field_coverage": "partial",
    "publication_from": "2026-10-28T07:00:00+00:00",
    "publication_before": "2026-10-28T09:00:00+00:00",
    "baseline": null,
    "limits": "limits_offline_fixture"
   },
   "acquisition": {
    "route": "offline-x-json",
    "version": "offline-x-v1",
    "synthetic": true,
    "declared_coverage": "complete",
    "fixture_sha256": "0bbe09292ab3231dac596f2a3b901e19491dfdf82756eedd527d40f1fdf3751e",
    "requests": 1,
    "bytes_read": 465,
    "policy_context_id": "offline-x",
    "policy_version": 1,
    "max_records": 10,
    "sampling": {
     "method": "literal-query-capture-order-v1",
     "record_schema": "offline-x-record-v1",
     "file_record_limit": 200,
     "file_byte_limit": 262144
    }
   },
   "sample_kind": "synthetic_sample",
   "collected_by": "monitoring-operator",
   "imported_at": "2026-10-28T13:01:00+00:00",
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
   "member_count": 2,
   "members": [
    {
     "observation_id": "5e4ed29b-2186-486f-896f-5d7a13866d7b",
     "native_id": "900",
     "capture_id": "offline-900",
     "source_reference": "https://x.com/i/status/900",
     "state": "available",
     "body": {
      "text": "cushion offline 900",
      "metrics": {}
     },
     "captured_at": "2026-10-28T08:35:00+00:00",
     "published_at": "2026-10-28T08:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T13:01:00+00:00",
     "retain_until": "2026-10-29T08:35:00+00:00",
     "missing_fields": [
      "metric_measured_at",
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "0bbe09292ab3231dac596f2a3b901e19491dfdf82756eedd527d40f1fdf3751e",
      "requests": 1,
      "bytes_read": 465,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "9619c749-89bf-4f1e-a0a5-62bc98dfe79c",
     "native_id": "901",
     "capture_id": "offline-901",
     "source_reference": "https://x.com/i/status/901",
     "state": "available",
     "body": {
      "text": "cushion offline 901",
      "metrics": {}
     },
     "captured_at": "2026-10-28T08:35:00+00:00",
     "published_at": "2026-10-28T08:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T13:01:00+00:00",
     "retain_until": "2026-10-29T08:35:00+00:00",
     "missing_fields": [
      "metric_measured_at",
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "0bbe09292ab3231dac596f2a3b901e19491dfdf82756eedd527d40f1fdf3751e",
      "requests": 1,
      "bytes_read": 465,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "cc513153bb5e70a621cf42f333d25072dc35143d4f884270276ec0ab094fcfc9"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "windowPeriodic": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "84a848a9-0ed8-42fa-a8c0-0a0ca1a868c0",
  "data": {
   "window_id": "35a6558d-23ab-4e50-ab9c-942e2c15d2aa",
   "topic_key": "cushion",
   "topic_version": 1,
   "configuration": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 10,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "window_start": "2026-10-28T10:00:00+00:00",
   "window_end": "2026-10-28T12:00:00+00:00",
   "coverage": {
    "collection_status": "partial",
    "market_coverage": "unknown",
    "scanned_records": 3,
    "unassessable_records": 0,
    "duplicate_records": 0,
    "withdrawn_records": 0,
    "record_limit_reached": false,
    "selected_records": 3,
    "query": "cushion",
    "field_coverage": "partial",
    "publication_from": "2026-10-28T10:00:00+00:00",
    "publication_before": "2026-10-28T12:00:00+00:00",
    "baseline": null,
    "limits": "limits_live_page"
   },
   "acquisition": {
    "route": "x-recent-search",
    "version": "x-recent-search-v1",
    "synthetic": false,
    "declared_coverage": "partial",
    "response_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
    "response_sha256": "fd2055d8a46dbee08ec848e5f1ca13e453101056504a8d5604f30bf6d751adff",
    "requests": 1,
    "bytes_read": 510,
    "request_bytes": 222,
    "response_status": 200,
    "cooldown_seconds": 0,
    "elapsed_seconds": 0.004173416993580759,
    "returned_records": 3,
    "pagination_remaining": false,
    "retrieved_at": "2026-10-28T12:01:00+00:00",
    "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
    "policy_context_id": "offline-x",
    "policy_version": 1,
    "max_records": 10,
    "sampling": {
     "method": "literal-query-recent-page-v1",
     "record_schema": "x-api-v2-recent-v1",
     "file_record_limit": 10,
     "file_byte_limit": 65536,
     "max_seconds": 20
    },
    "bounds": {
     "max_requests": 1,
     "max_records": 10,
     "max_response_bytes": 65536,
     "max_request_bytes": 2048,
     "minimum_interval_seconds": 2,
     "max_elapsed_seconds": 20,
     "socket_timeout_seconds": 15
    }
   },
   "sample_kind": "live_page_sample",
   "collected_by": "x-worker",
   "imported_at": "2026-10-28T12:01:00+00:00",
   "collection_saturated": false,
   "metrics_retrieved_at": "2026-10-28T12:01:00+00:00",
   "retrieval_bound_seconds": 0.004173416993580759,
   "sample_class": "complete_sample",
   "current_permissions": {
    "process": true,
    "display": true,
    "retain": true
   },
   "support_permitted": true,
   "member_count": 3,
   "members": [
    {
     "observation_id": "82e87865-bc8c-419c-b64a-63019381db46",
     "native_id": "400",
     "capture_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1:400",
     "source_reference": "https://x.com/i/status/400",
     "state": "available",
     "body": {
      "text": "cushion sample 400",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:01:00+00:00",
     "retain_until": "2026-10-29T12:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
      "response_sha256": "fd2055d8a46dbee08ec848e5f1ca13e453101056504a8d5604f30bf6d751adff",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.004173416993580759,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:01:00+00:00",
      "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "a4630f60-43a1-4f75-b773-fead6283bbaa",
     "native_id": "401",
     "capture_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1:401",
     "source_reference": "https://x.com/i/status/401",
     "state": "available",
     "body": {
      "text": "cushion sample 401",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:01:00+00:00",
     "retain_until": "2026-10-29T12:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
      "response_sha256": "fd2055d8a46dbee08ec848e5f1ca13e453101056504a8d5604f30bf6d751adff",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.004173416993580759,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:01:00+00:00",
      "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "01e3587a-f246-46dd-90a0-c00a1721d829",
     "native_id": "402",
     "capture_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1:402",
     "source_reference": "https://x.com/i/status/402",
     "state": "available",
     "body": {
      "text": "cushion sample 402",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:01:00+00:00",
     "retain_until": "2026-10-29T12:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "57aa3841-e821-4c5a-8b6c-067aee77d1e1",
      "response_sha256": "fd2055d8a46dbee08ec848e5f1ca13e453101056504a8d5604f30bf6d751adff",
      "requests": 1,
      "bytes_read": 510,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.004173416993580759,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:01:00+00:00",
      "operation_id": "b5b22128-7344-45aa-ad35-293c344b3402",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "9ecd659e277b4dc33be24d327e47ef76162dbbef07e4b83722d44a2bb557cf7e"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "capture": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "f0276d2b-5554-4ef2-b9b7-d24602b6a399",
  "data": {
   "observation_id": "5e4ed29b-2186-486f-896f-5d7a13866d7b",
   "native_id": "900",
   "capture_id": "offline-900",
   "source_reference": "https://x.com/i/status/900",
   "state": "available",
   "body": {
    "text": "cushion offline 900",
    "metrics": {}
   },
   "captured_at": "2026-10-28T08:35:00+00:00",
   "published_at": "2026-10-28T08:30:00+00:00",
   "metric_measured_at": null,
   "imported_at": "2026-10-28T13:01:00+00:00",
   "retain_until": "2026-10-29T08:35:00+00:00",
   "missing_fields": [
    "metric_measured_at",
    "like_count",
    "repost_count",
    "reply_count",
    "view_count"
   ],
   "policy_context_id": "offline-x",
   "acquisition": {
    "route": "offline-x-json",
    "version": "offline-x-v1",
    "synthetic": true,
    "declared_coverage": "complete",
    "fixture_sha256": "0bbe09292ab3231dac596f2a3b901e19491dfdf82756eedd527d40f1fdf3751e",
    "requests": 1,
    "bytes_read": 465,
    "policy_context_id": "offline-x",
    "policy_version": 1,
    "max_records": 10,
    "sampling": {
     "method": "literal-query-capture-order-v1",
     "record_schema": "offline-x-record-v1",
     "file_record_limit": 200,
     "file_byte_limit": 262144
    }
   },
   "metric_definitions": [
    "like_count",
    "repost_count",
    "reply_count",
    "view_count"
   ]
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "9d2a79f5966b796aaf48a65c084e11aad79c69bd7bfcf86a7227e04bf7c27f7a"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "historyVolume": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "abf0fa73-0c13-4309-b5b2-822c8d0903a0",
  "data": {
   "method": "volume",
   "topic_key": null,
   "assessments": [
    {
     "assessment_id": "4d6e1f05-17c3-49c3-87bc-b9d1d5169647",
     "alert_id": null,
     "outcome": "not_assessable",
     "status": null,
     "reason": null,
     "current_support": "available",
     "method_version": "distinct-post-volume-live-page-v1",
     "limitations": [
      "baseline_missing"
     ],
     "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
     "baseline_window_id": null,
     "recorded_by": "monitoring-operator",
     "actor_kind": "human",
     "recorded_at": "2026-10-28T13:01:00+00:00"
    },
    {
     "assessment_id": "1cb7870e-61fb-4da1-823e-0c4db80411d3",
     "alert_id": "7f6b417c-d3a2-47ce-88ed-4c153ac81628",
     "outcome": "significant_change",
     "status": null,
     "reason": null,
     "current_support": "available",
     "method_version": "distinct-post-volume-live-page-v1",
     "limitations": [
      "collection_saturated"
     ],
     "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
     "baseline_window_id": "20fa8963-4bfc-4892-8a4d-37c55084ae21",
     "recorded_by": "monitoring-operator",
     "actor_kind": "human",
     "recorded_at": "2026-10-28T13:01:00+00:00"
    }
   ],
   "assessment_count": 2,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.821177+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "historyControversy": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "875d6657-67a3-4a4c-acb0-b44f887b6406",
  "data": {
   "method": "controversy",
   "topic_key": "cushion",
   "assessments": [
    {
     "assessment_id": "8a0be210-a69a-4833-b981-6771d3af8a97",
     "alert_id": "847a33c2-7319-4a88-a046-404f1409d8bc",
     "outcome": "possible_controversy",
     "status": "succeeded",
     "reason": null,
     "current_support": "available",
     "method_version": "bounded-quality-controversy-live-page-v1",
     "limitations": [
      "collection_saturated",
      "language_and_usefulness_not_human_validated",
      "no_baseline_no_change_claim",
      "no_external_search_or_scope_authority",
      "not_complete_market_coverage",
      "positions_need_not_address_same_proposition",
      "provisional_automated_interpretation",
      "semantic_entailment_not_verified",
      "source_claims_not_independent_verification"
     ],
     "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
     "baseline_window_id": null,
     "recorded_by": "monitoring-operator",
     "actor_kind": "human",
     "recorded_at": "2026-10-28T13:01:00+00:00"
    }
   ],
   "assessment_count": 1,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.835791+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "volume": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "b35dbc33-eef2-46cf-8eb6-c9aa6a25f2ca",
  "data": {
   "assessment_id": "1cb7870e-61fb-4da1-823e-0c4db80411d3",
   "method": "volume",
   "alert_id": "7f6b417c-d3a2-47ce-88ed-4c153ac81628",
   "notification_id": "7d50829d-14a6-4c7d-80f3-33a8534d6ace",
   "outcome": "significant_change",
   "current_support": "available",
   "limitations": [
    "collection_saturated"
   ],
   "method_document": {
    "name": "distinct_native_post_volume",
    "version": "distinct-post-volume-live-page-v1",
    "significance": "configured_threshold_signal",
    "configuration": {
     "minimum_baseline_posts": 1,
     "minimum_increase_posts": 3,
     "minimum_ratio": 3
    },
    "metric": "metric_distinct_posts",
    "uncertainty": "uncertainty_volume_live_page"
   },
   "windows": {
    "baseline": {
     "window_id": "20fa8963-4bfc-4892-8a4d-37c55084ae21",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T06:00:00+00:00",
     "window_end": "2026-10-28T08:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 2,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 2,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T06:00:00+00:00",
      "publication_before": "2026-10-28T08:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "c85bd403-2db4-43da-bde8-1380f5f156ba",
      "response_sha256": "229c34f206df47f5b3b81b55e8d8e9c05223190ea67ca552ce1bd9672a4ab9e5",
      "requests": 1,
      "bytes_read": 345,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 2,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 2
    },
    "detection": {
     "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T08:00:00+00:00",
     "window_end": "2026-10-28T10:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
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
      "publication_before": "2026-10-28T10:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "saturated_sample",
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
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "comparison": {
    "baseline_posts": 2,
    "detection_posts": 10,
    "increase_posts": 8,
    "ratio": 5.0,
    "count_bound": "lower_bound"
   },
   "result_statement": {
    "decision": {
     "code": "significant_change",
     "data": {
      "outcome": "significant_change"
     }
    },
    "population": {
     "code": "distinct_x_posts",
     "data": {
      "topic_key": "cushion"
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "saturated_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": "complete_sample"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T06:00:00+00:00",
      "baseline_end": "2026-10-28T08:00:00+00:00",
      "start": "2026-10-28T08:00:00+00:00",
      "end": "2026-10-28T10:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "distinct-post-volume-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_lower_bound",
     "data": {
      "baseline_posts": 2,
      "detection_posts": 10,
      "increase_posts": 8,
      "ratio": 5.0
     }
    },
    "uncertainty": {
     "code": "uncertainty_volume_live_page",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "collection_saturated"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "d1143f684c4ac387f446b6db12062f0e90ca37a80c94b90c94ef34fab446ae89"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "volumeAlone": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "137d03ab-697c-4a69-8f05-8514aa812303",
  "data": {
   "assessment_id": "4d6e1f05-17c3-49c3-87bc-b9d1d5169647",
   "method": "volume",
   "alert_id": null,
   "notification_id": null,
   "outcome": "not_assessable",
   "current_support": "available",
   "limitations": [
    "baseline_missing"
   ],
   "method_document": {
    "name": "distinct_native_post_volume",
    "version": "distinct-post-volume-live-page-v1",
    "significance": "configured_threshold_signal",
    "configuration": {
     "minimum_baseline_posts": 1,
     "minimum_increase_posts": 3,
     "minimum_ratio": 3
    },
    "metric": "metric_distinct_posts",
    "uncertainty": "uncertainty_volume_live_page"
   },
   "windows": {
    "baseline": null,
    "detection": {
     "window_id": "e7d0dc72-7edb-4a5b-91d0-b38437460632",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T07:00:00+00:00",
     "window_end": "2026-10-28T09:00:00+00:00",
     "coverage": {
      "collection_status": "complete",
      "market_coverage": "unknown",
      "scanned_records": 2,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 2,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T07:00:00+00:00",
      "publication_before": "2026-10-28T09:00:00+00:00",
      "baseline": null,
      "limits": "limits_offline_fixture"
     },
     "acquisition": {
      "route": "offline-x-json",
      "version": "offline-x-v1",
      "synthetic": true,
      "declared_coverage": "complete",
      "fixture_sha256": "0bbe09292ab3231dac596f2a3b901e19491dfdf82756eedd527d40f1fdf3751e",
      "requests": 1,
      "bytes_read": 465,
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-capture-order-v1",
       "record_schema": "offline-x-record-v1",
       "file_record_limit": 200,
       "file_byte_limit": 262144
      }
     },
     "sample_kind": "synthetic_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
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
     "member_count": 2
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "comparison": null,
   "result_statement": {
    "decision": {
     "code": "not_assessable",
     "data": {
      "outcome": "not_assessable"
     }
    },
    "population": {
     "code": "distinct_x_posts",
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
      "baseline_sample_class": null
     }
    },
    "time_window": {
     "code": "detection_only",
     "data": {
      "baseline_start": null,
      "baseline_end": null,
      "start": "2026-10-28T07:00:00+00:00",
      "end": "2026-10-28T09:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "distinct-post-volume-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_unavailable",
     "data": {
      "baseline_posts": null,
      "detection_posts": null,
      "increase_posts": null,
      "ratio": null
     }
    },
    "uncertainty": {
     "code": "uncertainty_volume_live_page",
     "data": {}
    },
    "freshness": {
     "code": "receipt_not_recorded",
     "data": {
      "metrics_retrieved_at": null,
      "retrieval_bound_seconds": null,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "baseline_missing"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "cc513153bb5e70a621cf42f333d25072dc35143d4f884270276ec0ab094fcfc9"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "controversy": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "b1ed878d-d4b0-4635-9495-0b60c112f0ca",
  "data": {
   "assessment_id": "8a0be210-a69a-4833-b981-6771d3af8a97",
   "method": "controversy",
   "alert_id": "847a33c2-7319-4a88-a046-404f1409d8bc",
   "notification_id": "3d8bc5b4-a50b-4ceb-bc60-2364fd2191f8",
   "outcome": "possible_controversy",
   "current_support": "available",
   "limitations": [
    "collection_saturated",
    "language_and_usefulness_not_human_validated",
    "no_baseline_no_change_claim",
    "no_external_search_or_scope_authority",
    "not_complete_market_coverage",
    "positions_need_not_address_same_proposition",
    "provisional_automated_interpretation",
    "semantic_entailment_not_verified",
    "source_claims_not_independent_verification"
   ],
   "method_document": {
    "name": "possible_quality_controversy",
    "version": "bounded-quality-controversy-live-page-v1",
    "schema_version": "exact-post-quality-position-v1",
    "significance": "configured_mixed_position_sample_signal",
    "configuration": {
     "minimum_concern_posts": 2,
     "minimum_counterposition_posts": 2
    },
    "input_limit": 20,
    "context_byte_limit": 131072,
    "uncertainty": "uncertainty_controversy"
   },
   "windows": {
    "window": {
     "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T08:00:00+00:00",
     "window_end": "2026-10-28T10:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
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
      "publication_before": "2026-10-28T10:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "saturated_sample",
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
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "status": "succeeded",
   "reason": null,
   "usable": true,
   "support_purged": false,
   "judgments": [
    {
     "observation_id": "5c74035a-492e-4062-b90b-02faab72893c",
     "native_id": "100",
     "position": "quality_concern",
     "start": 0,
     "end": 18,
     "excerpt": "cushion sample 100"
    },
    {
     "observation_id": "aaea498e-3861-4f2a-a538-86a320c7a61d",
     "native_id": "101",
     "position": "quality_concern",
     "start": 0,
     "end": 18,
     "excerpt": "cushion sample 101"
    },
    {
     "observation_id": "58d1b319-f0da-423e-98e9-345fd988567c",
     "native_id": "102",
     "position": "quality_counterposition",
     "start": 0,
     "end": 18,
     "excerpt": "cushion sample 102"
    },
    {
     "observation_id": "c343d036-3dd5-4aec-a98d-416ea989bac1",
     "native_id": "103",
     "position": "quality_counterposition",
     "start": 0,
     "end": 18,
     "excerpt": "cushion sample 103"
    },
    {
     "observation_id": "975e912c-14ee-466d-94d1-ac6736db54e4",
     "native_id": "104",
     "position": "unresolved",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "3dc48014-6725-4ea0-bc5b-ebfb2e62c463",
     "native_id": "105",
     "position": "unresolved",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "a8608695-bbbc-4329-bd2a-598b219650c6",
     "native_id": "106",
     "position": "unresolved",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "b8e482d6-d8eb-4ef3-9e04-5a4b965f5ef3",
     "native_id": "107",
     "position": "unresolved",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "d8c6d0a3-1c78-4524-8cb2-a2df736dd8c2",
     "native_id": "108",
     "position": "unresolved",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "d0de1910-5fd2-4ef7-ab3e-de610a9dc28f",
     "native_id": "109",
     "position": "unresolved",
     "start": null,
     "end": null,
     "excerpt": null
    }
   ],
   "judgment_count": 10,
   "judgments_truncated": false,
   "position_counts": {
    "quality_concern": 2,
    "quality_counterposition": 2,
    "unresolved": 6,
    "count_bound": "lower_bound"
   },
   "input_observation_ids": [
    "5c74035a-492e-4062-b90b-02faab72893c",
    "aaea498e-3861-4f2a-a538-86a320c7a61d",
    "58d1b319-f0da-423e-98e9-345fd988567c",
    "c343d036-3dd5-4aec-a98d-416ea989bac1",
    "975e912c-14ee-466d-94d1-ac6736db54e4",
    "3dc48014-6725-4ea0-bc5b-ebfb2e62c463",
    "a8608695-bbbc-4329-bd2a-598b219650c6",
    "b8e482d6-d8eb-4ef3-9e04-5a4b965f5ef3",
    "d8c6d0a3-1c78-4524-8cb2-a2df736dd8c2",
    "d0de1910-5fd2-4ef7-ab3e-de610a9dc28f"
   ],
   "input_digest": "8d97ba7a875688c3fcbc06d31914a09b168491009b4cc67de1822e199ea7c0f6",
   "configuration": {
    "model": "synthetic-responses-model-v1",
    "model_version": "synthetic-model-revision-v1",
    "scope_id": "semantic-model",
    "rate_version": "synthetic-rates-v1",
    "input_weight": "1",
    "cached_weight": "0.5",
    "cache_write_weight": "1.5",
    "output_weight": "2",
    "measurement_policy": "synthetic-transport-input-bound-v1",
    "execution_mode": "simulated",
    "provider": "openai-responses",
    "execution": "simulated_only",
    "max_input_tokens": 4000,
    "max_output_tokens": 500,
    "max_request_bytes": 100000,
    "max_response_bytes": 20000,
    "timeout_seconds": 2,
    "model_contract_version": null
   },
   "comparison": {
    "baseline_window_id": null,
    "change_status": "not_assessed"
   },
   "generated_by": {
    "actor_id": "monitoring-quality-model",
    "kind": "automation"
   },
   "operation_id": "65c90079-d3ee-4886-9854-756e8f0014d5",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T13:01:00+00:00",
   "result_statement": {
    "decision": {
     "code": "possible_controversy",
     "data": {
      "outcome": "possible_controversy"
     }
    },
    "population": {
     "code": "distinct_x_posts",
     "data": {
      "topic_key": "cushion"
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "saturated_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": null
     }
    },
    "time_window": {
     "code": "single_window",
     "data": {
      "baseline_start": null,
      "baseline_end": null,
      "start": "2026-10-28T08:00:00+00:00",
      "end": "2026-10-28T10:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "bounded-quality-controversy-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_lower_bound",
     "data": {
      "quality_concern": 2,
      "quality_counterposition": 2,
      "unresolved": 6
     }
    },
    "uncertainty": {
     "code": "uncertainty_controversy",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "collection_saturated",
       "language_and_usefulness_not_human_validated",
       "no_baseline_no_change_claim",
       "no_external_search_or_scope_authority",
       "not_complete_market_coverage",
       "positions_need_not_address_same_proposition",
       "provisional_automated_interpretation",
       "semantic_entailment_not_verified",
       "source_claims_not_independent_verification"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "cb7a8b2f46caac1f204204a2e643461f5b8918f6655f95b54f91d343459a0672"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "topicsEngagement": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "d6ee2cf2-ded6-4755-91ee-11b00505de46",
  "data": {
   "topics": [
    {
     "topic_key": "cushion",
     "version": 1,
     "query": "cushion",
     "polling_state": "paused",
     "last_collection": {
      "window_id": "f4b1c683-0e75-43e9-981d-8f44cc981f58",
      "window_end": "2026-10-28T09:00:00+00:00",
      "imported_at": "2026-10-28T13:01:00+00:00",
      "metrics_retrieved_at": null,
      "collection_saturated": null,
      "sample_kind": "synthetic_sample"
     }
    },
    {
     "topic_key": "serum",
     "version": 1,
     "query": "serum",
     "polling_state": "not_activated",
     "last_collection": null
    }
   ],
   "topic_count": 2,
   "topics_truncated": false,
   "defaults": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 50,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "policies": [
    {
     "context_id": "offline-x",
     "version": 1,
     "can_process": true,
     "can_display": true,
     "can_retain": true,
     "revoked": false,
     "expires_at": null
    }
   ],
   "policy_count": 1,
   "policies_truncated": false,
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": {
      "platform": "x",
      "metric": "like_count",
      "unit": "likes",
      "statistic": "median",
      "reference_age_seconds": 9000,
      "age_tolerance_seconds": 5400,
      "indexing_delay_seconds": 3600,
      "minimum_sample_posts": 3,
      "minimum_increase": 5,
      "minimum_ratio": 2,
      "missing_value_policy": "exclude"
     },
     "state": "ready",
     "reason": null
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": null,
     "model_ready": false
    }
   },
   "monitoring_operator": true,
   "offline_route": true,
   "campaign_required": false
  },
  "allowed_actions": [
   "configure_topic"
  ],
  "checked_at": "2026-12-26T08:47:12.431994+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "assessedEngagement": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "8ddbfe05-2502-4f92-9a4d-1a31183762ae",
  "data": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "86659f2a-ca84-4ae8-abb1-3317f432ad98",
   "assessment_id": "1b9aed22-8691-4ea1-a971-b402816b632c",
   "alert_id": "d1873755-3b69-425e-9949-dfa250268bce",
   "outcome": "significant_change"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-26T08:47:12.454135+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "0cb8f9d1-e96d-40eb-b3b0-f51dc35c08f4",
  "receipt": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "86659f2a-ca84-4ae8-abb1-3317f432ad98",
   "assessment_id": "1b9aed22-8691-4ea1-a971-b402816b632c",
   "alert_id": "d1873755-3b69-425e-9949-dfa250268bce",
   "outcome": "significant_change"
  }
 },
 "historyEngagement": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "ffd11505-b79c-47b8-b623-70658fe8a4e9",
  "data": {
   "method": "engagement",
   "topic_key": null,
   "assessments": [
    {
     "assessment_id": "1b9aed22-8691-4ea1-a971-b402816b632c",
     "alert_id": "d1873755-3b69-425e-9949-dfa250268bce",
     "outcome": "significant_change",
     "status": null,
     "reason": null,
     "current_support": "available",
     "method_version": "matched-age-engagement-live-page-v1",
     "limitations": [],
     "window_id": "86659f2a-ca84-4ae8-abb1-3317f432ad98",
     "baseline_window_id": "14fa4817-21f6-4ba3-b2aa-5929afbde3e6",
     "recorded_by": "monitoring-operator",
     "actor_kind": "human",
     "recorded_at": "2026-10-28T13:01:00+00:00"
    }
   ],
   "assessment_count": 1,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-26T08:47:12.474114+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "engagement": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "6fac689a-990a-4f7b-8b0e-09f4a495ff42",
  "data": {
   "assessment_id": "1b9aed22-8691-4ea1-a971-b402816b632c",
   "method": "engagement",
   "alert_id": "d1873755-3b69-425e-9949-dfa250268bce",
   "notification_id": "db5a5957-a5fb-4182-b5b6-c44baa4dbb52",
   "outcome": "significant_change",
   "current_support": "available",
   "limitations": [],
   "method_document": {
    "name": "matched_age_native_engagement",
    "version": "matched-age-engagement-live-page-v1",
    "definition": {
     "platform": "x",
     "metric": "like_count",
     "unit": "likes",
     "statistic": "median",
     "reference_age_seconds": 9000,
     "age_tolerance_seconds": 5400,
     "indexing_delay_seconds": 3600,
     "minimum_sample_posts": 3,
     "minimum_increase": 5,
     "minimum_ratio": 2,
     "missing_value_policy": "exclude"
    },
    "significance": "configured_threshold_signal",
    "uncertainty": "sample_not_population"
   },
   "windows": {
    "baseline": {
     "window_id": "14fa4817-21f6-4ba3-b2aa-5929afbde3e6",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T02:00:00+00:00",
     "window_end": "2026-10-28T04:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T02:00:00+00:00",
      "publication_before": "2026-10-28T04:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "5d39f357-22bd-4f1f-81cd-b9512d3b0e68",
      "response_sha256": "3d1c259b41afc8106a732c82deaa85383324c48d75b92bf3155c8c0d30cdab8d",
      "requests": 1,
      "bytes_read": 504,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    },
    "detection": {
     "window_id": "86659f2a-ca84-4ae8-abb1-3317f432ad98",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T04:00:00+00:00",
     "window_end": "2026-10-28T06:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T04:00:00+00:00",
      "publication_before": "2026-10-28T06:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "bdaad435-0fc9-448a-a82f-5f144a6a0683",
      "response_sha256": "8d3222f741b1f8a17951868587c5353cdeef72698214868e4f4252f8a90d4adc",
      "requests": 1,
      "bytes_read": 507,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "comparison": {
    "statistic": "median",
    "metric": "like_count",
    "unit": "likes",
    "age_basis": "receipt_upper_bound",
    "label": "young_age",
    "baseline": {
     "value": 3,
     "sample": 3,
     "missing": 0,
     "out_of_band": 0,
     "support_ids": [
      "1054940e-526a-4ad6-9810-853343859434",
      "1943c126-b69c-462d-aa45-690e5f618d1e",
      "acf563d4-f2a1-4b56-8758-a210b411209e"
     ],
     "median_age_seconds": 12600
    },
    "detection": {
     "value": 30,
     "sample": 3,
     "missing": 0,
     "out_of_band": 0,
     "support_ids": [
      "0533df84-18a3-4203-bf17-1edf37b08a68",
      "b17c7a4a-70e4-4854-8878-49a967ad8fe3",
      "eaa4b695-d2c8-4e00-a18c-52ea1028f6c6"
     ],
     "median_age_seconds": 5400
    },
    "increase": 27,
    "ratio": 10
   },
   "result_statement": {
    "decision": {
     "code": "significant_change",
     "data": {
      "outcome": "significant_change"
     }
    },
    "population": {
     "code": "distinct_x_posts_in_age_band",
     "data": {
      "topic_key": "cushion",
      "reference_age_seconds": 9000,
      "age_tolerance_seconds": 5400
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "complete_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": "complete_sample"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T02:00:00+00:00",
      "baseline_end": "2026-10-28T04:00:00+00:00",
      "start": "2026-10-28T04:00:00+00:00",
      "end": "2026-10-28T06:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "matched-age-engagement-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_exact",
     "data": {
      "baseline_sample": 3,
      "baseline_missing": 0,
      "baseline_out_of_band": 0,
      "detection_sample": 3,
      "detection_missing": 0,
      "detection_out_of_band": 0
     }
    },
    "uncertainty": {
     "code": "sample_not_population",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "age_basis": "receipt_upper_bound",
      "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "none",
     "data": {
      "limitations": []
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "457aa7dbadf14165169cfd3fd1d4cd63c4c8819f1be890612152c4aab9388f5e"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "topicsShift": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "dfb5cde8-fe19-49fd-a1bb-123ea174a846",
  "data": {
   "topics": [
    {
     "topic_key": "cushion",
     "version": 1,
     "query": "cushion",
     "polling_state": "paused",
     "last_collection": {
      "window_id": "208509ac-246d-44c1-81cc-d79450d54ee6",
      "window_end": "2026-10-28T09:00:00+00:00",
      "imported_at": "2026-10-28T13:01:00+00:00",
      "metrics_retrieved_at": null,
      "collection_saturated": null,
      "sample_kind": "synthetic_sample"
     }
    },
    {
     "topic_key": "serum",
     "version": 1,
     "query": "serum",
     "polling_state": "not_activated",
     "last_collection": null
    }
   ],
   "topic_count": 2,
   "topics_truncated": false,
   "defaults": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 50,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "policies": [
    {
     "context_id": "offline-x",
     "version": 1,
     "can_process": true,
     "can_display": true,
     "can_retain": true,
     "revoked": false,
     "expires_at": null
    }
   ],
   "policy_count": 1,
   "policies_truncated": false,
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": {
      "platform": "x",
      "metric": "like_count",
      "unit": "likes",
      "statistic": "median",
      "reference_age_seconds": 9000,
      "age_tolerance_seconds": 5400,
      "indexing_delay_seconds": 3600,
      "minimum_sample_posts": 3,
      "minimum_increase": 5,
      "minimum_ratio": 2,
      "missing_value_policy": "exclude"
     },
     "state": "ready",
     "reason": null
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": {
      "minimum_resolved_posts": 2,
      "maximum_unresolved_percent": 50,
      "minimum_change_points": 20,
      "maximum_language_difference_points": 100
     },
     "model_ready": true
    }
   },
   "monitoring_operator": true,
   "offline_route": true,
   "campaign_required": false
  },
  "allowed_actions": [
   "configure_topic"
  ],
  "checked_at": "2026-12-27T09:49:09.137199+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "topicShift": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "8fd85e81-4ca9-48cb-892b-c29320ba6016",
  "data": {
   "topic_key": "cushion",
   "version": 1,
   "current": {
    "version": 1,
    "settings": {
     "query": "cushion",
     "cadence_minutes": 60,
     "window_minutes": 120,
     "max_records": 10,
     "retention_hours": 24,
     "source_policy_id": "offline-x"
    },
    "request_id": "topic-1",
    "recorded_by": "monitoring-operator",
    "recorded_at": "2026-10-28T12:00:00+00:00"
   },
   "revisions": [
    {
     "version": 1,
     "settings": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "request_id": "topic-1",
     "recorded_by": "monitoring-operator",
     "recorded_at": "2026-10-28T12:00:00+00:00"
    }
   ],
   "revision_count": 1,
   "revisions_truncated": false,
   "policy": {
    "context_id": "offline-x",
    "version": 1,
    "can_process": true,
    "can_display": true,
    "can_retain": true,
    "revoked": false,
    "expires_at": null
   },
   "methods": {
    "volume": {
     "version": "distinct-post-volume-live-page-v1",
     "threshold": {
      "minimum_baseline_posts": 1,
      "minimum_increase_posts": 3,
      "minimum_ratio": 3
     }
    },
    "controversy": {
     "version": "bounded-quality-controversy-live-page-v1",
     "threshold": {
      "minimum_concern_posts": 2,
      "minimum_counterposition_posts": 2
     },
     "model_ready": true
    },
    "engagement": {
     "version": "matched-age-engagement-live-page-v1",
     "definition": {
      "platform": "x",
      "metric": "like_count",
      "unit": "likes",
      "statistic": "median",
      "reference_age_seconds": 9000,
      "age_tolerance_seconds": 5400,
      "indexing_delay_seconds": 3600,
      "minimum_sample_posts": 3,
      "minimum_increase": 5,
      "minimum_ratio": 2,
      "missing_value_policy": "exclude"
     },
     "state": "ready",
     "reason": null
    },
    "semantic_shift": {
     "version": "coded-negative-share-shift-live-page-v1",
     "definition": {
      "minimum_resolved_posts": 2,
      "maximum_unresolved_percent": 50,
      "minimum_change_points": 20,
      "maximum_language_difference_points": 100
     },
     "model_ready": true
    }
   },
   "polling_state": "paused",
   "stalled_reason": null,
   "activations": [
    {
     "activation_id": "1643ed6c-2796-4bb1-80c4-cd01e8554f44",
     "topic_version": 1,
     "request_id": "m1:activation:ced14498-e709-4083-9571-55c53c39c147",
     "next_window_end": "2026-10-28T13:00:00+00:00",
     "activated_by": "monitoring-operator",
     "activated_at": "2026-10-28T10:01:00+00:00",
     "enabled": false,
     "checked_at": "2026-12-27T09:49:08.399343+00:00"
    }
   ],
   "activation_count": 1,
   "activations_truncated": false,
   "attempts": [
    {
     "occurrence_id": "5cbc6398-d04b-4f80-b025-98c402dd141c",
     "activation_id": "1643ed6c-2796-4bb1-80c4-cd01e8554f44",
     "operation_id": "b04c8536-eecf-4c0b-80b3-47e5d09b8fb4",
     "window_id": null,
     "window_end": "2026-10-28T13:00:00+00:00",
     "topic_version": 1,
     "state": "uncertain",
     "reason": "live_x_pending_or_http_uncertain",
     "recorded_at": "2026-10-28T13:01:00+00:00",
     "requests": 1,
     "bytes_read": 2,
     "response_status": 500,
     "cooldown_seconds": 0
    },
    {
     "occurrence_id": "f1086342-0e34-4e03-b302-2ca3a9dbaa7f",
     "activation_id": "1643ed6c-2796-4bb1-80c4-cd01e8554f44",
     "operation_id": "49d0b703-732c-4112-b1ce-b042f0a82165",
     "window_id": "d15f61d8-fc99-4a6e-9367-54058486aef9",
     "window_end": "2026-10-28T12:00:00+00:00",
     "topic_version": 1,
     "state": "collected",
     "reason": null,
     "recorded_at": "2026-10-28T12:01:00+00:00",
     "requests": 1,
     "bytes_read": 510,
     "response_status": 200,
     "cooldown_seconds": 0
    },
    {
     "occurrence_id": "c58146f1-7989-4451-8f8f-e4e90466e5d3",
     "activation_id": "1643ed6c-2796-4bb1-80c4-cd01e8554f44",
     "operation_id": "ca4bc3fe-04e0-497a-8144-7ae63e6ecc74",
     "window_id": "74e2aa5d-b987-49ba-b67c-fcc6a10f30a5",
     "window_end": "2026-10-28T11:00:00+00:00",
     "topic_version": 1,
     "state": "collected",
     "reason": null,
     "recorded_at": "2026-10-28T11:01:00+00:00",
     "requests": 1,
     "bytes_read": 510,
     "response_status": 200,
     "cooldown_seconds": 0
    }
   ],
   "attempt_count": 3,
   "attempts_truncated": false,
   "blocking_attempt": null,
   "last_collection": {
    "window_id": "208509ac-246d-44c1-81cc-d79450d54ee6",
    "window_end": "2026-10-28T09:00:00+00:00",
    "imported_at": "2026-10-28T13:01:00+00:00",
    "metrics_retrieved_at": null,
    "collection_saturated": null,
    "sample_kind": "synthetic_sample"
   },
   "suggested_first_window_end": "2026-10-28T14:00:00+00:00",
   "activation_blockers": [],
   "window_count": 7
  },
  "allowed_actions": [
   "configure_topic",
   "activate_topic",
   "collect_offline",
   "assess_volume",
   "assess_engagement",
   "assess_controversy",
   "assess_semantic_shift"
  ],
  "checked_at": "2026-12-27T09:49:09.161923+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "assessedSemanticShift": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "5de268c8-4bfb-4b51-8b39-1144366a9c42",
  "data": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
   "assessment_id": "671c9716-ec7c-4835-b714-dafcbbda2a7f",
   "alert_id": "daee3a0c-b9cc-4cf9-b251-7004ba8b9172",
   "outcome": "possible_semantic_shift"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T09:49:09.277078+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "56e13fa7-f955-458c-9804-e054596a8528",
  "receipt": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
   "assessment_id": "671c9716-ec7c-4835-b714-dafcbbda2a7f",
   "alert_id": "daee3a0c-b9cc-4cf9-b251-7004ba8b9172",
   "outcome": "possible_semantic_shift"
  }
 },
 "assessedShiftSnapshot": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "c6dd144f-c902-4ade-aadc-7e61a34e73e4",
  "data": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
   "assessment_id": "472d6352-6425-4d4c-a50c-e2379a01a143",
   "alert_id": null,
   "outcome": "snapshot_only"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T09:49:09.387783+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "228f86f1-f9b6-44d3-809e-58d7930dc33f",
  "receipt": {
   "status": "assessed",
   "topic_key": null,
   "version": null,
   "activation_id": null,
   "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
   "assessment_id": "472d6352-6425-4d4c-a50c-e2379a01a143",
   "alert_id": null,
   "outcome": "snapshot_only"
  }
 },
 "historySemanticShift": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "6c7f2620-f951-42a0-9397-100c8fe25687",
  "data": {
   "method": "semantic_shift",
   "topic_key": null,
   "assessments": [
    {
     "assessment_id": "671c9716-ec7c-4835-b714-dafcbbda2a7f",
     "alert_id": "daee3a0c-b9cc-4cf9-b251-7004ba8b9172",
     "outcome": "possible_semantic_shift",
     "status": "succeeded",
     "reason": null,
     "current_support": "available",
     "method_version": "coded-negative-share-shift-live-page-v1",
     "limitations": [
      "language_and_usefulness_not_human_validated",
      "not_complete_market_coverage",
      "provisional_automated_interpretation",
      "semantic_entailment_not_verified",
      "source_claims_not_independent_verification"
     ],
     "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
     "baseline_window_id": "419090a2-822b-4f1f-9df2-72f9950d311a",
     "recorded_by": "monitoring-operator",
     "actor_kind": "human",
     "recorded_at": "2026-10-28T13:01:00+00:00"
    },
    {
     "assessment_id": "472d6352-6425-4d4c-a50c-e2379a01a143",
     "alert_id": null,
     "outcome": "snapshot_only",
     "status": "succeeded",
     "reason": null,
     "current_support": "available",
     "method_version": "coded-negative-share-shift-live-page-v1",
     "limitations": [
      "baseline_missing",
      "language_and_usefulness_not_human_validated",
      "not_complete_market_coverage",
      "provisional_automated_interpretation",
      "semantic_entailment_not_verified",
      "source_claims_not_independent_verification"
     ],
     "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
     "baseline_window_id": null,
     "recorded_by": "monitoring-operator",
     "actor_kind": "human",
     "recorded_at": "2026-10-28T13:01:00+00:00"
    }
   ],
   "assessment_count": 2,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T09:49:09.410036+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "semanticShift": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "e4b40107-c5bc-4c5f-81f7-4704ad476d4b",
  "data": {
   "assessment_id": "671c9716-ec7c-4835-b714-dafcbbda2a7f",
   "method": "semantic_shift",
   "alert_id": "daee3a0c-b9cc-4cf9-b251-7004ba8b9172",
   "notification_id": "fb0116a2-3190-4026-bdfe-5f5b9fcb617b",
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
     "minimum_resolved_posts": 2,
     "maximum_unresolved_percent": 50,
     "minimum_change_points": 20,
     "maximum_language_difference_points": 100
    },
    "unresolved_limit_counts": "ambiguous and unresolved posts",
    "significance": "configured_threshold_signal",
    "uncertainty": "provisional_coding_not_public_opinion",
    "input_limit": 20,
    "context_byte_limit": 131072
   },
   "windows": {
    "detection": {
     "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T04:00:00+00:00",
     "window_end": "2026-10-28T06:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T04:00:00+00:00",
      "publication_before": "2026-10-28T06:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "93ff8bf7-971e-45a1-b48a-26a35c27f0c5",
      "response_sha256": "8d3222f741b1f8a17951868587c5353cdeef72698214868e4f4252f8a90d4adc",
      "requests": 1,
      "bytes_read": 507,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    },
    "baseline": {
     "window_id": "419090a2-822b-4f1f-9df2-72f9950d311a",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T02:00:00+00:00",
     "window_end": "2026-10-28T04:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T02:00:00+00:00",
      "publication_before": "2026-10-28T04:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "150969b5-698b-40a0-852d-89bdefcb2199",
      "response_sha256": "3d1c259b41afc8106a732c82deaa85383324c48d75b92bf3155c8c0d30cdab8d",
      "requests": 1,
      "bytes_read": 504,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T13:01:00+00:00",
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
     "observation_id": "39313f18-6523-4456-9a42-68a4192a8674",
     "window": "detection",
     "native_id": "801",
     "code": "negative",
     "language": "en",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 801"
    },
    {
     "observation_id": "6a7162cf-91ac-4790-bab3-a77e663848ef",
     "window": "baseline",
     "native_id": "702",
     "code": "neutral",
     "language": "ja",
     "start": null,
     "end": null,
     "excerpt": null
    },
    {
     "observation_id": "84543b3e-e075-4a24-af96-a22e70e12ede",
     "window": "detection",
     "native_id": "800",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 800"
    },
    {
     "observation_id": "b8056ce3-6a3a-4a2a-859f-624253971fb4",
     "window": "baseline",
     "native_id": "701",
     "code": "positive",
     "language": "en",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 701"
    },
    {
     "observation_id": "bf63cbad-3b3e-42ff-83ab-aa81f495b56a",
     "window": "detection",
     "native_id": "802",
     "code": "ambiguous",
     "language": "undetermined",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 802"
    },
    {
     "observation_id": "fe60d687-bb04-40f8-b9e3-5ee4d9f8c625",
     "window": "baseline",
     "native_id": "700",
     "code": "positive",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 700"
    }
   ],
   "judgment_count": 6,
   "judgments_truncated": false,
   "coding": {
    "detection": {
     "negative": 2,
     "positive": 0,
     "neutral": 0,
     "ambiguous": 1,
     "unresolved": 0,
     "resolved": 2,
     "coded": 3,
     "negative_share": 100,
     "languages": {
      "ko": 1,
      "ja": 0,
      "en": 1,
      "other": 0,
      "undetermined": 1
     }
    },
    "baseline": {
     "negative": 0,
     "positive": 2,
     "neutral": 1,
     "ambiguous": 0,
     "unresolved": 0,
     "resolved": 3,
     "coded": 3,
     "negative_share": 0,
     "languages": {
      "ko": 1,
      "ja": 1,
      "en": 1,
      "other": 0,
      "undetermined": 0
     }
    }
   },
   "comparison": {
    "state": "assessed",
    "baseline_window_id": "419090a2-822b-4f1f-9df2-72f9950d311a",
    "change_points": 100,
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
     "6a7162cf-91ac-4790-bab3-a77e663848ef",
     "b8056ce3-6a3a-4a2a-859f-624253971fb4",
     "fe60d687-bb04-40f8-b9e3-5ee4d9f8c625"
    ],
    "detection": [
     "39313f18-6523-4456-9a42-68a4192a8674",
     "84543b3e-e075-4a24-af96-a22e70e12ede",
     "bf63cbad-3b3e-42ff-83ab-aa81f495b56a"
    ]
   },
   "input_digest": "2d5f562a5c136fb907d3c8ecd3d2859fda285f53cbef94d7b1978d8a0ea6e432",
   "generated_by": {
    "actor_id": "monitoring-shift-model",
    "kind": "automation"
   },
   "operation_id": "3efc318a-5a79-429f-905e-791ded8be21e",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T13:01:00+00:00",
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
     "code": "complete_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": "complete_sample"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T02:00:00+00:00",
      "baseline_end": "2026-10-28T04:00:00+00:00",
      "start": "2026-10-28T04:00:00+00:00",
      "end": "2026-10-28T06:00:00+00:00"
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
      "baseline_negative": 0,
      "baseline_resolved": 3,
      "baseline_coded": 3,
      "detection_negative": 2,
      "detection_resolved": 2,
      "detection_coded": 3
     }
    },
    "uncertainty": {
     "code": "provisional_coding_not_public_opinion",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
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
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "6a04a0ca6eeaadbf7e3a43d6db3f55c7a5efd8039fee200c0696ef658edee70a"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "semanticShiftSnapshot": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "7e43b0f7-7b89-4556-93d2-72f50840aa85",
  "data": {
   "assessment_id": "472d6352-6425-4d4c-a50c-e2379a01a143",
   "method": "semantic_shift",
   "alert_id": null,
   "notification_id": null,
   "outcome": "snapshot_only",
   "current_support": "available",
   "limitations": [
    "baseline_missing",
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
     "minimum_resolved_posts": 2,
     "maximum_unresolved_percent": 50,
     "minimum_change_points": 20,
     "maximum_language_difference_points": 100
    },
    "unresolved_limit_counts": "ambiguous and unresolved posts",
    "significance": "configured_threshold_signal",
    "uncertainty": "provisional_coding_not_public_opinion",
    "input_limit": 20,
    "context_byte_limit": 131072
   },
   "windows": {
    "detection": {
     "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T04:00:00+00:00",
     "window_end": "2026-10-28T06:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T04:00:00+00:00",
      "publication_before": "2026-10-28T06:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "93ff8bf7-971e-45a1-b48a-26a35c27f0c5",
      "response_sha256": "8d3222f741b1f8a17951868587c5353cdeef72698214868e4f4252f8a90d4adc",
      "requests": 1,
      "bytes_read": 507,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    },
    "baseline": null
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "status": "succeeded",
   "reason": null,
   "usable": true,
   "support_purged": false,
   "validation": {
    "checks": {
     "spans": "passed",
     "bounds": "passed",
     "baseline": "not_run",
     "coverage": "passed",
     "membership": "passed"
    },
    "version": "shift-output-validator-v1"
   },
   "judgments": [
    {
     "observation_id": "39313f18-6523-4456-9a42-68a4192a8674",
     "window": "detection",
     "native_id": "801",
     "code": "negative",
     "language": "en",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 801"
    },
    {
     "observation_id": "84543b3e-e075-4a24-af96-a22e70e12ede",
     "window": "detection",
     "native_id": "800",
     "code": "negative",
     "language": "ko",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 800"
    },
    {
     "observation_id": "bf63cbad-3b3e-42ff-83ab-aa81f495b56a",
     "window": "detection",
     "native_id": "802",
     "code": "ambiguous",
     "language": "undetermined",
     "start": 0,
     "end": 16,
     "excerpt": "cushion live 802"
    }
   ],
   "judgment_count": 3,
   "judgments_truncated": false,
   "coding": {
    "detection": {
     "negative": 2,
     "positive": 0,
     "neutral": 0,
     "ambiguous": 1,
     "unresolved": 0,
     "resolved": 2,
     "coded": 3,
     "negative_share": 100,
     "languages": {
      "ko": 1,
      "ja": 0,
      "en": 1,
      "other": 0,
      "undetermined": 1
     }
    },
    "baseline": null
   },
   "comparison": {
    "state": "not_assessed",
    "baseline_window_id": null,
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
    "baseline": null,
    "detection": [
     "39313f18-6523-4456-9a42-68a4192a8674",
     "84543b3e-e075-4a24-af96-a22e70e12ede",
     "bf63cbad-3b3e-42ff-83ab-aa81f495b56a"
    ]
   },
   "input_digest": "5a56dca6375115ba948b97afb168d48842a0eb9072a8c0d5779dd3f334ce3aca",
   "generated_by": {
    "actor_id": "monitoring-shift-model",
    "kind": "automation"
   },
   "operation_id": "2d4e6793-ec31-41ff-be0f-8c65b2bfcfc1",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T13:01:00+00:00",
   "result_statement": {
    "decision": {
     "code": "snapshot_only",
     "data": {
      "outcome": "snapshot_only"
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
     "code": "complete_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": null
     }
    },
    "time_window": {
     "code": "detection_only",
     "data": {
      "baseline_start": null,
      "baseline_end": null,
      "start": "2026-10-28T04:00:00+00:00",
      "end": "2026-10-28T06:00:00+00:00"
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
      "baseline_negative": null,
      "baseline_resolved": null,
      "baseline_coded": null,
      "detection_negative": 2,
      "detection_resolved": 2,
      "detection_coded": 3
     }
    },
    "uncertainty": {
     "code": "provisional_coding_not_public_opinion",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "baseline_missing",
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
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "dc4a9a834d29f92a0181531d693f3e7dcec8c1c7b6c0f0125b44f9ed44e80274"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "notFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "3d9a74cd-1885-42e0-9c4b-64c52075e5b9",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:56.888779+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "not_found",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "monitoring_topic_not_found"
  }
 },
 "volumeLost": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "8296f216-6c27-4109-a766-a092d5b306e5",
  "data": {
   "assessment_id": "1cb7870e-61fb-4da1-823e-0c4db80411d3",
   "method": "volume",
   "alert_id": "7f6b417c-d3a2-47ce-88ed-4c153ac81628",
   "notification_id": "7d50829d-14a6-4c7d-80f3-33a8534d6ace",
   "outcome": "significant_change",
   "current_support": "unavailable",
   "limitations": [
    "collection_saturated",
    "source_support_unavailable"
   ],
   "method_document": {
    "name": "distinct_native_post_volume",
    "version": "distinct-post-volume-live-page-v1",
    "significance": "configured_threshold_signal",
    "configuration": {
     "minimum_baseline_posts": 1,
     "minimum_increase_posts": 3,
     "minimum_ratio": 3
    },
    "metric": "metric_distinct_posts",
    "uncertainty": "uncertainty_volume_live_page"
   },
   "windows": {
    "baseline": {
     "window_id": "20fa8963-4bfc-4892-8a4d-37c55084ae21",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T06:00:00+00:00",
     "window_end": "2026-10-28T08:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 2,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 2,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T06:00:00+00:00",
      "publication_before": "2026-10-28T08:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "c85bd403-2db4-43da-bde8-1380f5f156ba",
      "response_sha256": "229c34f206df47f5b3b81b55e8d8e9c05223190ea67ca552ce1bd9672a4ab9e5",
      "requests": 1,
      "bytes_read": 345,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 2,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 2
    },
    "detection": {
     "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T08:00:00+00:00",
     "window_end": "2026-10-28T10:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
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
      "publication_before": "2026-10-28T10:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "saturated_sample",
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
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "comparison": null,
   "result_statement": {
    "decision": {
     "code": "support_unavailable",
     "data": {
      "outcome": "significant_change"
     }
    },
    "population": {
     "code": "distinct_x_posts",
     "data": {
      "topic_key": "cushion"
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "saturated_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": "complete_sample"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T06:00:00+00:00",
      "baseline_end": "2026-10-28T08:00:00+00:00",
      "start": "2026-10-28T08:00:00+00:00",
      "end": "2026-10-28T10:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "distinct-post-volume-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_unavailable",
     "data": {
      "baseline_posts": null,
      "detection_posts": null,
      "increase_posts": null,
      "ratio": null
     }
    },
    "uncertainty": {
     "code": "uncertainty_volume_live_page",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "collection_saturated",
       "source_support_unavailable"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "285f67b315b388ae7c889da7624e62107c9ef2d8e90370ec895a839d977bc709"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "controversyLost": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "362f7bcf-942b-49fd-bab7-2ea69bdb4e94",
  "data": {
   "assessment_id": "8a0be210-a69a-4833-b981-6771d3af8a97",
   "method": "controversy",
   "alert_id": "847a33c2-7319-4a88-a046-404f1409d8bc",
   "notification_id": "3d8bc5b4-a50b-4ceb-bc60-2364fd2191f8",
   "outcome": "possible_controversy",
   "current_support": "unavailable",
   "limitations": [
    "collection_saturated",
    "language_and_usefulness_not_human_validated",
    "no_baseline_no_change_claim",
    "no_external_search_or_scope_authority",
    "not_complete_market_coverage",
    "positions_need_not_address_same_proposition",
    "provisional_automated_interpretation",
    "semantic_entailment_not_verified",
    "semantic_input_support_unavailable",
    "source_claims_not_independent_verification"
   ],
   "method_document": {
    "name": "possible_quality_controversy",
    "version": "bounded-quality-controversy-live-page-v1",
    "schema_version": "exact-post-quality-position-v1",
    "significance": "configured_mixed_position_sample_signal",
    "configuration": {
     "minimum_concern_posts": 2,
     "minimum_counterposition_posts": 2
    },
    "input_limit": 20,
    "context_byte_limit": 131072,
    "uncertainty": "uncertainty_controversy"
   },
   "windows": {
    "window": {
     "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T08:00:00+00:00",
     "window_end": "2026-10-28T10:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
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
      "publication_before": "2026-10-28T10:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T10:01:00+00:00",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "saturated_sample",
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
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "status": "succeeded",
   "reason": null,
   "usable": false,
   "support_purged": true,
   "judgments": [],
   "judgment_count": 0,
   "judgments_truncated": false,
   "position_counts": null,
   "input_observation_ids": [
    "5c74035a-492e-4062-b90b-02faab72893c",
    "aaea498e-3861-4f2a-a538-86a320c7a61d",
    "58d1b319-f0da-423e-98e9-345fd988567c",
    "c343d036-3dd5-4aec-a98d-416ea989bac1",
    "975e912c-14ee-466d-94d1-ac6736db54e4",
    "3dc48014-6725-4ea0-bc5b-ebfb2e62c463",
    "a8608695-bbbc-4329-bd2a-598b219650c6",
    "b8e482d6-d8eb-4ef3-9e04-5a4b965f5ef3",
    "d8c6d0a3-1c78-4524-8cb2-a2df736dd8c2",
    "d0de1910-5fd2-4ef7-ab3e-de610a9dc28f"
   ],
   "input_digest": "8d97ba7a875688c3fcbc06d31914a09b168491009b4cc67de1822e199ea7c0f6",
   "configuration": {
    "model": "synthetic-responses-model-v1",
    "model_version": "synthetic-model-revision-v1",
    "scope_id": "semantic-model",
    "rate_version": "synthetic-rates-v1",
    "input_weight": "1",
    "cached_weight": "0.5",
    "cache_write_weight": "1.5",
    "output_weight": "2",
    "measurement_policy": "synthetic-transport-input-bound-v1",
    "execution_mode": "simulated",
    "provider": "openai-responses",
    "execution": "simulated_only",
    "max_input_tokens": 4000,
    "max_output_tokens": 500,
    "max_request_bytes": 100000,
    "max_response_bytes": 20000,
    "timeout_seconds": 2,
    "model_contract_version": null
   },
   "comparison": {
    "baseline_window_id": null,
    "change_status": "not_assessed"
   },
   "generated_by": {
    "actor_id": "monitoring-quality-model",
    "kind": "automation"
   },
   "operation_id": "65c90079-d3ee-4886-9854-756e8f0014d5",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T13:01:00+00:00",
   "result_statement": {
    "decision": {
     "code": "support_unavailable",
     "data": {
      "outcome": "possible_controversy"
     }
    },
    "population": {
     "code": "distinct_x_posts",
     "data": {
      "topic_key": "cushion"
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "saturated_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": null
     }
    },
    "time_window": {
     "code": "single_window",
     "data": {
      "baseline_start": null,
      "baseline_end": null,
      "start": "2026-10-28T08:00:00+00:00",
      "end": "2026-10-28T10:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "bounded-quality-controversy-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_unavailable",
     "data": {
      "quality_concern": null,
      "quality_counterposition": null,
      "unresolved": null
     }
    },
    "uncertainty": {
     "code": "uncertainty_controversy",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "collection_saturated",
       "language_and_usefulness_not_human_validated",
       "no_baseline_no_change_claim",
       "no_external_search_or_scope_authority",
       "not_complete_market_coverage",
       "positions_need_not_address_same_proposition",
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
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "ab0467d7dc8d068ed9c5ba3af11e541178c2b6b1a91835151ba96daba3349d2e"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "windowLost": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "d0b1f11f-31f5-4551-9631-625a71a5334d",
  "data": {
   "window_id": "e8816f05-3b88-4e56-aa61-a600ca6fbb1c",
   "topic_key": "cushion",
   "topic_version": 1,
   "configuration": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 120,
    "max_records": 10,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "window_start": "2026-10-28T08:00:00+00:00",
   "window_end": "2026-10-28T10:00:00+00:00",
   "coverage": {
    "collection_status": "partial",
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
    "publication_before": "2026-10-28T10:00:00+00:00",
    "baseline": null,
    "limits": "limits_live_page"
   },
   "acquisition": {
    "route": "x-recent-search",
    "version": "x-recent-search-v1",
    "synthetic": false,
    "declared_coverage": "partial",
    "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
    "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
    "requests": 1,
    "bytes_read": 1651,
    "request_bytes": 222,
    "response_status": 200,
    "cooldown_seconds": 0,
    "elapsed_seconds": 0.25,
    "returned_records": 10,
    "pagination_remaining": true,
    "retrieved_at": "2026-10-28T10:01:00+00:00",
    "policy_context_id": "offline-x",
    "policy_version": 1,
    "max_records": 10,
    "sampling": {
     "method": "literal-query-recent-page-v1",
     "record_schema": "x-api-v2-recent-v1",
     "file_record_limit": 10,
     "file_byte_limit": 65536,
     "max_seconds": 20
    },
    "bounds": {
     "max_requests": 1,
     "max_records": 10,
     "max_response_bytes": 65536,
     "max_request_bytes": 2048,
     "minimum_interval_seconds": 2,
     "max_elapsed_seconds": 20,
     "socket_timeout_seconds": 15
    }
   },
   "sample_kind": "live_page_sample",
   "collected_by": "monitoring-operator",
   "imported_at": "2026-10-28T10:01:00+00:00",
   "collection_saturated": true,
   "metrics_retrieved_at": "2026-10-28T10:01:00+00:00",
   "retrieval_bound_seconds": 0.25,
   "sample_class": "saturated_sample",
   "current_permissions": {
    "process": true,
    "display": true,
    "retain": true
   },
   "support_permitted": true,
   "member_count": 10,
   "members": [
    {
     "observation_id": "5c74035a-492e-4062-b90b-02faab72893c",
     "native_id": "100",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:100",
     "source_reference": "https://x.com/i/status/100",
     "state": "source_withdrawn",
     "body": null,
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "aaea498e-3861-4f2a-a538-86a320c7a61d",
     "native_id": "101",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:101",
     "source_reference": "https://x.com/i/status/101",
     "state": "available",
     "body": {
      "text": "cushion sample 101",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "58d1b319-f0da-423e-98e9-345fd988567c",
     "native_id": "102",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:102",
     "source_reference": "https://x.com/i/status/102",
     "state": "available",
     "body": {
      "text": "cushion sample 102",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "c343d036-3dd5-4aec-a98d-416ea989bac1",
     "native_id": "103",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:103",
     "source_reference": "https://x.com/i/status/103",
     "state": "available",
     "body": {
      "text": "cushion sample 103",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "975e912c-14ee-466d-94d1-ac6736db54e4",
     "native_id": "104",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:104",
     "source_reference": "https://x.com/i/status/104",
     "state": "available",
     "body": {
      "text": "cushion sample 104",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "3dc48014-6725-4ea0-bc5b-ebfb2e62c463",
     "native_id": "105",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:105",
     "source_reference": "https://x.com/i/status/105",
     "state": "available",
     "body": {
      "text": "cushion sample 105",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "a8608695-bbbc-4329-bd2a-598b219650c6",
     "native_id": "106",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:106",
     "source_reference": "https://x.com/i/status/106",
     "state": "available",
     "body": {
      "text": "cushion sample 106",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "b8e482d6-d8eb-4ef3-9e04-5a4b965f5ef3",
     "native_id": "107",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:107",
     "source_reference": "https://x.com/i/status/107",
     "state": "available",
     "body": {
      "text": "cushion sample 107",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "d8c6d0a3-1c78-4524-8cb2-a2df736dd8c2",
     "native_id": "108",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:108",
     "source_reference": "https://x.com/i/status/108",
     "state": "available",
     "body": {
      "text": "cushion sample 108",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    },
    {
     "observation_id": "d0de1910-5fd2-4ef7-ab3e-de610a9dc28f",
     "native_id": "109",
     "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:109",
     "source_reference": "https://x.com/i/status/109",
     "state": "available",
     "body": {
      "text": "cushion sample 109",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T09:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T10:01:00+00:00",
     "retain_until": "2026-10-29T10:01:00+00:00",
     "missing_fields": [
      "captured_at",
      "metric_measured_at",
      "view_count"
     ],
     "policy_context_id": "offline-x",
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
      "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
      "requests": 1,
      "bytes_read": 1651,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 10,
      "pagination_remaining": true,
      "retrieved_at": "2026-10-28T10:01:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "metric_definitions": [
      "like_count",
      "repost_count",
      "reply_count",
      "view_count"
     ]
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "ab0467d7dc8d068ed9c5ba3af11e541178c2b6b1a91835151ba96daba3349d2e"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "captureLost": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "86b0a5d0-dba3-4610-b3e6-c172a798136c",
  "data": {
   "observation_id": "5c74035a-492e-4062-b90b-02faab72893c",
   "native_id": "100",
   "capture_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de:100",
   "source_reference": "https://x.com/i/status/100",
   "state": "source_withdrawn",
   "body": null,
   "captured_at": null,
   "published_at": "2026-10-28T09:30:00+00:00",
   "metric_measured_at": null,
   "imported_at": "2026-10-28T10:01:00+00:00",
   "retain_until": "2026-10-29T10:01:00+00:00",
   "missing_fields": [
    "captured_at",
    "metric_measured_at",
    "view_count"
   ],
   "policy_context_id": "offline-x",
   "acquisition": {
    "route": "x-recent-search",
    "version": "x-recent-search-v1",
    "synthetic": false,
    "declared_coverage": "partial",
    "response_id": "468ee6b4-cb62-4029-b9bf-7daf201f54de",
    "response_sha256": "b061df87d887b3b53818df11b6d2ad15a069199fa13aa10914585f96146b1ce9",
    "requests": 1,
    "bytes_read": 1651,
    "request_bytes": 222,
    "response_status": 200,
    "cooldown_seconds": 0,
    "elapsed_seconds": 0.25,
    "returned_records": 10,
    "pagination_remaining": true,
    "retrieved_at": "2026-10-28T10:01:00+00:00",
    "policy_context_id": "offline-x",
    "policy_version": 1,
    "max_records": 10,
    "sampling": {
     "method": "literal-query-recent-page-v1",
     "record_schema": "x-api-v2-recent-v1",
     "file_record_limit": 10,
     "file_byte_limit": 65536,
     "max_seconds": 20
    },
    "bounds": {
     "max_requests": 1,
     "max_records": 10,
     "max_response_bytes": 65536,
     "max_request_bytes": 2048,
     "minimum_interval_seconds": 2,
     "max_elapsed_seconds": 20,
     "socket_timeout_seconds": 15
    }
   },
   "metric_definitions": [
    "like_count",
    "repost_count",
    "reply_count",
    "view_count"
   ]
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "739afc36865349c0fd8c2a6a975e94d20881a712ac91590e9415bd73541e84c9"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "engagementLost": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "f4f5d7f2-e796-48fe-bd28-e9883d6f0af8",
  "data": {
   "assessment_id": "1b9aed22-8691-4ea1-a971-b402816b632c",
   "method": "engagement",
   "alert_id": "d1873755-3b69-425e-9949-dfa250268bce",
   "notification_id": "db5a5957-a5fb-4182-b5b6-c44baa4dbb52",
   "outcome": "significant_change",
   "current_support": "unavailable",
   "limitations": [
    "source_support_unavailable"
   ],
   "method_document": {
    "name": "matched_age_native_engagement",
    "version": "matched-age-engagement-live-page-v1",
    "definition": {
     "platform": "x",
     "metric": "like_count",
     "unit": "likes",
     "statistic": "median",
     "reference_age_seconds": 9000,
     "age_tolerance_seconds": 5400,
     "indexing_delay_seconds": 3600,
     "minimum_sample_posts": 3,
     "minimum_increase": 5,
     "minimum_ratio": 2,
     "missing_value_policy": "exclude"
    },
    "significance": "configured_threshold_signal",
    "uncertainty": "sample_not_population"
   },
   "windows": {
    "baseline": {
     "window_id": "14fa4817-21f6-4ba3-b2aa-5929afbde3e6",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T02:00:00+00:00",
     "window_end": "2026-10-28T04:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T02:00:00+00:00",
      "publication_before": "2026-10-28T04:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "5d39f357-22bd-4f1f-81cd-b9512d3b0e68",
      "response_sha256": "3d1c259b41afc8106a732c82deaa85383324c48d75b92bf3155c8c0d30cdab8d",
      "requests": 1,
      "bytes_read": 504,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    },
    "detection": {
     "window_id": "86659f2a-ca84-4ae8-abb1-3317f432ad98",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T04:00:00+00:00",
     "window_end": "2026-10-28T06:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T04:00:00+00:00",
      "publication_before": "2026-10-28T06:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "bdaad435-0fc9-448a-a82f-5f144a6a0683",
      "response_sha256": "8d3222f741b1f8a17951868587c5353cdeef72698214868e4f4252f8a90d4adc",
      "requests": 1,
      "bytes_read": 507,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T13:01:00+00:00",
   "comparison": null,
   "result_statement": {
    "decision": {
     "code": "support_unavailable",
     "data": {
      "outcome": "significant_change"
     }
    },
    "population": {
     "code": "distinct_x_posts_in_age_band",
     "data": {
      "topic_key": "cushion",
      "reference_age_seconds": 9000,
      "age_tolerance_seconds": 5400
     }
    },
    "market_coverage": {
     "code": "unknown",
     "data": {}
    },
    "source_coverage": {
     "code": "complete_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": "complete_sample"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T02:00:00+00:00",
      "baseline_end": "2026-10-28T04:00:00+00:00",
      "start": "2026-10-28T04:00:00+00:00",
      "end": "2026-10-28T06:00:00+00:00"
     }
    },
    "method_versions": {
     "code": "registered",
     "data": {
      "version": "matched-age-engagement-live-page-v1"
     }
    },
    "evidence": {
     "code": "counts_unavailable",
     "data": {
      "baseline_sample": null,
      "baseline_missing": null,
      "baseline_out_of_band": null,
      "detection_sample": null,
      "detection_missing": null,
      "detection_out_of_band": null
     }
    },
    "uncertainty": {
     "code": "sample_not_population",
     "data": {}
    },
    "freshness": {
     "code": "receipt_upper_bound",
     "data": {
      "age_basis": "receipt_upper_bound",
      "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
     }
    },
    "limits": {
     "code": "listed",
     "data": {
      "limitations": [
       "source_support_unavailable"
      ]
     }
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "353c67c52a65911ad689459a0aa2931400cb3133cba10e03fbb15d3795ce2b18"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "semanticShiftLost": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "fe25c080-f7c2-4509-ac22-77c00b36a7d0",
  "data": {
   "assessment_id": "671c9716-ec7c-4835-b714-dafcbbda2a7f",
   "method": "semantic_shift",
   "alert_id": "daee3a0c-b9cc-4cf9-b251-7004ba8b9172",
   "notification_id": "fb0116a2-3190-4026-bdfe-5f5b9fcb617b",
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
     "minimum_resolved_posts": 2,
     "maximum_unresolved_percent": 50,
     "minimum_change_points": 20,
     "maximum_language_difference_points": 100
    },
    "unresolved_limit_counts": "ambiguous and unresolved posts",
    "significance": "configured_threshold_signal",
    "uncertainty": "provisional_coding_not_public_opinion",
    "input_limit": 20,
    "context_byte_limit": 131072
   },
   "windows": {
    "detection": {
     "window_id": "e7dda742-0fa3-4527-a157-57eb22841120",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T04:00:00+00:00",
     "window_end": "2026-10-28T06:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T04:00:00+00:00",
      "publication_before": "2026-10-28T06:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "93ff8bf7-971e-45a1-b48a-26a35c27f0c5",
      "response_sha256": "8d3222f741b1f8a17951868587c5353cdeef72698214868e4f4252f8a90d4adc",
      "requests": 1,
      "bytes_read": 507,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    },
    "baseline": {
     "window_id": "419090a2-822b-4f1f-9df2-72f9950d311a",
     "topic_key": "cushion",
     "topic_version": 1,
     "configuration": {
      "query": "cushion",
      "cadence_minutes": 60,
      "window_minutes": 120,
      "max_records": 10,
      "retention_hours": 24,
      "source_policy_id": "offline-x"
     },
     "window_start": "2026-10-28T02:00:00+00:00",
     "window_end": "2026-10-28T04:00:00+00:00",
     "coverage": {
      "collection_status": "partial",
      "market_coverage": "unknown",
      "scanned_records": 3,
      "unassessable_records": 0,
      "duplicate_records": 0,
      "withdrawn_records": 0,
      "record_limit_reached": false,
      "selected_records": 3,
      "query": "cushion",
      "field_coverage": "partial",
      "publication_from": "2026-10-28T02:00:00+00:00",
      "publication_before": "2026-10-28T04:00:00+00:00",
      "baseline": null,
      "limits": "limits_live_page"
     },
     "acquisition": {
      "route": "x-recent-search",
      "version": "x-recent-search-v1",
      "synthetic": false,
      "declared_coverage": "partial",
      "response_id": "150969b5-698b-40a0-852d-89bdefcb2199",
      "response_sha256": "3d1c259b41afc8106a732c82deaa85383324c48d75b92bf3155c8c0d30cdab8d",
      "requests": 1,
      "bytes_read": 504,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.25,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T07:00:00+00:00",
      "policy_context_id": "offline-x",
      "policy_version": 1,
      "max_records": 10,
      "sampling": {
       "method": "literal-query-recent-page-v1",
       "record_schema": "x-api-v2-recent-v1",
       "file_record_limit": 10,
       "file_byte_limit": 65536,
       "max_seconds": 20
      },
      "bounds": {
       "max_requests": 1,
       "max_records": 10,
       "max_response_bytes": 65536,
       "max_request_bytes": 2048,
       "minimum_interval_seconds": 2,
       "max_elapsed_seconds": 20,
       "socket_timeout_seconds": 15
      }
     },
     "sample_kind": "live_page_sample",
     "collected_by": "monitoring-operator",
     "imported_at": "2026-10-28T13:01:00+00:00",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
     "retrieval_bound_seconds": 0.25,
     "sample_class": "complete_sample",
     "current_permissions": {
      "process": true,
      "display": true,
      "retain": true
     },
     "support_permitted": true,
     "member_count": 3
    }
   },
   "recorded_by": "monitoring-operator",
   "actor_kind": "human",
   "recorded_at": "2026-10-28T13:01:00+00:00",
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
    "baseline_window_id": "419090a2-822b-4f1f-9df2-72f9950d311a",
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
     "6a7162cf-91ac-4790-bab3-a77e663848ef",
     "b8056ce3-6a3a-4a2a-859f-624253971fb4",
     "fe60d687-bb04-40f8-b9e3-5ee4d9f8c625"
    ],
    "detection": [
     "39313f18-6523-4456-9a42-68a4192a8674",
     "84543b3e-e075-4a24-af96-a22e70e12ede",
     "bf63cbad-3b3e-42ff-83ab-aa81f495b56a"
    ]
   },
   "input_digest": "2d5f562a5c136fb907d3c8ecd3d2859fda285f53cbef94d7b1978d8a0ea6e432",
   "generated_by": {
    "actor_id": "monitoring-shift-model",
    "kind": "automation"
   },
   "operation_id": "3efc318a-5a79-429f-905e-791ded8be21e",
   "usage": {
    "input_tokens": 100,
    "output_tokens": 40,
    "total_tokens": 140,
    "cached_tokens": 20,
    "cache_write_tokens": 10,
    "reasoning_tokens": 12
   },
   "finished_at": "2026-10-28T13:01:00+00:00",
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
     "code": "complete_sample",
     "data": {
      "sample_kind": "live_page_sample",
      "collection_status": "partial",
      "baseline_sample_class": "complete_sample"
     }
    },
    "time_window": {
     "code": "baseline_and_detection",
     "data": {
      "baseline_start": "2026-10-28T02:00:00+00:00",
      "baseline_end": "2026-10-28T04:00:00+00:00",
      "start": "2026-10-28T04:00:00+00:00",
      "end": "2026-10-28T06:00:00+00:00"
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
     "code": "receipt_upper_bound",
     "data": {
      "metrics_retrieved_at": "2026-10-28T07:00:00+00:00",
      "retrieval_bound_seconds": 0.25,
      "recorded_at": "2026-10-28T13:01:00+00:00"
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
  "checked_at": "2026-10-28T13:01:00+00:00",
  "frontier": {
   "recent_x": "e43529eb1018567dc2c93127748b10d662ffa46119543df859657e568be03c4e"
  },
  "display_valid_until": "2026-10-28T13:01:30+00:00",
  "content_state": "governed"
 },
 "snapshots": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "e1dfe549-4365-4777-beaf-8f4d731f35db",
  "data": {
   "investigations": [
    {
     "investigation_id": "e7f6c890-b04e-4cbc-93ee-185a31de9842",
     "question": "Which Hero Cushion mentions and commerce markers appear in these selected captions?",
     "market_context": "JP",
     "scope_version": 1,
     "insight_version": 0,
     "owner_id": "monitoring-operator",
     "created_at": "2026-12-23T19:55:55.763352+00:00",
     "truncated_fields": []
    }
   ],
   "investigation_count": 1,
   "investigations_truncated": false
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:55.782015+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "capability": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "b5b3bf67-d9f9-47e1-b0a8-af1a34687e4e",
  "data": {
   "route_id": "x-recent-search",
   "registry_version": "source-capabilities-v1",
   "label": "Official X recent search for monitoring topics",
   "operations": [
    "recent_search"
   ],
   "platform": "x",
   "native_namespace": "public",
   "fields": [
    "caption",
    "published_at"
   ],
   "unavailable_fields": [
    "author_account",
    "creator",
    "product_association"
   ],
   "metrics": [
    "x_public_like_count",
    "x_public_reply_count",
    "x_public_repost_count"
   ],
   "time_semantics": {
    "published_at": "returned",
    "captured_at": "unknown",
    "measured_at": "unknown"
   },
   "limits": {
    "max_requests": 1,
    "max_records": 10,
    "max_request_bytes": 2048,
    "max_response_bytes": 65536,
    "max_window_days": 7
   },
   "policy_basis": "monitoring_source_policy",
   "task_integration": "monitoring",
   "acquires_task_records": false,
   "supplement": null,
   "entry_digest": "3f3f9ab6834a5fbc12bae03a0291c653c2f870b6cd6ace2cb9621cb190b91913",
   "readiness": {
    "installed": true,
    "configuration": "disabled",
    "missing_prerequisites": [],
    "manifest_check": "not_applicable",
    "permission": "not_applicable",
    "access": "not_applicable",
    "activation": "not_applicable"
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-23T19:55:55.792179+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 }
};
