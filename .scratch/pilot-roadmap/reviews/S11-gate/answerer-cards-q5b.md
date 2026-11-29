## S11-Q5b — Must the registry-version key be present in every configuration file?
Situation: your rule S11-Q5 adds one REQUIRED operator key that names the expected registry version. A fact the first card did not state: every existing pilot configuration file lacks the key, so after the upgrade each one fails at startup until the operator adds it. In the repository this also means about 40 edited lines in 9 existing test files, which the owner must approve one by one at sign-off.
Requirement: "Registry configuration is operator-owned and versioned"
Options:
  (a) Keep it required: a file without the key fails at startup (as decided). — every operator must edit the file once; about 40 existing test lines change.
  (b) Optional: a file without the key starts as today (no version check); a file with the key fails at startup when the installed version differs. — no existing file breaks; no existing test changes; an operator who wants the upgrade check adds the key.
Proposal: coordinator (b): the version check stays available, and the upgrade breaks no existing configuration.
Earlier decision: S11-Q5 (one required key; startup fails when the installed version differs).
Checked facts: the contract's existing-test edit list (9 files, about 40 lines) exists only because the key is required (contracts/S11-contract.md, "Existing-test edit list").
