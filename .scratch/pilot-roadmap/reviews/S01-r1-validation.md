# S01 validation, round 1

## Verdict

ACCEPTED FINDINGS: S01-R1-F1

Counts: **ACCEPT 1 / PARTIAL 0 / REJECT 0**. No additional Validator findings.

Independently assessed `f73d93f..6db209f` on `integration/pilot-roadmap`, with HEAD at `6db209f`. Only this report was written. None of the four prohibited scratch directories was opened.

## Per-finding judgments

### S01-R1-F1 — ACCEPT, MINOR

**Concern:** Current documentation still presents the repaired fixture problem as pending, and links target a deleted heading.

**Requirement:** The repository's root `AGENTS.md` requires `docs/` to describe the current implementation. S01's documentation obligation requires the verified result and replacement clock guidance. The shared check itself passes; this is a documentation consistency defect, not a failure of the clock implementation.

**Independent evidence:**

- `docs/user-guide.md:961` still calls this the “current freshness-fixture limitation” and warns of the known assistant-enrichment failure.
- `docs/roadmap.md:17` still lists “Freshness-sensitive test fixtures — pending.” This contradicts the installed conversion and my passing complete shared check.
- Both locations and `implementation-roadmap/gap-analysis.md:29,48` link to `development.md#current-test-fixture-limitation`. A read-only Python check reproduced all four references and confirmed that `docs/development.md` instead contains `Relative fixture time`, `Complete failure inventory`, and `Verified baseline` headings.
- The planning links originate in `implementation-roadmap/source/gap-analysis.md.tmpl:29,48`. `source/write_sequence.py:195–197` renders that template. The generated-file restriction therefore changes the edit route, without invalidating the finding.
- `tools/check_docs.py:19` discards fragments before checking target existence, explaining why the shared documentation check does not detect these links. Extending the checker is unnecessary for S01.

**Expected versus actual:** The operator guide and current-work roadmap should direct readers to the repaired clock workflow and dated verification evidence. They currently describe resolved work as pending and send readers to a nonexistent section. This is a small, reproducible operator-documentation defect worth fixing in the local MVP.

**Correction judgment:** Accept the reviewer's narrow documentation correction. Route the planning-link edits through the source template and regeneration. Preserve the inherited planning run as historical evidence; no wholesale roadmap rewrite, clock-code change, or anchor-checker feature is required.

**Functional spot checks:** My complete shared check passed all **911 tests** against real PostgreSQL. A focused selection passed **12 tests in each of shift 0 and +90**, using the same freshly captured UTC base. It exercised fresh/stale/unknown captures through query and assistant operations, accounting before/at/after its period, rolling seven-day eligibility, retention and permanent withholding, independent reads, the ingestion later-of rule, and PostgreSQL expiry. I also reproduced the original baseline failure directly from `f73d93f`; the converted test passed in both focused modes. Production code is unchanged, and my diff scan found no removed assertions or added skips/xfails/deselection.

The full historical 903-test inventory and both complete 332-test shifted selections were not rerun by this Validator. I inspected the handoff's permitted evidence logs and independently checked the original failing node, full current suite, and focused paired boundaries; I do not claim those logs as my executions.

## Implementor instructions

1. In `docs/user-guide.md` §25.1, replace the paragraph at line 961 with guidance linking to `development.md#relative-fixture-time` and `development.md#complete-failure-inventory`. Retain the useful instruction to rerun checks before claiming a current pass, without describing the repaired baseline failure as current.
2. Remove the completed freshness-fixture row from the outstanding-work table in `docs/roadmap.md:17`. Do not remove or relabel the separate actual-human/provider readiness gates.
3. In **`implementation-roadmap/source/gap-analysis.md.tmpl`**, replace both deleted-heading links with `../docs/development.md#verified-baseline`, with text identifying that link as the current verification result. Clearly label the inherited failing run and its old counts as historical planning evidence rather than a current unresolved limitation. Preserve that historical evidence and the `{{stable-verification-clock}}` references. **Do not directly edit `implementation-roadmap/gap-analysis.md` or other generated roadmap files.**
4. Regenerate through `python implementation-roadmap/source/build_plan.py` followed by `python implementation-roadmap/source/write_sequence.py`, then run `python implementation-roadmap/source/verify_plan.py --frontier` and the shared check. Keep tests sequential. No production or test-code change is requested.

