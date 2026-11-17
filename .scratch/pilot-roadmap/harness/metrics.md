# Harness metrics

Harness v1 (legacy loop: one Reviewer, one Validator, Answerer on request). Source rows: `ledger.jsonl`. S05 was never run.

| Ticket | First-round PASS | Rounds to pass | Accepted by tag/severity | Raised | Accepted | Lens precision (legacy single review) | Answerer overrides | Escaped defects | Codex quota used | Wall time | Stops for user |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S01 | no | 2 | doc-drift MINOR×1 | 1 | 1 | 1.00 (1/1) | 0 | 0 | ≈68–100 points of one 5h window, est. [^q1] | 5h08m [^w1] | 0 |
| S02 | no | 3 | hostile-input MINOR×4, composition-order MINOR×1, behaviour-change MINOR×1 | 6 | 6 | 1.00 (6/6) | 0 | 4 | ≈90 points of one 5h window plus an unmeasured share of the previous window, est. [^q2] | unknown, ≥5h01m [^w2] | 0 |
| S03 | no | 3 | registry-drift MINOR×1, doc-drift MINOR×1 | 2 | 2 | 1.00 (2/2) | 0 | 1 | unknown, ≥9 points [^q3] | 7h10m [^w3] | 0 [^s3] |
| S04 | **yes** | 1 | none | 0 | 0 | n/a (0/0) | 0 | 0 | ≤84 points of one 5h window, est. [^q4] | 1h49m [^w4] | 0 |
| S06 | no | 2 | behaviour-change MINOR×1, registry-drift MINOR×1 | 2 | 2 | 1.00 (2/2) | 1 [^a6] | 0 | ≈96 points, ~10 + ~86 across two 5h windows, est. [^q6] | 4h59m [^w6] | 0 |
| S07 | no | 4 (one extra round authorized by the user) | composition-order MAJOR×3, composition-order MINOR×1, text-unicode MAJOR×2, text-unicode MINOR×3, spec-intent MAJOR×1, doc-drift MINOR×1 | 13 (12 unique) | 11 | 0.92 (11/12 unique; 11/13 lines = 0.85) [^p7] | 1 [^a7] | 7 [^e7] | 5h: ≥103 points measured in 2 windows, ≥2 further windows unmeasured; weekly: ≥20 points [^q7] | 27h07m [^w7] | 4 [^s7] |
| **Total** | 1/6 | 15 rounds (mean 2.5) | composition-order 5 (MAJOR 3, MINOR 2), text-unicode 5 (MAJOR 2, MINOR 3), hostile-input 4 (MINOR), doc-drift 3 (MINOR), behaviour-change 2 (MINOR), registry-drift 2 (MINOR), spec-intent 1 (MAJOR) | 24 (23 unique) | 22 | 0.96 (22/23 unique; 22/24 lines = 0.92) | 2 | 12 | unknown, see per-ticket notes | 49h32m elapsed, 2026-11-07 11:42 to 2026-11-09 13:14 KST [^wt] | 4 |

Accepted MAJOR findings: 6, all in S07 (S07-R1-F1, F2, F3, S07-R2-F1, S07-R2-D1, S07-R3-F1). There were no BLOCKERs.

## Harness v2

| Ticket | First-round PASS | Rounds to pass | Accepted by tag/severity | Raised | Accepted | Lens precision (accepted/raised) | Answerer overrides | Escaped defects | Codex quota used | Wall time | Stops for user |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | no | not passed: 6 rounds (5 + 1 extra granted by the user), closed with 4 known issues [^h1k] | behaviour-change BLOCKER×1, MAJOR×4, MINOR×4; hostile-input MAJOR×5, MINOR×3; spec-intent MAJOR×4, MINOR×6; doc-drift MINOR×6; text-unicode MINOR×4 (+ text MINOR×1); registry-drift MAJOR×1; composition-order MINOR×1; test-gap MINOR×1 | 56 | 41 by vote + 3 by Answerer = 44 | 0.79 (44/56) | 10 (7 reject, 2 accept, 1 out of scope) [^h1a] | 29 lines marked escaped; 9 regressions of an earlier correction [^h1r] | unknown; ≥3 full 5h windows (one quota stop at 21:40, 16 Nov); weekly ≈63%→49% over rounds 3–6, est. | 23h40m elapsed, 2026-11-16 10:30 to 2026-11-17 10:10 KST, incl. ≈2h20m quota wait and ≈7h50m waiting for the user | 3 (NEEDS ATTENTION; CI-limit decision; protected-change sign-off, granted 13:21; green record a61008a) |

