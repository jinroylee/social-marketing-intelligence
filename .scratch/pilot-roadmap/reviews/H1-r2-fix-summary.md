# H1 round 2 correction summary

The correction changes the H1 Python and Node static inspectors, adds lexical-name helpers, and adds tests/test_h1_round2.py. The contract includes the six closed scope clauses, equivalent-import exception, and R97 through R101. Development and module-owner documentation describe the scope and RECORD_INVALID recovery.

C2 covers the listed literal API mutations and explicit baseline writes. C3 adds module collection-control writes. C1 covers the listed public skip forms and same-file unittest inheritance. C4 covers the listed definition sites and process-replacement APIs. C6 permits equivalent independently introduced imports. C7 separates comprehension and lexical locals from enclosing bindings. C11 distinguishes non-finite numeric values from null.

R98, R99, and R100 retain the intended behavior for baseline imported-owner mutation, unavailable CI comparison windows, and invalid-attempt recovery. The CLI adds --rerun guidance. The core recorder and CI selection modules are unchanged this round. C5 and C10 were rejected. C8, C9, and C12 remain intended.

The final focused suite reports 434 passing tests. Client checks report 49 passing Node tests and valid EN/KO catalogs. The whole-H1 guard reports 22 PROTECTED_CHANGE, 4 TEST_CHANGE, and 4 ASSERTION_CHANGE diagnostics. The latter eight are in tests/test_repository_checks.py. The full Python suite reports 1680 passed in 1193.96s and exits 0. The interim recorder exits 1 at the guard and does not run later stages.

Source and tests are committed at a7a2bcd9c5babf59a5933460002d7c9a77afe211. The detailed report and logs are in ../implementor/H1-r2-fix-report.md. Human exact approval and a subsequent valid green full recorded check remain outstanding.

The executed record SHA is 9fe171958d120d95ce3485610d0fcf59aa218df7. The generated record is ../harness/check-records/9fe171958d12.json. Its raw log hash and final index entry were verified. The final evidence commit changes only scratch artifacts.
