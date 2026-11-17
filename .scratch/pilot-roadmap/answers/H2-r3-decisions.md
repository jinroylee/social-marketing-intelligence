# H2 round 3 — intent decision

Counts: one item decided; one intended refusal with documentation/regression clarification; zero out of scope, zero escalations. This report decides intent only, not correctness votes.

## C6 — DECISION: refuse unsupported Git path encoding across the entire candidate tree

A candidate revision is supported only when every tracked Git pathname decodes as strict UTF-8, including names beneath default-hidden or fixed-excluded directories. Encountering any unsupported pathname during snapshot validation must refuse with exit 1 `unsupported_git_path` before checkout/publication, for every role; no replacement decoding, omission or visible-only exception is required. Document this whole-tree boundary and add synthetic hidden/excluded cases alongside the visible-name case.

This clarifies the scope of the round-2 C5 correction. It does not revise the prohibition on reading excluded file contents: Git tree path/mode/object metadata may be examined for snapshot validation, but excluded blobs remain unread and unpublished. A failed refresh preserves the old ready generation and assignment; validation of that old supported revision must not be blocked merely because a newer requested revision is unsupported.

### Contract row (ready to paste)

| R134 | C6 | Candidate Git tree has a non-UTF-8 pathname under src/, an unselected default-hidden review directory, answers/, or implementor/; separately refresh a supported ready A to such a B. | Each unsupported candidate refuses with exit 1 unsupported_git_path before checkout/publication for every role, without pathname-byte echo, replacement decoding, excluded-blob reads or publication. Failed refresh leaves A ready and unchanged; status/run of A validate A rather than unsupported B. Documentation states that the UTF-8 pathname requirement covers the entire tracked tree, including hidden/excluded entries. Synthetic regression evidence covers visible, hidden and fixed-excluded cases. | AC3, AC5–6, AC14–15 |

### CONSTRAINT (neutral)

Every candidate tracked pathname must decode as strict UTF-8 before role projection; unsupported names anywhere in the tree cause exit 1 unsupported_git_path. Tree metadata inspection does not authorize excluded blob reads. Preserve the previous ready generation on refusal and do not echo unsupported pathname bytes.

### Rationale

H2 already validates whole-tree metadata for normalization collisions and supported Git entry shapes before projection. A single explicit pathname-encoding boundary keeps that validation deterministic without introducing a second byte-level exclusion and collision system for private paths. Inspecting a path in Git tree metadata is distinct from reading its file contents, so this does not weaken isolation. The real repository has no affected names according to the supplied finding; support for arbitrary Git byte names is not necessary for the local workflow.

The correction should make the restriction explicit rather than imply hidden names are portable. Existing ready assignments remain usable after a rejected new candidate, as required by the lifecycle contract.

## CONSTRAINTS (neutral; addition ready to paste)

34. Require strict UTF-8 for every tracked pathname in the candidate Git tree, including hidden and fixed-excluded entries, for all roles. Unsupported names refuse with exit 1 unsupported_git_path before checkout/publication; do not echo their bytes or read excluded blobs. Document the whole-tree boundary and cover visible/hidden/excluded synthetic cases. Failed refresh preserves the previous ready assignment, whose status/run validation uses its own supported revision.

## ESCALATE: none

No spec requirement or earlier binding constraint is weakened. No tests, application edits, lifecycle operations or credential-file reads were performed.
