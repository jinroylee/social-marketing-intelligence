DONE
Head SHA: 6a47bd19cbf398da86d5d4cbff865593fbd7f55c (control checkout, `coord/pilot-roadmap`; the two files below are written and not committed)
Outcome: succeeded
Report path: .scratch/pilot-roadmap/answers/H3-r1-decisions.md
Files modified:
- .scratch/pilot-roadmap/answers/H3-r1-decisions.md (new)
- .scratch/pilot-roadmap/dispatch/H3-r1-ans.result.md (new)

Counts by decision:
- Items: 2. Confirmed as the Implementor reads them: 2 (K1, K2). Changed readings: 0.
- Contract conflicts named, with the governing statement: 1 (C10, for K2: AC6 and rows R12, R19, R20 govern; the corpus definition changes).
- Contract text: 1 block inserted in AC10 (K1), 1 block inserted in the definition *Resolution corpus* (K2), 1 sentence appended to AC16 (K2).
- Rows: 2 added (R148, R149), 1 changed (R146), 0 removed.
- Constraints: 2 new (43, 44), 0 revised.
- Escalations: 0. Spec requirement changes: 0.

Summary:
- K1: confirmed. The four `invalid_monitoring_topic_<field>` codes are recent-registry codes by the AC10 table as written, and the appendix entry is the correct record of the codes and their baseline site. The loop with registry constants bound to a target named `code` is accepted; no mapping is added. Wording is added all the same: an AC10 block, R148 (the emitted code for each field, the field order, a concatenation in a slot, operator `REASONS` without the four codes) and a clause in R146. Reason: no baseline test names these four codes, and no row had a concatenation in a slot.
- K2: confirmed. `tools/docs_freshness_allowlist.toml` is never part of the resolution corpus, by path, in the real tree and in synthetic trees. It stays in the repository listing. No other file leaves the corpus. This is contract text (definition), a row (R149) and a constraint (44). `docs/development.md` states it (AC16).
- One correction of an earlier statement of mine: the round-0 rationale for G38 said that the baseline has one site that builds a code. There are two in covered slots (`src/smi_costs/contracts.py:13`, `src/smi_monitoring/recent/store.py:124`). The G38 decision does not change. A third built code (`src/smi_ingestion/adapters/tiktok_keyword/__init__.py:215`) is in the excluded ingestion vocabulary and stays unchanged.
- The K2 defect came from the round-0 corpus definition together with the whole-token rule; the Implementor's exclusion is the smallest correction.
- Facts were read from the baseline `fb3552c` and from the writer tree at `ec4ccb7`. In the writer tree the code change for K1 and the corpus exclusion for K2 are present. I did not find the K2 sentence in the writer tree's `docs/development.md` with a text search; AC16 now requires it.
- No test, database operation, product-file change, commit or credential-file read was done.
