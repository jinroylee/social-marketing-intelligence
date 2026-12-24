/** One recorded real response of each S1 read and of SC1, each status and each reason (S26 AC21).
 *
 * `tests/test_s26_client_values.py` made these envelopes from real PostgreSQL rows that the real producers wrote. It makes
 * them again in each run and compares each key, each list shape and each JSON type. Do not edit a value by hand.
 */
export const RECORDED = {
 "overview": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "536f7c78-11cd-456e-915c-c7a9da59696b",
  "data": {
   "definitions": [
    {
     "definition": "MODEL",
     "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
     "scope_id": "model-usd",
     "provider": "synthetic-local",
     "service": "model-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00",
     "unit": "request",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "not_configured",
     "can_configure": true,
     "allowance": null
    },
    {
     "definition": "fixture",
     "definition_digest": "a21f57d2942f008bb2681425e40d12d7d496fd2508af1f33a2f806642e15febe",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00",
     "unit": "fixture-unit",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "configured",
     "can_configure": false,
     "allowance": {
      "scope_id": "fixture-oct",
      "currency": "USD",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "classification": "metered",
      "ceiling_amount": "1",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T17:17:34.306656+00:00",
      "actual_amount": "0.25",
      "outstanding_amount": "0.25",
      "declared_commitment_amount": "0.25",
      "available_amount": "0.5",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": "cost_coverage_unavailable",
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "bounded_synthetic_service_contract_only",
      "operation_count": 3,
      "entry_count": 6,
      "reconciliation_count": 1,
      "meter_recovery_count": 1,
      "unresolved_commitment_count": 1,
      "unresolved_uncertainty_count": 1,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": true,
      "checked_at": "2026-12-24T17:17:34.764164+00:00",
      "result_statement": {
       "decision": "cost_coverage_unavailable",
       "observed_population": {
        "scope_operation_count": 3
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.764164+00:00"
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
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "unit": null,
      "rate_version": null,
      "unit_rate": null,
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T17:17:34.291199+00:00"
     },
     "allowance": {
      "scope_id": "forecast-krw",
      "currency": "KRW",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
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
      "rate_version": null,
      "measurement_basis": "synthetic",
      "enforcement_basis": "no_enforced_monetary_ceiling",
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T17:17:34.764164+00:00",
      "result_statement": {
       "decision": "not_enforced",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.764164+00:00"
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
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "unit": "fixture-unit",
      "rate_version": "synthetic-v1",
      "unit_rate": "0.125",
      "synthetic": true,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T17:17:34.298720+00:00"
     },
     "allowance": {
      "scope_id": "plain-usd",
      "currency": "USD",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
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
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "no_enforced_monetary_ceiling",
      "operation_count": 1,
      "entry_count": 0,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T17:17:34.764164+00:00",
      "result_statement": {
       "decision": "cost_control_missing",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.764164+00:00"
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
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "unit": "request",
      "rate_version": "provider-v1",
      "unit_rate": "0.001",
      "measurement_basis": "provider_reported",
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T17:17:34.281455+00:00"
     },
     "allowance": {
      "scope_id": "provider-usd",
      "currency": "USD",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "classification": "metered",
      "ceiling_amount": "5",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T17:17:34.318442+00:00",
      "actual_amount": "0.002",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": "4.998",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": null,
      "rate_version": "provider-v1",
      "measurement_basis": "provider_reported",
      "enforcement_basis": "declared_bounded_provider_contract",
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T17:17:34.764164+00:00",
      "result_statement": {
       "decision": "admission_open",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.764164+00:00"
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
  "checked_at": "2026-12-24T17:17:34.783387+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "overviewViewer": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "f3e2d0ae-d0c0-4aa4-a958-20a56d47f263",
  "data": {
   "definitions": [
    {
     "definition": "MODEL",
     "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
     "scope_id": "model-usd",
     "provider": "synthetic-local",
     "service": "model-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00",
     "unit": "request",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "not_configured",
     "can_configure": false,
     "allowance": null
    },
    {
     "definition": "fixture",
     "definition_digest": "a21f57d2942f008bb2681425e40d12d7d496fd2508af1f33a2f806642e15febe",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "classification": "metered",
     "measurement_basis": "synthetic",
     "currency": "USD",
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00",
     "unit": "fixture-unit",
     "rate_version": "synthetic-v1",
     "unit_rate": "0.125",
     "state": "configured",
     "can_configure": false,
     "allowance": {
      "scope_id": "fixture-oct",
      "currency": "USD",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "classification": "metered",
      "ceiling_amount": "1",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T17:17:34.306656+00:00",
      "actual_amount": "0.25",
      "outstanding_amount": "0.25",
      "declared_commitment_amount": "0.25",
      "available_amount": "0.5",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": "cost_coverage_unavailable",
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "bounded_synthetic_service_contract_only",
      "operation_count": 3,
      "entry_count": 6,
      "reconciliation_count": 1,
      "meter_recovery_count": 1,
      "unresolved_commitment_count": 1,
      "unresolved_uncertainty_count": 1,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": true,
      "checked_at": "2026-12-24T17:17:34.788298+00:00",
      "result_statement": {
       "decision": "cost_coverage_unavailable",
       "observed_population": {
        "scope_operation_count": 3
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.788298+00:00"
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
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "unit": null,
      "rate_version": null,
      "unit_rate": null,
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T17:17:34.291199+00:00"
     },
     "allowance": {
      "scope_id": "forecast-krw",
      "currency": "KRW",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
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
      "rate_version": null,
      "measurement_basis": "synthetic",
      "enforcement_basis": "no_enforced_monetary_ceiling",
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T17:17:34.788298+00:00",
      "result_statement": {
       "decision": "not_enforced",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.788298+00:00"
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
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "unit": "fixture-unit",
      "rate_version": "synthetic-v1",
      "unit_rate": "0.125",
      "synthetic": true,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T17:17:34.298720+00:00"
     },
     "allowance": {
      "scope_id": "plain-usd",
      "currency": "USD",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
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
      "rate_version": "synthetic-v1",
      "measurement_basis": "synthetic",
      "enforcement_basis": "no_enforced_monetary_ceiling",
      "operation_count": 1,
      "entry_count": 0,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T17:17:34.788298+00:00",
      "result_statement": {
       "decision": "cost_control_missing",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.788298+00:00"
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
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "unit": "request",
      "rate_version": "provider-v1",
      "unit_rate": "0.001",
      "measurement_basis": "provider_reported",
      "synthetic": false,
      "operator_id": "task-marketer",
      "configured_at": "2026-12-24T17:17:34.281455+00:00"
     },
     "allowance": {
      "scope_id": "provider-usd",
      "currency": "USD",
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00",
      "classification": "metered",
      "ceiling_amount": "5",
      "paused": false,
      "operator_id": "task-marketer",
      "updated_at": "2026-12-24T17:17:34.318442+00:00",
      "actual_amount": "0.002",
      "outstanding_amount": "0",
      "declared_commitment_amount": "0",
      "available_amount": "4.998",
      "over_ceiling_amount": "0",
      "enforced_monetary_control": true,
      "blocked_reason": null,
      "rate_version": "provider-v1",
      "measurement_basis": "provider_reported",
      "enforcement_basis": "declared_bounded_provider_contract",
      "operation_count": 1,
      "entry_count": 1,
      "reconciliation_count": 0,
      "meter_recovery_count": 0,
      "unresolved_commitment_count": 0,
      "unresolved_uncertainty_count": 0,
      "unrecovered_meter_failure_count": 0,
      "unknown_cost": false,
      "checked_at": "2026-12-24T17:17:34.788298+00:00",
      "result_statement": {
       "decision": "admission_open",
       "observed_population": {
        "scope_operation_count": 1
       },
       "market_coverage": "not_applicable",
       "source_coverage": "not_applicable",
       "time_window": {
        "period_start": "2026-11-27T17:17:33.578311+00:00",
        "period_end": "2027-12-24T17:17:33.578311+00:00"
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
        "checked_at": "2026-12-24T17:17:34.788298+00:00"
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
  "checked_at": "2026-12-24T17:17:34.809341+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationsFirst": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "2dcfda95-5b73-47d3-9faf-b2bc896cb048",
  "data": {
   "scope": null,
   "operations": [
    {
     "operation_id": "feb7ee2f-f00d-4b99-8265-01c32b49a302",
     "scope_id": "plain-usd",
     "provider": "synthetic-local",
     "service": "plain-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6",
     "attempt_id": "14765d04-a8d8-4a31-bdb0-0ed280bfa424",
     "created_at": "2026-12-24T17:17:34.725621+00:00",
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
     "operation_id": "30c1f17c-f6ae-4894-bc1a-be061c990ca0",
     "scope_id": "forecast-krw",
     "provider": "synthetic-local",
     "service": "planning",
     "currency": "KRW",
     "method": "planning-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T17:17:34.663960+00:00",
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
   "next_cursor": "WyIxNzk4MTMyNjU0NjYzOTYwIiwiMzBjMWYxN2MtZjZhZS00ODk0LWJjMWEtYmUwNjFjOTkwY2EwIl0"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:34.835065+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationsNext": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "468c4638-3f63-420f-a598-a754c0b5866e",
  "data": {
   "scope": null,
   "operations": [
    {
     "operation_id": "227deaeb-3989-4986-a348-ba2941916fe0",
     "scope_id": "provider-usd",
     "provider": "openai",
     "service": "responses",
     "currency": "USD",
     "method": "responses-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T17:17:34.617167+00:00",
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
     "operation_id": "af77356f-c4cf-4268-8eb8-b2c79c0b7fb3",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-plan-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T17:17:34.532006+00:00",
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
   "next_cursor": "WyIxNzk4MTMyNjU0NTMyMDA2IiwiYWY3NzM1NmYtYzRjZi00MjY4LThlYjgtYjJjNzljMGI3ZmIzIl0"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:34.871031+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationsScope": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "95f3fec3-1010-4be3-860f-adca595e06cf",
  "data": {
   "scope": "fixture-oct",
   "operations": [
    {
     "operation_id": "af77356f-c4cf-4268-8eb8-b2c79c0b7fb3",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-plan-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T17:17:34.532006+00:00",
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
     "operation_id": "b3f3441d-bfb6-4e53-9fe2-6ddc6cee958b",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": null,
     "attempt_id": null,
     "created_at": "2026-12-24T17:17:34.402338+00:00",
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
     "operation_id": "b85b007f-982c-420a-be6d-e03a81ab1901",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6",
     "attempt_id": "14765d04-a8d8-4a31-bdb0-0ed280bfa424",
     "created_at": "2026-12-24T17:17:34.347409+00:00",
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
  "checked_at": "2026-12-24T17:17:34.896538+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationSettled": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "2a9324f5-abec-4173-8397-bce060f32a96",
  "data": {
   "operation_id": "b85b007f-982c-420a-be6d-e03a81ab1901",
   "workspace_id": "local",
   "request_id": "settled",
   "scope": {
    "scope_id": "fixture-oct",
    "provider": "synthetic-local",
    "service": "fixture-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T17:17:34.273650+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-read-v1",
   "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6",
   "attempt_id": "14765d04-a8d8-4a31-bdb0-0ed280bfa424",
   "created_at": "2026-12-24T17:17:34.347409+00:00",
   "entries": [
    {
     "measurement_id": "admission:b85b007f-982c-420a-be6d-e03a81ab1901",
     "kind": "usage",
     "units": "1",
     "unit": "fixture-unit",
     "unit_rate": "0.125",
     "rate_version": "synthetic-v1",
     "amount": "0.125",
     "measured_at": "2026-12-24T17:17:33.578311+00:00",
     "provenance": "bounded-synthetic-adapter-v1",
     "synthetic": true,
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T17:17:34.388373+00:00"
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
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "classification": "metered",
    "ceiling_amount": "1",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T17:17:34.306656+00:00",
    "actual_amount": "0.25",
    "outstanding_amount": "0.25",
    "declared_commitment_amount": "0.25",
    "available_amount": "0.5",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": "cost_coverage_unavailable",
    "rate_version": "synthetic-v1",
    "measurement_basis": "synthetic",
    "enforcement_basis": "bounded_synthetic_service_contract_only",
    "operation_count": 3,
    "entry_count": 6,
    "reconciliation_count": 1,
    "meter_recovery_count": 1,
    "unresolved_commitment_count": 1,
    "unresolved_uncertainty_count": 1,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": true,
    "checked_at": "2026-12-24T17:17:34.901710+00:00",
    "result_statement": {
     "decision": "cost_coverage_unavailable",
     "observed_population": {
      "scope_operation_count": 3
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00"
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
      "checked_at": "2026-12-24T17:17:34.901710+00:00"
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00"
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
     "checked_at": "2026-12-24T17:17:34.901710+00:00"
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
  "checked_at": "2026-12-24T17:17:34.913310+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationReconciled": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "0ce82e4f-b9a2-4dbc-94f3-fa4cabec5303",
  "data": {
   "operation_id": "b3f3441d-bfb6-4e53-9fe2-6ddc6cee958b",
   "workspace_id": "local",
   "request_id": "violated",
   "scope": {
    "scope_id": "fixture-oct",
    "provider": "synthetic-local",
    "service": "fixture-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T17:17:34.273650+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-read-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T17:17:34.402338+00:00",
   "entries": [
    {
     "measurement_id": "admission-meter:b3f3441d-bfb6-4e53-9fe2-6ddc6cee958b",
     "kind": "meter_failure",
     "measured_at": "2026-12-24T17:17:33.578311+00:00",
     "provenance": "bounded-synthetic-adapter-v1",
     "reason": "synthetic_service_bound_violated",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T17:17:34.438211+00:00"
    },
    {
     "measurement_id": "bill-violated",
     "kind": "usage",
     "units": "1",
     "unit": "fixture-unit",
     "unit_rate": "0.125",
     "rate_version": "synthetic-v1",
     "amount": "0.125",
     "measured_at": "2026-12-16T17:17:33.578311+00:00",
     "provenance": "simulated-final-meter-v1",
     "synthetic": true,
     "recorder": {
      "actor_id": "task-marketer",
      "kind": "human"
     },
     "recorded_at": "2026-12-24T17:17:34.494789+00:00"
    }
   ],
   "reconciliations": [
    {
     "reconciliation_id": "final-violated",
     "measurement_id": "bill-violated",
     "settle_admission": true,
     "commitment_ids": [],
     "uncertainty_ids": [
      "admission-meter:b3f3441d-bfb6-4e53-9fe2-6ddc6cee958b"
     ],
     "evidence_id": "simulated-final-report-1",
     "outcome": "succeeded",
     "reconciled_at": "2026-12-31T17:17:33.578311+00:00",
     "provenance": "simulated-final-meter-v1",
     "operator": {
      "actor_id": "task-marketer",
      "kind": "human"
     },
     "recorded_at": "2026-12-24T17:17:34.494789+00:00"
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
      "admission-meter:b3f3441d-bfb6-4e53-9fe2-6ddc6cee958b"
     ],
     "recovered_at": "2027-01-01T17:17:33.578311+00:00",
     "provenance": "simulated-health-check-v1",
     "evidence_id": "simulated-health-report-1",
     "operator": {
      "actor_id": "task-marketer",
      "kind": "human"
     },
     "recorded_at": "2026-12-24T17:17:34.521706+00:00"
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
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "classification": "metered",
    "ceiling_amount": "1",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T17:17:34.306656+00:00",
    "actual_amount": "0.25",
    "outstanding_amount": "0.25",
    "declared_commitment_amount": "0.25",
    "available_amount": "0.5",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": "cost_coverage_unavailable",
    "rate_version": "synthetic-v1",
    "measurement_basis": "synthetic",
    "enforcement_basis": "bounded_synthetic_service_contract_only",
    "operation_count": 3,
    "entry_count": 6,
    "reconciliation_count": 1,
    "meter_recovery_count": 1,
    "unresolved_commitment_count": 1,
    "unresolved_uncertainty_count": 1,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": true,
    "checked_at": "2026-12-24T17:17:34.918426+00:00",
    "result_statement": {
     "decision": "cost_coverage_unavailable",
     "observed_population": {
      "scope_operation_count": 3
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00"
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
      "checked_at": "2026-12-24T17:17:34.918426+00:00"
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00"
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
     "checked_at": "2026-12-24T17:17:34.918426+00:00"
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
  "checked_at": "2026-12-24T17:17:34.928917+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationDeclared": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "224e476b-c878-4615-97b2-f18f20adca57",
  "data": {
   "operation_id": "af77356f-c4cf-4268-8eb8-b2c79c0b7fb3",
   "workspace_id": "local",
   "request_id": "declared",
   "scope": {
    "scope_id": "fixture-oct",
    "provider": "synthetic-local",
    "service": "fixture-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T17:17:34.273650+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-plan-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T17:17:34.532006+00:00",
   "entries": [
    {
     "measurement_id": "commitment-1",
     "kind": "commitment",
     "measured_at": "2026-12-16T17:17:33.578311+00:00",
     "provenance": "simulated-order-v1",
     "amount": "0.25",
     "currency": "USD",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T17:17:34.566900+00:00"
    },
    {
     "measurement_id": "forecast-1",
     "kind": "forecast",
     "measured_at": "2026-12-16T17:17:33.578311+00:00",
     "provenance": "simulated-plan-v1",
     "amount": "0.5",
     "currency": "USD",
     "assumptions": "two requests",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T17:17:34.587799+00:00"
    },
    {
     "measurement_id": "unknown-1",
     "kind": "unknown",
     "measured_at": "2026-12-16T17:17:33.578311+00:00",
     "provenance": "simulated-counter-v1",
     "reason": "counter_unavailable",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T17:17:34.608146+00:00"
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
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "classification": "metered",
    "ceiling_amount": "1",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T17:17:34.306656+00:00",
    "actual_amount": "0.25",
    "outstanding_amount": "0.25",
    "declared_commitment_amount": "0.25",
    "available_amount": "0.5",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": "cost_coverage_unavailable",
    "rate_version": "synthetic-v1",
    "measurement_basis": "synthetic",
    "enforcement_basis": "bounded_synthetic_service_contract_only",
    "operation_count": 3,
    "entry_count": 6,
    "reconciliation_count": 1,
    "meter_recovery_count": 1,
    "unresolved_commitment_count": 1,
    "unresolved_uncertainty_count": 1,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": true,
    "checked_at": "2026-12-24T17:17:34.933823+00:00",
    "result_statement": {
     "decision": "cost_coverage_unavailable",
     "observed_population": {
      "scope_operation_count": 3
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00"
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
      "checked_at": "2026-12-24T17:17:34.933823+00:00"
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00"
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
     "checked_at": "2026-12-24T17:17:34.933823+00:00"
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
  "checked_at": "2026-12-24T17:17:34.944539+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationProvider": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "bfa68219-1a5e-4ec1-940c-bd2a7b7886cc",
  "data": {
   "operation_id": "227deaeb-3989-4986-a348-ba2941916fe0",
   "workspace_id": "local",
   "request_id": "provider",
   "scope": {
    "scope_id": "provider-usd",
    "provider": "openai",
    "service": "responses",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "unit": "request",
    "rate_version": "provider-v1",
    "unit_rate": "0.001",
    "measurement_basis": "provider_reported",
    "synthetic": false,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T17:17:34.281455+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "responses-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T17:17:34.617167+00:00",
   "entries": [
    {
     "measurement_id": "admission:227deaeb-3989-4986-a348-ba2941916fe0",
     "kind": "usage",
     "units": "2",
     "unit": "request",
     "unit_rate": "0.001",
     "rate_version": "provider-v1",
     "amount": "0.002",
     "measured_at": "2026-12-24T17:17:33.578311+00:00",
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
     "recorded_at": "2026-12-24T17:17:34.651092+00:00"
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
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "classification": "metered",
    "ceiling_amount": "5",
    "paused": false,
    "operator_id": "task-marketer",
    "updated_at": "2026-12-24T17:17:34.318442+00:00",
    "actual_amount": "0.002",
    "outstanding_amount": "0",
    "declared_commitment_amount": "0",
    "available_amount": "4.998",
    "over_ceiling_amount": "0",
    "enforced_monetary_control": true,
    "blocked_reason": null,
    "rate_version": "provider-v1",
    "measurement_basis": "provider_reported",
    "enforcement_basis": "declared_bounded_provider_contract",
    "operation_count": 1,
    "entry_count": 1,
    "reconciliation_count": 0,
    "meter_recovery_count": 0,
    "unresolved_commitment_count": 0,
    "unresolved_uncertainty_count": 0,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": false,
    "checked_at": "2026-12-24T17:17:34.949596+00:00",
    "result_statement": {
     "decision": "admission_open",
     "observed_population": {
      "scope_operation_count": 1
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00"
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
      "checked_at": "2026-12-24T17:17:34.949596+00:00"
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00"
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
     "checked_at": "2026-12-24T17:17:34.949596+00:00"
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
  "checked_at": "2026-12-24T17:17:34.960144+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationForecast": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "8c746df3-f7cd-496a-b4e7-cfca886bd81d",
  "data": {
   "operation_id": "30c1f17c-f6ae-4894-bc1a-be061c990ca0",
   "workspace_id": "local",
   "request_id": "forecast",
   "scope": {
    "scope_id": "forecast-krw",
    "provider": "synthetic-local",
    "service": "planning",
    "classification": "forecast_only",
    "currency": "KRW",
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "unit": null,
    "rate_version": null,
    "unit_rate": null,
    "synthetic": false,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T17:17:34.291199+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "planning-v1",
   "task_id": null,
   "attempt_id": null,
   "created_at": "2026-12-24T17:17:34.663960+00:00",
   "entries": [
    {
     "measurement_id": "forecast-krw-1",
     "kind": "forecast",
     "measured_at": "2026-12-16T17:17:33.578311+00:00",
     "provenance": "simulated-plan-v1",
     "amount": "12000",
     "currency": "KRW",
     "assumptions": "monthly estimate",
     "recorder": {
      "actor_id": "offline-task-worker",
      "kind": "automation"
     },
     "recorded_at": "2026-12-24T17:17:34.699539+00:00"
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
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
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
    "rate_version": null,
    "measurement_basis": "synthetic",
    "enforcement_basis": "no_enforced_monetary_ceiling",
    "operation_count": 1,
    "entry_count": 1,
    "reconciliation_count": 0,
    "meter_recovery_count": 0,
    "unresolved_commitment_count": 0,
    "unresolved_uncertainty_count": 0,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": false,
    "checked_at": "2026-12-24T17:17:34.965566+00:00",
    "result_statement": {
     "decision": "not_enforced",
     "observed_population": {
      "scope_operation_count": 1
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00"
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
      "checked_at": "2026-12-24T17:17:34.965566+00:00"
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00"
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
     "checked_at": "2026-12-24T17:17:34.965566+00:00"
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
  "checked_at": "2026-12-24T17:17:34.976180+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationRefused": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "3abe196f-afbc-49d3-a194-0ccf1021cc5c",
  "data": {
   "operation_id": "feb7ee2f-f00d-4b99-8265-01c32b49a302",
   "workspace_id": "local",
   "request_id": "refused",
   "scope": {
    "scope_id": "plain-usd",
    "provider": "synthetic-local",
    "service": "plain-meter",
    "classification": "metered",
    "currency": "USD",
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
    "unit": "fixture-unit",
    "rate_version": "synthetic-v1",
    "unit_rate": "0.125",
    "synthetic": true,
    "operator_id": "task-marketer",
    "configured_at": "2026-12-24T17:17:34.298720+00:00"
   },
   "actor": {
    "actor_id": "offline-task-worker",
    "kind": "automation"
   },
   "method": "fixture-read-v1",
   "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6",
   "attempt_id": "14765d04-a8d8-4a31-bdb0-0ed280bfa424",
   "created_at": "2026-12-24T17:17:34.725621+00:00",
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
    "period_start": "2026-11-27T17:17:33.578311+00:00",
    "period_end": "2027-12-24T17:17:33.578311+00:00",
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
    "rate_version": "synthetic-v1",
    "measurement_basis": "synthetic",
    "enforcement_basis": "no_enforced_monetary_ceiling",
    "operation_count": 1,
    "entry_count": 0,
    "reconciliation_count": 0,
    "meter_recovery_count": 0,
    "unresolved_commitment_count": 0,
    "unresolved_uncertainty_count": 0,
    "unrecovered_meter_failure_count": 0,
    "unknown_cost": false,
    "checked_at": "2026-12-24T17:17:34.980912+00:00",
    "result_statement": {
     "decision": "cost_control_missing",
     "observed_population": {
      "scope_operation_count": 1
     },
     "market_coverage": "not_applicable",
     "source_coverage": "not_applicable",
     "time_window": {
      "period_start": "2026-11-27T17:17:33.578311+00:00",
      "period_end": "2027-12-24T17:17:33.578311+00:00"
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
      "checked_at": "2026-12-24T17:17:34.980912+00:00"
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00"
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
     "checked_at": "2026-12-24T17:17:34.980912+00:00"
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
    "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6"
   }
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:34.990540+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "task": {
  "api_version": 1,
  "kind": "read",
  "correlation_id": "625d96f6-cc73-4a8d-b90f-899587929139",
  "data": {
   "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6",
   "operations": [
    {
     "operation_id": "feb7ee2f-f00d-4b99-8265-01c32b49a302",
     "scope_id": "plain-usd",
     "provider": "synthetic-local",
     "service": "plain-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6",
     "attempt_id": "14765d04-a8d8-4a31-bdb0-0ed280bfa424",
     "created_at": "2026-12-24T17:17:34.725621+00:00",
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
     "operation_id": "b85b007f-982c-420a-be6d-e03a81ab1901",
     "scope_id": "fixture-oct",
     "provider": "synthetic-local",
     "service": "fixture-meter",
     "currency": "USD",
     "method": "fixture-read-v1",
     "actor_kind": "automation",
     "task_id": "992e8a91-4a1b-4feb-b09d-836ff45b01d6",
     "attempt_id": "14765d04-a8d8-4a31-bdb0-0ed280bfa424",
     "created_at": "2026-12-24T17:17:34.347409+00:00",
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00",
     "classification": "metered",
     "ceiling_amount": "1",
     "paused": false,
     "operator_id": "task-marketer",
     "updated_at": "2026-12-24T17:17:34.306656+00:00",
     "actual_amount": "0.25",
     "outstanding_amount": "0.25",
     "declared_commitment_amount": "0.25",
     "available_amount": "0.5",
     "over_ceiling_amount": "0",
     "enforced_monetary_control": true,
     "blocked_reason": "cost_coverage_unavailable",
     "rate_version": "synthetic-v1",
     "measurement_basis": "synthetic",
     "enforcement_basis": "bounded_synthetic_service_contract_only",
     "operation_count": 3,
     "entry_count": 6,
     "reconciliation_count": 1,
     "meter_recovery_count": 1,
     "unresolved_commitment_count": 1,
     "unresolved_uncertainty_count": 1,
     "unrecovered_meter_failure_count": 0,
     "unknown_cost": true,
     "checked_at": "2026-12-24T17:17:35.013026+00:00",
     "result_statement": {
      "decision": "cost_coverage_unavailable",
      "observed_population": {
       "scope_operation_count": 3
      },
      "market_coverage": "not_applicable",
      "source_coverage": "not_applicable",
      "time_window": {
       "period_start": "2026-11-27T17:17:33.578311+00:00",
       "period_end": "2027-12-24T17:17:33.578311+00:00"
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
       "checked_at": "2026-12-24T17:17:35.013026+00:00"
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
     "period_start": "2026-11-27T17:17:33.578311+00:00",
     "period_end": "2027-12-24T17:17:33.578311+00:00",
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
     "rate_version": "synthetic-v1",
     "measurement_basis": "synthetic",
     "enforcement_basis": "no_enforced_monetary_ceiling",
     "operation_count": 1,
     "entry_count": 0,
     "reconciliation_count": 0,
     "meter_recovery_count": 0,
     "unresolved_commitment_count": 0,
     "unresolved_uncertainty_count": 0,
     "unrecovered_meter_failure_count": 0,
     "unknown_cost": false,
     "checked_at": "2026-12-24T17:17:35.013026+00:00",
     "result_statement": {
      "decision": "cost_control_missing",
      "observed_population": {
       "scope_operation_count": 1
      },
      "market_coverage": "not_applicable",
      "source_coverage": "not_applicable",
      "time_window": {
       "period_start": "2026-11-27T17:17:33.578311+00:00",
       "period_end": "2027-12-24T17:17:33.578311+00:00"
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
       "checked_at": "2026-12-24T17:17:35.013026+00:00"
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
  "checked_at": "2026-12-24T17:17:35.032739+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "operationNotFound": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "a6e718b5-d3a0-49c5-9b40-5ffe4ffa833a",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.040895+00:00",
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
  "correlation_id": "917f8d30-994f-431b-8fb1-7db8d868b4ab",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.047875+00:00",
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
  "correlation_id": "f9503c34-f7e5-4364-9abd-59bdfb6853c4",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.056140+00:00",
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
  "correlation_id": "cc886eb0-8bc4-4502-b234-9371c0742af9",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.056281+00:00",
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
  "correlation_id": "f10bddaf-ac56-4d31-b3cd-00fc096e8012",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.056352+00:00",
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
  "correlation_id": "76e88f9e-6245-4bc1-a1a1-8cf5028e9470",
  "data": {
   "status": "configured",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
   "recorded_at": "2026-12-24T17:17:35.068411+00:00"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.071586+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
  "receipt": {
   "status": "configured",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
   "recorded_at": "2026-12-24T17:17:35.068411+00:00"
  }
 },
 "duplicate": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "b08481f2-0871-44ac-9bdb-a0a9198337d6",
  "data": {
   "status": "duplicate",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
   "recorded_at": "2026-12-24T17:17:35.068411+00:00"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.078221+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
  "receipt": {
   "status": "duplicate",
   "request_id": "a6c3e8f0-5c1b-4d2a-9e7f-000000000001",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
   "recorded_at": "2026-12-24T17:17:35.068411+00:00"
  }
 },
 "unchanged": {
  "api_version": 1,
  "kind": "command",
  "correlation_id": "abd7e981-908d-494c-bc62-0b2a5dbbf690",
  "data": {
   "status": "unchanged",
   "request_id": "e0262ed4-0555-482c-b026-5196c854588d",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
   "recorded_at": "2026-12-24T17:17:35.089261+00:00"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.093114+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "e0262ed4-0555-482c-b026-5196c854588d",
  "receipt": {
   "status": "unchanged",
   "request_id": "e0262ed4-0555-482c-b026-5196c854588d",
   "definition": "MODEL",
   "scope_id": "model-usd",
   "definition_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350",
   "recorded_at": "2026-12-24T17:17:35.089261+00:00"
  }
 },
 "operatorRequired": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "5be1c735-2421-4cdf-8bd2-14e615c87e47",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.093294+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "638878e7-6da8-4b2e-9dfe-3e2fe7c8da6d",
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
  "correlation_id": "ca4c8af9-b3c7-41ae-acb3-a5893de92ac5",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.093366+00:00",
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
  "correlation_id": "d7777be3-8b79-49ef-8b9b-aa02b1524328",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.101893+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "f528feaf-9f30-4dda-864f-99ca3a5f53ca",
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
  "correlation_id": "0a0c4226-b7e6-4a64-a5f6-783531debc23",
  "data": {
   "current_digest": "52c604862593638b0ddd8e69638e90f2598d89fb43bf5b4a6824b40c6271e350"
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.108725+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "1f76ad23-42ca-4b7d-b92b-5a10a9fbe287",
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
  "correlation_id": "cf4ba821-8e22-48e4-a39e-d344b901fd68",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.116281+00:00",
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
  "correlation_id": "3fb6a7d6-c767-43d2-a94f-919eb2334b2b",
  "data": {
   "scope": "model-usd",
   "operations": [],
   "operation_count": 0,
   "next_cursor": null
  },
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.126460+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free"
 },
 "scopeConflict": {
  "api_version": 1,
  "kind": "error",
  "correlation_id": "fdef7b3d-4045-4782-9860-a813cd277ae1",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.142712+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "3bf18775-c907-454c-bd90-363ec145d0da",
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
  "correlation_id": "9f5779f9-986c-4564-a246-1f3eb6ac781f",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.142852+00:00",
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
  "correlation_id": "f3b581e9-ff28-41ba-90ed-f9ce6d3ce42a",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.142904+00:00",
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
  "correlation_id": "58057eab-2f63-4b7c-b409-427df3847a14",
  "data": {},
  "allowed_actions": [],
  "checked_at": "2026-12-24T17:17:35.143023+00:00",
  "frontier": null,
  "display_valid_until": null,
  "content_state": "source_free",
  "request_id": "9446e635-3db5-4e62-8633-f2c5ee7e720b",
  "error": {
   "code": "unavailable",
   "phase": "command",
   "retry_kind": "unknown-external-response",
   "next_action": "inspect",
   "reason": null
  }
 }
};
