/** One recorded real response of each P1 read and command, each status and each reason that the screen handles (S30 AC22).
 *
 * `tests/test_s30_client_values.py` made these envelopes from real PostgreSQL rows that the real producers wrote. It makes
 * them again in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
export const RECORDED = {
 "campaignsList": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "7d75b7af-c749-4253-88ba-da7115876191",
  "data": {
   "campaigns": [
    {
     "campaign_id": "15ec8ddc-777c-46ca-bd89-c4d7f5379426",
     "created_at": "2026-12-25T01:34:24.453138+00:00",
     "owner_id": "operator",
     "brief_version": 1,
     "shortlist_version": 1,
     "objective": "Investigate candidate accounts for Hero Cushion sales in Japan",
     "brand_id": "aprilskin",
     "target_market": "JP"
    }
   ],
   "next_cursor": null,
   "inputs": {
    "dataset_count": 0,
    "catalog_count": 1
   }
  },
  "allowed_actions": [
   "create_campaign"
  ],
  "checked_at": "2026-12-25T01:34:24.723621+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "campaign": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "9403d578-a093-4d6c-964e-c0125da160fa",
  "data": {
   "campaign_id": "15ec8ddc-777c-46ca-bd89-c4d7f5379426",
   "brief": {
    "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
    "version": 1,
    "objective": "Investigate candidate accounts for Hero Cushion sales in Japan",
    "product_ids": [
     "aprilskin-hero-cushion"
    ]
   },
   "shortlists": [
    {
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "version": 1,
     "status": "generated",
     "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
     "actor_kind": "automation",
     "method_version": "current-kb-deterministic-shortlist-v1",
     "source_mode": "current_knowledge",
     "selected_count": 2,
     "export_offered": true,
     "packet_count": 0
    }
   ],
   "shortlist_count": 1,
   "shortlists_truncated": false,
   "plan_head": 0,
   "note_head": 0,
   "allowed_actions": [
    "save_plan",
    "add_note",
    "export_packet"
   ]
  },
  "allowed_actions": [
   "save_plan",
   "add_note",
   "export_packet"
  ],
  "checked_at": "2026-12-25T01:34:24.756354+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "plansEmpty": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "73253c72-9bb2-43f3-b09b-e8170459b33e",
  "data": {
   "plans": [],
   "plan_count": 0,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.766012+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "notesEmpty": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "f255d4a0-3cdf-4212-937f-7d2aa617ee99",
  "data": {
   "notes": [],
   "note_count": 0,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.773906+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "packetsEmpty": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "313117c5-13d8-441b-8165-8f0ee0c81d0a",
  "data": {
   "packets": [],
   "packet_count": 0,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.782583+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "planProposed": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "728b13bc-7402-43d3-a2ba-70a5c8a7dffd",
  "data": {
   "status": "proposed",
   "plan_id": "2610c5d2-2be3-4dc2-8b22-1617401ffd72",
   "version": 1
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.807570+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000001",
  "receipt": {
   "status": "proposed",
   "plan_id": "2610c5d2-2be3-4dc2-8b22-1617401ffd72",
   "version": 1
  }
 },
 "planDuplicate": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "d190678f-c708-4fbf-b2bd-0430f9182236",
  "data": {
   "status": "duplicate",
   "plan_id": "2610c5d2-2be3-4dc2-8b22-1617401ffd72",
   "version": 1
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.816666+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000001",
  "receipt": {
   "status": "duplicate",
   "plan_id": "2610c5d2-2be3-4dc2-8b22-1617401ffd72",
   "version": 1
  }
 },
 "planVersionConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "058cc9d4-c6e7-4bfc-9d87-27de3af50c26",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.835656+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "53dbd3b1-8912-47b7-9360-f4f30b56d940",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "measurement_plan_version_conflict"
  }
 },
 "planRequestConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "b0cc8587-9e2c-48e4-9a68-9a805dcb7326",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.844133+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000001",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "planning_request_conflict"
  }
 },
 "planInvalid": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "44299d4f-1c15-405c-9b18-ed3b189dee2b",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.844312+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "e897c080-e3fb-407d-b584-449c617aae78",
  "error": {
   "code": "invalid_request",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "invalid_learning_payload"
  }
 },
 "productScope": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "3872b5d1-23fc-4092-aff1-b5ec78208c46",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.870502+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "29e4e628-bf8c-4456-af22-33157af8f17a",
  "error": {
   "code": "invalid_request",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "measurement_product_scope_invalid"
  }
 },
 "referenceMismatch": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "dedf1586-6ce8-444e-9b00-68dfaec27eee",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.891953+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "55f02e3d-d227-46e0-97cf-483b829147a1",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "planning_reference_mismatch"
  }
 },
 "shortlistNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "cc525ca6-fa69-4c18-9d47-b933d9447802",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.902943+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "aec3ed9c-7f84-4e83-b793-4557ef096a1b",
  "error": {
   "code": "not_found",
   "phase": "command",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "shortlist_not_found"
  }
 },
 "plans": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "88fef439-0579-4006-821e-934ab11d5183",
  "data": {
   "plans": [
    {
     "plan_id": "b229f6da-397d-48a6-ba1e-1dc8cb305df1",
     "version": 2,
     "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "status": "proposed",
     "outcome_access": "not_verified",
     "outcomes": null,
     "document": {
      "objective": "Second objective",
      "outcome_definition": "Orders matched to the campaign window",
      "product_ids": [],
      "gaps": [
       "Order export access is not verified."
      ],
      "intended_source": null,
      "source_owner": null,
      "listing": null,
      "currency": null,
      "period": null,
      "baseline": null,
      "matching_approach": null,
      "attribution_assumptions": null
     },
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:24.908275+00:00"
    },
    {
     "plan_id": "2610c5d2-2be3-4dc2-8b22-1617401ffd72",
     "version": 1,
     "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "status": "proposed",
     "outcome_access": "not_verified",
     "outcomes": null,
     "document": {
      "objective": "Measure sales of the hero cushion",
      "outcome_definition": "Orders matched to the campaign window",
      "product_ids": [
       "aprilskin-hero-cushion"
      ],
      "gaps": [
       "Order export access is not verified."
      ],
      "intended_source": null,
      "source_owner": null,
      "listing": null,
      "currency": "JPY",
      "period": null,
      "baseline": null,
      "matching_approach": null,
      "attribution_assumptions": null
     },
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:24.786867+00:00"
    }
   ],
   "plan_count": 2,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.939431+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "plansFirst": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "5ccf7513-6b13-400e-92a7-82fb986a17e1",
  "data": {
   "plans": [
    {
     "plan_id": "b229f6da-397d-48a6-ba1e-1dc8cb305df1",
     "version": 2,
     "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "status": "proposed",
     "outcome_access": "not_verified",
     "outcomes": null,
     "document": {
      "objective": "Second objective",
      "outcome_definition": "Orders matched to the campaign window",
      "product_ids": [],
      "gaps": [
       "Order export access is not verified."
      ],
      "intended_source": null,
      "source_owner": null,
      "listing": null,
      "currency": null,
      "period": null,
      "baseline": null,
      "matching_approach": null,
      "attribution_assumptions": null
     },
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:24.908275+00:00"
    }
   ],
   "plan_count": 2,
   "next_cursor": "2"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.947547+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "plansNext": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "cd107caf-16c9-49ca-af45-f14ad2475b5c",
  "data": {
   "plans": [
    {
     "plan_id": "2610c5d2-2be3-4dc2-8b22-1617401ffd72",
     "version": 1,
     "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "status": "proposed",
     "outcome_access": "not_verified",
     "outcomes": null,
     "document": {
      "objective": "Measure sales of the hero cushion",
      "outcome_definition": "Orders matched to the campaign window",
      "product_ids": [
       "aprilskin-hero-cushion"
      ],
      "gaps": [
       "Order export access is not verified."
      ],
      "intended_source": null,
      "source_owner": null,
      "listing": null,
      "currency": "JPY",
      "period": null,
      "baseline": null,
      "matching_approach": null,
      "attribution_assumptions": null
     },
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:24.786867+00:00"
    }
   ],
   "plan_count": 2,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:24.956379+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "noteRecorded": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "376fe319-e053-4067-acee-bae47537b959",
  "data": {
   "status": "recorded",
   "note_id": "be0dfad6-6025-4789-a84a-17856bf9431e",
   "version": 1
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.005629+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000002",
  "receipt": {
   "status": "recorded",
   "note_id": "be0dfad6-6025-4789-a84a-17856bf9431e",
   "version": 1
  }
 },
 "noteDuplicate": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "a8a065fe-7e72-4457-9ddb-073efa3b3d6c",
  "data": {
   "status": "duplicate",
   "note_id": "be0dfad6-6025-4789-a84a-17856bf9431e",
   "version": 1
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.014154+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000002",
  "receipt": {
   "status": "duplicate",
   "note_id": "be0dfad6-6025-4789-a84a-17856bf9431e",
   "version": 1
  }
 },
 "noteVersionConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "beb16ca6-3ddd-457c-b296-69e0aadf3a1a",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.034434+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "5ab72dff-2748-4a27-832f-0e5a43d67930",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "decision_note_version_conflict"
  }
 },
 "learningRequestConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "aab288dd-d0c6-45ee-ab6d-eabe4b8cc9c0",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.042465+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000001",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "learning_request_conflict"
  }
 },
 "notes": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "cbfefcbb-00e1-41c6-b02c-0e9c11a146ed",
  "data": {
   "notes": [
    {
     "note_id": "0174e327-4dbb-4ac0-bbb9-5923d938413b",
     "version": 2,
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "basis": "human_supplied",
     "support_state": "available",
     "text": "not verified sales lift",
     "support_ids": [],
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:25.047730+00:00"
    },
    {
     "note_id": "be0dfad6-6025-4789-a84a-17856bf9431e",
     "version": 1,
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "basis": "human_supplied",
     "support_state": "available",
     "text": "Aster는 좋음",
     "support_ids": [],
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:24.961301+00:00"
    }
   ],
   "note_count": 2,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.109087+00:00",
  "frontier": {
   "shortlist:abff2a99-95c1-4974-9f20-25db31fcd93b": {
    "campaigns": "3d41989576d7dc240895959c1c26980b5ff573aa65ffd5b0672e7e36d8d68776",
    "ingestion": "730e56eb3a5dcc9c4ec38049cf952bfd6e283a308a956f7e92c1d679ad6f2813"
   }
  },
  "display_valid_until": "2026-12-25T01:34:55.109087+00:00",
  "content_state": "governed"
 },
 "packetExported": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "ec16223b-a1e3-4f57-961c-7ee08a60956a",
  "data": {
   "status": "exported",
   "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.233485+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000003",
  "receipt": {
   "status": "exported",
   "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9"
  }
 },
 "packetDuplicate": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "bece4a24-762d-44bc-ad94-6526037090a7",
  "data": {
   "status": "duplicate",
   "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.241324+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "b7d4e9f1-6c2a-4e3b-8f10-000000000003",
  "receipt": {
   "status": "duplicate",
   "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9"
  }
 },
 "packetPending": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "ef287755-831e-4d77-977c-d801c2661454",
  "data": {
   "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9",
   "rubric": "operational-result-review-v1",
   "result_kind": "recommendation",
   "result_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
   "exported_by": "local-marketer",
   "exported_at": "2026-12-25T01:34:25.160892+00:00",
   "available": true,
   "recording_status": "pending",
   "membership": [
    "0cf13eff-ef19-4492-a39b-b8d5e470c1a6",
    "517e0c29-8ca1-42b4-b2d9-20607acbc7d7"
   ],
   "membership_count": 2,
   "membership_truncated": false,
   "denominators": {
    "selected": 2,
    "submitted": 0,
    "countable": 0,
    "unavailable": 0
   },
   "quality": {
    "technical": "pending",
    "translation_assisted": "pending",
    "japanese_original": "not_validated",
    "marketer_usefulness": "pending"
   },
   "label_counts": {
    "supported": 0,
    "unsupported": 0,
    "ambiguous": 0,
    "not_assessable": 0
   },
   "records": [],
   "record_count": 0,
   "records_truncated": false,
   "review_items": null,
   "review_item_count": 0,
   "review_items_truncated": false,
   "sources": [
    {
     "observation_id": "19c5b327-3234-44bc-aa3c-f151904b905d",
     "available": true,
     "texts": [
      {
       "support_id": "4d93d414-e2a6-4a07-81ad-4bf76ba2c609",
       "field": "caption",
       "original_text": "Aster cushion review",
       "original_language": "not_recorded",
       "source_published_at": null
      },
      {
       "support_id": "7a25db60-b587-4b47-901f-067917d85551",
       "field": "caption",
       "original_text": "쿠션 리필만 샀어요",
       "original_language": "not_recorded",
       "source_published_at": null
      },
      {
       "support_id": "cd5e5ad7-917d-4236-9990-0867d5992e91",
       "field": "display_name",
       "original_text": "first",
       "original_language": "not_recorded",
       "source_published_at": null
      }
     ]
    },
    {
     "observation_id": "7868d1e9-4d2b-431a-a129-3c737dc1f3ac",
     "available": true,
     "texts": [
      {
       "support_id": "85db9313-d829-467a-af8a-f89eba09c57f",
       "field": "display_name",
       "original_text": "second",
       "original_language": "not_recorded",
       "source_published_at": null
      },
      {
       "support_id": "88ccdbb5-ce0f-4287-9ace-9ee60fda46c0",
       "field": "caption",
       "original_text": "ケースだけ買い替えた",
       "original_language": "not_recorded",
       "source_published_at": null
      }
     ]
    }
   ],
   "source_count": 2,
   "sources_truncated": false,
   "submission": "operator_tool",
   "truncated_fields": []
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.245365+00:00",
  "frontier": {
   "support": "730e56eb3a5dcc9c4ec38049cf952bfd6e283a308a956f7e92c1d679ad6f2813",
   "knowledge": "none"
  },
  "display_valid_until": "2026-12-25T01:34:55.245365+00:00",
  "content_state": "governed"
 },
 "packet": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "ac3bf8ef-7e1e-4477-a08b-bccbdd2edb8b",
  "data": {
   "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9",
   "rubric": "operational-result-review-v1",
   "result_kind": "recommendation",
   "result_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
   "exported_by": "local-marketer",
   "exported_at": "2026-12-25T01:34:25.160892+00:00",
   "available": true,
   "recording_status": "recorded",
   "membership": [
    "0cf13eff-ef19-4492-a39b-b8d5e470c1a6",
    "517e0c29-8ca1-42b4-b2d9-20607acbc7d7"
   ],
   "membership_count": 2,
   "membership_truncated": false,
   "denominators": {
    "selected": 2,
    "submitted": 2,
    "countable": 2,
    "unavailable": 0
   },
   "quality": {
    "technical": "pending",
    "translation_assisted": "recorded",
    "japanese_original": "not_validated",
    "marketer_usefulness": "pending"
   },
   "label_counts": {
    "supported": 0,
    "unsupported": 1,
    "ambiguous": 1,
    "not_assessable": 0
   },
   "records": [
    {
     "record_id": "9635f35a-457c-4532-b7e0-9065b4bc74c7",
     "version": 1,
     "reviewer": "operator",
     "reviewed_at": "2026-10-29T10:00:00+09:00",
     "method_version": "synthetic-translation-review-v1",
     "reviewed_item_count": 2,
     "translators": [
      {
       "kind": "automation",
       "actor_id": "synthetic-translator",
       "model_version": "synthetic-model-v1",
       "method_version": "synthetic-translation-v1"
      },
      {
       "kind": "automation",
       "actor_id": "synthetic-translator",
       "model_version": "synthetic-model-v1",
       "method_version": "synthetic-translation-v1"
      }
     ],
     "recorded_at": "2026-12-25T01:34:25.366639+00:00",
     "purged": false
    }
   ],
   "record_count": 1,
   "records_truncated": false,
   "review_items": [
    {
     "item_id": "0cf13eff-ef19-4492-a39b-b8d5e470c1a6",
     "label": "unsupported",
     "translation": "Synthetic translation, not verified truth.",
     "translator": {
      "kind": "automation",
      "actor_id": "synthetic-translator",
      "model_version": "synthetic-model-v1",
      "method_version": "synthetic-translation-v1"
     },
     "ambiguity": "Synthetic ambiguity.",
     "material_error": false,
     "error": null,
     "correction": null
    },
    {
     "item_id": "517e0c29-8ca1-42b4-b2d9-20607acbc7d7",
     "label": "ambiguous",
     "translation": "Synthetic translation, not verified truth.",
     "translator": {
      "kind": "automation",
      "actor_id": "synthetic-translator",
      "model_version": "synthetic-model-v1",
      "method_version": "synthetic-translation-v1"
     },
     "ambiguity": "Synthetic ambiguity.",
     "material_error": false,
     "error": null,
     "correction": null
    }
   ],
   "review_item_count": 2,
   "review_items_truncated": false,
   "sources": [
    {
     "observation_id": "19c5b327-3234-44bc-aa3c-f151904b905d",
     "available": true,
     "texts": [
      {
       "support_id": "4d93d414-e2a6-4a07-81ad-4bf76ba2c609",
       "field": "caption",
       "original_text": "Aster cushion review",
       "original_language": "not_recorded",
       "source_published_at": null
      },
      {
       "support_id": "7a25db60-b587-4b47-901f-067917d85551",
       "field": "caption",
       "original_text": "쿠션 리필만 샀어요",
       "original_language": "not_recorded",
       "source_published_at": null
      },
      {
       "support_id": "cd5e5ad7-917d-4236-9990-0867d5992e91",
       "field": "display_name",
       "original_text": "first",
       "original_language": "not_recorded",
       "source_published_at": null
      }
     ]
    },
    {
     "observation_id": "7868d1e9-4d2b-431a-a129-3c737dc1f3ac",
     "available": true,
     "texts": [
      {
       "support_id": "85db9313-d829-467a-af8a-f89eba09c57f",
       "field": "display_name",
       "original_text": "second",
       "original_language": "not_recorded",
       "source_published_at": null
      },
      {
       "support_id": "88ccdbb5-ce0f-4287-9ace-9ee60fda46c0",
       "field": "caption",
       "original_text": "ケースだけ買い替えた",
       "original_language": "not_recorded",
       "source_published_at": null
      }
     ]
    }
   ],
   "source_count": 2,
   "sources_truncated": false,
   "submission": "operator_tool",
   "truncated_fields": []
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.428489+00:00",
  "frontier": {
   "support": "730e56eb3a5dcc9c4ec38049cf952bfd6e283a308a956f7e92c1d679ad6f2813",
   "knowledge": "none"
  },
  "display_valid_until": "2026-12-25T01:34:55.428489+00:00",
  "content_state": "governed"
 },
 "campaignAfter": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "6ad5bd62-c766-40db-8d0c-b0b23a3cc8ab",
  "data": {
   "campaign_id": "15ec8ddc-777c-46ca-bd89-c4d7f5379426",
   "brief": {
    "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
    "version": 1,
    "objective": "Investigate candidate accounts for Hero Cushion sales in Japan",
    "product_ids": [
     "aprilskin-hero-cushion"
    ]
   },
   "shortlists": [
    {
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "version": 1,
     "status": "generated",
     "brief_id": "90616b85-e388-446e-b610-48c2e07d38b3",
     "actor_kind": "automation",
     "method_version": "current-kb-deterministic-shortlist-v1",
     "source_mode": "current_knowledge",
     "selected_count": 2,
     "export_offered": true,
     "packet_count": 1
    }
   ],
   "shortlist_count": 1,
   "shortlists_truncated": false,
   "plan_head": 2,
   "note_head": 2,
   "allowed_actions": [
    "save_plan",
    "add_note",
    "export_packet"
   ]
  },
  "allowed_actions": [
   "save_plan",
   "add_note",
   "export_packet"
  ],
  "checked_at": "2026-12-25T01:34:25.510697+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "packets": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "32888365-1cca-4de7-be95-70d1a543a08a",
  "data": {
   "packets": [
    {
     "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9",
     "result_kind": "recommendation",
     "result_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "campaign_id": "15ec8ddc-777c-46ca-bd89-c4d7f5379426",
     "exported_by": "local-marketer",
     "exported_at": "2026-12-25T01:34:25.160892+00:00",
     "membership_count": 2,
     "record_count": 1
    }
   ],
   "packet_count": 1,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.519414+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "packetsCampaign": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "6de794fe-be06-47bd-b733-9fc75a592e6a",
  "data": {
   "packets": [
    {
     "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9",
     "result_kind": "recommendation",
     "result_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "campaign_id": "15ec8ddc-777c-46ca-bd89-c4d7f5379426",
     "exported_by": "local-marketer",
     "exported_at": "2026-12-25T01:34:25.160892+00:00",
     "membership_count": 2,
     "record_count": 1
    }
   ],
   "packet_count": 1,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.529979+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "campaignNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "63203c85-3f88-41d7-8063-80e391e1679d",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.538169+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "not_found",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "campaign_not_found"
  }
 },
 "packetNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "55bebad2-c23f-4968-aec5-9a80bd621127",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.545109+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "not_found",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "operational_review_not_found"
  }
 },
 "invalidCursor": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "44bc1c93-36bc-4b40-82a6-c7f72e3d5eb6",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.545253+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "invalid_request",
   "phase": "request",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "invalid_learning_cursor"
  }
 },
 "routerRefused": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "76c3537e-4eb9-4e4b-bc0d-57eee0915be2",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.545308+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "invalid_request",
   "phase": "request",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": null
  }
 },
 "csrfRequired": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "9c4e400f-14af-42e0-b90a-ce213a92048d",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.545353+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "csrf_required",
   "phase": "request",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": null
  }
 },
 "resultNotCurrent": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "22bb11c3-507a-491a-88b0-e711468b24ac",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.553164+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "81b23a9b-8c86-406d-8310-df764e0a413e",
  "error": {
   "code": "not_found",
   "phase": "command",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "shortlist_not_found"
  }
 },
 "supportUnavailable": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "212d654b-c74d-4c95-afee-116cdc644704",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.580072+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "cc08114a-a227-4807-82f7-d013a8538ab0",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "decision_note_support_unavailable"
  }
 },
 "notesWithdrawn": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "91d568e5-42ff-4d16-ae8b-e4079211b62f",
  "data": {
   "notes": [
    {
     "note_id": "0174e327-4dbb-4ac0-bbb9-5923d938413b",
     "version": 2,
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "basis": "human_supplied",
     "support_state": "unavailable",
     "text": null,
     "support_ids": [],
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:25.047730+00:00"
    },
    {
     "note_id": "be0dfad6-6025-4789-a84a-17856bf9431e",
     "version": 1,
     "shortlist_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
     "basis": "human_supplied",
     "support_state": "unavailable",
     "text": null,
     "support_ids": [],
     "recorded_by": "local-marketer",
     "recorded_at": "2026-12-25T01:34:24.961301+00:00"
    }
   ],
   "note_count": 2,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.586343+00:00",
  "frontier": {
   "shortlist:abff2a99-95c1-4974-9f20-25db31fcd93b": {
    "campaigns": "3d41989576d7dc240895959c1c26980b5ff573aa65ffd5b0672e7e36d8d68776",
    "ingestion": "96105db4a94286a29358b4fec7b19a6a0d7a192393d100a6e17685537107fb1c"
   }
  },
  "display_valid_until": "2026-12-25T01:34:55.586343+00:00",
  "content_state": "governed"
 },
 "packetWithdrawn": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "f372c15a-4faf-4a50-a007-25733baf6ee4",
  "data": {
   "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9",
   "rubric": "operational-result-review-v1",
   "result_kind": "recommendation",
   "result_id": "abff2a99-95c1-4974-9f20-25db31fcd93b",
   "exported_by": "local-marketer",
   "exported_at": "2026-12-25T01:34:25.160892+00:00",
   "available": false,
   "recording_status": "support_unavailable",
   "membership": [
    "0cf13eff-ef19-4492-a39b-b8d5e470c1a6",
    "517e0c29-8ca1-42b4-b2d9-20607acbc7d7"
   ],
   "membership_count": 2,
   "membership_truncated": false,
   "denominators": {
    "selected": 2,
    "submitted": 2,
    "countable": 0,
    "unavailable": 2
   },
   "quality": {
    "technical": "pending",
    "translation_assisted": "pending",
    "japanese_original": "not_validated",
    "marketer_usefulness": "pending"
   },
   "label_counts": {
    "supported": 0,
    "unsupported": 0,
    "ambiguous": 0,
    "not_assessable": 0
   },
   "records": [
    {
     "record_id": "9635f35a-457c-4532-b7e0-9065b4bc74c7",
     "version": 1,
     "reviewer": "operator",
     "reviewed_at": "2026-10-29T10:00:00+09:00",
     "method_version": "synthetic-translation-review-v1",
     "reviewed_item_count": 2,
     "translators": [
      {
       "kind": "automation",
       "actor_id": "synthetic-translator",
       "model_version": "synthetic-model-v1",
       "method_version": "synthetic-translation-v1"
      },
      {
       "kind": "automation",
       "actor_id": "synthetic-translator",
       "model_version": "synthetic-model-v1",
       "method_version": "synthetic-translation-v1"
      }
     ],
     "recorded_at": "2026-12-25T01:34:25.366639+00:00",
     "purged": false
    }
   ],
   "record_count": 1,
   "records_truncated": false,
   "review_items": null,
   "review_item_count": 0,
   "review_items_truncated": false,
   "sources": [
    {
     "observation_id": "19c5b327-3234-44bc-aa3c-f151904b905d",
     "available": false,
     "texts": []
    },
    {
     "observation_id": "7868d1e9-4d2b-431a-a129-3c737dc1f3ac",
     "available": true,
     "texts": [
      {
       "support_id": "85db9313-d829-467a-af8a-f89eba09c57f",
       "field": "display_name",
       "original_text": "second",
       "original_language": "not_recorded",
       "source_published_at": null
      },
      {
       "support_id": "88ccdbb5-ce0f-4287-9ace-9ee60fda46c0",
       "field": "caption",
       "original_text": "ケースだけ買い替えた",
       "original_language": "not_recorded",
       "source_published_at": null
      }
     ]
    }
   ],
   "source_count": 2,
   "sources_truncated": false,
   "submission": "operator_tool",
   "truncated_fields": []
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.631461+00:00",
  "frontier": {
   "support": "96105db4a94286a29358b4fec7b19a6a0d7a192393d100a6e17685537107fb1c",
   "knowledge": "none"
  },
  "display_valid_until": "2026-12-25T01:34:55.631461+00:00",
  "content_state": "governed"
 },
 "notesWithheld": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "20702d4d-a066-4983-ab0b-156c619b4fa1",
  "data": {
   "selection": {
    "kind": "learning_notes",
    "campaign_id": "15ec8ddc-777c-46ca-bd89-c4d7f5379426"
   },
   "reason": "unavailable"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.725930+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "withheld"
 },
 "packetWithheld": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "cd3a56d3-7905-4404-9e22-c4de17c1d486",
  "data": {
   "selection": {
    "kind": "learning_packet",
    "packet_id": "6fb8d7f8-c60e-457b-8bea-8987b3e4c0e9"
   },
   "reason": "unavailable"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.783047+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "withheld"
 },
 "humanActionRequired": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "560c8cd1-fe21-40cc-96f0-ade0c7394fba",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.783410+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "aac6eb82-93c0-4dfd-b6e9-ac01a04471d4",
  "error": {
   "code": "configuration_required",
   "phase": "command",
   "retry_kind": "configuration-required",
   "next_action": "configure",
   "reason": "human_action_required"
  }
 },
 "unavailable": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "dfc198f6-1ac4-454b-9a91-d654059419e0",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-25T01:34:25.783508+00:00",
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
