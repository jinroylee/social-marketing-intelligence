# L4 — contracts and drift

Pinned source: `2b5c6a1b198c074fa4d2113ffdb5cf176073010b`. Reviewed correction range first, full range second.

## S14-R2-L4-1 — Approval documentation still promises a task from the approval POST

- Class: **doc-drift**. Severity: **MINOR**.
- Location: `docs/tasks.md:492`; contradictory implementation: `src/smi_review/research_reads.py:378` and `:389` (receipt default at `:262`).
- Expected: AC1, AC5, AC15 and E35/E37 require separate approval and submission. Round-1 C6 required the documented workflow to distinguish the approval ID from the task ID and the later submission.
- Actual: the browser-operation instructions still state, “The protected approval POST saves the human approval and then acknowledges its one task,” and describe an interruption “between those commits” recoverable with the original request identity. AC2 now calls only an approval owner and returns a receipt with `task_id: null`. AC3 is another operation with a separate `a1:submission:` identity. A reader following this paragraph expects a task after approval and the former combined retry behavior.
- Input classification: **real** — this is tracked product documentation for the documented browser approval path. The reproduction is a static probe of the exact executor and receipt code, with no fabricated database state.
- New evidence versus decided C6: the correction changed `docs/user-guide.md`; this is a different surviving instance in `docs/tasks.md`, which AC15 explicitly names. It was accurate for the prior combined browser action, so the drift is caused by S14, not a pre-existing behavior mismatch.
- Reproduction (run from the pinned source):

```sh
python3 /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/hunt-L4-approval-probe.py
```

Literal output:

```text
approve owner calls: self.enrichment.approve, self.tasks.approve_proposal
approve receipt(result['status'], proposal_id=command['proposal_id'], scope_digest=command['scope_digest'], approval_id=result['approval_id'], journey_id=journey['journey_id'] if journey else None)
submit owner calls: self.enrichment.submit, self.tasks.submit_approved
submit receipt(result['status'], proposal_id=command['proposal_id'], scope_digest=command['scope_digest'], approval_id=command['approval_id'], task_id=result['task_id'], journey_id=journey['journey_id'] if journey else None)
receipt task_id default: None
```

- All instances found of the remaining combined approval/task claim: `docs/tasks.md:492`. The corrected user-guide sequence and new assistant-journey section already describe separate operations.

## S14-R2-L4-2 — The new browser checklist asks for two outcomes the A1 screen cannot show

- Class: **doc-drift**. Severity: **MINOR**.
- Locations: `docs/client-review-checklist.md:46` and `:47`; implementation: `src/smi_review/research_reads.py:305`, `src/smi_review/static/client/research.mjs:415`, and `:316`.
- Expected: AC14 requires an A1 human checklist; E38 requires its documented steps to run as written. The checklist must describe the installed interface. Contract AC2 puts exact saved scope, route, limits, spending and uncertainty in AR2; AC3 puts follow-up links/status in AR4.
- Actual, all instances in this checklist:
  1. Step 1 tells the reviewer to save a scope and confirm that the **journey view** shows the exact query, subjects/window, route description, limits, spending and uncertainty. For a saved proposal AR4 deliberately sets `pending_scope` to null and provides only the proposal link; the journey renderer displays no such scope fields. These checks belong on `/proposals/{proposal_id}`.
  2. Step 2 tells the reviewer to approve without confirmation and confirm the refusal text. The approval button starts disabled; the click handler returns when unchecked. There is no POST and no refusal text. The installed observable outcome is a disabled action until confirmation.
- Input classification: **real** — normal saved-journey and unchecked-approval states are produced through documented AC1/AC2 screen paths. The non-DB reproduction mounts the actual client with the existing tracked Node harness and the normal AR4/AR2 shapes; no hostile or unproducible input is needed. This is technical Node proof, not execution of the deferred human browser checklist.
- New evidence: these two inaccurate steps are newly added S14 documentation and were not the user-guide paragraph corrected for C6.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/8e5bb667354645a39f9d1a8917a77abd/dispatches/S14-r2-review/hunt-L4-probe.mjs
```

Literal output:

```text
saved journey exact scope fields: search_query=false subject_ids=false published_from=false published_before=false route=false limits=false spending_basis=false uncertainty=false
saved journey proposal href: /proposals/11111111-1111-4111-8111-111111111111
unchecked approval button disabled: true
unchecked approval POSTs: 0
unchecked approval refusal text: null
```

## Other verification and limits

- `node --test tests/client/research.test.mjs`: **22 passed, 0 failed**. Includes the 28 code leaves / 408 EN/KO renders, unknown/wrong-type fallbacks, C2 finding-value shapes, C3 list freshness and C5 localized purpose. No registry-drift candidate found.
- Ran individual `git grep -l -F <literal> -- src tests docs implementation-roadmap` probes for **65 literals** from the A1/tool registries and caption-value code maps. Inventory: `hunt-L4-literal-probes.txt`. Checked owner emitters, A1/error mapping, client maps and quoted documentation.
- All six changed/new AGENTS.md files have relative sibling symlinks `CLAUDE.md -> AGENTS.md`.
- The roadmap's old “Agent wrappers ... absent” text is retained as planning: `implementation-roadmap/README.md:3` explicitly says the roadmap is a proposed plan and is not implemented behavior. Not reported.
- Used the staged check record (`valid: true`, `source_unchanged: true`, exit 1 at the expected guard) and staged full-suite evidence. No full-suite or `tools/check.py` rerun, no database probe and no live provider call. Source worktree stayed clean.
- Two exploratory `git grep` attempts against the staged contract path failed because the path is outside the source repository; used direct reads of that authorized input instead. An exploratory `/dev/null` pathspec also failed as outside the repository. These failed commands produced no evidence used for a finding.
