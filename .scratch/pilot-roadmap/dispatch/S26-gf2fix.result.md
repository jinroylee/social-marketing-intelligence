QUESTION
role: implementor2
dispatch_id: S26-gf2fix
head: 6bc6f8af (integration/pilot-roadmap-b, worktree /Users/makinarocks/smi-b; fast-forwarded to coord/pilot-roadmap 4d927e5b at the start; not pushed)
report: .scratch/pilot-roadmap/implementor/S26-gf2-report.md

Outcome: items 2, 4, 5, 6 and S26-GF4 are done (failing tests first in 1e5054d9, fixes in 9670c52d, E164 test 43620490, contract/notes/report 6bc6f8af). Items 1 and 3 are not done: each needs an owner choice, because each fix makes an existing test fail or breaks contract I10.

Done:
- Item 2 (AC6, E33): src/smi_costs/ledger.py allowance_figures: blocked reason UNREADABLE when the resolved IDs or the open commitments are UNREADABLE (any classification).
- Item 4 (AC15): catalogs.mjs spending.costCode.* -> spending.code.* (62 EN + 62 KO keys; spending.* key count 768 unchanged); spending-display.mjs map name `code`; tests/test_s26_client_display.py:139 map key.
- Item 5 (G17): spending-display.mjs `export const GUARD_REASONS = SPENDING_MAPS.guardReason`.
- Item 6 (S26-GF3, E163): reply.CappedList takes a path from the top of data for its count and flag (key form unchanged for all other reads); SR3 SHAPES declares each `unresolved` list with `unresolved_counts`/`unresolved_truncated`. The object never becomes the marker.
- Contract: AC4 sentence (GF3), E59 sentence (GF4), rows E163, E164 (164 edge rows). Notes: S26-plan-notes.md "Gate fix 2". AGENTS: src/smi_review/AGENTS.md (CappedList path form, SR3 unresolved lists).

Checks: new/touched Python tests 82 passed (test_s26_client_display, test_s26_rules, test_s26_reads, test_s26_client_values, test_s26_gf2, test_decisions_reply_budget; test_s26_damage 106-run with gf2 also passed); spending client tests 47/47; model checker default 7,072 states, exhausted, 0 violations; Node stage 718/718; check_client 3,710 keys; ruff src tests tools pass; mypy on the 3 changed src files pass; check_docs pass; import contracts 11 kept.

QUESTION 1 (item 1, AC7/AC9: `apply_cost_definition` in configuration/operator.py).
Measured: with SC1 importing the function from configuration.operator (even inside the function), lint-imports gives "I10 ReviewApp imports no configuration parser or CLI adapters BROKEN": smi_review.app -> smi_review.spending_reads -> smi_review.configuration.operator -> configuration.entrypoints and configuration.settings. A module-level import also makes a run-time cycle (configuration/__init__ -> composition -> ..app). Options:
 (a) RECOMMENDED: contract amendment, no product change. AC7 and AC9 name `smi_review/spending_scopes.py` as the home of `apply_cost_definition` and `CostDefinitionRefusal` (operator.py imports them for the CLI); the AC9 scan excludes `configuration/operator.py` and `spending_scopes.py` (tests/test_s26_rules.py:35 TRUSTED_PATHS already holds both). I10 holds by structure.
 (b) Injection: the function moves to operator.py; ReviewApp gets a new argument (for example `scope_selection`), compose passes operator.apply_cost_definition through a call-time import (operator imports composition at module level); without it SC1 answers 503. Existing-test edits needed: tests/s26_support.py:43 (pass the function to ReviewApp), tests/test_s26_client_values.py:78 (monkeypatch the app attribute in place of spending_reads.apply_cost_definition), tests/test_s26_client_display.py:125 (read operator.py), tests/test_s26_rules.py:35 (TRUSTED_PATHS). Hidden tests that build ReviewApp directly also need the argument.
 (c) Split operator.py so it imports no parser (OperatorArgumentParser, add_commands, run move to a new module; smi_ingestion/cli.py:27 changes), and SC1 imports operator.py at call time. The ReviewApp process still loads configuration/__init__ (settings, composition) at run time, so I10 holds for the linter but not in its intent. Not recommended.

QUESTION 2 (item 3, AC12: drop `rate_version`, `measurement_basis`, `enforcement_basis` from the allowance view).
The product change is small (store._scope_view passes the versions to ledger.scope_statement; operation_statement takes measurement_basis from the allowance statement; the three leaves leave the ALLOWANCE display schema). It makes existing tests fail:
 - tests/test_s26_rules.py:230-231 (test_e142_each_statement_value_equals_the_field_its_key_names) asserts `statement['versions'] == {view['rate_version'], view['measurement_basis'], view['enforcement_basis']}` (KeyError).
 - tests/client/spending-values.mjs (the recording that tests/test_s26_client_values.py compares by keys) holds the three keys in each allowance.
Note: after the change, AC12 "each statement value equals the field of the same body that its key names" has no field of the allowance view for `versions.*`.
Options:
 (a) RECOMMENDED: approve the change and these edits: test_e142 lines 230-231 compare `versions` with the SR1 row `configuration` (`rate_version`; `measurement_basis`, or `synthetic` when the stored document has no such key) and `versions.enforcement_basis` with `ledger.enforcement_basis(configuration, view['enforced_monetary_control'])`; regenerate spending-values.mjs through tests/test_s26_client_values.py (keys only change); AC12 gets the sentence that `versions` names the scope configuration. No assertion becomes weaker.
 (b) Keep the three keys and amend AC12 to list them (contract only; reverses the S26-GF5 line for this point).