[^h1k]: `reviews/H1-known-issues.md`: H1-R6-C1 MAJOR, H1-R6-C2, C3, C4 MINOR. Ledger counts; accepted per round 11+1, 6+1, 10, 6, 4, 4 (vote + Answerer).
[^h1a]: Answerer outcomes that differ from the vote count: ANSWERER-REJECT ×7, ANSWERER-ACCEPT ×2, ANSWERER-OUT-OF-SCOPE ×1. Four more accepted findings were narrowed in scope by the Answerer.
[^h1r]: H1-R3-C1, C2, C5, C8; H1-R4-C1, C2, C3; H1-R5-C1; H1-R6-C4.

## Method

- **Counts come from `ledger.jsonl`.** A finding line is any reviewer, Validator ("V") or interrupted-draft ("D") finding. Items labelled "observation" or "not a finding" are excluded. One example is S06 r2 O1, which the Validator recorded as "REJECT as a required correction" but which the Reviewer had labelled an observation.
- **Accepted** means ACCEPT, PARTIAL or ANSWERER-ACCEPT. **Raised** counts every finding line, including Validator-raised V-findings (S03-R1-V1, S07-R3-V1); all of them count toward the single legacy lens.
- **S07-R2-D3 is a duplicate.** It is the interrupted draft's F2, the same defect as the fresh review's S07-R2-F1, and it was never judged separately. It is in Raised, but it is left out of the "unique" precision figure and of the escaped count.
- **Tags follow research §1.2 except S07-R2-F1.** That finding is tagged spec-intent, not text-unicode: the Validator rejected it as not established by the written requirements, and the Answerer resolved it as a product-owner amendment (`answers/S07-r2-clarification.md`). Some single-tag choices are judgement calls: S06-R1-F2 (registry-drift, with a doc-drift part), S07-R1-F3 (composition-order; it could be read as hostile-input or behaviour-change) and S07-R2-D1 (text-unicode; it could be read as composition-order).
- **Answerer overrides** count findings where the Answerer put a Validator REJECT back in scope (S06-R1-F1, S07-R2-F1). S06-R1-F2 also had its PARTIAL correction widened by the Answerer (`answerer_widened_scope`). That is not counted as an override.
- **Escaped** means the defective code was already present at the head of an earlier reviewed range of the same ticket. Each case was checked with `git show <sha>:<path>`: S02 at `09d61d3`, S03 at `3123432`, S07 at `5bf253f`/`d410245`, and S07-R3 also at `325c200`. No cross-ticket escape was found.
- **Rounds** count only delivered review rounds. The interrupted S07 r2 attempt 1 is not a round.
- **Quota.** All three Codex roles share one account. A 5h-window reading is "% left", so points used = earlier % − later %, plus 100 − reading across a reset. A reset is assumed to restore 100%, and the window start is inferred as the reset time minus 5h. Usage overlapping another ticket is attributed by time. The weekly limit was first read on 2026-11-08 13:38, so weekly use before S07 is unknown. Nothing in the tracker measures Claude (Reviewer) quota.
- **Wall time** runs from the ticket's first dispatch to its COMPLETED timestamp in `orchestration-state.md`. It includes holds, stalls and waits for the user, and tickets can overlap (S02 started while S01 r2 validation ran). Dispatch times given in Z are converted to KST (+09:00).
- **Stops for user** count the times the orchestrator asked the user and waited. Incidents the user found or fixed on their own initiative are not counted.

