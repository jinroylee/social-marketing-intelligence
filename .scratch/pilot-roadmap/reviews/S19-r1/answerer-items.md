# S19 review round 1 — Answerer items

Context: S19 builds both live-page method versions as trusted-constructor options with no product path that selects them (W02 stays open); your plan-gate decisions Q1 and Q2 (option C and option A) and constraint 1 govern. The full candidate text is in .scratch/pilot-roadmap/reviews/S19-r1/candidates.md (item C3).

## C3 — Roadmap spec and plan still say live-page versions are "registered only when W02 is accepted"

- Lens: L4-3.
- Proposed severity: MINOR (stale statement; possibly a product decision on whether the spec or the contract reading governs).
- PRE-EXISTING: no for the defect, yes for the text. The sentence is unchanged from b1f744d (`git show b1f744d:implementation-roadmap/specs/19-monitoring-depth-and-timing.md` line 35 matches); S19 then registered both versions in constructor allowlists (`alerts/store.py:21,173`, `semantic/method.py:14`), which the contract (AC9) and `docs/monitoring.md:214,290` describe.
- Instances: `implementation-roadmap/specs/19-monitoring-depth-and-timing.md:35`; `implementation-roadmap/plan.json:1057`; `implementation-roadmap/source/plan_source.json:1675`. (`plan.json:1040` "enabled only under an accepted W02" remains true.)
- Reproduction: `git grep -n "registered only when W02" 357833f -- implementation-roadmap`.
Question: do the three roadmap files (the S19 spec and the two plan files) have to change so that they agree with the built behaviour (versions are registered in the constructor allowlists and selectable only by the trusted `method_version` argument; enablement in the product still waits for an accepted W02), or is the sentence "registered only when W02 is accepted" acceptable as written (the spec reading governs, the files stay unchanged, no known issue)? If a change is needed, give the exact replacement wording for each instance, in neutral words.
