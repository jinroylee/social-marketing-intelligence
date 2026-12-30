# WRAP-5: ticket history removed from five documents

- BASE `3e8a6e467ce4d8b0f32fa202a31783d17b2a984d`, document commit `a055f057`.
- Lines with a ticket name, a date of the live probe or a `.scratch` path, before and after: `campaigns` 7 → 0, `costs` 5 → 3, `knowledge` 8 → 0, `source-integrations` 15 → 7, `user-guide` 6 → 4. Total 41 → 14.
- No heading changed. No link to `.scratch`, `ORCHESTRATION.md` or `implementation-roadmap` stays.

**Checks.** `tools/check_docs.py` with the freshness check passes. Tests that read the documents: 315 passed, 1 failed. The Node stage and the full suite did not run, as ordered.

**The failure** is `test_s29_docs.py::test_e162`, red since WRAP-2. It compares sentences with an old commit. I recommend to remove it.

**Content changes to know**
- `user-guide`, section 16.3: the demo file now goes to `~/smi-local-demo/recent-x-current.json`, not to `.scratch/local-demo/`. I did not run the recipe.
- `source-integrations`: the link to the retained Bright Data receipt in `.scratch` is gone. The facts of the receipt stay.

**Places that stay because a test demands the text**
- `costs`: "S26 adds five routes", "No rollback to a build before S28", "The email channel (S29)".
- `source-integrations`: "Installed (S24)", "belongs to S31", three sentences with the probe dates.
- `user-guide`: "belongs to S31", "before S28", two lines with the probe dates.

**Places that stay for another reason**
- `source-integrations`: the sentence about the removed directory `.scratch/operational-implementation/` (a path, not a link). Without it, the freshness check fails on an unused entry of `tools/docs_freshness_allowlist.toml`, which is not in my scope. Remove the sentence and the entry together.
- Dates on which a primary source was checked, model and contract version names, data-set names and example dates.

**`schedule-form.test.mjs` (from WRAP-2):** still running, no result.
