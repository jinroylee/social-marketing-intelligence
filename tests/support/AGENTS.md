# Shared test support

This directory owns test-only time inputs. `clock.py` provides relative dates, independent mutable clocks, and scoped module-local `datetime` bindings. It depends on the standard library. Production modules must not import it.

Use public `clock=` injection when constructing an owner. The explicit binding allowlist lives in `tests/conftest.py` for default and reconstructed owners. Add a binding only for a concrete time consumer and retain checks across its eligibility boundary. Keep datetime parsing, timezone behavior, type checks, and teardown restoration intact.

Keep PostgreSQL time, monotonic transport deadlines, and concurrency synchronization independent. Express database expiry fixtures with SQL-relative intervals. Preserve intentional disagreement between clocks, including ingestion's later-of rule.

The marker selection and verification commands live in `docs/development.md`. A shifted check needs relative inputs and an eligibility clock that both move. Real-default and subprocess checks remain separate evidence. Keep support focused on time inputs rather than business-result stubs or unrelated fixture utilities.
