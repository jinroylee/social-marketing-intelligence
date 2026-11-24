## S09-R1-C1
DECISION: (a)
RULE: A tick honours an explicit bound at or below the configured pool size exactly, and refuses a bound above the pool size with the existing invalid-tick-bounds error before any work starts.
WHY: The configured value is the operator's ceiling; a caller must not exceed it, and a silently changed input hides a wrong setup.
