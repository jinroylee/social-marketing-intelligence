# H1 verification policy and evidence

Own immutable Git comparisons, bounded Python/Acorn syntax inspection, external approval resolution, runner stage framing and script-written check records. Public commands are tools/check_test_integrity.py, tools/check_record.py and the existing shared tools/check.py. Application behavior stays in src/.

Compare the selected direct base against index and working tree independently. Parse filenames with NUL separators. Keep exact paths and literal values; only protected-name lookup folds ASCII case. Never import inspected modules or follow test symlinks. Python uses ast/tokenize; Node uses the tools-locked Acorn 8.15.0 ECMAScript-2022 grammar. Unknown input fails closed.

The Python and JavaScript name helpers own lexical slots and bounded static import/assignment/context aliases. Keep comprehension and block locals separate from baseline module owners. They return syntax facts; they never import inspected source or infer helper-call effects. Additive detection is limited to the approved closed contract; exact existing-code and protected-path checks remain independent of that list.

Only the fixed Git-common-directory h1-trust/context.json and its immutable manifest objects confer authority. Agents must never write the real context. Synthetic test repositories own their own stores. Whole-file approvals include exact modes, bytes, base, paths and rules. Pending requests and candidate flags confer no approval. Protect this package, parser, locks and policy along with the enumerated harness surfaces.

Runner-owned frames carry stage byte offsets outside child stdout. Preserve all log bytes; parse only terminal stage summaries. Record not-run, interrupted, failed and invalid evidence distinctly. Reuse only the latest completed matching identity after source/trust/artifact validation. File locks release on process exit; explicit reruns retain separate attempts. No output-directory creation on import, help or dirty preflight.

Update docs/development.md for interfaces and schemas. Verify all retained H1 contract rows with ordinary synthetic-repository and controlled-subprocess tests, never real credentials or real trust mutations. No check bypass, generated success record, signing infrastructure, general DLP or H2 isolation belongs here.

The CI-only `python -m tools.h1.ci` entry point reads the Actions event and resolves checkout-fetched comparison history, fetching missing history from origin before the shared checker runs. Preserve nonzero push/PR bases; branch/tag creation uses a distinct default-branch fork. Missing history refuses actionably. This fetch exception never applies to the guard or recorder, and event contents/credentials must not enter diagnostics.
