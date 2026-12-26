# S24 gap cards (product decisions). Decide each. Short rules in ASD-STE100.
Ticket S24: "Detect provisional semantic shifts with a comparable baseline". Baseline-aware semantic coding with one model call, an independent deterministic validator and a provisional label. Decided already (do not reopen): S24-Q1 to S24-Q15 of reviews/S24-constraints.md (five codes; resolved posts only as the denominator; both directions; one blind call; offsets and exact quote, quote not stored; language mix; validator always runs; saturated window not assessable; no baseline gives a snapshot; no runtime component; kind semantic_shift in IR1, IR2, IC1; only definition_unconfigured as new M1 reason; history point only for the detection window). Answer each card with the letter and one line of reason; say if you want another option.

## S24-G2 — Does the limit on unresolved posts count `ambiguous`?
Options: (a) `ambiguous` + `unresolved` (the contract); (b) `unresolved` only (the constraint words); (c) two limits.
Recommendation: (a). The screen shows both counts (S24-Q2). Put the words "ambiguous and unresolved" in the definition field text, the method document, `docs/monitoring.md` and the catalogs, and amend the constraint wording in the contract.

## S24-G3 — What does "adds only `semantic_shift_definition_unconfigured`" count?
Options: (a) new M1 reasons only; (b) all new codes of any registry.
Recommendation: (a). The contract adds the shift codes as an owner registry (`shift/codes.py`). List the owner sets by name (see section 3, AC15) and keep M1 reasons at one new code.

## S24-G7 — Which check owns a type error and which owns a null mismatch?
Options: (a) `bounds` for a non-integer, non-null type of `start`, `end` and for a non-string `quote`; `spans` for each null or non-null mismatch with the code; (b) `bounds` for each mismatch.
Recommendation: (a). It keeps E29 (`true` gives bounds; a span on `neutral` gives spans). Add the rows of G7.

## S24-G13 — Does the contract fix a sizing rule for the answer of 40 items?
Options: (a) the instructions ask for the shortest sufficient quote, the docs state the minimum route output bound, and an oversize answer is a `meter_failure` as installed; (b) lower the span bound from 300 to a small number; (c) split the call.
Recommendation: (a). The spec fixes one call (S24-Q4) and the span rule (S24-Q5). Add the two rows of G13 to the table and a line in `docs/costs.md`.

## S24-G16 — What does the pilot do when the composed transport is `FixtureResponsesTransport`?
Options: (a) as the controversy method: MR2 offers the action and each submit ends `transport_uncertain` (held liability); (b) make `model_ready` false for a transport that cannot answer the schema; (c) teach the fixture transport the schema.
Recommendation: (a). Option (c) would simulate semantic coding, which `simulation.py` says it must not do. State (a) in the contract, `docs/monitoring.md` and the readiness text (`unsupported_capabilities` already lists `semantic_detection`).

## S24-G20 — Are `0000123` and `123` one post?
Options: (a) two posts (string identity, as the installed owners); (b) one post by integer value.
Recommendation: (a). State it in `shift/AGENTS.md` and add the row.

## S24-G21 — Which predicate decides a damaged window?
Options: (a) `window_readable(recorded_window(...))` (installed controversy); (b) `window_damaged` over a snapshot (S22: also checks the captures and the policy).
Recommendation: (b) for `assess` (new claim) and for MR8 `usable`, so that MC8, MR8, IC1 and IR2 agree. Keep the installed rule for the controversy owner. Add `configuration.query` as a string and `acquisition.synthetic` as a boolean to the rows.
