Vote: REAL
Severity: MINOR
own_repro: true

Evidence:
- Activation: cwd `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; detached HEAD (branch output empty).
- Independently ran the installed `RecentXMapper.normalize` over the documented promotion payload shape and rendered its emitted `author_account.reason` with `graphDisplayAt(GRAPH_DISPLAY.entity.fields.attributes.item, attribute, ['reason'])` in both locales.
- Commands, from the pinned cwd: `/Users/makinarocks/smi-h2/environments/review/1989800833cc4a98ab2d28b78a8e5e5e/bin/python -B /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C4-1/producer.py > /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C4-1/attribute.json`; then `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/vote-C4-1/probe.mjs`.
- Literal successful output:
```text
mapper_field=author_account
mapper_state=not_returned
mapper_reason=source_did_not_return_author
registered=false
en=Unknown value
ko=알 수 없는 값
```
- `graph-display.mjs:9` documents each map as one owner code set; C5.6 requires rendering every code of every owner set in each locale. The reason is a normal installed code, so the unknown-code fallback does not discharge completeness. AC12 supplies the shared display/catalog obligation.
- Reachable through the selected-recent promotion documented at `docs/user-guide.md:964` onward and `docs/monitoring.md:398`. `promotion/store.py:98` installs this mapper; `canonical.py:120–124` stores its reason unchanged; `graph/store.py:246–248` forwards the attribute unchanged. This is a real producer path, not a synthetic-only code.
- `graph-display.mjs:73–77` omits that reason; shared ATTRIBUTE at `:382` affects entity and page node rendering in EN and KO. The main `not_returned` state remains meaningful, limiting the impact to a missing explanation; MINOR is appropriate.
- Baseline has the mapper and lacks `graph-display.mjs`; this consumer mismatch is introduced in the reviewed range. No database/provider/full-suite command was run.

```jsonl
{"candidate":"C4","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
```
