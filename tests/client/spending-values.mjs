/** One recorded real response of each S1 read and of SC1, each status and each reason (S26 AC21).
 *
 * `tests/test_s26_client_values.py` made these envelopes from real PostgreSQL rows that the real producers wrote. It makes
 * them again in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
export const RECORDED = {
 "overview": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "28889479-008a-42bf-9678-f7469d7af0f2",
  "data": {
   "definitions": [
    {
     "definition": "MODEL",
     "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
     "scope_id": "model-usd",
     "provider": "synthetic-local",
     "service": "model-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00",
     "unit": "request",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "not_configured",
     "can_configure": true,
     "allowance": null
    },
    {
     "definition": "fixture",
     "definition_digest": "98388211b72974f257bc322a329f3241b579bd80b56990415390c8eecf36e8d5",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00",
     "unit": "fixture-unit",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "configured",
     "can_configure": false,
     "allowance": {
      "scope_id": "fixture-oct",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "metered",
      "ceiling_amount": "1",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T23:32:30.112201+00:00",
      "actual_amount": "0.25",
      "outstanding_amount": "0.25",
      "declared_commitment_amount": "0.25",
      "available_amount": "0.5",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": "cost_coverage_unavailable",
      "operation_count": 3,
      "entry_count": 6,
      "reconciliation_count": 1,
      "meter_recovery_count": 1,
      "unresolved_commitment_count": 1,
      "unresolved_uncertainty_count": 1,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": true,
      "checked_at": "2026-12-24T23:32:30.531037+00:00",
      "result_statement": {
       "decision": "cost_coverage_unavailable",
       "observed_population": {
        "scope_operation_count": 3
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": "synthetic-v1",
        "measurement_basis": "synthetic",
        "enforcement_basis": "bounded_synthetic_service_contract_only"
       },
       "evidence": {
        "scope_entry_count": 6,
        "scope_reconciliation_count": 1,
        "scope_meter_recovery_count": 1
       },
       "uncertainty": {
        "unknown_cost": true,
        "scope_unresolved_commitment_count": 1,
        "scope_unresolved_uncertainty_count": 1,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.531037+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    }
   ],
   "definition_count": 2,
   "definitions_truncated": false,
   "other_scopes": [
    {
     "scope_id": "forecast-krw",
     "configuration": {
      "scope_id": "forecast-krw",
      "provider": "synthetic-local",
      "service": "planning",
      "classification": "forecast_only",
      "currency": "KRW",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "unit": null,
      "rate_version": null,
      "unit_rate": null,
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T23:32:30.095714+00:00"
     },
     "allowance": {
      "scope_id": "forecast-krw",
      "currency": "KRW",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "forecast_only",
      "ceiling_amount": null,
      "paused": false,
      "operator_id": null,
      "updated_at": null,
      "actual_amount": "0",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": null,
      "over_ceiling_amount": null,
      "enforced_monetary_control": false,
      "blocked_reason": null,
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T23:32:30.531037+00:00",
      "result_statement": {
       "decision": "not_enforced",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": null,
        "measurement_basis": "synthetic",
        "enforcement_basis": "no_enforced_monetary_ceiling"
       },
       "evidence": {
        "scope_entry_count": 1,
        "scope_reconciliation_count": 0,
        "scope_meter_recovery_count": 0
       },
       "uncertainty": {
        "unknown_cost": false,
        "scope_unresolved_commitment_count": 0,
        "scope_unresolved_uncertainty_count": 0,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.531037+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    },
    {
     "scope_id": "plain-usd",
     "configuration": {
      "scope_id": "plain-usd",
      "provider": "synthetic-local",
      "service": "plain-meter",
      "classification": "metered",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "unit": "fixture-unit",
      "rate_version": "synthetic-v1",
      "unit_rate": "0.125",
      "synthetic": true,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T23:32:30.104450+00:00"
     },
     "allowance": {
      "scope_id": "plain-usd",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "metered",
      "ceiling_amount": null,
      "paused": false,
      "operator_id": null,
      "updated_at": null,
      "actual_amount": "0",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": null,
      "over_ceiling_amount": null,
      "enforced_monetary_control": false,
      "blocked_reason": "cost_control_missing",
      "operation_count": 1,
      "entry_count": 0,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T23:32:30.531037+00:00",
      "result_statement": {
       "decision": "cost_control_missing",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": "synthetic-v1",
        "measurement_basis": "synthetic",
        "enforcement_basis": "no_enforced_monetary_ceiling"
       },
       "evidence": {
        "scope_entry_count": 0,
        "scope_reconciliation_count": 0,
        "scope_meter_recovery_count": 0
       },
       "uncertainty": {
        "unknown_cost": false,
        "scope_unresolved_commitment_count": 0,
        "scope_unresolved_uncertainty_count": 0,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.531037+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    },
    {
     "scope_id": "provider-usd",
     "configuration": {
      "scope_id": "provider-usd",
      "provider": "openai",
      "service": "responses",
      "classification": "metered",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "unit": "request",
      "rate_version": "provider-v1",
      "unit_rate": "0.001",
      "measurement_basis": "provider_reported",
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T23:32:30.089123+00:00"
     },
     "allowance": {
      "scope_id": "provider-usd",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "metered",
      "ceiling_amount": "5",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T23:32:30.125220+00:00",
      "actual_amount": "0.002",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": "4.998",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": null,
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T23:32:30.531037+00:00",
      "result_statement": {
       "decision": "admission_open",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": "provider-v1",
        "measurement_basis": "provider_reported",
        "enforcement_basis": "declared_bounded_provider_contract"
       },
       "evidence": {
        "scope_entry_count": 1,
        "scope_reconciliation_count": 0,
        "scope_meter_recovery_count": 0
       },
       "uncertainty": {
        "unknown_cost": false,
        "scope_unresolved_commitment_count": 0,
        "scope_unresolved_uncertainty_count": 0,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.531037+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    }
   ],
   "other_scope_count": 3,
   "other_scopes_truncated": false,
   "spending_operator": true,
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ]
  },
  "allowed_actions": [
   "configure_scope"
  ],
  "checked_at": "2026-12-24T23:32:30.549283+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "overviewViewer": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "11c4d674-b6af-4c5e-86cf-73443e238825",
  "data": {
   "definitions": [
    {
     "definition": "MODEL",
     "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
     "scope_id": "model-usd",
     "provider": "synthetic-local",
     "service": "model-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00",
     "unit": "request",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "not_configured",
     "can_configure": false,
     "allowance": null
    },
    {
     "definition": "fixture",
     "definition_digest": "98388211b72974f257bc322a329f3241b579bd80b56990415390c8eecf36e8d5",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00",
     "unit": "fixture-unit",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "configured",
     "can_configure": false,
     "allowance": {
      "scope_id": "fixture-oct",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "metered",
      "ceiling_amount": "1",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T23:32:30.112201+00:00",
      "actual_amount": "0.25",
      "outstanding_amount": "0.25",
      "declared_commitment_amount": "0.25",
      "available_amount": "0.5",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": "cost_coverage_unavailable",
      "operation_count": 3,
      "entry_count": 6,
      "reconciliation_count": 1,
      "meter_recovery_count": 1,
      "unresolved_commitment_count": 1,
      "unresolved_uncertainty_count": 1,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": true,
      "checked_at": "2026-12-24T23:32:30.554117+00:00",
      "result_statement": {
       "decision": "cost_coverage_unavailable",
       "observed_population": {
        "scope_operation_count": 3
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": "synthetic-v1",
        "measurement_basis": "synthetic",
        "enforcement_basis": "bounded_synthetic_service_contract_only"
       },
       "evidence": {
        "scope_entry_count": 6,
        "scope_reconciliation_count": 1,
        "scope_meter_recovery_count": 1
       },
       "uncertainty": {
        "unknown_cost": true,
        "scope_unresolved_commitment_count": 1,
        "scope_unresolved_uncertainty_count": 1,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.554117+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    }
   ],
   "definition_count": 2,
   "definitions_truncated": false,
   "other_scopes": [
    {
     "scope_id": "forecast-krw",
     "configuration": {
      "scope_id": "forecast-krw",
      "provider": "synthetic-local",
      "service": "planning",
      "classification": "forecast_only",
      "currency": "KRW",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "unit": null,
      "rate_version": null,
      "unit_rate": null,
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T23:32:30.095714+00:00"
     },
     "allowance": {
      "scope_id": "forecast-krw",
      "currency": "KRW",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "forecast_only",
      "ceiling_amount": null,
      "paused": false,
      "operator_id": null,
      "updated_at": null,
      "actual_amount": "0",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": null,
      "over_ceiling_amount": null,
      "enforced_monetary_control": false,
      "blocked_reason": null,
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T23:32:30.554117+00:00",
      "result_statement": {
       "decision": "not_enforced",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": null,
        "measurement_basis": "synthetic",
        "enforcement_basis": "no_enforced_monetary_ceiling"
       },
       "evidence": {
        "scope_entry_count": 1,
        "scope_reconciliation_count": 0,
        "scope_meter_recovery_count": 0
       },
       "uncertainty": {
        "unknown_cost": false,
        "scope_unresolved_commitment_count": 0,
        "scope_unresolved_uncertainty_count": 0,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.554117+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    },
    {
     "scope_id": "plain-usd",
     "configuration": {
      "scope_id": "plain-usd",
      "provider": "synthetic-local",
      "service": "plain-meter",
      "classification": "metered",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "unit": "fixture-unit",
      "rate_version": "synthetic-v1",
      "unit_rate": "0.125",
      "synthetic": true,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T23:32:30.104450+00:00"
     },
     "allowance": {
      "scope_id": "plain-usd",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "metered",
      "ceiling_amount": null,
      "paused": false,
      "operator_id": null,
      "updated_at": null,
      "actual_amount": "0",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": null,
      "over_ceiling_amount": null,
      "enforced_monetary_control": false,
      "blocked_reason": "cost_control_missing",
      "operation_count": 1,
      "entry_count": 0,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T23:32:30.554117+00:00",
      "result_statement": {
       "decision": "cost_control_missing",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": "synthetic-v1",
        "measurement_basis": "synthetic",
        "enforcement_basis": "no_enforced_monetary_ceiling"
       },
       "evidence": {
        "scope_entry_count": 0,
        "scope_reconciliation_count": 0,
        "scope_meter_recovery_count": 0
       },
       "uncertainty": {
        "unknown_cost": false,
        "scope_unresolved_commitment_count": 0,
        "scope_unresolved_uncertainty_count": 0,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.554117+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    },
    {
     "scope_id": "provider-usd",
     "configuration": {
      "scope_id": "provider-usd",
      "provider": "openai",
      "service": "responses",
      "classification": "metered",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "unit": "request",
      "rate_version": "provider-v1",
      "unit_rate": "0.001",
      "measurement_basis": "provider_reported",
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T23:32:30.089123+00:00"
     },
     "allowance": {
      "scope_id": "provider-usd",
      "currency": "USD",
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00",
      "classification": "metered",
      "ceiling_amount": "5",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T23:32:30.125220+00:00",
      "actual_amount": "0.002",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": "4.998",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": null,
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T23:32:30.554117+00:00",
      "result_statement": {
       "decision": "admission_open",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T23:32:29.488446+00:00",
        "period_end": "2027-12-24T23:32:29.488446+00:00"
       },
       "versions": {
        "rate_version": "provider-v1",
        "measurement_basis": "provider_reported",
        "enforcement_basis": "declared_bounded_provider_contract"
       },
       "evidence": {
        "scope_entry_count": 1,
        "scope_reconciliation_count": 0,
        "scope_meter_recovery_count": 0
       },
       "uncertainty": {
        "unknown_cost": false,
        "scope_unresolved_commitment_count": 0,
        "scope_unresolved_uncertainty_count": 0,
        "scope_unrecovered_meter_failure_count": 0
       },
       "freshness": {
        "checked_at": "2026-12-24T23:32:30.554117+00:00"
       },
       "limits": {
        "zero_overshoot_guaranteed": false,
        "billing_lag_bound": null,
        "commercial_charge_verified": false
       }
      }
     }
    }
   ],
   "other_scope_count": 3,
   "other_scopes_truncated": false,
   "spending_operator": false,
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ]
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.569221+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationsFirst": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "4bfc3793-c1b5-47f9-9ff1-a34f9f2190ec",
  "data": {
   "scope": null,
   "operations": [
    {
     "operation_id": "a3a14bff-5098-4bf4-9b9b-6ca367ab548b",
     "scope_id": "plain-usd",
     "provider": "synthetic-local",
     "service": "plain-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6",
     "attempt_id": "2446585a-3348-4d9b-91d5-dfec7cf3864e",
     "created_at": "2026-12-24T23:32:30.501305+00:00",
     "coverage_status": "unmeasured",
     "unknown_cost": true,
     "billing_state": "no_final_report_recorded",
     "meter_health": "no_failure_recorded",
     "bound_status": "declared",
     "enforcement_basis": "no_enforced_monetary_ceiling",
     "known_charge_bound": "0.125",
     "admission_state": "refused",
     "admission_reason": "cost_control_missing",
     "actual_amount": null,
     "commitment_amount": null,
     "forecast_amount": null
    },
    {
     "operation_id": "e43ffc4c-7a20-4c8e-9835-7bb8a968ccf5",
     "scope_id": "forecast-krw",
     "provider": "synthetic-local",
     "service": "planning",
     "currency": "KRW",
     "method": "planning-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T23:32:30.448903+00:00",
     "coverage_status": "forecast_only",
     "unknown_cost": true,
     "billing_state": "forecast_only",
     "meter_health": "no_failure_recorded",
     "bound_status": "not_recorded",
     "enforcement_basis": "no_enforced_monetary_ceiling",
     "known_charge_bound": null,
     "admission_state": null,
     "admission_reason": null,
     "actual_amount": null,
     "commitment_amount": null,
     "forecast_amount": "12000"
    }
   ],
   "operation_count": 6,
   "next_cursor": "WyIxNzk4MTU1MTUwNDQ4OTAzIiwiZTQzZmZjNGMtN2EyMC00YzhlLTk4MzUtN2JiOGE5NjhjY2Y1Il0"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.591993+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationsNext": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "243bb4ea-d8d2-416d-b771-697ad608e884",
  "data": {
   "scope": null,
   "operations": [
    {
     "operation_id": "9416d5f7-bb16-42b5-8c36-28738ac4f1c0",
     "scope_id": "provider-usd",
     "provider": "openai",
     "service": "responses",
     "currency": "USD",
     "method": "responses-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T23:32:30.408248+00:00",
     "coverage_status": "provider_reported",
     "unknown_cost": false,
     "billing_state": "final_measurement_recorded",
     "meter_health": "no_failure_recorded",
     "bound_status": "within_bound",
     "enforcement_basis": "declared_bounded_provider_contract",
     "known_charge_bound": "0.005",
     "admission_state": "settled",
     "admission_reason": null,
     "actual_amount": "0.002",
     "commitment_amount": null,
     "forecast_amount": null
    },
    {
     "operation_id": "c290b3de-4429-4cae-b1d5-f41385b7033d",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-plan-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T23:32:30.328211+00:00",
     "coverage_status": "unknown",
     "unknown_cost": true,
     "billing_state": "awaiting_final_measurement",
     "meter_health": "no_failure_recorded",
     "bound_status": "not_recorded",
     "enforcement_basis": "bounded_synthetic_service_contract_only",
     "known_charge_bound": null,
     "admission_state": null,
     "admission_reason": null,
     "actual_amount": null,
     "commitment_amount": "0.25",
     "forecast_amount": "0.5"
    }
   ],
   "operation_count": 6,
   "next_cursor": "WyIxNzk4MTU1MTUwMzI4MjExIiwiYzI5MGIzZGUtNDQyOS00Y2FlLWIxZDUtZjQxMzg1YjcwMzNkIl0"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.612610+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationsScope": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "acd91cc7-e250-4fd1-b7d8-7899f2a55b89",
  "data": {
   "scope": "fixture-oct",
   "operations": [
    {
     "operation_id": "c290b3de-4429-4cae-b1d5-f41385b7033d",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-plan-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T23:32:30.328211+00:00",
     "coverage_status": "unknown",
     "unknown_cost": true,
     "billing_state": "awaiting_final_measurement",
     "meter_health": "no_failure_recorded",
     "bound_status": "not_recorded",
     "enforcement_basis": "bounded_synthetic_service_contract_only",
     "known_charge_bound": null,
     "admission_state": null,
     "admission_reason": null,
     "actual_amount": null,
     "commitment_amount": "0.25",
     "forecast_amount": "0.5"
    },
    {
     "operation_id": "74b0b865-ad39-41de-8dcd-b8ea49820dfa",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T23:32:30.195900+00:00",
     "coverage_status": "synthetic_measured",
     "unknown_cost": false,
     "billing_state": "final_measurement_recorded",
     "meter_health": "recovered",
     "bound_status": "within_bound",
     "enforcement_basis": "bounded_synthetic_service_contract_only",
     "known_charge_bound": "0.125",
     "admission_state": "settled",
     "admission_reason": null,
     "actual_amount": "0.125",
     "commitment_amount": null,
     "forecast_amount": null
    },
    {
     "operation_id": "152372df-561d-48fc-b8de-b014b6d81b6b",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6",
     "attempt_id": "2446585a-3348-4d9b-91d5-dfec7cf3864e",
     "created_at": "2026-12-24T23:32:30.152779+00:00",
     "coverage_status": "synthetic_measured",
     "unknown_cost": false,
     "billing_state": "final_measurement_recorded",
     "meter_health": "no_failure_recorded",
     "bound_status": "within_bound",
     "enforcement_basis": "bounded_synthetic_service_contract_only",
     "known_charge_bound": "0.125",
     "admission_state": "settled",
     "admission_reason": null,
     "actual_amount": "0.125",
     "commitment_amount": null,
     "forecast_amount": null
    }
   ],
   "operation_count": 3,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.632565+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationSettled": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "2959924f-a994-4396-ba46-746247cb2d38",
  "data": {
   "operation_id": "152372df-561d-48fc-b8de-b014b6d81b6b",
   "workspace_id": "local",
   "request_id": "settled",
   "scope": {
    "scope_id": "fixture-oct",
    "provider": "synthetic-local",
    "service": "fixture-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T23:32:30.081520+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-read-v1",
   "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6",
   "attempt_id": "2446585a-3348-4d9b-91d5-dfec7cf3864e",
   "created_at": "2026-12-24T23:32:30.152779+00:00",
   "entries": [
    {
     "measurement_id": "admission:152372df-561d-48fc-b8de-b014b6d81b6b",
     "kind": "usage",
     "units": "1",
     "unit": "fixture-unit",
     "unit_rate": "0.125",
     "rate_version": "synthetic-v1",
     "amount": "0.125",
     "measured_at": "2026-12-24T23:32:29.488446+00:00",
     "provenance": "bounded-synthetic-adapter-v1",
     "synthetic": true,
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T23:32:30.185541+00:00"
    }
   ],
   "reconciliations": [],
   "unresolved": {
    "commitment_ids": [],
    "uncertainty_ids": [],
    "meter_failure_ids": []
   },
   "meter_recoveries": [],
   "limits": {
    "known_unit_bound": "1",
    "known_charge_bound": "0.125",
    "bound_status": "within_bound",
    "billing_lag_bound": null,
    "billing_state": "final_measurement_recorded",
    "meter_health": "no_failure_recorded",
    "enforcement_basis": "bounded_synthetic_service_contract_only",
    "zero_overshoot_guaranteed": false
   },
   "actuals": {
    "amount": "0.125",
    "synthetic": true,
    "commercial_charge": false
   },
   "forecasts": {
    "amount": null
   },
   "commitments": {
    "amount": null
   },
   "coverage": {
    "status": "synthetic_measured",
    "unknown_cost": false
   },
   "admission": {
    "max_units": "1",
    "reserved_amount": "0.125",
    "state": "settled",
    "reason": null
   },
   "allowance": {
    "scope_id": "fixture-oct",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "classification": "metered",
    "ceiling_amount": "1",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T23:32:30.112201+00:00",
    "actual_amount": "0.25",
    "outstanding_amount": "0.25",
    "declared_commitment_amount": "0.25",
    "available_amount": "0.5",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": "cost_coverage_unavailable",
    "operation_count": 3,
    "entry_count": 6,
    "reconciliation_count": 1,
    "meter_recovery_count": 1,
    "unresolved_commitment_count": 1,
    "unresolved_uncertainty_count": 1,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": true,
    "checked_at": "2026-12-24T23:32:30.637224+00:00",
    "result_statement": {
     "decision": "cost_coverage_unavailable",
     "observed_population": {
      "scope_operation_count": 3
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00"
     },
     "versions": {
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "bounded_synthetic_service_contract_only"
     },
     "evidence": {
      "scope_entry_count": 6,
      "scope_reconciliation_count": 1,
      "scope_meter_recovery_count": 1
     },
     "uncertainty": {
      "unknown_cost": true,
      "scope_unresolved_commitment_count": 1,
      "scope_unresolved_uncertainty_count": 1,
      "scope_unrecovered_meter_failure_count": 0
     },
     "freshness": {
      "checked_at": "2026-12-24T23:32:30.637224+00:00"
     },
     "limits": {
      "zero_overshoot_guaranteed": false,
      "billing_lag_bound": null,
      "commercial_charge_verified": false
     }
    }
   },
   "enforced_monetary_control": true,
   "result_statement": {
    "decision": "cost_coverage_unavailable",
    "observed_population": {
     "scope_operation_count": 3,
     "operation_entry_count": 1
    },
    "market_coverage": "not_applicable",
    "source_coverage": "not_applicable",
    "time_window": {
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00"
    },
    "versions": {
     "rate_version": "synthetic-v1",
     "measurement_basis": "synthetic",
     "enforcement_basis": "bounded_synthetic_service_contract_only"
    },
    "evidence": {
     "scope_entry_count": 6,
     "scope_reconciliation_count": 1,
     "scope_meter_recovery_count": 1,
     "operation_entry_count": 1,
     "operation_reconciliation_count": 0,
     "operation_meter_recovery_count": 0
    },
    "uncertainty": {
     "unknown_cost": true,
     "scope_unresolved_commitment_count": 1,
     "scope_unresolved_uncertainty_count": 1,
     "scope_unrecovered_meter_failure_count": 0,
     "operation_unknown_cost": false,
     "operation_unresolved_commitment_count": 0,
     "operation_unresolved_uncertainty_count": 0,
     "operation_unresolved_meter_failure_count": 0
    },
    "freshness": {
     "checked_at": "2026-12-24T23:32:30.637224+00:00"
    },
    "limits": {
     "zero_overshoot_guaranteed": false,
     "billing_lag_bound": null,
     "commercial_charge_verified": false
    }
   },
   "entry_count": 1,
   "entries_truncated": false,
   "reconciliation_count": 0,
   "reconciliations_truncated": false,
   "meter_recovery_count": 0,
   "meter_recoveries_truncated": false,
   "unresolved_counts": {
    "commitment_ids": 0,
    "uncertainty_ids": 0,
    "meter_failure_ids": 0
   },
   "unresolved_truncated": {
    "commitment_ids": false,
    "uncertainty_ids": false,
    "meter_failure_ids": false
   },
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ],
   "task_wait": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.648099+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationReconciled": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "cb317269-6578-4f69-a091-e6829ec7c5a5",
  "data": {
   "operation_id": "74b0b865-ad39-41de-8dcd-b8ea49820dfa",
   "workspace_id": "local",
   "request_id": "violated",
   "scope": {
    "scope_id": "fixture-oct",
    "provider": "synthetic-local",
    "service": "fixture-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T23:32:30.081520+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-read-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T23:32:30.195900+00:00",
   "entries": [
    {
     "measurement_id": "admission-meter:74b0b865-ad39-41de-8dcd-b8ea49820dfa",
     "kind": "meter_failure",
     "measured_at": "2026-12-24T23:32:29.488446+00:00",
     "provenance": "bounded-synthetic-adapter-v1",
     "reason": "synthetic_service_bound_violated",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T23:32:30.235863+00:00"
    },
    {
     "measurement_id": "bill-violated",
     "kind": "usage",
     "units": "1",
     "unit": "fixture-unit",
     "unit_rate": "0.125",
     "rate_version": "synthetic-v1",
     "amount": "0.125",
     "measured_at": "2026-12-16T23:32:29.488446+00:00",
     "provenance": "simulated-final-meter-v1",
     "synthetic": true,
     "recorder": {
      "actor_id": "task-marketer",
      "kind": "human"
     },
     "recorded_at": "2026-12-24T23:32:30.291544+00:00"
    }
   ],
   "reconciliations": [
    {
     "reconciliation_id": "final-violated",
     "measurement_id": "bill-violated",
     "settle_admission": true,
     "commitment_ids": [],
     "uncertainty_ids": [
      "admission-meter:74b0b865-ad39-41de-8dcd-b8ea49820dfa"
     ],
     "evidence_id": "simulated-final-report-1",
     "outcome": "succeeded",
     "reconciled_at": "2026-12-31T23:32:29.488446+00:00",
     "provenance": "simulated-final-meter-v1",
     "operator": {
      "actor_id": "task-marketer",
      "kind": "human"
     },
     "recorded_at": "2026-12-24T23:32:30.291544+00:00"
    }
   ],
   "unresolved": {
    "commitment_ids": [],
    "uncertainty_ids": [],
    "meter_failure_ids": []
   },
   "meter_recoveries": [
    {
     "recovery_id": "recovery-violated",
     "failure_ids": [
      "admission-meter:74b0b865-ad39-41de-8dcd-b8ea49820dfa"
     ],
     "recovered_at": "2027-01-01T23:32:29.488446+00:00",
     "provenance": "simulated-health-check-v1",
     "evidence_id": "simulated-health-report-1",
     "operator": {
      "actor_id": "task-marketer",
      "kind": "human"
     },
     "recorded_at": "2026-12-24T23:32:30.317166+00:00"
    }
   ],
   "limits": {
    "known_unit_bound": "1",
    "known_charge_bound": "0.125",
    "bound_status": "within_bound",
    "billing_lag_bound": null,
    "billing_state": "final_measurement_recorded",
    "meter_health": "recovered",
    "enforcement_basis": "bounded_synthetic_service_contract_only",
    "zero_overshoot_guaranteed": false
   },
   "actuals": {
    "amount": "0.125",
    "synthetic": true,
    "commercial_charge": false
   },
   "forecasts": {
    "amount": null
   },
   "commitments": {
    "amount": null
   },
   "coverage": {
    "status": "synthetic_measured",
    "unknown_cost": false
   },
   "admission": {
    "max_units": "1",
    "reserved_amount": "0.125",
    "state": "settled",
    "reason": null
   },
   "allowance": {
    "scope_id": "fixture-oct",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "classification": "metered",
    "ceiling_amount": "1",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T23:32:30.112201+00:00",
    "actual_amount": "0.25",
    "outstanding_amount": "0.25",
    "declared_commitment_amount": "0.25",
    "available_amount": "0.5",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": "cost_coverage_unavailable",
    "operation_count": 3,
    "entry_count": 6,
    "reconciliation_count": 1,
    "meter_recovery_count": 1,
    "unresolved_commitment_count": 1,
    "unresolved_uncertainty_count": 1,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": true,
    "checked_at": "2026-12-24T23:32:30.652822+00:00",
    "result_statement": {
     "decision": "cost_coverage_unavailable",
     "observed_population": {
      "scope_operation_count": 3
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00"
     },
     "versions": {
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "bounded_synthetic_service_contract_only"
     },
     "evidence": {
      "scope_entry_count": 6,
      "scope_reconciliation_count": 1,
      "scope_meter_recovery_count": 1
     },
     "uncertainty": {
      "unknown_cost": true,
      "scope_unresolved_commitment_count": 1,
      "scope_unresolved_uncertainty_count": 1,
      "scope_unrecovered_meter_failure_count": 0
     },
     "freshness": {
      "checked_at": "2026-12-24T23:32:30.652822+00:00"
     },
     "limits": {
      "zero_overshoot_guaranteed": false,
      "billing_lag_bound": null,
      "commercial_charge_verified": false
     }
    }
   },
   "enforced_monetary_control": true,
   "result_statement": {
    "decision": "cost_coverage_unavailable",
    "observed_population": {
     "scope_operation_count": 3,
     "operation_entry_count": 2
    },
    "market_coverage": "not_applicable",
    "source_coverage": "not_applicable",
    "time_window": {
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00"
    },
    "versions": {
     "rate_version": "synthetic-v1",
     "measurement_basis": "synthetic",
     "enforcement_basis": "bounded_synthetic_service_contract_only"
    },
    "evidence": {
     "scope_entry_count": 6,
     "scope_reconciliation_count": 1,
     "scope_meter_recovery_count": 1,
     "operation_entry_count": 2,
     "operation_reconciliation_count": 1,
     "operation_meter_recovery_count": 1
    },
    "uncertainty": {
     "unknown_cost": true,
     "scope_unresolved_commitment_count": 1,
     "scope_unresolved_uncertainty_count": 1,
     "scope_unrecovered_meter_failure_count": 0,
     "operation_unknown_cost": false,
     "operation_unresolved_commitment_count": 0,
     "operation_unresolved_uncertainty_count": 0,
     "operation_unresolved_meter_failure_count": 0
    },
    "freshness": {
     "checked_at": "2026-12-24T23:32:30.652822+00:00"
    },
    "limits": {
     "zero_overshoot_guaranteed": false,
     "billing_lag_bound": null,
     "commercial_charge_verified": false
    }
   },
   "entry_count": 2,
   "entries_truncated": false,
   "reconciliation_count": 1,
   "reconciliations_truncated": false,
   "meter_recovery_count": 1,
   "meter_recoveries_truncated": false,
   "unresolved_counts": {
    "commitment_ids": 0,
    "uncertainty_ids": 0,
    "meter_failure_ids": 0
   },
   "unresolved_truncated": {
    "commitment_ids": false,
    "uncertainty_ids": false,
    "meter_failure_ids": false
   },
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ],
   "task_wait": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.661018+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationDeclared": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "114c6cc5-6b27-4ab8-88d3-f77ac5f05c76",
  "data": {
   "operation_id": "c290b3de-4429-4cae-b1d5-f41385b7033d",
   "workspace_id": "local",
   "request_id": "declared",
   "scope": {
    "scope_id": "fixture-oct",
    "provider": "synthetic-local",
    "service": "fixture-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T23:32:30.081520+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-plan-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T23:32:30.328211+00:00",
   "entries": [
    {
     "measurement_id": "commitment-1",
     "kind": "commitment",
     "measured_at": "2026-12-16T23:32:29.488446+00:00",
     "provenance": "simulated-order-v1",
     "amount": "0.25",
     "currency": "USD",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T23:32:30.361429+00:00"
    },
    {
     "measurement_id": "forecast-1",
     "kind": "forecast",
     "measured_at": "2026-12-16T23:32:29.488446+00:00",
     "provenance": "simulated-plan-v1",
     "amount": "0.5",
     "currency": "USD",
     "assumptions": "two requests",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T23:32:30.379710+00:00"
    },
    {
     "measurement_id": "unknown-1",
     "kind": "unknown",
     "measured_at": "2026-12-16T23:32:29.488446+00:00",
     "provenance": "simulated-counter-v1",
     "reason": "counter_unavailable",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T23:32:30.398917+00:00"
    }
   ],
   "reconciliations": [],
   "unresolved": {
    "commitment_ids": [
     "commitment-1"
    ],
    "uncertainty_ids": [
     "unknown-1"
    ],
    "meter_failure_ids": []
   },
   "meter_recoveries": [],
   "limits": {
    "known_unit_bound": null,
    "known_charge_bound": null,
    "bound_status": "not_recorded",
    "billing_lag_bound": null,
    "billing_state": "awaiting_final_measurement",
    "meter_health": "no_failure_recorded",
    "enforcement_basis": "bounded_synthetic_service_contract_only",
    "zero_overshoot_guaranteed": false
   },
   "actuals": {
    "amount": null,
    "synthetic": true,
    "commercial_charge": false
   },
   "forecasts": {
    "amount": "0.5"
   },
   "commitments": {
    "amount": "0.25"
   },
   "coverage": {
    "status": "unknown",
    "unknown_cost": true
   },
   "admission": null,
   "allowance": {
    "scope_id": "fixture-oct",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "classification": "metered",
    "ceiling_amount": "1",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T23:32:30.112201+00:00",
    "actual_amount": "0.25",
    "outstanding_amount": "0.25",
    "declared_commitment_amount": "0.25",
    "available_amount": "0.5",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": "cost_coverage_unavailable",
    "operation_count": 3,
    "entry_count": 6,
    "reconciliation_count": 1,
    "meter_recovery_count": 1,
    "unresolved_commitment_count": 1,
    "unresolved_uncertainty_count": 1,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": true,
    "checked_at": "2026-12-24T23:32:30.666309+00:00",
    "result_statement": {
     "decision": "cost_coverage_unavailable",
     "observed_population": {
      "scope_operation_count": 3
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00"
     },
     "versions": {
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "bounded_synthetic_service_contract_only"
     },
     "evidence": {
      "scope_entry_count": 6,
      "scope_reconciliation_count": 1,
      "scope_meter_recovery_count": 1
     },
     "uncertainty": {
      "unknown_cost": true,
      "scope_unresolved_commitment_count": 1,
      "scope_unresolved_uncertainty_count": 1,
      "scope_unrecovered_meter_failure_count": 0
     },
     "freshness": {
      "checked_at": "2026-12-24T23:32:30.666309+00:00"
     },
     "limits": {
      "zero_overshoot_guaranteed": false,
      "billing_lag_bound": null,
      "commercial_charge_verified": false
     }
    }
   },
   "enforced_monetary_control": true,
   "result_statement": {
    "decision": "cost_coverage_unavailable",
    "observed_population": {
     "scope_operation_count": 3,
     "operation_entry_count": 3
    },
    "market_coverage": "not_applicable",
    "source_coverage": "not_applicable",
    "time_window": {
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00"
    },
    "versions": {
     "rate_version": "synthetic-v1",
     "measurement_basis": "synthetic",
     "enforcement_basis": "bounded_synthetic_service_contract_only"
    },
    "evidence": {
     "scope_entry_count": 6,
     "scope_reconciliation_count": 1,
     "scope_meter_recovery_count": 1,
     "operation_entry_count": 3,
     "operation_reconciliation_count": 0,
     "operation_meter_recovery_count": 0
    },
    "uncertainty": {
     "unknown_cost": true,
     "scope_unresolved_commitment_count": 1,
     "scope_unresolved_uncertainty_count": 1,
     "scope_unrecovered_meter_failure_count": 0,
     "operation_unknown_cost": true,
     "operation_unresolved_commitment_count": 1,
     "operation_unresolved_uncertainty_count": 1,
     "operation_unresolved_meter_failure_count": 0
    },
    "freshness": {
     "checked_at": "2026-12-24T23:32:30.666309+00:00"
    },
    "limits": {
     "zero_overshoot_guaranteed": false,
     "billing_lag_bound": null,
     "commercial_charge_verified": false
    }
   },
   "entry_count": 3,
   "entries_truncated": false,
   "reconciliation_count": 0,
   "reconciliations_truncated": false,
   "meter_recovery_count": 0,
   "meter_recoveries_truncated": false,
   "unresolved_counts": {
    "commitment_ids": 1,
    "uncertainty_ids": 1,
    "meter_failure_ids": 0
   },
   "unresolved_truncated": {
    "commitment_ids": false,
    "uncertainty_ids": false,
    "meter_failure_ids": false
   },
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ],
   "task_wait": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.677705+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationProvider": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "f72ccf8c-9427-49d5-9d60-18dd0d16755b",
  "data": {
   "operation_id": "9416d5f7-bb16-42b5-8c36-28738ac4f1c0",
   "workspace_id": "local",
   "request_id": "provider",
   "scope": {
    "scope_id": "provider-usd",
    "provider": "openai",
    "service": "responses",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "unit": "request",
    "rate_version": "provider-v1",
    "unit_rate": "0.001",
    "measurement_basis": "provider_reported",
    "synthetic": false,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T23:32:30.089123+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "responses-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T23:32:30.408248+00:00",
   "entries": [
    {
     "measurement_id": "admission:9416d5f7-bb16-42b5-8c36-28738ac4f1c0",
     "kind": "usage",
     "units": "2",
     "unit": "request",
     "unit_rate": "0.001",
     "rate_version": "provider-v1",
     "amount": "0.002",
     "measured_at": "2026-12-24T23:32:29.488446+00:00",
     "provenance": "openai-responses-reported-usage-v1",
     "synthetic": false,
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "measurement_basis": "provider_reported",
     "token_usage": {
      "input_tokens": "1000",
      "output_tokens": "200",
      "total_tokens": "1200",
      "cached_tokens": "100",
      "cache_write_tokens": "50",
      "reasoning_tokens": "20"
     },
     "recorded_at": "2026-12-24T23:32:30.436859+00:00"
    }
   ],
   "reconciliations": [],
   "unresolved": {
    "commitment_ids": [],
    "uncertainty_ids": [],
    "meter_failure_ids": []
   },
   "meter_recoveries": [],
   "limits": {
    "known_unit_bound": "5",
    "known_charge_bound": "0.005",
    "bound_status": "within_bound",
    "billing_lag_bound": null,
    "billing_state": "final_measurement_recorded",
    "meter_health": "no_failure_recorded",
    "enforcement_basis": "declared_bounded_provider_contract",
    "zero_overshoot_guaranteed": false
   },
   "actuals": {
    "amount": "0.002",
    "synthetic": false,
    "commercial_charge": null
   },
   "forecasts": {
    "amount": null
   },
   "commitments": {
    "amount": null
   },
   "coverage": {
    "status": "provider_reported",
    "unknown_cost": false
   },
   "admission": {
    "max_units": "5",
    "reserved_amount": "0.005",
    "state": "settled",
    "reason": null
   },
   "allowance": {
    "scope_id": "provider-usd",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "classification": "metered",
    "ceiling_amount": "5",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T23:32:30.125220+00:00",
    "actual_amount": "0.002",
    "outstanding_amount": "0",
    "declared_commitment_amount": "0",
    "available_amount": "4.998",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": null,
    "operation_count": 1,
    "entry_count": 1,
    "reconciliation_count": 0,
    "meter_recovery_count": 0,
    "unresolved_commitment_count": 0,
    "unresolved_uncertainty_count": 0,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": false,
    "checked_at": "2026-12-24T23:32:30.681932+00:00",
    "result_statement": {
     "decision": "admission_open",
     "observed_population": {
      "scope_operation_count": 1
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00"
     },
     "versions": {
      "rate_version": "provider-v1",
      "measurement_basis": "provider_reported",
      "enforcement_basis": "declared_bounded_provider_contract"
     },
     "evidence": {
      "scope_entry_count": 1,
      "scope_reconciliation_count": 0,
      "scope_meter_recovery_count": 0
     },
     "uncertainty": {
      "unknown_cost": false,
      "scope_unresolved_commitment_count": 0,
      "scope_unresolved_uncertainty_count": 0,
      "scope_unrecovered_meter_failure_count": 0
     },
     "freshness": {
      "checked_at": "2026-12-24T23:32:30.681932+00:00"
     },
     "limits": {
      "zero_overshoot_guaranteed": false,
      "billing_lag_bound": null,
      "commercial_charge_verified": false
     }
    }
   },
   "enforced_monetary_control": true,
   "result_statement": {
    "decision": "admission_open",
    "observed_population": {
     "scope_operation_count": 1,
     "operation_entry_count": 1
    },
    "market_coverage": "not_applicable",
    "source_coverage": "not_applicable",
    "time_window": {
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00"
    },
    "versions": {
     "rate_version": "provider-v1",
     "measurement_basis": "provider_reported",
     "enforcement_basis": "declared_bounded_provider_contract"
    },
    "evidence": {
     "scope_entry_count": 1,
     "scope_reconciliation_count": 0,
     "scope_meter_recovery_count": 0,
     "operation_entry_count": 1,
     "operation_reconciliation_count": 0,
     "operation_meter_recovery_count": 0
    },
    "uncertainty": {
     "unknown_cost": false,
     "scope_unresolved_commitment_count": 0,
     "scope_unresolved_uncertainty_count": 0,
     "scope_unrecovered_meter_failure_count": 0,
     "operation_unknown_cost": false,
     "operation_unresolved_commitment_count": 0,
     "operation_unresolved_uncertainty_count": 0,
     "operation_unresolved_meter_failure_count": 0
    },
    "freshness": {
     "checked_at": "2026-12-24T23:32:30.681932+00:00"
    },
    "limits": {
     "zero_overshoot_guaranteed": false,
     "billing_lag_bound": null,
     "commercial_charge_verified": false
    }
   },
   "entry_count": 1,
   "entries_truncated": false,
   "reconciliation_count": 0,
   "reconciliations_truncated": false,
   "meter_recovery_count": 0,
   "meter_recoveries_truncated": false,
   "unresolved_counts": {
    "commitment_ids": 0,
    "uncertainty_ids": 0,
    "meter_failure_ids": 0
   },
   "unresolved_truncated": {
    "commitment_ids": false,
    "uncertainty_ids": false,
    "meter_failure_ids": false
   },
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ],
   "task_wait": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.691518+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationForecast": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "63923626-840a-4be9-92f6-5d15585baf2e",
  "data": {
   "operation_id": "e43ffc4c-7a20-4c8e-9835-7bb8a968ccf5",
   "workspace_id": "local",
   "request_id": "forecast",
   "scope": {
    "scope_id": "forecast-krw",
    "provider": "synthetic-local",
    "service": "planning",
    "classification": "forecast_only",
    "currency": "KRW",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "unit": null,
    "rate_version": null,
    "unit_rate": null,
    "synthetic": false,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T23:32:30.095714+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "planning-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T23:32:30.448903+00:00",
   "entries": [
    {
     "measurement_id": "forecast-krw-1",
     "kind": "forecast",
     "measured_at": "2026-12-16T23:32:29.488446+00:00",
     "provenance": "simulated-plan-v1",
     "amount": "12000",
     "currency": "KRW",
     "assumptions": "monthly estimate",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T23:32:30.479630+00:00"
    }
   ],
   "reconciliations": [],
   "unresolved": {
    "commitment_ids": [],
    "uncertainty_ids": [],
    "meter_failure_ids": []
   },
   "meter_recoveries": [],
   "limits": {
    "known_unit_bound": null,
    "known_charge_bound": null,
    "bound_status": "not_recorded",
    "billing_lag_bound": null,
    "billing_state": "forecast_only",
    "meter_health": "no_failure_recorded",
    "enforcement_basis": "no_enforced_monetary_ceiling",
    "zero_overshoot_guaranteed": false
   },
   "actuals": {
    "amount": null,
    "synthetic": true,
    "commercial_charge": false
   },
   "forecasts": {
    "amount": "12000"
   },
   "commitments": {
    "amount": null
   },
   "coverage": {
    "status": "forecast_only",
    "unknown_cost": true
   },
   "admission": null,
   "allowance": {
    "scope_id": "forecast-krw",
    "currency": "KRW",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "classification": "forecast_only",
    "ceiling_amount": null,
    "paused": false,
    "operator_id": null,
    "updated_at": null,
    "actual_amount": "0",
    "outstanding_amount": "0",
    "declared_commitment_amount": "0",
    "available_amount": null,
    "over_ceiling_amount": null,
    "enforced_monetary_control": false,
    "blocked_reason": null,
    "operation_count": 1,
    "entry_count": 1,
    "reconciliation_count": 0,
    "meter_recovery_count": 0,
    "unresolved_commitment_count": 0,
    "unresolved_uncertainty_count": 0,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": false,
    "checked_at": "2026-12-24T23:32:30.696141+00:00",
    "result_statement": {
     "decision": "not_enforced",
     "observed_population": {
      "scope_operation_count": 1
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00"
     },
     "versions": {
      "rate_version": null,
      "measurement_basis": "synthetic",
      "enforcement_basis": "no_enforced_monetary_ceiling"
     },
     "evidence": {
      "scope_entry_count": 1,
      "scope_reconciliation_count": 0,
      "scope_meter_recovery_count": 0
     },
     "uncertainty": {
      "unknown_cost": false,
      "scope_unresolved_commitment_count": 0,
      "scope_unresolved_uncertainty_count": 0,
      "scope_unrecovered_meter_failure_count": 0
     },
     "freshness": {
      "checked_at": "2026-12-24T23:32:30.696141+00:00"
     },
     "limits": {
      "zero_overshoot_guaranteed": false,
      "billing_lag_bound": null,
      "commercial_charge_verified": false
     }
    }
   },
   "enforced_monetary_control": false,
   "result_statement": {
    "decision": "not_enforced",
    "observed_population": {
     "scope_operation_count": 1,
     "operation_entry_count": 1
    },
    "market_coverage": "not_applicable",
    "source_coverage": "not_applicable",
    "time_window": {
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00"
    },
    "versions": {
     "rate_version": null,
     "measurement_basis": "synthetic",
     "enforcement_basis": "no_enforced_monetary_ceiling"
    },
    "evidence": {
     "scope_entry_count": 1,
     "scope_reconciliation_count": 0,
     "scope_meter_recovery_count": 0,
     "operation_entry_count": 1,
     "operation_reconciliation_count": 0,
     "operation_meter_recovery_count": 0
    },
    "uncertainty": {
     "unknown_cost": false,
     "scope_unresolved_commitment_count": 0,
     "scope_unresolved_uncertainty_count": 0,
     "scope_unrecovered_meter_failure_count": 0,
     "operation_unknown_cost": true,
     "operation_unresolved_commitment_count": 0,
     "operation_unresolved_uncertainty_count": 0,
     "operation_unresolved_meter_failure_count": 0
    },
    "freshness": {
     "checked_at": "2026-12-24T23:32:30.696141+00:00"
    },
    "limits": {
     "zero_overshoot_guaranteed": false,
     "billing_lag_bound": null,
     "commercial_charge_verified": false
    }
   },
   "entry_count": 1,
   "entries_truncated": false,
   "reconciliation_count": 0,
   "reconciliations_truncated": false,
   "meter_recovery_count": 0,
   "meter_recoveries_truncated": false,
   "unresolved_counts": {
    "commitment_ids": 0,
    "uncertainty_ids": 0,
    "meter_failure_ids": 0
   },
   "unresolved_truncated": {
    "commitment_ids": false,
    "uncertainty_ids": false,
    "meter_failure_ids": false
   },
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ],
   "task_wait": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.704802+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationRefused": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "9724c93e-5564-4191-8ec3-f4b74ed754f6",
  "data": {
   "operation_id": "a3a14bff-5098-4bf4-9b9b-6ca367ab548b",
   "workspace_id": "local",
   "request_id": "refused",
   "scope": {
    "scope_id": "plain-usd",
    "provider": "synthetic-local",
    "service": "plain-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T23:32:30.104450+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-read-v1",
   "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6",
   "attempt_id": "2446585a-3348-4d9b-91d5-dfec7cf3864e",
   "created_at": "2026-12-24T23:32:30.501305+00:00",
   "entries": [],
   "reconciliations": [],
   "unresolved": {
    "commitment_ids": [],
    "uncertainty_ids": [],
    "meter_failure_ids": []
   },
   "meter_recoveries": [],
   "limits": {
    "known_unit_bound": "1",
    "known_charge_bound": "0.125",
    "bound_status": "declared",
    "billing_lag_bound": null,
    "billing_state": "no_final_report_recorded",
    "meter_health": "no_failure_recorded",
    "enforcement_basis": "no_enforced_monetary_ceiling",
    "zero_overshoot_guaranteed": false
   },
   "actuals": {
    "amount": null,
    "synthetic": true,
    "commercial_charge": false
   },
   "forecasts": {
    "amount": null
   },
   "commitments": {
    "amount": null
   },
   "coverage": {
    "status": "unmeasured",
    "unknown_cost": true
   },
   "admission": {
    "max_units": "1",
    "reserved_amount": "0.125",
    "state": "refused",
    "reason": "cost_control_missing"
   },
   "allowance": {
    "scope_id": "plain-usd",
    "currency": "USD",
    "period_start": "2026-11-27T23:32:29.488446+00:00",
    "period_end": "2027-12-24T23:32:29.488446+00:00",
    "classification": "metered",
    "ceiling_amount": null,
    "paused": false,
    "operator_id": null,
    "updated_at": null,
    "actual_amount": "0",
    "outstanding_amount": "0",
    "declared_commitment_amount": "0",
    "available_amount": null,
    "over_ceiling_amount": null,
    "enforced_monetary_control": false,
    "blocked_reason": "cost_control_missing",
    "operation_count": 1,
    "entry_count": 0,
    "reconciliation_count": 0,
    "meter_recovery_count": 0,
    "unresolved_commitment_count": 0,
    "unresolved_uncertainty_count": 0,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": false,
    "checked_at": "2026-12-24T23:32:30.710048+00:00",
    "result_statement": {
     "decision": "cost_control_missing",
     "observed_population": {
      "scope_operation_count": 1
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T23:32:29.488446+00:00",
      "period_end": "2027-12-24T23:32:29.488446+00:00"
     },
     "versions": {
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "no_enforced_monetary_ceiling"
     },
     "evidence": {
      "scope_entry_count": 0,
      "scope_reconciliation_count": 0,
      "scope_meter_recovery_count": 0
     },
     "uncertainty": {
      "unknown_cost": false,
      "scope_unresolved_commitment_count": 0,
      "scope_unresolved_uncertainty_count": 0,
      "scope_unrecovered_meter_failure_count": 0
     },
     "freshness": {
      "checked_at": "2026-12-24T23:32:30.710048+00:00"
     },
     "limits": {
      "zero_overshoot_guaranteed": false,
      "billing_lag_bound": null,
      "commercial_charge_verified": false
     }
    }
   },
   "enforced_monetary_control": false,
   "result_statement": {
    "decision": "cost_control_missing",
    "observed_population": {
     "scope_operation_count": 1,
     "operation_entry_count": 0
    },
    "market_coverage": "not_applicable",
    "source_coverage": "not_applicable",
    "time_window": {
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00"
    },
    "versions": {
     "rate_version": "synthetic-v1",
     "measurement_basis": "synthetic",
     "enforcement_basis": "no_enforced_monetary_ceiling"
    },
    "evidence": {
     "scope_entry_count": 0,
     "scope_reconciliation_count": 0,
     "scope_meter_recovery_count": 0,
     "operation_entry_count": 0,
     "operation_reconciliation_count": 0,
     "operation_meter_recovery_count": 0
    },
    "uncertainty": {
     "unknown_cost": false,
     "scope_unresolved_commitment_count": 0,
     "scope_unresolved_uncertainty_count": 0,
     "scope_unrecovered_meter_failure_count": 0,
     "operation_unknown_cost": true,
     "operation_unresolved_commitment_count": 0,
     "operation_unresolved_uncertainty_count": 0,
     "operation_unresolved_meter_failure_count": 0
    },
    "freshness": {
     "checked_at": "2026-12-24T23:32:30.710048+00:00"
    },
    "limits": {
     "zero_overshoot_guaranteed": false,
     "billing_lag_bound": null,
     "commercial_charge_verified": false
    }
   },
   "entry_count": 0,
   "entries_truncated": false,
   "reconciliation_count": 0,
   "reconciliations_truncated": false,
   "meter_recovery_count": 0,
   "meter_recoveries_truncated": false,
   "unresolved_counts": {
    "commitment_ids": 0,
    "uncertainty_ids": 0,
    "meter_failure_ids": 0
   },
   "unresolved_truncated": {
    "commitment_ids": false,
    "uncertainty_ids": false,
    "meter_failure_ids": false
   },
   "trusted_operations": [
    "reconcile_usage",
    "recover_meter",
    "record_usage",
    "configure-cost-scope",
    "bind-cost-route",
    "set-cost-ceiling"
   ],
   "task_wait": {
    "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6"
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.719502+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "task": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "9747b9cc-e507-4e64-9c43-5b119feaec6a",
  "data": {
   "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6",
   "operations": [
    {
     "operation_id": "a3a14bff-5098-4bf4-9b9b-6ca367ab548b",
     "scope_id": "plain-usd",
     "provider": "synthetic-local",
     "service": "plain-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6",
     "attempt_id": "2446585a-3348-4d9b-91d5-dfec7cf3864e",
     "created_at": "2026-12-24T23:32:30.501305+00:00",
     "coverage_status": "unmeasured",
     "unknown_cost": true,
     "billing_state": "no_final_report_recorded",
     "meter_health": "no_failure_recorded",
     "bound_status": "declared",
     "enforcement_basis": "no_enforced_monetary_ceiling",
     "known_charge_bound": "0.125",
     "admission_state": "refused",
     "admission_reason": "cost_control_missing",
     "actual_amount": null,
     "commitment_amount": null,
     "forecast_amount": null
    },
    {
     "operation_id": "152372df-561d-48fc-b8de-b014b6d81b6b",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "df9f5918-a3b4-4399-8063-09aaf73f5fe6",
     "attempt_id": "2446585a-3348-4d9b-91d5-dfec7cf3864e",
     "created_at": "2026-12-24T23:32:30.152779+00:00",
     "coverage_status": "synthetic_measured",
     "unknown_cost": false,
     "billing_state": "final_measurement_recorded",
     "meter_health": "no_failure_recorded",
     "bound_status": "within_bound",
     "enforcement_basis": "bounded_synthetic_service_contract_only",
     "known_charge_bound": "0.125",
     "admission_state": "settled",
     "admission_reason": null,
     "actual_amount": "0.125",
     "commitment_amount": null,
     "forecast_amount": null
    }
   ],
   "operation_count": 2,
   "operations_truncated": false,
   "truncated": false,
   "limit": 100,
   "coverage": "recorded_attribution_only",
   "allowances": [
    {
     "scope_id": "fixture-oct",
     "currency": "USD",
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00",
     "classification": "metered",
     "ceiling_amount": "1",
     "paused": false,
     "operator_id": "task-marketer",
     "updated_at": "2026-12-24T23:32:30.112201+00:00",
     "actual_amount": "0.25",
     "outstanding_amount": "0.25",
     "declared_commitment_amount": "0.25",
     "available_amount": "0.5",
     "over_ceiling_amount": "0",
     "enforced_monetary_control": true,
     "blocked_reason": "cost_coverage_unavailable",
     "operation_count": 3,
     "entry_count": 6,
     "reconciliation_count": 1,
     "meter_recovery_count": 1,
     "unresolved_commitment_count": 1,
     "unresolved_uncertainty_count": 1,
     "unrecovered_meter_failure_count": 0,
     "unknown_cost": true,
     "checked_at": "2026-12-24T23:32:30.737366+00:00",
     "result_statement": {
      "decision": "cost_coverage_unavailable",
      "observed_population": {
       "scope_operation_count": 3
      },
      "market_coverage": "not_applicable",
      "source_coverage": "not_applicable",
      "time_window": {
       "period_start": "2026-11-27T23:32:29.488446+00:00",
       "period_end": "2027-12-24T23:32:29.488446+00:00"
      },
      "versions": {
       "rate_version": "synthetic-v1",
       "measurement_basis": "synthetic",
       "enforcement_basis": "bounded_synthetic_service_contract_only"
      },
      "evidence": {
       "scope_entry_count": 6,
       "scope_reconciliation_count": 1,
       "scope_meter_recovery_count": 1
      },
      "uncertainty": {
       "unknown_cost": true,
       "scope_unresolved_commitment_count": 1,
       "scope_unresolved_uncertainty_count": 1,
       "scope_unrecovered_meter_failure_count": 0
      },
      "freshness": {
       "checked_at": "2026-12-24T23:32:30.737366+00:00"
      },
      "limits": {
       "zero_overshoot_guaranteed": false,
       "billing_lag_bound": null,
       "commercial_charge_verified": false
      }
     }
    },
    {
     "scope_id": "plain-usd",
     "currency": "USD",
     "period_start": "2026-11-27T23:32:29.488446+00:00",
     "period_end": "2027-12-24T23:32:29.488446+00:00",
     "classification": "metered",
     "ceiling_amount": null,
     "paused": false,
     "operator_id": null,
     "updated_at": null,
     "actual_amount": "0",
     "outstanding_amount": "0",
     "declared_commitment_amount": "0",
     "available_amount": null,
     "over_ceiling_amount": null,
     "enforced_monetary_control": false,
     "blocked_reason": "cost_control_missing",
     "operation_count": 1,
     "entry_count": 0,
     "reconciliation_count": 0,
     "meter_recovery_count": 0,
     "unresolved_commitment_count": 0,
     "unresolved_uncertainty_count": 0,
     "unrecovered_meter_failure_count": 0,
     "unknown_cost": false,
     "checked_at": "2026-12-24T23:32:30.737366+00:00",
     "result_statement": {
      "decision": "cost_control_missing",
      "observed_population": {
       "scope_operation_count": 1
      },
      "market_coverage": "not_applicable",
      "source_coverage": "not_applicable",
      "time_window": {
       "period_start": "2026-11-27T23:32:29.488446+00:00",
       "period_end": "2027-12-24T23:32:29.488446+00:00"
      },
      "versions": {
       "rate_version": "synthetic-v1",
       "measurement_basis": "synthetic",
       "enforcement_basis": "no_enforced_monetary_ceiling"
      },
      "evidence": {
       "scope_entry_count": 0,
       "scope_reconciliation_count": 0,
       "scope_meter_recovery_count": 0
      },
      "uncertainty": {
       "unknown_cost": false,
       "scope_unresolved_commitment_count": 0,
       "scope_unresolved_uncertainty_count": 0,
       "scope_unrecovered_meter_failure_count": 0
      },
      "freshness": {
       "checked_at": "2026-12-24T23:32:30.737366+00:00"
      },
      "limits": {
       "zero_overshoot_guaranteed": false,
       "billing_lag_bound": null,
       "commercial_charge_verified": false
      }
     }
    }
   ],
   "allowance_count": 2,
   "allowances_truncated": false
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.754263+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "b1913602-33f6-40d6-ba43-c97c26a82e44",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.760222+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "not_found",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "cost_operation_not_found"
  }
 },
 "taskNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "121b669f-2248-4b3a-9eb9-103fa5f8bd24",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.766915+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "not_found",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "cost_task_attribution_not_found"
  }
 },
 "scopeNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "5c606ee8-8970-49d1-a1b3-321e946cc0f7",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.772540+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "not_found",
   "phase": "request",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "cost_scope_not_found"
  }
 },
 "invalidScope": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "4d5763f0-056e-478a-9648-241e7699d248",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.772655+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "invalid_request",
   "phase": "request",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "invalid_spending_scope"
  }
 },
 "invalidCursor": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "d1f7de8e-3753-44ec-8b38-338ed172adaa",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.772728+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "error": {
   "code": "invalid_request",
   "phase": "request",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "invalid_spending_cursor"
  }
 },
 "configured": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "f1045daf-4c8a-438e-9c57-21e324109153",
  "data": {
   "status": "configured",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
   "recorded_at": "2026-12-24T23:32:30.782387+00:00"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.784608+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
  "receipt": {
   "status": "configured",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
   "recorded_at": "2026-12-24T23:32:30.782387+00:00"
  }
 },
 "duplicate": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "5276dba3-530f-4205-befd-a56bafc7adbc",
  "data": {
   "status": "duplicate",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
   "recorded_at": "2026-12-24T23:32:30.782387+00:00"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.789812+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
  "receipt": {
   "status": "duplicate",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
   "recorded_at": "2026-12-24T23:32:30.782387+00:00"
  }
 },
 "unchanged": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "73e340fa-47fe-4b7d-98a5-5dcc82a01c86",
  "data": {
   "status": "unchanged",
   "request_id": "2eac8cb6-04ed-4770-b662-d9be572308ea",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
   "recorded_at": "2026-12-24T23:32:30.801077+00:00"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.803710+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "2eac8cb6-04ed-4770-b662-d9be572308ea",
  "receipt": {
   "status": "unchanged",
   "request_id": "2eac8cb6-04ed-4770-b662-d9be572308ea",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f",
   "recorded_at": "2026-12-24T23:32:30.801077+00:00"
  }
 },
 "operatorRequired": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "751c0681-8e75-4978-acef-10387a871e11",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.803873+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "1a68101e-6a40-436d-8298-b6356aed1039",
  "error": {
   "code": "configuration_required",
   "phase": "command",
   "retry_kind": "configuration-required",
   "next_action": "configure",
   "reason": "spending_operator_required"
  }
 },
 "invalidPayload": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "7db5aab8-c4a5-425c-a86e-4bd93493138f",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.803945+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000002",
  "error": {
   "code": "invalid_request",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "invalid_spending_payload"
  }
 },
 "definitionNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "f21f5abb-289f-445b-83ee-3eaf8ba3f8bd",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.809896+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "ddee5cdd-8056-47f2-a110-fab5f984f16f",
  "error": {
   "code": "not_found",
   "phase": "command",
   "retry_kind": "same-read",
   "next_action": "retry-read",
   "reason": "cost_definition_not_found"
  }
 },
 "definitionChanged": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "4c15873e-5af5-4a83-b422-a25877d550ec",
  "data": {
   "current_digest": "576a7842a32be2ca6c81fb5c2a920f00a5795b3ee989eb39b298933435320b9f"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.815848+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "969ea8e2-e88d-4929-9a22-1b30821711cf",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "cost_definition_changed"
  }
 },
 "requestConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "0e9d1158-f2d8-41af-b5ab-1d2097ae114c",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.822333+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "new-human-request",
   "next_action": "new-request",
   "reason": "cost_scope_request_conflict"
  }
 },
 "operationsEmpty": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "3849d4c9-0d57-435e-b111-5ab61d261329",
  "data": {
   "scope": "model-usd",
   "operations": [],
   "operation_count": 0,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.830323+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "scopeConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "07e3d406-e745-4ae8-a73d-f5cdd1416447",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.844814+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "c9f666e3-39ce-4c80-9d51-755c106d2148",
  "error": {
   "code": "conflict",
   "phase": "command",
   "retry_kind": "operator-reconciliation",
   "next_action": "reconcile",
   "reason": "cost_scope_conflict"
  }
 },
 "csrfRequired": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "821dbc21-2ef0-4329-b3d9-aa3db18ef7ab",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.844947+00:00",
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
 "routerRefused": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "f00a7217-6fb0-4acd-a0ed-438473265c03",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.844998+00:00",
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
 "unavailable": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "6dc514f4-ed06-45bb-9f7e-714f90dbf498",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T23:32:30.845122+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "12091b4a-c115-42d0-900a-004c70ea4435",
  "error": {
   "code": "unavailable",
   "phase": "command",
   "retry_kind": "unknown-external-response",
   "next_action": "inspect",
   "reason": null
  }
 }
};
