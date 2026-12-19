# S16-r1fix summary

- C1: The settings form resolves "load current" and "keep mine" against the newest applied DR1 read. A rejected older read changes no form value and starts no command. The checker no longer exempts recovery reads. It checks that a rejected read cannot change the result.
- C2: A current document above 262,144 encoded bytes is unreadable state. DC1, DC2 (both directions), DC3 and the runtime tick refuse with `schedule_state_unreadable` and write nothing. The trusted Python `configure` is the recovery path.
- C3: DR1, DR2 and the owner reads show `route_authority` only when its mode is `live`. Every other non-null value reads as the unreadable value.
- C4: DC3 and the runtime tick refuse with `schedule_state_unreadable` when the schedule head names a version with no row.
- C5: `docs/local-review.md`: DC3 returns only `acknowledged`, its request ID is required and not stored, and the replay sentence names DC1 and DC2.
- C6: One allowance rule (1 to 100,000) serves the document and the allowance fallback. A stored cap outside it reads as unreadable in `limit` and `remaining`.
- C7: `src/smi_runtime/AGENTS.md` names `RuntimeStore.instance_count()` as a separate read (protected file).
- The collected damage-test cases catch a closed tuple of failure kinds instead of `BaseException`.
- Evidence:
  - Full managed pytest: 6,820 passed at `7ecf4df3`.
  - Node: 331 passed.
  - Record at `d315d9f9`: exit 1 at the guard with PROTECTED_CHANGE 7, ASSERTION_CHANGE 24 and TEST_CHANGE 5.
- Report: `.scratch/pilot-roadmap/implementor/S16-r1fix-report.md`.
