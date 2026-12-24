DONE
role: implementor2
generation: none (second writer; the ticket has no generation line)
dispatch_id: S26-gapmerge
head: 5004095c (integration/pilot-roadmap-b; fast-forwarded to coord c30ef027 first; not pushed)

Outcome: the S26 contract now matches each line of reviews/S26-constraints.md, makes each gap of reviews/S26-contract-gaps.md binding, and fixes the 12 items that could not be tested. Scratch files only; no product code, tests or tools/ changed. No product question remains.

Files modified:
- .scratch/pilot-roadmap/contracts/S26-contract.md
- .scratch/pilot-roadmap/implementor/S26-plan-notes.md (new section "Gap merge" lists each change)

Counts: 22 ACs; 161 edge rows (E01–E161; E111–E155 are one row for each gap G1–G45, E156–E161 close the untestable items); 60 parity rows (P01–P60: every label, heading, field, link, empty state, status and identifier spelling of the three legacy pages); 17 existing-test entries.

Main changes:
- G18: `cost_scope_request_conflict` is an S1 code, not a COST_CODES value. The owner returns `held` with the saved claim and `apply_cost_definition` decides. COST_CODES, STORED_REASONS, CONTROVERSY_REASONS and the discovery and monitoring code maps stay unchanged. So `codes.py` and `test_h3_registry_golden.py` are no longer edited.
- G5–G9: one fetch rule. Tolerant reads extract each field in SQL (`jsonb_typeof`, `#>>`, numbers as text, `isfinite` times); Python decodes no stored JSON. SC1 compares the stored document by jsonb `=`, so damage is `cost_scope_conflict`, not a 503.
- G37: the shell canonicalizes the legacy UUID spellings. SR4 calls the task owner read, so an unknown or foreign task stays a 404. This keeps test_task_retirement.py:125 and docs/costs.md:88 true.
- G2: `spending_operator` joins the configuration digest only when true.
- G17: `admission.reason` is code-or-text, like `entries[].reason`, because a guard may store any text of 1–200 code points.
- Every untestable item is now defined: control rows C1–C10 with first match; a fixed alphabet of 21 labels; 25 named mutations; cursor format; unresolved counts; statement sources; probes; fixture manifest.

Note for the coordinator (not a question): the list of existing-test edits still has 17 entries, but one is swapped. `test_h3_registry_golden.py` is out; `test_discovery_display.py::missing_prerequisites` is in (it reads the AST of `allowance_figures` in `ledger.py`). The entries for test_costs.py, test_task_retirement.py and test_h3_registries_db.py now name more lines. Each entry names the fact that it keeps. Please confirm that S26-Q5 covers the list as it is now.