[^q1]: 32% left at ~04:40Z (13:40 KST) gives ≥68 points by then. The window was exhausted ~14:55 KST, shared with S02 phase 1. S01 r2 validation finished after the 16:34 reset, unmeasured.
[^q2]: Window reset 16:34 (100%) → 10% left at S03 dispatch 20:03 = 90 points. S01 r2 validation (16:36–16:50) used part of this. The intermediate reading was "45% left, resets 21:36". Window-1 use (plan gate, re-polling while blocked) is not measured.
[^q3]: 10% at dispatch 20:03 → 5% at Answerer dispatch → 1% at 20:12 = 9 points. After the 21:36 reset no reading was taken before the window rolled over (the next window reset at 07:38), so implementation, correction r1/r2 and validation r1–r3 are unmeasured.
[^q4]: The window started ~02:38 (inferred from "resets 07:38"): 40% left at 04:04, <25% at validation start 04:49, 16% at S06 dispatch 05:07 = 84 points. That includes S03 correction r2 (docs only) and S03 validation r3 (03:00–03:12).
[^q6]: 16% at dispatch 05:07 → 6% at 05:13 = 10 points. Window reset 07:38 → 49% at 09:04, 39% at 09:10, 21% at 10:01, 14% at S07 dispatch 10:07 = 86 points.
[^q7]: 14% at dispatch 10:07 → 2% at 10:20 = 12 points. Window reset 12:40 → 16% at 14:59, 9% at 15:08 = 91 points. Windows after the 17:42 reset and the overnight reset (98% at 08:30 on 11-09) have no end-of-use reading. Weekly: 24% left at 13:38 (11-08) → 21% (14:09) → 18% (17:44) → 14% (18:24) → 13% (23:31) → 12% (08:30, 11-09) → 6% (NEEDS ATTENTION) → 4% (13:10) = 20 points; 10:07–13:38 is unmeasured. The tracker also gives rates of ≈3 points per 30 min and ≈6 points/hour of Implementor work.
[^w1]: Dispatched 02:42Z (11:42 KST) 2026-11-07, completed 16:50 KST. Includes ~1h41m quota hold (INC-004).
[^w2]: The tracker does not state the S02 dispatch time. The first S02 log timestamp is 14:59 KST (quota limit while the plan gate was blocked), and S02 completed at 20:00 KST, so wall time is ≥5h01m. It overlaps S01 until 16:50.
[^w3]: Dispatched 20:03 KST 2026-11-07, completed 03:13 KST 2026-11-08. Includes ~1h26m quota hold (INC-007) and ~3h coordinator stall (INC-008).
[^w4]: Dispatched 03:16 KST, completed 05:05 KST 2026-11-08.
[^w6]: Dispatched 05:07 KST, completed 10:06 KST 2026-11-08. Includes ~2h27m quota hold (INC-009).
[^w7]: Dispatched 10:07 KST 2026-11-08, completed 13:14 KST 2026-11-09. Includes the quota holds (INC-010, INC-012), the login expiry and reboot (INC-013, INC-014), the overnight Validator approval wait (INC-015) and the user decision on the extra round.
[^wt]: This is elapsed calendar time from the S01 dispatch to the S07 completion, not the sum of the rows. The post-S07 weekly-quota hold (INC-018) is excluded.
[^s3]: The 3h stall (INC-008) was detected because the user asked. That is not counted as an orchestrator stop.
[^s7]: The four stops were (1) 23:52 restoring Codex Full Access for Validator r2, (2) 10:41 approving or restoring for Validator r3, (3) NEEDS ATTENTION after r3, where the user authorized one extra round, and (4) authorizing the Validator-only `/permissions` switch before validation r4. The user's `/login` and choice of Reviewer tab after the reboot are recorded as recovery steps, not orchestrator stops.
[^a6]: S06-R1-F1. The Validator voted REJECT, and `answers/S06-r1-clarification.md` Q1(b) put it back in scope.
[^a7]: S07-R2-F1. The Validator voted REJECT, and `answers/S07-r2-clarification.md` decision (b) put it back in scope.
[^p7]: The only non-accepted lines are S07-R1-F5 (REJECT) and S07-R2-D3 (duplicate, not judged).
[^e7]: The seven escaped defects are S07-R2-F1, F2, F3, D1, D2, S07-R3-F1 and S07-R3-V1. All were present at the round-1 head (`5bf253f`/`d410245`), and S07-R3-F1 and V1 were also present at the round-2 head (`325c200`). The duplicate D3 is not counted.
