# Edge-case strategy library

This directory owns the shared Hypothesis strategies and metamorphic helpers for the classes C1, C2 and C3 of the edge-case catalog. It is for tests only. Production modules must not import it. The rules for contract rows, the profile and reproduction are in the "Hypothesis strategy library" section of `docs/development.md`.

Interface: `CATALOG_ROWS` and `NotApplicable` in `__init__.py`, `run_property`, the strategy modules `text` (C1), `composition` (C2) and `hostile` (C3), and `metamorphic` (`assert_never_adds`, `assert_cap_after_filter`). Importing the package loads the `smi-check` profile from `profile.py` and sets the Hypothesis storage directory to a temporary directory. Dependencies: Hypothesis, the standard library and, for real fixture formats, public product contracts such as `SourcePolicy` and `_policy_json`.

Rules:

- A strategy returns plain values or `(input, expected)` tuples. Calculate `expected` with an independent rule that the strategy states, never with the product function under test.
- Keep each strategy in the character or value class that its catalog row names. State the exact generated class in the docstring, also when it is narrower than the catalog class. Do not generate an input that a known limit excludes. Name each input that is not generated, with its known limit or reason, and cover rare inputs with fixed examples in the contract row.
- Add a strategy for a catalog row to `CATALOG_ROWS` with the literal row ID. A catalog row is not detected automatically.
- Each strategy and helper has a test against a product function and a near-miss control on a named wrong implementation in the test file.
- Keep the six profile values. Do not add a Hypothesis setting in `conftest.py` or `pyproject.toml`.

Do not:

- Do not write a parser or a scanner. Do not tokenize or walk source text or source files.
- Do not add per-test `settings` that turn off a health check or set a deadline.
- Do not use an expected-failure marker for a product defect. Record a known limit with a backlog line.
- Do not import a test module from the library.
