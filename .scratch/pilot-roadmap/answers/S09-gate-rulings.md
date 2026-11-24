# S09 holdout gate round 1: rulings (orchestrator)

Source: holdout run, 3 remaining failures after holdout repairs (~/smi-h2-holdout-reserved/S09/GATE-ROUND1.md).

## G1-R64 (contract gap, AC9 cursor bullets vs row R64)
Ruling: follow row R64. When the call on the LAST dataset uses exactly the remaining bound, the stage has reached the last dataset with bound left or exactly spent: the cursor goes back to the first dataset. Run 3 then starts at D1. A call on a NON-last dataset that uses the remaining bound keeps the cursor at that dataset (unchanged).
Reason: the row is the explicit worked example of AC9; reading 1 makes a run skip D1 although bound was available.

## G1-R28 (contract gap: "one query")
Ruling: "one query" means one bounded page query with no per-task query. A second constant aggregate statement for `next_not_before` is allowed (it is part of the AC4 result). The test asserts: statement count is constant (at most 2) and does not grow with the number of queued tasks. No product change.

## G1-AC5 (product defect)
AC5: "An exception from an item call counts that item as failed" and "A detect call that raises counts as failed". `src/smi_runtime/runtime.py` ~line 402 catches only EvidenceError for `QuantitativeAlerts.detect`; a RuntimeError aborts the tick and an OSError marks the component failing. Ruling: every item call (run_one and detect only; AC5 says a maintenance stage exception is a COMPONENT exception and stays under AC7, unchanged) counts the item failed on any Exception (not BaseException), with a stable code for non-EvidenceError exceptions, and the item is not called again in this instance (volume, per AC8). Component calls keep AC7.

Correction 2026-11-24 20:35: the first version of this ruling listed maintenance stage calls as item calls. That was wrong. AC5 (contract line 62) states that a maintenance stage exception is a component exception. Maintenance behaviour is unchanged.
