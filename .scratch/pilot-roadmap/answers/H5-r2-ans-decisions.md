## H5-B4
DECISION: (b)
RULE: Put the per-worker database setup in a new test plugin file that both the shared check and a direct parallel pytest run load, change no existing test file, and list the pytest configuration edit for owner sign-off at close.
WHY: Every way of running the tests in parallel gets one database for each worker, and the protected test setup file stays untouched.

## H5-B6
DECISION: (a); this widens the edit scope of earlier decisions H5-Q7 and H5-G-Q1.
RULE: The Implementor may change exactly the two stage-list lines named in the card to the new 10-stage list, changes nothing else in those files, keeps the recorder strict, and lists each edit with file, line and reason for owner sign-off at close.
WHY: The edits follow directly from the approved stage change; a recorder that accepts two lists weakens the check that protects the evidence.
