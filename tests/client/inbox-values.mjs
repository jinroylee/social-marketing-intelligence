/** One recorded real response of each N1 read and command and of the refusals that the screen handles (S29 AC16, E165).
 *
 * `tests/test_s29_client_values.py` made these envelopes from real PostgreSQL rows that the real producers wrote. It makes them again
 * in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
export const RECORDED = {
 "inboxEmpty": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "2ae5c1c6-3de5-4def-befb-1f5653f5a255",
  "data": {
   "items": [],
   "next_cursor": null,
   "owners": {
    "task_completion": {
     "state": "available"
    },
    "volume": {
     "state": "available"
    },
    "controversy": {
     "state": "available"
    },
    "engagement": {
     "state": "available"
    },
    "semantic_shift": {
     "state": "available"
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:49.298308+00:00",
  "frontier": {
   "inbox": "649533bddf47f39357f810051426c36ecf32097062212a44d99db45ca3900f25"
  },
  "display_valid_until": "2026-12-27T20:44:19.298308+00:00",
  "content_state": "governed"
 },
 "channelNotConfigured": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "4d1e7794-ef8f-43d6-836f-04db8a8ff3c5",
  "data": {
   "state": "not_configured",
   "reason": null,
   "mode": null,
   "sender": null,
   "recipient": null,
   "link_base": null,
   "language": null,
   "configuration_digest": null,
   "version": 0,
   "frontier_at": null,
   "recorded_by": null,
   "recorded_at": null,
   "notification_operator": false,
   "counts": {
    "unread": 0,
    "waiting": 0,
    "sending": 0,
    "failed": 0,
    "uncertain": 0
   },
   "attention_needed": [],
   "attention_needed_truncated": false,
   "sender_configured": false
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:51.779961+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "channelNotActivated": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "86ecd9e6-7117-4e85-b9d5-664de50dfeb1",
  "data": {
   "state": "not_activated",
   "reason": null,
   "mode": "provider",
   "sender": "alerts@sender.example.invalid",
   "recipient": "Reader.One@Example.invalid",
   "link_base": "http://127.0.0.1:8000",
   "language": "en",
   "configuration_digest": "1e37641f0335463856ec067e57534497ec6be0c5fee71dd6f1163dfbb694e140",
   "version": 0,
   "frontier_at": null,
   "recorded_by": null,
   "recorded_at": null,
   "notification_operator": true,
   "counts": {
    "unread": 0,
    "waiting": 0,
    "sending": 0,
    "failed": 0,
    "uncertain": 0
   },
   "attention_needed": [],
   "attention_needed_truncated": false,
   "sender_configured": true
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:51.789902+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "inboxUnregistered": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "c2cf8bee-c7a8-4277-a9ac-b08c2151b40d",
  "data": {
   "items": [
    {
     "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
     "owner_kind": "task_completion",
     "created_at": "2026-10-28T09:00:00+00:00",
     "outcome": "usable_update",
     "subject_id": "ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "href": "/tasks/ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "history": {
      "requested_inputs": 1,
      "collected_observations": 1,
      "ingested_observations": 1,
      "quarantined_observations": 0,
      "published_members": 1,
      "remaining_inputs": 0,
      "failure": null
     },
     "availability": {
      "available_members": 1,
      "unavailable_members": 0,
      "publications": [
       {
        "publication_id": "ecc87cbb-4a00-4425-a33c-686595662630",
        "href": "/knowledge/publications/ecc87cbb-4a00-4425-a33c-686595662630?include_synthetic=yes",
        "available_members": 1,
        "unavailable_members": 0
       }
      ],
      "publication_count": 1,
      "publications_truncated": false
     },
     "campaign": {
      "campaign_id": "4e735c35-ee68-4134-bfc2-3bf3df21017a",
      "shortlist_id": "41a647f1-7967-4ec1-8ec8-a1332b8fdea1",
      "offer_open": true,
      "reason": null
     },
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "not_registered",
      "state": null,
      "reason": null,
      "delivery_id": null,
      "attempt_count": null,
      "next_attempt_at": null,
      "finished_at": null,
      "simulated": null
     }
    },
    {
     "event_id": "e62bf40e-5f0b-4121-9b42-1ff6c32ddb4f",
     "owner_kind": "engagement",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "eb285c81-9f18-482b-b9b4-d636ea19c896",
     "href": "/monitoring/engagement-assessments/afd1607a-6bdf-4dc7-b350-8673576e434b",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "synthetic",
       "age_basis": "measured",
       "baseline_median": 2,
       "detection_median": 14.5
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "not_registered",
      "state": null,
      "reason": null,
      "delivery_id": null,
      "attempt_count": null,
      "next_attempt_at": null,
      "finished_at": null,
      "simulated": null
     }
    },
    {
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "owner_kind": "controversy",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "href": "/monitoring/semantic-alerts/2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "supplied"
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "not_registered",
      "state": null,
      "reason": null,
      "delivery_id": null,
      "attempt_count": null,
      "next_attempt_at": null,
      "finished_at": null,
      "simulated": null
     }
    },
    {
     "event_id": "7c814dd2-d3c8-450a-8828-5b162c5a04d6",
     "owner_kind": "volume",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "20700d52-b772-421b-8fdd-81f574e87919",
     "href": "/monitoring/alerts/20700d52-b772-421b-8fdd-81f574e87919",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "synthetic",
       "baseline_posts": 3,
       "detection_posts": 10,
       "count_bound": "exact"
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "not_registered",
      "state": null,
      "reason": null,
      "delivery_id": null,
      "attempt_count": null,
      "next_attempt_at": null,
      "finished_at": null,
      "simulated": null
     }
    },
    {
     "event_id": "77d91c19-7e36-4b93-a774-f24b8b348fe2",
     "owner_kind": "semantic_shift",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "href": "/monitoring/semantic-shift-alerts/dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "synthetic",
       "direction": "increase",
       "baseline_share": 33.33,
       "detection_share": 80,
       "baseline_negative": 1,
       "baseline_valid": 3,
       "detection_negative": 8,
       "detection_valid": 10
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "not_registered",
      "state": null,
      "reason": null,
      "delivery_id": null,
      "attempt_count": null,
      "next_attempt_at": null,
      "finished_at": null,
      "simulated": null
     }
    }
   ],
   "next_cursor": null,
   "owners": {
    "task_completion": {
     "state": "available"
    },
    "volume": {
     "state": "available"
    },
    "controversy": {
     "state": "available"
    },
    "engagement": {
     "state": "available"
    },
    "semantic_shift": {
     "state": "available"
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "b9a64cd04f76e91d52c6bc2456a8980e659e14df48c623c2de735a454539406c",
   "tasks": "e0c2576045fc21a0ec059cd8cc62f92e1c841f98182ec5fab828c0487cb4ba9a",
   "ingestion": "8eef479a035eaa295a85004ec424a93bb4cebd192992ea88bfcc7769aaba362e",
   "recent_x": "f83ec22e107b1287e99787b860216c9c306c2bb65db863670345ab3e9d6983b5"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "activated": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "325ff0fb-700b-4563-a28e-bfd71d56d64e",
  "data": {
   "status": "recorded",
   "version": 1,
   "state": "active",
   "frontier_at": "2026-12-27T20:43:51.977991+00:00"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:51.984321+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "35d6ec9f-a0de-4648-b006-1d37b05c76ba",
  "receipt": {
   "status": "recorded",
   "version": 1,
   "state": "active",
   "frontier_at": "2026-12-27T20:43:51.977991+00:00"
  }
 },
 "versionConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "36513be3-d21a-4fad-87d5-92ffc735835f",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:51.995390+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "90020e96-02a0-4682-b351-43942a199e50",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "channel_version_changed"
  }
 },
 "inbox": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "8335238b-eac4-4674-bc49-bd5716490333",
  "data": {
   "items": [
    {
     "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
     "owner_kind": "task_completion",
     "created_at": "2026-10-28T09:00:00+00:00",
     "outcome": "usable_update",
     "subject_id": "ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "href": "/tasks/ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "history": {
      "requested_inputs": 1,
      "collected_observations": 1,
      "ingested_observations": 1,
      "quarantined_observations": 0,
      "published_members": 1,
      "remaining_inputs": 0,
      "failure": null
     },
     "availability": {
      "available_members": 1,
      "unavailable_members": 0,
      "publications": [
       {
        "publication_id": "ecc87cbb-4a00-4425-a33c-686595662630",
        "href": "/knowledge/publications/ecc87cbb-4a00-4425-a33c-686595662630?include_synthetic=yes",
        "available_members": 1,
        "unavailable_members": 0
       }
      ],
      "publication_count": 1,
      "publications_truncated": false
     },
     "campaign": {
      "campaign_id": "4e735c35-ee68-4134-bfc2-3bf3df21017a",
      "shortlist_id": "41a647f1-7967-4ec1-8ec8-a1332b8fdea1",
      "offer_open": true,
      "reason": null
     },
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "uncertain",
      "reason": "acceptance_unknown",
      "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.285627+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "e62bf40e-5f0b-4121-9b42-1ff6c32ddb4f",
     "owner_kind": "engagement",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "eb285c81-9f18-482b-b9b4-d636ea19c896",
     "href": "/monitoring/engagement-assessments/afd1607a-6bdf-4dc7-b350-8673576e434b",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "synthetic",
       "age_basis": "measured",
       "baseline_median": 2,
       "detection_median": 14.5
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "accepted",
      "reason": "accepted",
      "delivery_id": "1d8b80cf-95a4-407d-8f16-751480b7eff5",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.357878+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "owner_kind": "controversy",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "href": "/monitoring/semantic-alerts/2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "supplied"
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "failed",
      "reason": "recipient_refused",
      "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.332368+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "7c814dd2-d3c8-450a-8828-5b162c5a04d6",
     "owner_kind": "volume",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "20700d52-b772-421b-8fdd-81f574e87919",
     "href": "/monitoring/alerts/20700d52-b772-421b-8fdd-81f574e87919",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "synthetic",
       "baseline_posts": 3,
       "detection_posts": 10,
       "count_bound": "exact"
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "waiting",
      "reason": "connection_failed",
      "delivery_id": "a85155d5-28ca-4519-ac02-4083410eb59d",
      "attempt_count": 1,
      "next_attempt_at": "2026-12-27T20:44:52.306755+00:00",
      "finished_at": null,
      "simulated": false
     }
    },
    {
     "event_id": "77d91c19-7e36-4b93-a774-f24b8b348fe2",
     "owner_kind": "semantic_shift",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "href": "/monitoring/semantic-shift-alerts/dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "history": null,
     "availability": {
      "current_support": "available",
      "facts": {
       "sample": "synthetic",
       "direction": "increase",
       "baseline_share": 33.33,
       "detection_share": 80,
       "baseline_negative": 1,
       "baseline_valid": 3,
       "detection_negative": 8,
       "detection_valid": 10
      }
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "accepted",
      "reason": "accepted",
      "delivery_id": "762869c1-ff29-453c-bed8-f582c10ea1b3",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.381126+00:00",
      "simulated": false
     }
    }
   ],
   "next_cursor": null,
   "owners": {
    "task_completion": {
     "state": "available"
    },
    "volume": {
     "state": "available"
    },
    "controversy": {
     "state": "available"
    },
    "engagement": {
     "state": "available"
    },
    "semantic_shift": {
     "state": "available"
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "d13d8873be97bd1ca6cdf8b2e5e5aff45897f69968beec28fd514ea3f261749a",
   "tasks": "e0c2576045fc21a0ec059cd8cc62f92e1c841f98182ec5fab828c0487cb4ba9a",
   "ingestion": "8eef479a035eaa295a85004ec424a93bb4cebd192992ea88bfcc7769aaba362e",
   "recent_x": "f83ec22e107b1287e99787b860216c9c306c2bb65db863670345ab3e9d6983b5"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "event_task_completion": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "7d056f51-b7ef-4f45-888b-6b2e3cb41ccb",
  "data": {
   "item": {
    "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
    "owner_kind": "task_completion",
    "created_at": "2026-10-28T09:00:00+00:00",
    "outcome": "usable_update",
    "subject_id": "ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
    "href": "/tasks/ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
    "history": {
     "requested_inputs": 1,
     "collected_observations": 1,
     "ingested_observations": 1,
     "quarantined_observations": 0,
     "published_members": 1,
     "remaining_inputs": 0,
     "failure": null
    },
    "availability": {
     "available_members": 1,
     "unavailable_members": 0,
     "publications": [
      {
       "publication_id": "ecc87cbb-4a00-4425-a33c-686595662630",
       "href": "/knowledge/publications/ecc87cbb-4a00-4425-a33c-686595662630?include_synthetic=yes",
       "available_members": 1,
       "unavailable_members": 0
      }
     ],
     "publication_count": 1,
     "publications_truncated": false
    },
    "campaign": {
     "campaign_id": "4e735c35-ee68-4134-bfc2-3bf3df21017a",
     "shortlist_id": "41a647f1-7967-4ec1-8ec8-a1332b8fdea1",
     "offer_open": true,
     "reason": null
    },
    "attention": {
     "state": "unread",
     "changed_at": null
    },
    "email": {
     "disposition": "planned",
     "state": "uncertain",
     "reason": "acceptance_unknown",
     "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
     "attempt_count": 1,
     "next_attempt_at": null,
     "finished_at": "2026-12-27T20:43:52.285627+00:00",
     "simulated": false
    }
   },
   "deliveries": [
    {
     "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
     "kind": "original",
     "number": 0,
     "state": "uncertain",
     "reason": "acceptance_unknown",
     "message_id": "<06d7f6ec40022daceca56dd1baaf4aad1fe2c34484fd7b248c508d94698129df@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": null,
     "attempt_count": 1,
     "next_attempt_at": null,
     "created_at": "2026-12-27T20:43:52.043594+00:00",
     "finished_at": "2026-12-27T20:43:52.285627+00:00",
     "attempts": [
      {
       "number": 1,
       "state": "finished",
       "code": "acceptance_unknown",
       "reply_code": null,
       "simulated": false,
       "prepared_at": "2026-12-27T20:43:52.269256+00:00",
       "dispatched_at": "2026-12-27T20:43:52.277665+00:00",
       "finished_at": "2026-12-27T20:43:52.285627+00:00"
      }
     ],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": true
    }
   ],
   "delivery_count": 1,
   "deliveries_truncated": false,
   "result_statement": {
    "decision": "usable_update",
    "population": 1,
    "market_coverage": "unknown",
    "source_coverage": "requested_inputs",
    "time_window": "2026-10-28T09:00:00+00:00",
    "method_versions": {
     "owner_kind": "task_completion",
     "template_version": "source-free-outcome-v1"
    },
    "evidence": "available",
    "uncertainty": "email_result_unknown",
    "freshness": "checked_at_read",
    "limits": {
     "market_coverage_unknown": true,
     "email_accepted_is_not_received": true,
     "evidence_in_email": false
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.639847+00:00",
  "frontier": {
   "inbox": "4a80b7ed3a55b41f3ba2d8e98c8689075ab2e6ba12ba78c7abcab68a6ba0ebba",
   "tasks": "e0c2576045fc21a0ec059cd8cc62f92e1c841f98182ec5fab828c0487cb4ba9a",
   "ingestion": "8eef479a035eaa295a85004ec424a93bb4cebd192992ea88bfcc7769aaba362e"
  },
  "display_valid_until": "2026-12-27T20:44:22.639847+00:00",
  "content_state": "governed"
 },
 "event_volume": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "53baed9a-55ff-4546-b061-8f00eb24972f",
  "data": {
   "item": {
    "event_id": "7c814dd2-d3c8-450a-8828-5b162c5a04d6",
    "owner_kind": "volume",
    "created_at": "2026-10-28T07:30:11+00:00",
    "outcome": "alert_created",
    "subject_id": "20700d52-b772-421b-8fdd-81f574e87919",
    "href": "/monitoring/alerts/20700d52-b772-421b-8fdd-81f574e87919",
    "history": null,
    "availability": {
     "current_support": "available",
     "facts": {
      "sample": "synthetic",
      "baseline_posts": 3,
      "detection_posts": 10,
      "count_bound": "exact"
     }
    },
    "campaign": null,
    "attention": {
     "state": "unread",
     "changed_at": null
    },
    "email": {
     "disposition": "planned",
     "state": "waiting",
     "reason": "connection_failed",
     "delivery_id": "a85155d5-28ca-4519-ac02-4083410eb59d",
     "attempt_count": 1,
     "next_attempt_at": "2026-12-27T20:44:52.306755+00:00",
     "finished_at": null,
     "simulated": false
    }
   },
   "deliveries": [
    {
     "delivery_id": "a85155d5-28ca-4519-ac02-4083410eb59d",
     "kind": "original",
     "number": 0,
     "state": "waiting",
     "reason": "connection_failed",
     "message_id": "<d25ca96968ab313635d718f612950e30bfc9adf4d4c476c0f520a23f59e53d47@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": null,
     "attempt_count": 1,
     "next_attempt_at": "2026-12-27T20:44:52.306755+00:00",
     "created_at": "2026-12-27T20:43:52.088534+00:00",
     "finished_at": null,
     "attempts": [
      {
       "number": 1,
       "state": "finished",
       "code": "connection_failed",
       "reply_code": null,
       "simulated": false,
       "prepared_at": "2026-12-27T20:43:52.295261+00:00",
       "dispatched_at": "2026-12-27T20:43:52.300055+00:00",
       "finished_at": "2026-12-27T20:43:52.306755+00:00"
      }
     ],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": false
    }
   ],
   "delivery_count": 1,
   "deliveries_truncated": false,
   "result_statement": {
    "decision": "alert_created",
    "population": null,
    "market_coverage": "unknown",
    "source_coverage": "saved_window",
    "time_window": "2026-10-28T07:30:11+00:00",
    "method_versions": {
     "owner_kind": "volume",
     "template_version": "source-free-outcome-v1"
    },
    "evidence": "available",
    "uncertainty": "support_can_change",
    "freshness": "checked_at_read",
    "limits": {
     "market_coverage_unknown": true,
     "email_accepted_is_not_received": true,
     "evidence_in_email": false
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "6f204ecf3707a37469fbc392b82a9db527ed5a8bd0612613d72cabb18c727019",
   "recent_x": "43bb3cccef6fae2b46248f4959f753dfc58b03111d2c78224078252cf9b23eb8"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "event_controversy": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "1e4b5eda-e2c9-4fb4-acd7-ba253463dd22",
  "data": {
   "item": {
    "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
    "owner_kind": "controversy",
    "created_at": "2026-10-28T07:30:11+00:00",
    "outcome": "alert_created",
    "subject_id": "2ae88d46-c318-4b09-bbe2-6647802ff6ef",
    "href": "/monitoring/semantic-alerts/2ae88d46-c318-4b09-bbe2-6647802ff6ef",
    "history": null,
    "availability": {
     "current_support": "available",
     "facts": {
      "sample": "supplied"
     }
    },
    "campaign": null,
    "attention": {
     "state": "unread",
     "changed_at": null
    },
    "email": {
     "disposition": "planned",
     "state": "failed",
     "reason": "recipient_refused",
     "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
     "attempt_count": 1,
     "next_attempt_at": null,
     "finished_at": "2026-12-27T20:43:52.332368+00:00",
     "simulated": false
    }
   },
   "deliveries": [
    {
     "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
     "kind": "original",
     "number": 0,
     "state": "failed",
     "reason": "recipient_refused",
     "message_id": "<ba2652df745c097ada3263724853fa275999b9a4b253dcf3dcf1f1a57cafea24@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": null,
     "attempt_count": 1,
     "next_attempt_at": null,
     "created_at": "2026-12-27T20:43:52.141755+00:00",
     "finished_at": "2026-12-27T20:43:52.332368+00:00",
     "attempts": [
      {
       "number": 1,
       "state": "finished",
       "code": "recipient_refused",
       "reply_code": null,
       "simulated": false,
       "prepared_at": "2026-12-27T20:43:52.319658+00:00",
       "dispatched_at": "2026-12-27T20:43:52.324843+00:00",
       "finished_at": "2026-12-27T20:43:52.332368+00:00"
      }
     ],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": true
    }
   ],
   "delivery_count": 1,
   "deliveries_truncated": false,
   "result_statement": {
    "decision": "alert_created",
    "population": null,
    "market_coverage": "unknown",
    "source_coverage": "saved_window",
    "time_window": "2026-10-28T07:30:11+00:00",
    "method_versions": {
     "owner_kind": "controversy",
     "template_version": "source-free-outcome-v1"
    },
    "evidence": "available",
    "uncertainty": "support_can_change",
    "freshness": "checked_at_read",
    "limits": {
     "market_coverage_unknown": true,
     "email_accepted_is_not_received": true,
     "evidence_in_email": false
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "c8d718d960ec00ed27143e7d3e1c8d49327b82b55527548183da21f264c27869",
   "recent_x": "891b89ca3a7a0e98459f7b957e9fd0a2eebd7d0396306d8c1a735a62024f1f29"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "event_engagement": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "901340a9-158b-4b86-8169-d0f7fae1d8fa",
  "data": {
   "item": {
    "event_id": "e62bf40e-5f0b-4121-9b42-1ff6c32ddb4f",
    "owner_kind": "engagement",
    "created_at": "2026-10-28T07:30:11+00:00",
    "outcome": "alert_created",
    "subject_id": "eb285c81-9f18-482b-b9b4-d636ea19c896",
    "href": "/monitoring/engagement-assessments/afd1607a-6bdf-4dc7-b350-8673576e434b",
    "history": null,
    "availability": {
     "current_support": "available",
     "facts": {
      "sample": "synthetic",
      "age_basis": "measured",
      "baseline_median": 2,
      "detection_median": 14.5
     }
    },
    "campaign": null,
    "attention": {
     "state": "unread",
     "changed_at": null
    },
    "email": {
     "disposition": "planned",
     "state": "accepted",
     "reason": "accepted",
     "delivery_id": "1d8b80cf-95a4-407d-8f16-751480b7eff5",
     "attempt_count": 1,
     "next_attempt_at": null,
     "finished_at": "2026-12-27T20:43:52.357878+00:00",
     "simulated": false
    }
   },
   "deliveries": [
    {
     "delivery_id": "1d8b80cf-95a4-407d-8f16-751480b7eff5",
     "kind": "original",
     "number": 0,
     "state": "accepted",
     "reason": "accepted",
     "message_id": "<bce250c7d95b063d8a473e77f5d027d0bfcd08861638536edf4da6f06eb1057e@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": null,
     "attempt_count": 1,
     "next_attempt_at": null,
     "created_at": "2026-12-27T20:43:52.187909+00:00",
     "finished_at": "2026-12-27T20:43:52.357878+00:00",
     "attempts": [
      {
       "number": 1,
       "state": "finished",
       "code": "accepted",
       "reply_code": 250,
       "simulated": false,
       "prepared_at": "2026-12-27T20:43:52.342259+00:00",
       "dispatched_at": "2026-12-27T20:43:52.348711+00:00",
       "finished_at": "2026-12-27T20:43:52.357878+00:00"
      }
     ],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": false
    }
   ],
   "delivery_count": 1,
   "deliveries_truncated": false,
   "result_statement": {
    "decision": "alert_created",
    "population": null,
    "market_coverage": "unknown",
    "source_coverage": "saved_window",
    "time_window": "2026-10-28T07:30:11+00:00",
    "method_versions": {
     "owner_kind": "engagement",
     "template_version": "source-free-outcome-v1"
    },
    "evidence": "available",
    "uncertainty": "support_can_change",
    "freshness": "checked_at_read",
    "limits": {
     "market_coverage_unknown": true,
     "email_accepted_is_not_received": true,
     "evidence_in_email": false
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "de958a3df6c552c04d64d094562d1aa7ddede03a517c2b9ea3f6758bcc240ea4",
   "recent_x": "43bb3cccef6fae2b46248f4959f753dfc58b03111d2c78224078252cf9b23eb8"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "event_semantic_shift": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "5adc80c9-ef3a-49d3-a40f-63853451ce09",
  "data": {
   "item": {
    "event_id": "77d91c19-7e36-4b93-a774-f24b8b348fe2",
    "owner_kind": "semantic_shift",
    "created_at": "2026-10-28T07:30:11+00:00",
    "outcome": "alert_created",
    "subject_id": "dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
    "href": "/monitoring/semantic-shift-alerts/dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
    "history": null,
    "availability": {
     "current_support": "available",
     "facts": {
      "sample": "synthetic",
      "direction": "increase",
      "baseline_share": 33.33,
      "detection_share": 80,
      "baseline_negative": 1,
      "baseline_valid": 3,
      "detection_negative": 8,
      "detection_valid": 10
     }
    },
    "campaign": null,
    "attention": {
     "state": "unread",
     "changed_at": null
    },
    "email": {
     "disposition": "planned",
     "state": "accepted",
     "reason": "accepted",
     "delivery_id": "762869c1-ff29-453c-bed8-f582c10ea1b3",
     "attempt_count": 1,
     "next_attempt_at": null,
     "finished_at": "2026-12-27T20:43:52.381126+00:00",
     "simulated": false
    }
   },
   "deliveries": [
    {
     "delivery_id": "762869c1-ff29-453c-bed8-f582c10ea1b3",
     "kind": "original",
     "number": 0,
     "state": "accepted",
     "reason": "accepted",
     "message_id": "<2ec73d3bdac5eaef1f3fcd7c312f37cd664b4bb3ef8aae06cd5d042e61a0d6b9@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": null,
     "attempt_count": 1,
     "next_attempt_at": null,
     "created_at": "2026-12-27T20:43:52.228867+00:00",
     "finished_at": "2026-12-27T20:43:52.381126+00:00",
     "attempts": [
      {
       "number": 1,
       "state": "finished",
       "code": "accepted",
       "reply_code": 250,
       "simulated": false,
       "prepared_at": "2026-12-27T20:43:52.368420+00:00",
       "dispatched_at": "2026-12-27T20:43:52.374016+00:00",
       "finished_at": "2026-12-27T20:43:52.381126+00:00"
      }
     ],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": false
    }
   ],
   "delivery_count": 1,
   "deliveries_truncated": false,
   "result_statement": {
    "decision": "alert_created",
    "population": null,
    "market_coverage": "unknown",
    "source_coverage": "saved_window",
    "time_window": "2026-10-28T07:30:11+00:00",
    "method_versions": {
     "owner_kind": "semantic_shift",
     "template_version": "source-free-outcome-v1"
    },
    "evidence": "available",
    "uncertainty": "support_can_change",
    "freshness": "checked_at_read",
    "limits": {
     "market_coverage_unknown": true,
     "email_accepted_is_not_received": true,
     "evidence_in_email": false
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "c6137f1c89d896e4c2cbf431960c7c9521675bf8aaa3209141163deccbcf2976",
   "recent_x": "d68df6284f3c5bbe57eda4b3f127e07486218cf70893f0b80689afe4e009d635"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "channelActive": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "dd860179-a495-401d-af16-3c17ebd30186",
  "data": {
   "state": "active",
   "reason": null,
   "mode": "provider",
   "sender": "alerts@sender.example.invalid",
   "recipient": "Reader.One@Example.invalid",
   "link_base": "http://127.0.0.1:8000",
   "language": "en",
   "configuration_digest": "1e37641f0335463856ec067e57534497ec6be0c5fee71dd6f1163dfbb694e140",
   "version": 1,
   "frontier_at": "2024-04-01T20:43:51.977991+00:00",
   "recorded_by": "monitoring-operator",
   "recorded_at": "2026-12-27T20:43:51.977991+00:00",
   "notification_operator": true,
   "counts": {
    "unread": 5,
    "waiting": 1,
    "sending": 0,
    "failed": 1,
    "uncertain": 1
   },
   "attention_needed": [
    {
     "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
     "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
     "state": "uncertain",
     "reason": "acceptance_unknown",
     "finished_at": "2026-12-27T20:43:52.285627+00:00",
     "can_reissue": true
    },
    {
     "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "state": "failed",
     "reason": "recipient_refused",
     "finished_at": "2026-12-27T20:43:52.332368+00:00",
     "can_reissue": true
    }
   ],
   "attention_needed_truncated": false,
   "sender_configured": true
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.816460+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "channelChanged": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "a0abca0d-1522-45ce-8635-d9a657cb2648",
  "data": {
   "state": "configuration_changed",
   "reason": null,
   "mode": "provider",
   "sender": "alerts@sender.example.invalid",
   "recipient": "Reader.One@Example.invalid",
   "link_base": "http://127.0.0.1:8000",
   "language": "en",
   "configuration_digest": "a1534ecfbf12467f48d229aa5047e27ba45719a00dca73bce45d65b72a642e44",
   "version": 1,
   "frontier_at": "2024-04-01T20:43:51.977991+00:00",
   "recorded_by": "monitoring-operator",
   "recorded_at": "2026-12-27T20:43:51.977991+00:00",
   "notification_operator": true,
   "counts": {
    "unread": 5,
    "waiting": 1,
    "sending": 0,
    "failed": 1,
    "uncertain": 1
   },
   "attention_needed": [
    {
     "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
     "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
     "state": "uncertain",
     "reason": "acceptance_unknown",
     "finished_at": "2026-12-27T20:43:52.285627+00:00",
     "can_reissue": false
    },
    {
     "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "state": "failed",
     "reason": "recipient_refused",
     "finished_at": "2026-12-27T20:43:52.332368+00:00",
     "can_reissue": false
    }
   ],
   "attention_needed_truncated": false,
   "sender_configured": true
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.834417+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "channelBlocked": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "0ce8cb0f-051e-445f-a451-31d069e9933d",
  "data": {
   "state": "blocked",
   "reason": "channel_route_disabled",
   "mode": "provider",
   "sender": "alerts@sender.example.invalid",
   "recipient": "Reader.One@Example.invalid",
   "link_base": "http://127.0.0.1:8000",
   "language": "en",
   "configuration_digest": "1e37641f0335463856ec067e57534497ec6be0c5fee71dd6f1163dfbb694e140",
   "version": 1,
   "frontier_at": "2024-04-01T20:43:51.977991+00:00",
   "recorded_by": "monitoring-operator",
   "recorded_at": "2026-12-27T20:43:51.977991+00:00",
   "notification_operator": true,
   "counts": {
    "unread": 5,
    "waiting": 1,
    "sending": 0,
    "failed": 1,
    "uncertain": 1
   },
   "attention_needed": [
    {
     "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
     "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
     "state": "uncertain",
     "reason": "acceptance_unknown",
     "finished_at": "2026-12-27T20:43:52.285627+00:00",
     "can_reissue": false
    },
    {
     "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "state": "failed",
     "reason": "recipient_refused",
     "finished_at": "2026-12-27T20:43:52.332368+00:00",
     "can_reissue": false
    }
   ],
   "attention_needed_truncated": false,
   "sender_configured": true
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.853730+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "markedRead": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "c6e46b74-3180-4302-8839-3921fc51adf2",
  "data": {
   "status": "recorded",
   "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
   "attention": {
    "state": "read",
    "changed_at": "2026-12-27T20:43:52.872854+00:00"
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.877658+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "73c3a7e8-0682-4d8d-9fbb-a0e06a76f904",
  "receipt": {
   "status": "recorded",
   "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
   "attention": {
    "state": "read",
    "changed_at": "2026-12-27T20:43:52.872854+00:00"
   }
  }
 },
 "markedDuplicate": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "b2b4f521-289d-4f1b-ba8f-68cc3cc12e20",
  "data": {
   "status": "duplicate",
   "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
   "attention": {
    "state": "read",
    "changed_at": "2026-12-27T20:43:52.872854+00:00"
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.902269+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "73c3a7e8-0682-4d8d-9fbb-a0e06a76f904",
  "receipt": {
   "status": "duplicate",
   "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
   "attention": {
    "state": "read",
    "changed_at": "2026-12-27T20:43:52.872854+00:00"
   }
  }
 },
 "reissued": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "28e34542-e87a-490b-9e3b-0b31e059fe8a",
  "data": {
   "status": "recorded",
   "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
   "original_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
   "number": 1,
   "message_id": "<00f0b631195717b875f5ae582d235ff231cc6e80bd9048460f3657057a858e8d@sender.example.invalid>"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.913716+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "420a4c09-94be-422f-88a7-210c16d4742c",
  "receipt": {
   "status": "recorded",
   "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
   "original_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
   "number": 1,
   "message_id": "<00f0b631195717b875f5ae582d235ff231cc6e80bd9048460f3657057a858e8d@sender.example.invalid>"
  }
 },
 "notReissuable": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "1f523e83-6476-4a4f-bcf6-7ad9b89a8dd0",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.924645+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "db7fdc86-aa49-43f3-a024-549ae9b21c0b",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "delivery_not_reissuable"
  }
 },
 "eventReissued": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "26eae4c7-b228-40a6-a80c-952b3fcd2184",
  "data": {
   "item": {
    "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
    "owner_kind": "task_completion",
    "created_at": "2026-10-28T09:00:00+00:00",
    "outcome": "usable_update",
    "subject_id": "ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
    "href": "/tasks/ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
    "history": {
     "requested_inputs": 1,
     "collected_observations": 1,
     "ingested_observations": 1,
     "quarantined_observations": 0,
     "published_members": 1,
     "remaining_inputs": 0,
     "failure": null
    },
    "availability": {
     "available_members": 1,
     "unavailable_members": 0,
     "publications": [
      {
       "publication_id": "ecc87cbb-4a00-4425-a33c-686595662630",
       "href": "/knowledge/publications/ecc87cbb-4a00-4425-a33c-686595662630?include_synthetic=yes",
       "available_members": 1,
       "unavailable_members": 0
      }
     ],
     "publication_count": 1,
     "publications_truncated": false
    },
    "campaign": {
     "campaign_id": "4e735c35-ee68-4134-bfc2-3bf3df21017a",
     "shortlist_id": "41a647f1-7967-4ec1-8ec8-a1332b8fdea1",
     "offer_open": true,
     "reason": null
    },
    "attention": {
     "state": "read",
     "changed_at": "2026-12-27T20:43:52.872854+00:00"
    },
    "email": {
     "disposition": "planned",
     "state": "waiting",
     "reason": null,
     "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
     "attempt_count": 0,
     "next_attempt_at": "2026-12-27T20:43:52.908023+00:00",
     "finished_at": null,
     "simulated": false
    }
   },
   "deliveries": [
    {
     "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
     "kind": "original",
     "number": 0,
     "state": "uncertain",
     "reason": "acceptance_unknown",
     "message_id": "<06d7f6ec40022daceca56dd1baaf4aad1fe2c34484fd7b248c508d94698129df@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": null,
     "attempt_count": 1,
     "next_attempt_at": null,
     "created_at": "2026-12-27T20:43:52.043594+00:00",
     "finished_at": "2026-12-27T20:43:52.285627+00:00",
     "attempts": [
      {
       "number": 1,
       "state": "finished",
       "code": "acceptance_unknown",
       "reply_code": null,
       "simulated": false,
       "prepared_at": "2026-12-27T20:43:52.269256+00:00",
       "dispatched_at": "2026-12-27T20:43:52.277665+00:00",
       "finished_at": "2026-12-27T20:43:52.285627+00:00"
      }
     ],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": false
    },
    {
     "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
     "kind": "reissue",
     "number": 1,
     "state": "waiting",
     "reason": null,
     "message_id": "<00f0b631195717b875f5ae582d235ff231cc6e80bd9048460f3657057a858e8d@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": "monitoring-operator",
     "attempt_count": 0,
     "next_attempt_at": "2026-12-27T20:43:52.908023+00:00",
     "created_at": "2026-12-27T20:43:52.908023+00:00",
     "finished_at": null,
     "attempts": [],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": false
    }
   ],
   "delivery_count": 2,
   "deliveries_truncated": false,
   "result_statement": {
    "decision": "usable_update",
    "population": 1,
    "market_coverage": "unknown",
    "source_coverage": "requested_inputs",
    "time_window": "2026-10-28T09:00:00+00:00",
    "method_versions": {
     "owner_kind": "task_completion",
     "template_version": "source-free-outcome-v1"
    },
    "evidence": "available",
    "uncertainty": "support_can_change",
    "freshness": "checked_at_read",
    "limits": {
     "market_coverage_unknown": true,
     "email_accepted_is_not_received": true,
     "evidence_in_email": false
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:52.932012+00:00",
  "frontier": {
   "inbox": "6cd9ae2c17e27b4f3c3675be6afac5ad34031750ca4e1ad4b0228a4c0dd29a4a",
   "tasks": "e0c2576045fc21a0ec059cd8cc62f92e1c841f98182ec5fab828c0487cb4ba9a",
   "ingestion": "8eef479a035eaa295a85004ec424a93bb4cebd192992ea88bfcc7769aaba362e"
  },
  "display_valid_until": "2026-12-27T20:44:22.932012+00:00",
  "content_state": "governed"
 },
 "inboxWithdrawn": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "c1d1f450-8d4f-4a6d-802d-a2ae70c33013",
  "data": {
   "items": [
    {
     "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
     "owner_kind": "task_completion",
     "created_at": "2026-10-28T09:00:00+00:00",
     "outcome": "usable_update",
     "subject_id": "ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "href": "/tasks/ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "history": {
      "requested_inputs": 1,
      "collected_observations": 1,
      "ingested_observations": 1,
      "quarantined_observations": 0,
      "published_members": 1,
      "remaining_inputs": 0,
      "failure": null
     },
     "availability": {
      "available_members": 0,
      "unavailable_members": 1,
      "publications": [
       {
        "publication_id": "ecc87cbb-4a00-4425-a33c-686595662630",
        "href": null,
        "available_members": 0,
        "unavailable_members": 1
       }
      ],
      "publication_count": 1,
      "publications_truncated": false
     },
     "campaign": {
      "campaign_id": "4e735c35-ee68-4134-bfc2-3bf3df21017a",
      "shortlist_id": "41a647f1-7967-4ec1-8ec8-a1332b8fdea1",
      "offer_open": false,
      "reason": "published_support_unavailable"
     },
     "attention": {
      "state": "read",
      "changed_at": "2026-12-27T20:43:52.872854+00:00"
     },
     "email": {
      "disposition": "planned",
      "state": "waiting",
      "reason": null,
      "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
      "attempt_count": 0,
      "next_attempt_at": "2026-12-27T20:43:52.908023+00:00",
      "finished_at": null,
      "simulated": false
     }
    },
    {
     "event_id": "e62bf40e-5f0b-4121-9b42-1ff6c32ddb4f",
     "owner_kind": "engagement",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "eb285c81-9f18-482b-b9b4-d636ea19c896",
     "href": "/monitoring/engagement-assessments/afd1607a-6bdf-4dc7-b350-8673576e434b",
     "history": null,
     "availability": {
      "current_support": "unavailable",
      "facts": null
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "accepted",
      "reason": "accepted",
      "delivery_id": "1d8b80cf-95a4-407d-8f16-751480b7eff5",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.357878+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "owner_kind": "controversy",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "href": "/monitoring/semantic-alerts/2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "history": null,
     "availability": {
      "current_support": "unavailable",
      "facts": null
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "failed",
      "reason": "recipient_refused",
      "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.332368+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "7c814dd2-d3c8-450a-8828-5b162c5a04d6",
     "owner_kind": "volume",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "20700d52-b772-421b-8fdd-81f574e87919",
     "href": "/monitoring/alerts/20700d52-b772-421b-8fdd-81f574e87919",
     "history": null,
     "availability": {
      "current_support": "unavailable",
      "facts": null
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "waiting",
      "reason": "connection_failed",
      "delivery_id": "a85155d5-28ca-4519-ac02-4083410eb59d",
      "attempt_count": 1,
      "next_attempt_at": "2026-12-27T20:44:52.306755+00:00",
      "finished_at": null,
      "simulated": false
     }
    },
    {
     "event_id": "77d91c19-7e36-4b93-a774-f24b8b348fe2",
     "owner_kind": "semantic_shift",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "href": "/monitoring/semantic-shift-alerts/dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "history": null,
     "availability": {
      "current_support": "unavailable",
      "facts": null
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "accepted",
      "reason": "accepted",
      "delivery_id": "762869c1-ff29-453c-bed8-f582c10ea1b3",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.381126+00:00",
      "simulated": false
     }
    }
   ],
   "next_cursor": null,
   "owners": {
    "task_completion": {
     "state": "available"
    },
    "volume": {
     "state": "available"
    },
    "controversy": {
     "state": "available"
    },
    "engagement": {
     "state": "available"
    },
    "semantic_shift": {
     "state": "available"
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "8d18d1ef9f5b081616c7e95b73ec3583f3f2f775bfbf99e1bae2d2feaa9788cb",
   "tasks": "26bff6d8b4e67e232633476c48b24576c759a1d041e6a14b9a4b92023b8932b8",
   "ingestion": "cd6bd95fa0060f08918b59a52e1e6489dd09f02ae57b5a454bb8999211e7b0d2",
   "recent_x": "e1da35f0c2a109b0ca99000ee0e5b1bd51606b017857f9790f542aa18874ec07"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "eventWithdrawn": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "639588e8-6528-4019-b33b-cab89e928240",
  "data": {
   "item": {
    "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
    "owner_kind": "task_completion",
    "created_at": "2026-10-28T09:00:00+00:00",
    "outcome": "usable_update",
    "subject_id": "ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
    "href": "/tasks/ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
    "history": {
     "requested_inputs": 1,
     "collected_observations": 1,
     "ingested_observations": 1,
     "quarantined_observations": 0,
     "published_members": 1,
     "remaining_inputs": 0,
     "failure": null
    },
    "availability": {
     "available_members": 0,
     "unavailable_members": 1,
     "publications": [
      {
       "publication_id": "ecc87cbb-4a00-4425-a33c-686595662630",
       "href": null,
       "available_members": 0,
       "unavailable_members": 1
      }
     ],
     "publication_count": 1,
     "publications_truncated": false
    },
    "campaign": {
     "campaign_id": "4e735c35-ee68-4134-bfc2-3bf3df21017a",
     "shortlist_id": "41a647f1-7967-4ec1-8ec8-a1332b8fdea1",
     "offer_open": false,
     "reason": "published_support_unavailable"
    },
    "attention": {
     "state": "read",
     "changed_at": "2026-12-27T20:43:52.872854+00:00"
    },
    "email": {
     "disposition": "planned",
     "state": "waiting",
     "reason": null,
     "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
     "attempt_count": 0,
     "next_attempt_at": "2026-12-27T20:43:52.908023+00:00",
     "finished_at": null,
     "simulated": false
    }
   },
   "deliveries": [
    {
     "delivery_id": "d46310db-c496-4516-9c78-8aefbfd0f3d4",
     "kind": "original",
     "number": 0,
     "state": "uncertain",
     "reason": "acceptance_unknown",
     "message_id": "<06d7f6ec40022daceca56dd1baaf4aad1fe2c34484fd7b248c508d94698129df@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": null,
     "attempt_count": 1,
     "next_attempt_at": null,
     "created_at": "2026-12-27T20:43:52.043594+00:00",
     "finished_at": "2026-12-27T20:43:52.285627+00:00",
     "attempts": [
      {
       "number": 1,
       "state": "finished",
       "code": "acceptance_unknown",
       "reply_code": null,
       "simulated": false,
       "prepared_at": "2026-12-27T20:43:52.269256+00:00",
       "dispatched_at": "2026-12-27T20:43:52.277665+00:00",
       "finished_at": "2026-12-27T20:43:52.285627+00:00"
      }
     ],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": false
    },
    {
     "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
     "kind": "reissue",
     "number": 1,
     "state": "waiting",
     "reason": null,
     "message_id": "<00f0b631195717b875f5ae582d235ff231cc6e80bd9048460f3657057a858e8d@sender.example.invalid>",
     "template_version": "source-free-outcome-v1",
     "preference_version": 1,
     "requested_by": "monitoring-operator",
     "attempt_count": 0,
     "next_attempt_at": "2026-12-27T20:43:52.908023+00:00",
     "created_at": "2026-12-27T20:43:52.908023+00:00",
     "finished_at": null,
     "attempts": [],
     "attempts_truncated": false,
     "attempts_purged": false,
     "can_reissue": false
    }
   ],
   "delivery_count": 2,
   "deliveries_truncated": false,
   "result_statement": {
    "decision": "usable_update",
    "population": 1,
    "market_coverage": "unknown",
    "source_coverage": "requested_inputs",
    "time_window": "2026-10-28T09:00:00+00:00",
    "method_versions": {
     "owner_kind": "task_completion",
     "template_version": "source-free-outcome-v1"
    },
    "evidence": "unavailable",
    "uncertainty": "support_can_change",
    "freshness": "checked_at_read",
    "limits": {
     "market_coverage_unknown": true,
     "email_accepted_is_not_received": true,
     "evidence_in_email": false
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:53.474661+00:00",
  "frontier": {
   "inbox": "115e559a3a9565a0f9256930b6e8b3cf6e7a7a00550962f98a7e75073491419f",
   "tasks": "26bff6d8b4e67e232633476c48b24576c759a1d041e6a14b9a4b92023b8932b8",
   "ingestion": "cd6bd95fa0060f08918b59a52e1e6489dd09f02ae57b5a454bb8999211e7b0d2"
  },
  "display_valid_until": "2026-12-27T20:44:23.474661+00:00",
  "content_state": "governed"
 },
 "channelDisabled": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "a922ed03-79d5-444b-b620-bbd2b8dbade8",
  "data": {
   "state": "disabled",
   "reason": null,
   "mode": "provider",
   "sender": "alerts@sender.example.invalid",
   "recipient": "Reader.One@Example.invalid",
   "link_base": "http://127.0.0.1:8000",
   "language": "en",
   "configuration_digest": "1e37641f0335463856ec067e57534497ec6be0c5fee71dd6f1163dfbb694e140",
   "version": 2,
   "frontier_at": "2024-04-01T20:43:51.977991+00:00",
   "recorded_by": "task-marketer",
   "recorded_at": "2026-12-27T20:43:53.521660+00:00",
   "notification_operator": true,
   "counts": {
    "unread": 4,
    "waiting": 0,
    "sending": 0,
    "failed": 1,
    "uncertain": 0
   },
   "attention_needed": [
    {
     "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "state": "failed",
     "reason": "recipient_refused",
     "finished_at": "2026-12-27T20:43:52.332368+00:00",
     "can_reissue": false
    }
   ],
   "attention_needed_truncated": false,
   "sender_configured": true
  },
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:53.543616+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operatorRequired": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "77c88af0-086c-4fdc-b860-5f7371fe8eff",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:53.555973+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "11b1dfd4-608c-4fa0-94e6-7e544d45bd01",
  "error": {
   "code": "configuration_required",
   "phase": "command",
   "retry_kind": "configuration-required",
   "next_action": "configure",
   "reason": "notification_operator_required"
  }
 },
 "invalidPayload": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "98c3f95e-32d1-483e-ab23-3cd7bcd2949c",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:53.556246+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "7423eb8a-25b5-4e8e-9bfe-26f9e0fcd327",
  "error": {
   "code": "invalid_request",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "invalid_notification_payload"
  }
 },
 "eventNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "83dc9a8a-7298-43ea-afee-a9e9d8678a89",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:53.626629+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "not_found",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "inbox_event_not_found"
  }
 },
 "deliveryNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "edd9441b-5dee-4db5-9a6f-8254a6ca543e",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:53.639584+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "873d0360-f69b-44b3-b916-5d9a54cec6c0",
  "error": {
   "code": "not_found",
   "phase": "command",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "delivery_not_found"
  }
 },
 "inboxOwnerUnavailable": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "c4f19345-4b17-4752-a649-1e9c835ef748",
  "data": {
   "items": [
    {
     "event_id": "3d30e575-5864-4454-81aa-034e1f914c2e",
     "owner_kind": "task_completion",
     "created_at": "2026-10-28T09:00:00+00:00",
     "outcome": "usable_update",
     "subject_id": "ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "href": "/tasks/ff1c50aa-7780-4aa7-9adc-43f8f09f09e2",
     "history": {
      "requested_inputs": 1,
      "collected_observations": 1,
      "ingested_observations": 1,
      "quarantined_observations": 0,
      "published_members": 1,
      "remaining_inputs": 0,
      "failure": null
     },
     "availability": {
      "available_members": 0,
      "unavailable_members": 1,
      "publications": [
       {
        "publication_id": "ecc87cbb-4a00-4425-a33c-686595662630",
        "href": null,
        "available_members": 0,
        "unavailable_members": 1
       }
      ],
      "publication_count": 1,
      "publications_truncated": false
     },
     "campaign": {
      "campaign_id": "4e735c35-ee68-4134-bfc2-3bf3df21017a",
      "shortlist_id": "41a647f1-7967-4ec1-8ec8-a1332b8fdea1",
      "offer_open": false,
      "reason": "published_support_unavailable"
     },
     "attention": {
      "state": "read",
      "changed_at": "2026-12-27T20:43:52.872854+00:00"
     },
     "email": {
      "disposition": "planned",
      "state": "cancelled",
      "reason": "recipient_disabled",
      "delivery_id": "200c0bc0-cf5c-465e-8f16-1f21a709ef7f",
      "attempt_count": 0,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:53.521660+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "e62bf40e-5f0b-4121-9b42-1ff6c32ddb4f",
     "owner_kind": "engagement",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "eb285c81-9f18-482b-b9b4-d636ea19c896",
     "href": "/monitoring/engagement-assessments/afd1607a-6bdf-4dc7-b350-8673576e434b",
     "history": null,
     "availability": {
      "current_support": "unavailable",
      "facts": null
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "accepted",
      "reason": "accepted",
      "delivery_id": "1d8b80cf-95a4-407d-8f16-751480b7eff5",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.357878+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "b53b13d8-b0bd-4308-902f-4b0839a973ae",
     "owner_kind": "controversy",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "href": "/monitoring/semantic-alerts/2ae88d46-c318-4b09-bbe2-6647802ff6ef",
     "history": null,
     "availability": {
      "current_support": "unavailable",
      "facts": null
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "failed",
      "reason": "recipient_refused",
      "delivery_id": "803d4ad2-210a-4aa9-8169-e24e5950a101",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.332368+00:00",
      "simulated": false
     }
    },
    {
     "event_id": "77d91c19-7e36-4b93-a774-f24b8b348fe2",
     "owner_kind": "semantic_shift",
     "created_at": "2026-10-28T07:30:11+00:00",
     "outcome": "alert_created",
     "subject_id": "dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "href": "/monitoring/semantic-shift-alerts/dcdd68c8-a4cd-4900-88b2-7ff2a48ed6d3",
     "history": null,
     "availability": {
      "current_support": "unavailable",
      "facts": null
     },
     "campaign": null,
     "attention": {
      "state": "unread",
      "changed_at": null
     },
     "email": {
      "disposition": "planned",
      "state": "accepted",
      "reason": "accepted",
      "delivery_id": "762869c1-ff29-453c-bed8-f582c10ea1b3",
      "attempt_count": 1,
      "next_attempt_at": null,
      "finished_at": "2026-12-27T20:43:52.381126+00:00",
      "simulated": false
     }
    }
   ],
   "next_cursor": "WyJlbmQiLCJzdGFydCIsImVuZCIsImVuZCIsImVuZCJd",
   "owners": {
    "task_completion": {
     "state": "available"
    },
    "volume": {
     "state": "unavailable"
    },
    "controversy": {
     "state": "available"
    },
    "engagement": {
     "state": "available"
    },
    "semantic_shift": {
     "state": "available"
    }
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T07:30:11+00:00",
  "frontier": {
   "inbox": "0d78f912ae72976225b59e9c77d4606c145ead9f2f8af8833fd41781eecc2514",
   "tasks": "26bff6d8b4e67e232633476c48b24576c759a1d041e6a14b9a4b92023b8932b8",
   "ingestion": "cd6bd95fa0060f08918b59a52e1e6489dd09f02ae57b5a454bb8999211e7b0d2",
   "recent_x": "d40bdff53a3ad2fc8791b77565b667107fc48e6b65cdb6b5c474d41fc07ef582"
  },
  "display_valid_until": "2026-10-28T07:30:41+00:00",
  "content_state": "governed"
 },
 "unavailable": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "8e74c222-cf87-4435-ab9a-04554ef07efd",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-27T20:43:53.770007+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "unavailable",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": null
  }
 }
};
