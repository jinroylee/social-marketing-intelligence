# S06 round-1 product-owner clarification

Read the [two findings](../reviews/S06-r1-review.md), [S06 plan gate](S06-plan-gate.md), cited worker/store/lineage/knowledge code, relevant product diff, and task contract. No test suite was run.

## Q1. F1 producer attribution

DECISION: choose (b), the worker that commits the interpretation work/checkpoint; correct the selection-checkpoint attribution.
Section 3 meant to preserve already committed authorship across recovery, not attribute new interpretation work to an earlier worker that only selected inputs.
The selected support/catalog frontier stays pinned independently of who later performs interpretation.

- Pin the interpretation producer atomically with the committed interpretation outcome/run IDs and claim IDs, using that execution's actor. A handoff before this commit uses the successor actor; a rolled-back interpretation transaction establishes no producer.
- Later resumes retain that producer for the runs and their task publication/receipt, even when another worker finishes publication. For `no_catalogs` or a checkpointed deterministic failure, use the actor committing that interpretation outcome. Preserve initial acquisition-worker and resume attribution separately; add no audit table.
- Keep exact support/catalog/method/request and receipt validation unchanged. Test handoffs before interpretation commit, after interpretation commit, and after publication commit/lost acknowledgment; expect successor authorship only in the first case. Update `docs/tasks.md:31–33` and related producer wording to match; do not rewrite existing committed history.

## Q2. F2 policy refusal, lineage, and documentation

DECISION: accept `phase=interpretation, code=knowledge_support_changed` at the earlier guard; require accurate lineage classification, bounded interpretation coverage, and corrected documentation.
The ordinary refusal requirement preserves rejection of unusable support and truthful outcomes, not the old phase/code when an earlier stage now detects the loss.
An interpretation-stage refusal must not be disguised as a deterministic extraction failure or as a publication attempt that occurred.

- Policy/derivation loss before interpretation yields ordinary task `failure`, no publication, and no `interpretation_failed` partial success. Loss detected during publication retains its actual publication refusal; withdrawal after a committed publication changes current usability without rewriting the historical outcome.
- Add the installed stable S06 extraction/preparation/refusal codes to TaskLineage's explicit safe allowlist, including `knowledge_support_changed`. Keep genuinely unknown/untrusted exception text as `unclassified_failure`; do not pass raw error strings through.
- Expose the existing interpretation status and bounded source-free counts through the lineage projection. Explicitly project approved scalar fields; do not dump catalogs/run IDs/claim IDs/support manifests, captions, excerpts, or arbitrary nested coverage. No new schema or standalone interpretation timeline is required.
- Keep publication `not_reached` for failure before publication, and report the actual interpretation-phase refusal. Preserve prior collection failure phase/code when it remains the primary failure of a partial update.
- Change `docs/tasks.md:41` and nearby failure/lineage wording: support loss can refuse interpretation before publication, or refuse publication if detected there; neither permits a usable-update claim without committed permitted support. Test public task/lineage agreement for early policy refusal and deterministic partial-update failure, including safe coverage and reconstruction, without moving the fault merely to preserve an old assertion.

ESCALATE: none. These clarify existing attribution/refusal/visibility requirements within S06; no provider, product-policy, or human-acceptance authority is added.
