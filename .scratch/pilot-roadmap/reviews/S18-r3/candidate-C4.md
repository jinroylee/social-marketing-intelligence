## Candidate C4

Lens(es): L4. Primary class tag: `registry-drift`. Proposed severity: **MINOR**.

PRE-EXISTING: **no**. Baseline checked with `git show 6ae04fc7d86b72dc17950848e80fb9cbfa996219:<path>`; evidence in baseline-checks.md. The graph display module/map is absent at baseline; the installed producer is pre-existing, while this new consumer mismatch is introduced in S18.

# S18-R3-L4-1 — Installed promotion attribute reason is absent from the graph registry

- Class: `registry-drift` (C5.1).
- Severity: **MINOR**.
- Location: `src/smi_review/static/client/graph-display.mjs:73` (consumer map); emitter `src/smi_monitoring/promotion/mapper.py:26`.
- Expected: S18 AC12 requires the visible PR leaves to use their EN/KO catalog texts; the public display-module contract at `graph-display.mjs:9` says each `GRAPH_*_TEXT` map covers one owner code set. Catalog C5.1 requires tracing every emitter and consumer. The installed reason `source_did_not_return_author` should retain its meaning (“the source did not return an author”), like the other installed attribute reasons.
- Actual: `RecentXMapper.normalize` always emits this reason for `author_account`. `CanonicalWriter` stores it unchanged (`src/smi_ingestion/canonical.py:120`–124), and graph projection appends the assertion unchanged (`src/smi_knowledge/graph/store.py:246`–248). The new graph reason map has only `absent_from_snapshot`, `invalid_source_value`, and `missing_stable_id`, so this normal reason shows the generic “Unknown value” in EN and KO. The reason itself is no longer explained.
- Real input: selected recent X promotion is a documented path (`docs/user-guide.md:964`–980; `docs/monitoring.md:398` explicitly says normal publication/query readers consume its support). The probe runs the actual installed mapper and passes its emitted reason to the actual graph display leaf. It requires no database or provider call.
- Reproduction (run from the pinned source tree):

  ```sh
  /Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/producer.py "$PWD" > /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/attribute.json
  node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l4/probe.mjs
  ```

  Relevant literal output:

  ```text
  producer_reason=source_did_not_return_author
  registered=false
  en=Unknown value
  ko=알 수 없는 값
  ```

- Every instance found: one missing code, consumed through the shared `ATTRIBUTE.reason` schema at `graph-display.mjs:382`; this affects both `GRAPH_DISPLAY.entity` and the `page.nodes[]` entity schema, and both locales. Catalog entries are absent from both the EN block near `catalogs.mjs:2141` and KO block near `catalogs.mjs:4530`. `git grep` across the tracked emitters found no other reachable missing attribute reason; `parent_support_purged` is emitted only by the purge path and is not claimed here.
- Decided-list overlap: none.
