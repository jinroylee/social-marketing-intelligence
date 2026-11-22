# Local pilot composition

Own bounded TOML loading, immutable settings, explicit CLI overrides, shared owner composition, fixture model selection and source-free readiness. Public interfaces are `PilotConfig.load`, `compose` and `readiness`. Entry points depend on this module; domain stores and `ReviewApp` must not import its parser or CLI adapters.

Loading is pure apart from reading the bounded local configuration file. Resolve every declared environment reference exactly at startup, including disabled routes. Keep transient credentials outside config, digests, representations and diagnostics. Emit fixed reasons with validated field/reference names, never raw parser, connection or provider exceptions. Hash effective non-secret settings and explicit overrides.

Construct owners without migrations, source calls, cost setup, catalog registration, task admission or activation. Recorded topic/schedule/task authority and immutable admitted scope remain owner-controlled. The offline worker factory always strips live gates. Read prerequisites through public domain operations; foreign-owner SQL and private-method access are forbidden.

The fixture transport demonstrates composition only. It selects configured additive criteria and exact current-input IDs, uses synthetic accounting, and never calls a provider or falls back from provider failure. Keep unsupported semantic detection and language/recommendation quality visibly unavailable. Readiness distinguishes installed/local prerequisites from unverified live acceptance; no global ready flag or owner receipt belongs in its projection.

Verify the shipped entry points and HTTP journeys against real PostgreSQL with simulated external boundaries. Update development, operator, architecture and local-review contracts alongside schema or composition changes. Continuous runtime, email sending and business setup commands belong to later tickets.

Preserve argparse's accepted unambiguous abbreviations. Record explicit canonical destinations at parsing, including false values and both global/subcommand options; never infer presence by scanning raw option spelling. Keep recursion errors inside the bounded TOML parser diagnostic boundary.

Keep the TOML decoding/parsing error boundary separate from byte-size and owner validation so plain integer-conversion errors are sanitized without swallowing named configuration errors. Filesystem path validation must not inherit short-label caps. Apply partial limits independently over each consumer's defaults. `PilotComposition.db` is available without storage; materialize its cached evidence/runner only at evidence operations, and never obtain the database through them for readiness, inspection, migration or worker construction. Actual worker construction still uses the configured root.

`OperatorCommands` adapts explicit cost/polling controls through the composed public owners. `cost_scopes` holds immutable validated named definitions; construction/readiness never applies them. Require a trusted file for this command family, reject identity overrides and use only the composed human for controls and allowed automation for due work. Keep domain retry semantics with each owner rather than adding a response cache. Ceiling commands require every amount/currency/period field and exactly one pause state. Sanitize CLI parsing, configuration, database and owner errors without echoing inputs; project only selected monetary metadata, generated UUIDs and fixed installed statuses/reasons. No source records, provider receipts/handles, raw exceptions or new audit model belong here.


Display maximum age and revalidation interval are strict presentation integers in 1..300, with interval no greater than maximum age. Defaults 30/15 are engineering settings, not source-policy thresholds. Include them in the effective digest and safe bootstrap, and inject them into the review app without importing client/parser code into domain owners.

`operator.py` builds `REASONS` (69 codes) and `STATUSES` (10 statuses) from individually named constants of the cost, recent and polling registries. An unlisted or unknown code prints `operator_command_failed`, and an unknown status prints `failed`. A new registry code does not enter `REASONS` automatically; add it by its constant name.