**Proof of correction:** A search for `current-test-fixture-limitation` in `docs/`, the gap-analysis template, and its rendered output returns no references. The replacement fragments correspond to actual development-document headings; the guide no longer calls the fixture defect current, and the outstanding-work table no longer calls its repair pending. Regeneration reproduces the repaired links, the roadmap verifier passes, and `uv run --locked python tools/check.py` exits 0.

## Commands run

All test processes ran sequentially. External providers remained simulated.

| Command / check | Observed result |
| --- | --- |
| `git rev-parse --short HEAD`; `git diff --stat f73d93f..6db209f -- . ':!.scratch'`; full diff read in file groups | `6db209f`; 24 files, 405 insertions, 75 deletions; reviewed helper, bindings, fixtures, markers, and documentation |
| `git diff --exit-code f73d93f..6db209f -- src` | Exit 0; no production changes |
| Read-only Python scan of removed assertions and added exclusions in the test/config/tool diff | Both result lists empty |
| `rg -n 'current-test-fixture-limitation' docs implementation-roadmap/source implementation-roadmap/gap-analysis.md`, plus Python assertions over the actual headings and link locations | Four rendered-document references, with two corresponding source-template references; deleted heading absent |
| Source inspection of `tools/check_docs.py`, `build_plan.py`, `write_sequence.py`; AST allowlist comparison with production `datetime.now` consumers | Fragment checks absent; template writer identified; 16 consumers, 16 explicit bindings, no omitted consumer |
| `uv run --locked python tools/check.py` | Exit 0; Ruff, documentation consistency and real PostgreSQL checks passed; **911 passed in 630.30s** |
| `git archive f73d93f -- tests examples pyproject.toml` extracted into an automatically removed temporary directory, then the repository virtualenv's Python ran `-m pytest -q --tb=short -p no:cacheprovider tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns` there | Expected pytest exit 1; **1 failed**, with `assert 'stale_published_information' is None` at baseline line 261. An initial launcher attempt resolved the virtualenv symlink to the base interpreter and failed collection for missing `psycopg`; rerunning with the unchanged virtualenv executable produced the actual behavior above. |
| Focused paired commands below | Both exit 0; **12 passed, 1 deselected** per run. The excluded unbound-clock test passed in the complete shared check. |
| `git diff --exit-code HEAD -- docs tests src pyproject.toml tools implementation-roadmap` | Exit 0; reviewed repository files remained unchanged |

The focused commands used the same real session base, `2026-11-07T04:27:23.128602+00:00`, first with `SMI_TEST_CLOCK_SHIFT_DAYS=0`, then with `SMI_TEST_CLOCK_SHIFT_DAYS=90`. The reported effective bases were respectively that instant and `2027-02-05T04:27:23.128602+00:00`. For each mode I ran:

```bash
uv run --locked pytest -v --tb=short -m 'not unbound_clock and not process_clock' \
  tests/test_verification_clock.py \
  tests/test_assistant_enrichment.py::test_only_supported_kb_gaps_offer_proposals_not_model_failures_or_generic_unknowns \
  tests/test_pipeline.py::test_expired_evidence_is_not_read_or_replayed \
  tests/test_monitoring_promotion.py::test_time_expiry_is_enforced_by_independent_kb_reads_before_permission_recovery \
  tests/test_monitoring_promotion.py::test_expired_other_workspace_does_not_block_an_independent_publication_read \
  tests/test_task_lineage.py::test_expiry_withholds_current_navigation_without_changing_historical_completion
```

The launcher set `SMI_TEST_CLOCK_BASE` to the recorded base and `SMI_TEST_CLOCK_SHIFT_DAYS` to the corresponding mode for each command. Normal mode took 5.41s; shifted mode took 5.35s. These are execution receipts, not performance measurements.
