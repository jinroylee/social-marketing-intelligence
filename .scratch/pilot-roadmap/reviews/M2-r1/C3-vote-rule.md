# C3: four reviewer votes (written 2026-12-29; the Validator had finished, but the coordinator had not opened its result)

- Codex lead's voters: REAL MINOR (own_repro true), REAL MINOR (own_repro false). The files were saved at 18:04, after the content notice of 18:03. The coordinator saw them only after the fallback votes.
- Claude fallback lead's voters: NOT REAL (own_repro true), NOT REAL (own_repro true). Both name a text that supports the candidate: `src/smi_review/monitoring_reads.py:161`.
- All four voters were blind and had the same brief. No vote is dropped. The result is 2 to 2, thus the Validator's vote decides C3. `tools/tally.py` reads only two reviewer votes, so its line for C3 does not count.
