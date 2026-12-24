# S26 gate card

**S26-GF1.** Form state model (AC16, facts F5 "conflict shown" and the control rows C5 and C6). A scope-selection form shows a conflict of reason `cost_scope_conflict` or `cost_scope_request_conflict` (fact F5 set; the form offers `acceptCurrent`? no: row C6 offers reload only). Then a later read of the scope definitions arrives and the stored digest of the selected definition has changed. The contract does not say whether this read replaces F5 (the form then offers `acceptCurrent`, row C5, because the human can now accept the new digest) or whether F5 stays and the form remains in row C6.
Options: (a) the applied read replaces F5 with the "digest changed" notice and row C5; (b) F5 stays until the human reloads; row C6.
Recommendation: (a). A newer fact from the server is more useful than an older conflict, and the human keeps the draft either way.
