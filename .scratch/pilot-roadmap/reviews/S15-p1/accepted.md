# S15 parity check accepted finding (reviews/S15-p1/)

Source: reviews/S15-parity-check-vote.md (Validator, read-only parity check at head c5e1fa16, 2026-12-17). Coordinator decision: P1 is accepted as MAJOR (AC15 and E54 name "finding fields"; no drop decision exists). It is fixed before the sign-off pack. P2, P3, P4 and P5 are MINOR: they become known issues and sign-off pack notes (P4 is a PRODUCT DECISION for the owner and stays as it is).

| ID | Tally severity | Validator severity | Result |
|---|---|---|---|
| P1 | MAJOR | MAJOR | fix |

## Validator finding and correction instruction

## P1 - MAJOR - The answer no longer names its findings (AC15, E54 "finding fields"). New in S15.

**Base.** `answer_views.py:40-41` shows each finding as `<h3>LABEL · KIND</h3>`. LABEL is the assertion field, the interpretation predicate or the metric definition (`finding['detail']`).
**Now.** `src/smi_review/conversation_reads.py:58` (`FINDING_KEYS`) has no label key, and `_governed` cuts each finding to these keys. CR3, CR4, the display schema (`catalogs.mjs`, `RESEARCH_DISPLAY.evidence.fields.findings`) and `renderAnswer` (`workspace.mjs:188-232`) have no label.

**Reproduction** (`scripts/test_parity_probe2.py`, `logs/probe2-full.log`): a real answer that selects four metrics.

| Retired page label | Value | What CR4 and the EN display text give |
| --- | --- | --- |
| `tiktok.web.views.v1` | 13100 | Kind: Metric; Value: 13100 |
| `tiktok.web.shares.v1` | 0 | Kind: Metric; Value: 0 |
| `tiktok.web.comments.v1` | 1 | Kind: Metric; Value: 1 |
| `tiktok.web.likes.v1` | 94 | Kind: Metric; Value: 94 |

The four findings have the same observation, publication, capture time and freshness. Only the support ID and the number are different. The words "views" and "likes" are not in the body or in the shown text. The final assertion of the probe fails for this reason ("4 findings have no name in CR4"). `scripts/test_parity_probe.py` gives the same result for two assertions of one account: `display_name` = "Aster" and `brand_claim` = "Aster" show as two equal findings.

**Effect.** The marketer cannot know what a number or a short text means. This is the main content of the answer.
**Workaround.** The linked page `/knowledge/results/{id}` shows the label beside the support ID. The person must compare UUIDs by hand.
**Contract.** AC15 and E54 need a place or a drop decision for the finding fields. I found no decision that drops the label. The projection definition (contract line 59) does not exclude it. It says that `findings` has the exact support IDs and the governed values of `KnowledgeAssistant.read`.
**Test gap.** `tests/test_conversation_parity.py` (E54) compares `kind`, `value`, `observation_id`, `captured_at`, `source_as_of` and `freshness`. It does not compare the label, so it passes.
**Related, pre-existing.** S14 AR5 uses the same key list (`research_reads.py`). It is outside this ticket.

Correction instruction:
- Behaviour: each finding of CR3 and CR4 gives its label (assertion field, interpretation predicate or metric definition), and the two answer views show it. It stays inside the governed read. The reply budget and the text cut also apply to it.
- Regression test first: in E54 use one observation with at least two metrics. Expected: each finding has the label of `finding['detail']` from the owner read, and the EN and KO display texts have it. A missing label must fail the test.
- Scope limit: no change to the owner read, the selection or the result page. The key name and the label text are free (not binding).

