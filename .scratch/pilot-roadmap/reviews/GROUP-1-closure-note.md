# Closure note: S28, M2, L1 and D1 (2026-12-30)

- Rule: one full recorded check for the group (`reviews/GROUP-1-test-rule.md`, approved by the owner on 2026-12-29). This one record is the record of all four tickets. The rule ends with this group.
- Green record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json` at `16331f58`, base `8cacd7d4`, label S28-M2-L1-D1-final. Exit 0, valid, source unchanged, 16,741 s, Python 3.13.9. All ten stages passed. Python 12,803 passed, 0 failed, 0 errors, 0 skipped. Node 1,154 passed. Changed-line coverage 99.23 % (651 lines, 5 missing). This is the first record whose coverage stage ran.
- First record: 16,723 s at `c80118fb`, valid, not green: 12,802 of 12,803; `test_e70` failed (a value read before the first tick). It stays in the index.
- Sign-off: pre-approved by the owner on 2026-12-24. Approval commits `4b3a2b72` (32 paths) and `4095aba5` (33 paths), decisions S28-M2-L1-D1-signoff and S28-M2-L1-D1-signoff-2; 28 entries in the trust store; a backup before each installation.

| Ticket | Review | Hidden tests | Open issue |
| --- | --- | --- | --- |
| S28 | round 1: 4 MINOR, all corrected; focused check | passed after the corrections | S28-V1, MINOR |
| M2 | round 1: 3 accepted (1 MAJOR, 2 MINOR), all corrected; 1 not accepted; focused check without findings | Node 20 of 20, Python 286 of 286 | none |
| L1 | round 1: no candidate; the Validator confirmed 7 of 7 criteria | Node 5 of 5, Python 112 of 112 | none |
| D1 | round 1: 1 candidate, a product decision: no change | Node 17 of 17, Python 41 of 41 | none; one known limit (two first setups at the same moment) |

- Corrections of the group: G1-C1 (`execute_next` and a checkpoint that is not a dict, from S27) and G1-C2 (the wait in `test_e70`, from S16). The Validator had no finding for the two.
- First found in the group check: only `test_e70`, a known unstable test. The four depth10000 failures of Python 3.13 were known before. The selection of the tickets missed no new product failure.
- Time: one group record takes 4 h 39 min; the group used two.
