/** Recorded real answers of MR10 for the fixture H1 of the S21 contract, and of MR5 for two of its windows (E110).
 *
 * `tests/test_s21_client_values.py` made these envelopes from real PostgreSQL rows. It makes them again in each run and
 * compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
export const HISTORY = {
 "page": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "9c43cdf4-937a-4662-9349-d4339ed78fc0",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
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
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 2,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 2,
      "denominator": 2,
      "support_ids": [
       "addfdce8-1a92-4dac-bd14-2814e974afc7",
       "6120a914-a24d-4bee-a1e2-560cd8d1fe48"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 10,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 10,
      "denominator": 10,
      "support_ids": [
       "75924708-6df7-452d-85c0-e8fe3f3daf37",
       "7aa0a1ed-21a3-482f-95e8-e8e740b82ccd",
       "d8c88d51-511a-43d4-abf7-fa097f52aee4",
       "03a52f61-1b1b-435e-ae4b-129977d4e14f",
       "97f71326-e8c9-4615-939b-a942b2c8f9a5",
       "2fb09c28-d859-4f31-9b16-dff11f3a5b21",
       "df7cd0d3-ccc9-4e48-835d-b70998e85064",
       "3770628e-9ef0-4723-ae9f-74098fd3d629",
       "78ea053c-ecb7-4a20-b04a-176a330d20d3",
       "568e2841-e864-4b2e-a407-78b77f231f1d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 0,
      "unit": "posts",
      "bound": "exact",
      "numerator": 0,
      "denominator": 0,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 3,
      "unit": "posts",
      "bound": "exact",
      "numerator": 3,
      "denominator": 3,
      "support_ids": [
       "52104d8a-957d-43e5-8a52-3d9442536f4d",
       "f30e4880-881f-4e33-8888-1ec7aba62f6e",
       "9ce01704-7c48-4f2d-9619-888ec7dfab9d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "4223c4e6c93910ec8208a52902f7895becf0e4dc8b8f6b7bc7d127321d705cf8"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "three1": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "52328064-f3fa-4354-b070-e3b89af0bf64",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 3,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T10:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 2,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 2,
      "denominator": 2,
      "support_ids": [
       "addfdce8-1a92-4dac-bd14-2814e974afc7",
       "6120a914-a24d-4bee-a1e2-560cd8d1fe48"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    }
   ],
   "next_cursor": "1793185200000000.1793194200000000.bf862c3fb56af08cfac7e235b289312caebb2fc1eb7e09c79a4a8a0d3af7ea43"
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "9008774c313d7af3590741f9115d5bae14564235fa81169f429bc25ba18297d3"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "three2": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "53694cff-98a7-453d-a188-fb4c35801a28",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 3,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T07:00:00+00:00",
   "loaded_to": "2026-10-28T10:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 10,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 10,
      "denominator": 10,
      "support_ids": [
       "75924708-6df7-452d-85c0-e8fe3f3daf37",
       "7aa0a1ed-21a3-482f-95e8-e8e740b82ccd",
       "d8c88d51-511a-43d4-abf7-fa097f52aee4",
       "03a52f61-1b1b-435e-ae4b-129977d4e14f",
       "97f71326-e8c9-4615-939b-a942b2c8f9a5",
       "2fb09c28-d859-4f31-9b16-dff11f3a5b21",
       "df7cd0d3-ccc9-4e48-835d-b70998e85064",
       "3770628e-9ef0-4723-ae9f-74098fd3d629",
       "78ea053c-ecb7-4a20-b04a-176a330d20d3",
       "568e2841-e864-4b2e-a407-78b77f231f1d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": "1793174400000000.1793194200000000.d0aff74db9fdb43f7bbf0795574697bdbd4b44e37df771272ebfd7684f2acb41"
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "08e4d0915ce181789fbaaa079b524d0abd72bdfdcb83acf81feb5ef510976ab6"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "three3": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "b0f5cf51-0399-454e-a663-290833b88a2a",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 3,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T07:00:00+00:00",
   "intervals": [
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 0,
      "unit": "posts",
      "bound": "exact",
      "numerator": 0,
      "denominator": 0,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 3,
      "unit": "posts",
      "bound": "exact",
      "numerator": 3,
      "denominator": 3,
      "support_ids": [
       "52104d8a-957d-43e5-8a52-3d9442536f4d",
       "f30e4880-881f-4e33-8888-1ec7aba62f6e",
       "9ce01704-7c48-4f2d-9619-888ec7dfab9d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "6a92ba81abaeb08002fc8fcdf873ea7dcaee4116c9c352a80ae43fbe9d462365"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "six1": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "70703705-43f0-40d7-8bd0-886a365238fc",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 6,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T07:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 2,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 2,
      "denominator": 2,
      "support_ids": [
       "addfdce8-1a92-4dac-bd14-2814e974afc7",
       "6120a914-a24d-4bee-a1e2-560cd8d1fe48"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 10,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 10,
      "denominator": 10,
      "support_ids": [
       "75924708-6df7-452d-85c0-e8fe3f3daf37",
       "7aa0a1ed-21a3-482f-95e8-e8e740b82ccd",
       "d8c88d51-511a-43d4-abf7-fa097f52aee4",
       "03a52f61-1b1b-435e-ae4b-129977d4e14f",
       "97f71326-e8c9-4615-939b-a942b2c8f9a5",
       "2fb09c28-d859-4f31-9b16-dff11f3a5b21",
       "df7cd0d3-ccc9-4e48-835d-b70998e85064",
       "3770628e-9ef0-4723-ae9f-74098fd3d629",
       "78ea053c-ecb7-4a20-b04a-176a330d20d3",
       "568e2841-e864-4b2e-a407-78b77f231f1d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": "1793174400000000.1793194200000000.d0aff74db9fdb43f7bbf0795574697bdbd4b44e37df771272ebfd7684f2acb41"
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "494c7b1e701627710f71975c4e4da3206671cf34249890612372cc49a34703ff"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "six2": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "be124b3b-0b57-42e1-a907-5298161611d9",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 6,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T07:00:00+00:00",
   "intervals": [
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 0,
      "unit": "posts",
      "bound": "exact",
      "numerator": 0,
      "denominator": 0,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 3,
      "unit": "posts",
      "bound": "exact",
      "numerator": 3,
      "denominator": 3,
      "support_ids": [
       "52104d8a-957d-43e5-8a52-3d9442536f4d",
       "f30e4880-881f-4e33-8888-1ec7aba62f6e",
       "9ce01704-7c48-4f2d-9619-888ec7dfab9d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "6a92ba81abaeb08002fc8fcdf873ea7dcaee4116c9c352a80ae43fbe9d462365"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "notInstalled": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "2569fc01-e13f-42a9-923c-9addade44b5e",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "coded_negative_share",
    "version": null,
    "unit": "percent",
    "state": "unavailable",
    "reason": "method_not_installed"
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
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
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": null
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": null
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": null
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "4223c4e6c93910ec8208a52902f7895becf0e4dc8b8f6b7bc7d127321d705cf8"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "window": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "1c6645b1-02ac-4b31-8d80-0ea2011149a6",
  "data": {
   "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
   "topic_key": "cushion",
   "topic_version": 1,
   "configuration": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 60,
    "max_records": 10,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "window_start": "2026-10-28T05:00:00+00:00",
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
    "publication_from": "2026-10-28T05:00:00+00:00",
    "publication_before": "2026-10-28T06:00:00+00:00",
    "baseline": null,
    "limits": "limits_live_page"
   },
   "acquisition": {
    "route": "x-recent-search",
    "version": "x-recent-search-v1",
    "synthetic": false,
    "declared_coverage": "partial",
    "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
    "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
    "requests": 1,
    "bytes_read": 498,
    "request_bytes": 222,
    "response_status": 200,
    "cooldown_seconds": 0,
    "elapsed_seconds": 0.007069959014188498,
    "returned_records": 3,
    "pagination_remaining": false,
    "retrieved_at": "2026-10-28T06:00:40+00:00",
    "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
   "imported_at": "2026-10-28T06:00:40+00:00",
   "collection_saturated": false,
   "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
   "retrieval_bound_seconds": 0.007069959014188498,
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
     "observation_id": "52104d8a-957d-43e5-8a52-3d9442536f4d",
     "native_id": "1",
     "capture_id": "5ada1874-2655-4f12-a836-806e52d81779:1",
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
     "published_at": "2026-10-28T05:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T06:00:40+00:00",
     "retain_until": "2026-10-29T06:00:40+00:00",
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
      "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
      "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
      "requests": 1,
      "bytes_read": 498,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007069959014188498,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T06:00:40+00:00",
      "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
     "observation_id": "f30e4880-881f-4e33-8888-1ec7aba62f6e",
     "native_id": "2",
     "capture_id": "5ada1874-2655-4f12-a836-806e52d81779:2",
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
     "published_at": "2026-10-28T05:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T06:00:40+00:00",
     "retain_until": "2026-10-29T06:00:40+00:00",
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
      "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
      "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
      "requests": 1,
      "bytes_read": 498,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007069959014188498,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T06:00:40+00:00",
      "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
     "observation_id": "9ce01704-7c48-4f2d-9619-888ec7dfab9d",
     "native_id": "3",
     "capture_id": "5ada1874-2655-4f12-a836-806e52d81779:3",
     "source_reference": "https://x.com/i/status/3",
     "state": "available",
     "body": {
      "text": "cushion sample 3",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T05:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T06:00:40+00:00",
     "retain_until": "2026-10-29T06:00:40+00:00",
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
      "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
      "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
      "requests": 1,
      "bytes_read": 498,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007069959014188498,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T06:00:40+00:00",
      "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "6a92ba81abaeb08002fc8fcdf873ea7dcaee4116c9c352a80ae43fbe9d462365"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "windowLatest": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "e407a297-abe9-436e-9222-b25a8cdccb25",
  "data": {
   "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "topic_key": "cushion",
   "topic_version": 1,
   "configuration": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 60,
    "max_records": 10,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "window_start": "2026-10-28T11:00:00+00:00",
   "window_end": "2026-10-28T12:00:00+00:00",
   "coverage": {
    "collection_status": "partial",
    "market_coverage": "unknown",
    "scanned_records": 3,
    "unassessable_records": 1,
    "duplicate_records": 0,
    "withdrawn_records": 0,
    "record_limit_reached": false,
    "selected_records": 2,
    "query": "cushion",
    "field_coverage": "partial",
    "publication_from": "2026-10-28T11:00:00+00:00",
    "publication_before": "2026-10-28T12:00:00+00:00",
    "baseline": null,
    "limits": "limits_live_page"
   },
   "acquisition": {
    "route": "x-recent-search",
    "version": "x-recent-search-v1",
    "synthetic": false,
    "declared_coverage": "partial",
    "response_id": "cdaabd7f-e35b-4960-9c86-e7fb40ec9248",
    "response_sha256": "069af3100e1ff8f597f671929499a84892780222bd6966714f6f50de49824af1",
    "requests": 1,
    "bytes_read": 468,
    "request_bytes": 222,
    "response_status": 200,
    "cooldown_seconds": 0,
    "elapsed_seconds": 0.01012991601601243,
    "returned_records": 3,
    "pagination_remaining": false,
    "retrieved_at": "2026-10-28T12:00:40+00:00",
    "operation_id": "3c86e511-32dc-4ca3-8e69-bd963666ba99",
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
   "imported_at": "2026-10-28T12:00:40+00:00",
   "collection_saturated": false,
   "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
   "retrieval_bound_seconds": 0.01012991601601243,
   "sample_class": "incomplete",
   "current_permissions": {
    "process": true,
    "display": true,
    "retain": true
   },
   "support_permitted": true,
   "member_count": 2,
   "members": [
    {
     "observation_id": "addfdce8-1a92-4dac-bd14-2814e974afc7",
     "native_id": "200",
     "capture_id": "cdaabd7f-e35b-4960-9c86-e7fb40ec9248:200",
     "source_reference": "https://x.com/i/status/200",
     "state": "available",
     "body": {
      "text": "cushion sample 200",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:00:40+00:00",
     "retain_until": "2026-10-29T12:00:40+00:00",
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
      "response_id": "cdaabd7f-e35b-4960-9c86-e7fb40ec9248",
      "response_sha256": "069af3100e1ff8f597f671929499a84892780222bd6966714f6f50de49824af1",
      "requests": 1,
      "bytes_read": 468,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.01012991601601243,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:00:40+00:00",
      "operation_id": "3c86e511-32dc-4ca3-8e69-bd963666ba99",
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
     "observation_id": "6120a914-a24d-4bee-a1e2-560cd8d1fe48",
     "native_id": "201",
     "capture_id": "cdaabd7f-e35b-4960-9c86-e7fb40ec9248:201",
     "source_reference": "https://x.com/i/status/201",
     "state": "available",
     "body": {
      "text": "cushion sample 201",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T11:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T12:00:40+00:00",
     "retain_until": "2026-10-29T12:00:40+00:00",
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
      "response_id": "cdaabd7f-e35b-4960-9c86-e7fb40ec9248",
      "response_sha256": "069af3100e1ff8f597f671929499a84892780222bd6966714f6f50de49824af1",
      "requests": 1,
      "bytes_read": 468,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.01012991601601243,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T12:00:40+00:00",
      "operation_id": "3c86e511-32dc-4ca3-8e69-bd963666ba99",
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
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "9008774c313d7af3590741f9115d5bae14564235fa81169f429bc25ba18297d3"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "assessed": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "11c43f85-812a-45f5-a769-acee50f419ca",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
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
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 2,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 2,
      "denominator": 2,
      "support_ids": [
       "addfdce8-1a92-4dac-bd14-2814e974afc7",
       "6120a914-a24d-4bee-a1e2-560cd8d1fe48"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 10,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 10,
      "denominator": 10,
      "support_ids": [
       "75924708-6df7-452d-85c0-e8fe3f3daf37",
       "7aa0a1ed-21a3-482f-95e8-e8e740b82ccd",
       "d8c88d51-511a-43d4-abf7-fa097f52aee4",
       "03a52f61-1b1b-435e-ae4b-129977d4e14f",
       "97f71326-e8c9-4615-939b-a942b2c8f9a5",
       "2fb09c28-d859-4f31-9b16-dff11f3a5b21",
       "df7cd0d3-ccc9-4e48-835d-b70998e85064",
       "3770628e-9ef0-4723-ae9f-74098fd3d629",
       "78ea053c-ecb7-4a20-b04a-176a330d20d3",
       "568e2841-e864-4b2e-a407-78b77f231f1d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "available",
       "outcome": "significant_change",
       "assessment_id": "6dcef602-24f3-42e2-9bdf-ec23bf653036",
       "baseline_window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2"
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 0,
      "unit": "posts",
      "bound": "exact",
      "numerator": 0,
      "denominator": 0,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 3,
      "unit": "posts",
      "bound": "exact",
      "numerator": 3,
      "denominator": 3,
      "support_ids": [
       "52104d8a-957d-43e5-8a52-3d9442536f4d",
       "f30e4880-881f-4e33-8888-1ec7aba62f6e",
       "9ce01704-7c48-4f2d-9619-888ec7dfab9d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "4223c4e6c93910ec8208a52902f7895becf0e4dc8b8f6b7bc7d127321d705cf8"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "inputs": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "33c67825-9c6f-4989-9489-3619b3e39084",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "controversy_inputs",
    "version": "controversy-input-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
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
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "posts",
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
      "method_version": null
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 10,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 10,
      "denominator": 10,
      "support_ids": [
       "75924708-6df7-452d-85c0-e8fe3f3daf37",
       "7aa0a1ed-21a3-482f-95e8-e8e740b82ccd",
       "d8c88d51-511a-43d4-abf7-fa097f52aee4",
       "03a52f61-1b1b-435e-ae4b-129977d4e14f",
       "97f71326-e8c9-4615-939b-a942b2c8f9a5",
       "2fb09c28-d859-4f31-9b16-dff11f3a5b21",
       "df7cd0d3-ccc9-4e48-835d-b70998e85064",
       "3770628e-9ef0-4723-ae9f-74098fd3d629",
       "78ea053c-ecb7-4a20-b04a-176a330d20d3",
       "568e2841-e864-4b2e-a407-78b77f231f1d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": "4ede9e2d-b07d-4478-a3d2-7c5ad65b368c",
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "bounded-quality-controversy-live-page-v1"
     }
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "posts",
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
      "method_version": null
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "posts",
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
      "method_version": null
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "4223c4e6c93910ec8208a52902f7895becf0e4dc8b8f6b7bc7d127321d705cf8"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "stub": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "aa599098-e8dd-4208-81ea-6129c38f34ed",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "stub_metric",
    "version": "stub-v1",
    "unit": "likes",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "stub_metric",
     "version": "stub-v1",
     "unit": "likes",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 12,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "likes",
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
      "method_version": "stub-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "likes",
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
      "method_version": "stub-v1"
     }
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "likes",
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
      "method_version": "stub-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 987654321,
      "unit": "likes",
      "bound": "exact",
      "numerator": null,
      "denominator": 1,
      "support_ids": [
       "52104d8a-957d-43e5-8a52-3d9442536f4d"
      ],
      "measurement_age_seconds": 600,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "stub-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "4223c4e6c93910ec8208a52902f7895becf0e4dc8b8f6b7bc7d127321d705cf8"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "withdrawn": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "b1ce5239-1827-4ca4-b5f2-845b01dc0da0",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "stub_metric",
     "version": "stub-v1",
     "unit": "likes",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 12,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": 2,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 2,
      "denominator": 2,
      "support_ids": [
       "addfdce8-1a92-4dac-bd14-2814e974afc7",
       "6120a914-a24d-4bee-a1e2-560cd8d1fe48"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 10,
      "unit": "posts",
      "bound": "lower_bound",
      "numerator": 10,
      "denominator": 10,
      "support_ids": [
       "75924708-6df7-452d-85c0-e8fe3f3daf37",
       "7aa0a1ed-21a3-482f-95e8-e8e740b82ccd",
       "d8c88d51-511a-43d4-abf7-fa097f52aee4",
       "03a52f61-1b1b-435e-ae4b-129977d4e14f",
       "97f71326-e8c9-4615-939b-a942b2c8f9a5",
       "2fb09c28-d859-4f31-9b16-dff11f3a5b21",
       "df7cd0d3-ccc9-4e48-835d-b70998e85064",
       "3770628e-9ef0-4723-ae9f-74098fd3d629",
       "78ea053c-ecb7-4a20-b04a-176a330d20d3",
       "568e2841-e864-4b2e-a407-78b77f231f1d"
      ],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "withheld",
       "outcome": null,
       "assessment_id": "6dcef602-24f3-42e2-9bdf-ec23bf653036",
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": 0,
      "unit": "posts",
      "bound": "exact",
      "numerator": 0,
      "denominator": 0,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": null,
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "unavailable",
     "reason": "support_unavailable",
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "posts",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "support_unavailable",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "274c8ba824506db28d55d27eef86de71b7d7e12b2de343d7b349cda24df207ad"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "windowWithdrawn": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "fd227707-02c0-4626-8af4-3160fbdd8b30",
  "data": {
   "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
   "topic_key": "cushion",
   "topic_version": 1,
   "configuration": {
    "query": "cushion",
    "cadence_minutes": 60,
    "window_minutes": 60,
    "max_records": 10,
    "retention_hours": 24,
    "source_policy_id": "offline-x"
   },
   "window_start": "2026-10-28T05:00:00+00:00",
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
    "publication_from": "2026-10-28T05:00:00+00:00",
    "publication_before": "2026-10-28T06:00:00+00:00",
    "baseline": null,
    "limits": "limits_live_page"
   },
   "acquisition": {
    "route": "x-recent-search",
    "version": "x-recent-search-v1",
    "synthetic": false,
    "declared_coverage": "partial",
    "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
    "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
    "requests": 1,
    "bytes_read": 498,
    "request_bytes": 222,
    "response_status": 200,
    "cooldown_seconds": 0,
    "elapsed_seconds": 0.007069959014188498,
    "returned_records": 3,
    "pagination_remaining": false,
    "retrieved_at": "2026-10-28T06:00:40+00:00",
    "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
   "imported_at": "2026-10-28T06:00:40+00:00",
   "collection_saturated": false,
   "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
   "retrieval_bound_seconds": 0.007069959014188498,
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
     "observation_id": "52104d8a-957d-43e5-8a52-3d9442536f4d",
     "native_id": "1",
     "capture_id": "5ada1874-2655-4f12-a836-806e52d81779:1",
     "source_reference": "https://x.com/i/status/1",
     "state": "source_withdrawn",
     "body": null,
     "captured_at": null,
     "published_at": "2026-10-28T05:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T06:00:40+00:00",
     "retain_until": "2026-10-29T06:00:40+00:00",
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
      "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
      "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
      "requests": 1,
      "bytes_read": 498,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007069959014188498,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T06:00:40+00:00",
      "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
     "observation_id": "f30e4880-881f-4e33-8888-1ec7aba62f6e",
     "native_id": "2",
     "capture_id": "5ada1874-2655-4f12-a836-806e52d81779:2",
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
     "published_at": "2026-10-28T05:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T06:00:40+00:00",
     "retain_until": "2026-10-29T06:00:40+00:00",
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
      "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
      "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
      "requests": 1,
      "bytes_read": 498,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007069959014188498,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T06:00:40+00:00",
      "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
     "observation_id": "9ce01704-7c48-4f2d-9619-888ec7dfab9d",
     "native_id": "3",
     "capture_id": "5ada1874-2655-4f12-a836-806e52d81779:3",
     "source_reference": "https://x.com/i/status/3",
     "state": "available",
     "body": {
      "text": "cushion sample 3",
      "metrics": {
       "like_count": 1,
       "repost_count": 0,
       "reply_count": 0
      }
     },
     "captured_at": null,
     "published_at": "2026-10-28T05:30:00+00:00",
     "metric_measured_at": null,
     "imported_at": "2026-10-28T06:00:40+00:00",
     "retain_until": "2026-10-29T06:00:40+00:00",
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
      "response_id": "5ada1874-2655-4f12-a836-806e52d81779",
      "response_sha256": "f0b7458c875093b7991fc54aa3eec940f4fe802c0c7fa21248558a8d5f5687b6",
      "requests": 1,
      "bytes_read": 498,
      "request_bytes": 222,
      "response_status": 200,
      "cooldown_seconds": 0,
      "elapsed_seconds": 0.007069959014188498,
      "returned_records": 3,
      "pagination_remaining": false,
      "retrieved_at": "2026-10-28T06:00:40+00:00",
      "operation_id": "7cbc2c1e-f355-4eb8-b01a-bfdd08d9c152",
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
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "55e48d96065a111b11f67e94ed0aedaff0966f2cd5652fe2f370af0094d93be3"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "stubWithdrawn": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "89b25405-769c-4572-93d3-8668b938ed1d",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "stub_metric",
    "version": "stub-v1",
    "unit": "likes",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "stub_metric",
     "version": "stub-v1",
     "unit": "likes",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 12,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "partial",
     "reason": "partial_collection",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "likes",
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
      "method_version": "stub-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "likes",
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
      "method_version": "stub-v1"
     }
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "collected",
     "reason": null,
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "likes",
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
      "method_version": "stub-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "unavailable",
     "reason": "support_unavailable",
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "likes",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "support_unavailable",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "stub-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "274c8ba824506db28d55d27eef86de71b7d7e12b2de343d7b349cda24df207ad"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 },
 "revoked": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "eb1291bf-019c-4c6d-996f-0da638578ffe",
  "data": {
   "topic_key": "cushion",
   "metric": {
    "metric_key": "posts",
    "version": "window-distinct-posts-v1",
    "unit": "posts",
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
     "version": null,
     "unit": "percent",
     "state": "unavailable",
     "reason": "method_not_installed"
    },
    {
     "metric_key": "controversy_inputs",
     "version": "controversy-input-posts-v1",
     "unit": "posts",
     "state": "available",
     "reason": null
    },
    {
     "metric_key": "stub_metric",
     "version": "stub-v1",
     "unit": "likes",
     "state": "available",
     "reason": null
    }
   ],
   "limit": 12,
   "from_time": null,
   "to_time": null,
   "latest_window_id": "31a70a1f-295e-4693-aade-3b6242697549",
   "latest_window_end": "2026-10-28T12:00:00+00:00",
   "loaded_from": "2026-10-28T05:00:00+00:00",
   "loaded_to": "2026-10-28T13:00:00+00:00",
   "intervals": [
    {
     "interval_key": "missed:e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c:2026-10-28T13:00:00+00:00",
     "interval_start": "2026-10-28T12:00:00+00:00",
     "interval_end": "2026-10-28T13:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:31a70a1f-295e-4693-aade-3b6242697549",
     "interval_start": "2026-10-28T11:00:00+00:00",
     "interval_end": "2026-10-28T12:00:00+00:00",
     "interval_count": 1,
     "status": "unavailable",
     "reason": "support_unavailable",
     "window_id": "31a70a1f-295e-4693-aade-3b6242697549",
     "topic_version": 1,
     "activation_id": "e9931d5a-40c6-4fe5-a7ef-761f2ce70e8c",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T12:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "posts",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "support_unavailable",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "gap:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T10:00:00+00:00",
     "interval_end": "2026-10-28T11:00:00+00:00",
     "interval_count": null,
     "status": "not_scheduled",
     "reason": "no_active_schedule",
     "window_id": null,
     "topic_version": null,
     "activation_id": null,
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "missed:f140cc79-d5c9-4c5b-95ce-3c5d76fb0185:2026-10-28T10:00:00+00:00",
     "interval_start": "2026-10-28T09:00:00+00:00",
     "interval_end": "2026-10-28T10:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "due_not_attempted",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "attempt:a5f5dc02-8866-4054-bbb2-55cafe8d56cb",
     "interval_start": "2026-10-28T08:00:00+00:00",
     "interval_end": "2026-10-28T09:00:00+00:00",
     "interval_count": 1,
     "status": "missing",
     "reason": "attempt_uncertain",
     "window_id": null,
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": null,
     "collection_saturated": null,
     "metrics_retrieved_at": null,
     "joins_previous": false,
     "point": null
    },
    {
     "interval_key": "window:ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "interval_start": "2026-10-28T07:00:00+00:00",
     "interval_end": "2026-10-28T08:00:00+00:00",
     "interval_count": 1,
     "status": "unavailable",
     "reason": "support_unavailable",
     "window_id": "ca885776-ba0f-4908-a3a5-2155ba1a393c",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": true,
     "metrics_retrieved_at": "2026-10-28T08:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "posts",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "support_unavailable",
      "assessment_id": null,
      "comparison": {
       "state": "withheld",
       "outcome": null,
       "assessment_id": "6dcef602-24f3-42e2-9bdf-ec23bf653036",
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "interval_start": "2026-10-28T06:00:00+00:00",
     "interval_end": "2026-10-28T07:00:00+00:00",
     "interval_count": 1,
     "status": "unavailable",
     "reason": "support_unavailable",
     "window_id": "cbd11506-0887-48ec-be4e-c7c9df7e3f66",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T07:00:40+00:00",
     "joins_previous": true,
     "point": {
      "value": null,
      "unit": "posts",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "support_unavailable",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    },
    {
     "interval_key": "window:3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "interval_start": "2026-10-28T05:00:00+00:00",
     "interval_end": "2026-10-28T06:00:00+00:00",
     "interval_count": 1,
     "status": "unavailable",
     "reason": "support_unavailable",
     "window_id": "3b76ed4b-3c51-4a00-9aed-6c7f8df597e2",
     "topic_version": 1,
     "activation_id": "f140cc79-d5c9-4c5b-95ce-3c5d76fb0185",
     "sample_kind": "live_page_sample",
     "collection_saturated": false,
     "metrics_retrieved_at": "2026-10-28T06:00:40+00:00",
     "joins_previous": false,
     "point": {
      "value": null,
      "unit": "posts",
      "bound": null,
      "numerator": null,
      "denominator": null,
      "support_ids": [],
      "measurement_age_seconds": null,
      "reason": "support_unavailable",
      "assessment_id": null,
      "comparison": {
       "state": "not_assessed",
       "outcome": null,
       "assessment_id": null,
       "baseline_window_id": null
      },
      "method_version": "window-distinct-posts-v1"
     }
    }
   ],
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-10-28T13:30:00+00:00",
  "frontier": {
   "recent_x": "c524c9ffddc4ccfb12adbb0e1622b207a48037ce98967b97b203eb610a1f82cf"
  },
  "display_valid_until": "2026-10-28T13:30:30+00:00",
  "content_state": "governed"
 }
};
