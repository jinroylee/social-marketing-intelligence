# H2 round 4 — intent decisions

Counts: two items decided, both in scope; two added contract rows and two neutral constraints; zero escalations. Intent only: correctness votes remain separate. No prior rule is weakened.

## C3 — DECISION: in scope; layout-independent argument errors take precedence

Validate the supplied operation/argument combination before accessing the layout or resolving repository objects. Empty run commands, credential-looking command tokens under the existing finite detector, missing create/refresh SHA, and non-full-hex or option-looking SHA must exit 2 with a fixed invalid-input diagnostic even when the layout is absent, unreadable or has a host-unsupported path. Preserve existing checks for misplaced flags/separators and invalid run IDs; do not echo argument values.

Only syntax and presence checks receive this precedence. With syntactically valid arguments, checking commit existence/type, branch state, role readiness and layout availability still requires the relevant resources and keeps existing operational/invalid-object outcomes. No global ordering among multiple independent syntax errors or new credential-detection grammar is required.

Contract row (add):
| R135 | C3 | Pair empty run command, credential-looking command token, missing create/refresh SHA, malformed/non-full-hex/option-looking SHA with missing, unreadable or ENAMETOOLONG layout; separately use valid argument syntax. | Each layout-independent argument error exits 2 with fixed invalid-input diagnostic before layout/filesystem/repository access, without argument echo, mutation or child launch. Valid syntax proceeds to existing resource checks; unavailable layout or unsupported path remains operational exit 1. Existing wrong-object and unavailable-commit distinctions remain unchanged. | AC1, AC15, Q9, Q18, R13, R100–101, R132 |

CONSTRAINT: Perform pure operation/argument validation before layout access; resource availability must not change its exit-2 outcome.

Rationale: A missing command or malformed SHA is already decidable from the invocation. Making its result depend on unrelated setup obscures the documented interface and yields inconsistent outcomes across equivalent invalid calls. This does not require speculative object resolution or replacing the boundary checks in the underlying module.

## C5 — DECISION: in scope; status reports transient busy during lifecycle ownership

For otherwise-valid input, an external status request that overlaps the same role's active lifecycle admission must fail fast with exit 1 `busy`, without reporting `drift` or `ready: true`. Acquire a coherent status view through the existing admission coordination before inspecting mutable readiness invariants; do not merely sample a lock and then validate after releasing protection. Status must remain read-only and must not initialize an absent layout or create lock/state/output artifacts.

This applies while refresh prepares B and while publication/old-generation cleanup is in progress. After successful completion status validates B normally; after failed preparation and completed rollback it validates preserved A normally. Actual permission/profile/HEAD drift outside active lifecycle ownership remains drift; stale/uncertain ownership keeps its existing recovery refusal and is not reclassified as harmless progress. An already admitted read-only managed run does not by itself make the otherwise-stable generation drift or require status to refuse for its entire duration.

Contract row (add):
| R136 | C5 | Poll status during same-role refresh A to B, including an unsealed parent and publication/cleanup; then finish successfully or fail with completed rollback; separately introduce real idle permission drift. | During lifecycle contention status fails fast with exit 1 busy, without ready=true or drift and without filesystem mutation. After success it reports validated B; after completed rollback it reports validated A. Genuine idle drift still refuses as drift; stale/uncertain ownership requires recovery. Other roles remain independently queryable. Status cannot race validation across lifecycle mutation. | AC3–4, AC12, AC14, Q5–6, R96–97, R134 |

CONSTRAINT: Status distinguishes active lifecycle contention from drift using a coherent, read-only admission-coordinated observation; it must not advertise readiness while readiness invariants are temporarily unsealed.

Rationale: The previous generation remains the retained assignment, but the ancestor permission invariant is temporarily not enforced while its lifecycle owner prepares a replacement. Returning ready would hide that fact; returning drift incorrectly directs the operator toward manual repair. The existing busy result accurately communicates temporary unavailability and keeps the finite fail-fast concurrency policy. No new refreshing-state schema, wait queue or permission exemption is needed; internal lifecycle response construction must not deadlock by reacquiring its own admission lock.

## CONSTRAINTS (neutral; additions ready to paste)

35. Validate layout-independent operation/argument syntax and required values before layout/filesystem/repository access. Empty run commands, existing-detector credential-looking command tokens, missing create/refresh SHA and malformed/non-full-hex/option-looking SHA exit 2 with a fixed diagnostic regardless of layout availability; no argument values are echoed. Resource-dependent checks retain existing outcomes after syntax succeeds.
36. External status during same-role lifecycle contention fails fast with exit 1 busy, not drift or ready=true. Coordinate the complete readiness observation with lifecycle admission without initializing or mutating filesystem artifacts. After successful lifecycle completion validate the new generation; after completed rollback validate the retained generation. Preserve actual idle-drift and stale-ownership recovery refusals, other-role independence and ordinary stable status during managed runs. Do not relax ancestor permission checks or deadlock internal lifecycle responses.

## ESCALATE: none

These decisions clarify precedence and transient observation under the existing contract. No tests, application edits, lifecycle operations or credential-file reads were performed.
