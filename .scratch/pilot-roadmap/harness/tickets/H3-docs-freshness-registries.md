# H3 — Docs freshness and one registry for each set of codes

Harness ticket (harness v2 section 5). Does not count toward the 45 specs or the 10-ticket checkpoint.
Expected to change `tools/check.py` and agent configuration (AGENTS.md): close needs the product owner's sign-off (section 6).

## Objective
Make the shared check fail when the documentation names something that no longer exists, and make each set of reason
codes and failure codes one registry that every emitter, consumer and document agrees with.

## Requirements
1. A docs-freshness check, run by `uv run --locked python tools/check.py` and runnable alone (extend `tools/check_docs.py`
   or add a sibling; the existing link, ERD and instruction-symlink checks stay). It fails when documentation names a
   code symbol, file path, CLI command or option, table, module or code value that does not exist in the repository, or
   when an AGENTS.md dependency or interface statement names a missing module or file. The failure names the document,
   the line and the missing item. A tracked, narrow allowlist covers intentional mentions (for example removed names kept
   as history); an entry needs a reason.
2. One registry for each set of reason codes and failure codes that crosses a module boundary (a set that one module emits
   and another module, a document or a test consumes). Each registry is one tracked definition owned by the emitting
   module. Emitters take their codes from it (no second literal for the same code), and consumers import it. The contract
   lists the sets it covers and the sets it leaves out, with the reason for each. Module-private codes stay as they are.
3. A test that all consumers agree with each registry: every emitted code is in the registry; every consumer handles each
   code or documents its fallback; an unknown code at a consumer gives the documented fallback and is not dropped or masked;
   the documented list equals the registry.
4. No behaviour change: every public code string, response and message stays byte-identical (golden tests over the covered
   sets). Adding the registries must not change any stored value or any API.
5. Tests for the docs check (each failure kind, an allowed entry, a clean tree) and for the registries.
6. Docs: `docs/development.md` and the relevant AGENTS.md describe the check, the allowlist and where each registry lives.

## Out of scope
The Hypothesis strategy library (H4); wider lint rules, type checking and coverage (H5); mutation testing (H6); new product
behaviour; changing any code value; codes that only one module emits and reads.
