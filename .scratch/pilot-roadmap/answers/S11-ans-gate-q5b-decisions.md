## S11-Q5b
DECISION: b (revises S11-Q5: the key becomes optional)
RULE: The expected-registry-version key is optional: a configuration file without it starts as today with no version check, and a file with it fails at startup when the installed registry version differs.
WHY: The key would only pin version 1, which S11 introduces, so making it required breaks every existing file for no check; S11-Q3 still stops pinned tasks when the version changes.
