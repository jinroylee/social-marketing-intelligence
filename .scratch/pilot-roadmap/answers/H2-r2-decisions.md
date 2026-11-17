# H2 round 2 — intent decisions

Counts: three items decided; C4 and C7 are in scope for correction; C6's exit 1 is intended, with a diagnostic clarification. No spec change or escalation. These are intent decisions, not correctness votes.

## C4 — DECISION: in scope

The absent-role no-mutation rule includes refresh. With otherwise valid arguments/configuration, refresh of an absent role exits 1 `absent` without initializing the layout, changing permissions or creating artifacts, whether the layout is initialized or not. This explicitly extends round-1 R128/constraint 28 beyond run/remove; it does not authorize implicit creation by refresh.

Contract row (add):
| R131 | C4 | Refresh an absent role with valid arguments/configuration, in initialized and uninitialized layouts. | Exit 1 absent; no layout initialization, directory/lock/state/output creation, permission change or child launch. Existing resources remain unchanged. | AC1, AC14, R128 |

CONSTRAINT: Absent-role refresh must have the same no-mutation boundary as absent-role run/remove.

Rationale: Refresh requires an existing assignment. Creating directories and making the layout unwritable cannot help an absent assignment and repeats the side effect excluded in round 1. Creation remains the operation that initializes a layout.

## C6 — DECISION: exit 1 is intended; distinguish the operational reason

Retain R10: a syntactically valid path unsupported by the host because of ENAMETOOLONG is operational refusal, exit 1, across all absolute-path consumers including acceptance. Use the fixed non-secret reason `unsupported_path` instead of `invalid_input` for this case; acceptance may keep its outer `acceptance_incomplete` status with that reason. Malformed path syntax, traversal and forbidden symlinks remain exit 2; do not introduce a platform-independent guessed length limit or echo rejected path values.

Contract row (add):
| R132 | C6 | Otherwise-valid absolute path causes host ENAMETOOLONG when used as layout, holdout, roles file, external input or persisted path; separately supply malformed/traversing/forbidden-symlink input. | ENAMETOOLONG exits 1 with fixed reason unsupported_path, including through acceptance; malformed/unsafe inputs exit 2 invalid_input. No traceback, path-value echo or resource mutation occurs. | AC14–15, R10, R24 |

CONSTRAINT: ENAMETOOLONG for otherwise-valid path input is exit 1 unsupported_path, not exit 2; invalid-input syntax/policy failures remain exit 2.

Rationale: R10 already resolves the numeric-code question and overrides the candidate's generic reading of R24. Naming the operational refusal accurately prevents callers and operators from mistaking that explicit exception for malformed metadata; this clarifies the diagnostic without revising R10.

## C7 — DECISION: in scope; use a finite vote-name grammar

Within `.scratch/pilot-roadmap/reviews/`, compare every relative path component using NFC plus casefold, split on ASCII hyphen, underscore and dot, and exclude the path if any resulting token is exactly `vote`, `votes`, `voter` or `voters`. This covers directories and files at any depth, all six demonstrated names, and the previously accepted C20 cases; fixed exclusion overrides explicit selection. Preserve other exclusions, default-deny review selection and public generic templates/replay; do not apply this review-artifact grammar repository-wide.

This replaces the finite basename list as the vote-name boundary, not the prohibition on exposing earlier vote content. Arbitrarily renamed/disguised content is outside automatic name detection: the coordinator must select only neutral inputs and must not copy or relabel private votes as neutral/external inputs. No content scanner, broad substring matching or semantic classifier is required.

Contract row (add):
| R133 | C7 | Explicitly select review artifacts vote-hunter.md, voter-1.md, votes-L1.md, validator-votes.md, claude-vote.md, votes.json, votes/<id>-claude-<n>.md and case variants; separately select a neutral candidate with no reserved token. | Every vote-token path is absent and selection exits 2 excluded_selection before publication, preserving the prior assignment. The neutral input remains eligible under other profile rules; public harness templates/replay are unaffected. Detection uses NFC/casefold per component, ASCII hyphen/underscore/dot tokenization and exact tokens vote/votes/voter/voters. | AC5–6, AC14, R83, R90 |

CONSTRAINT: The finite review vote-name grammar above replaces basename enumeration; it neither scans content nor permits private vote content through neutral selections or copies.

Rationale: Default-deny protects unselected siblings but does not implement exclusion precedence for explicitly selected vote paths. A small token grammar closes the named class, including accepted C20's vote-validator example, without an expanding list of provider names or arbitrary filename heuristics. Token equality avoids excluding unrelated words such as devoted; generic public voter instructions remain available outside the review-artifact root.

## CONSTRAINTS (neutral; additions ready to paste)

31. Extend R128/constraint 28 to refresh: with otherwise-valid input, absent-role refresh exits 1 absent and does not initialize or mutate layout directories, locks, permissions, state or outputs.
32. Preserve R10's operational exit 1 for host ENAMETOOLONG on otherwise-valid absolute paths across all consumers. Report fixed reason unsupported_path; acceptance may wrap it in acceptance_incomplete. Syntax/policy-invalid paths remain exit 2 invalid_input. Do not echo rejected path values or introduce guessed portable length limits.
33. Under `.scratch/pilot-roadmap/reviews/`, NFC/casefold each path component and split on ASCII hyphen, underscore and dot. Any exact token vote, votes, voter or voters makes the path fixed-excluded, overriding selection with exit 2 excluded_selection. Apply this at every depth to files/directories; preserve other exclusions and default-deny selection. Public templates/replay outside that root are unaffected. No content classifier is required; coordinator-selected neutral/external inputs must not contain relabeled/copied private votes.

## ESCALATE: none

No tests, application edits, credential-file reads or lifecycle operations were performed. Existing protected-file approval and human sign-off requirements remain unchanged.
