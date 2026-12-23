# S18 round 3 correction check — Validator vote (S18-r3-check)

role: validator · generation: 4510368bdadc4af889c6342eeed9741d · dispatch_id: S18-r3-check
Model: claude-opus-5-5

## Step 0

```
pwd: /Users/makinarocks/smi-h2/sources/validator/4510368bdadc4af889c6342eeed9741d/tree
git rev-parse HEAD: fc0cd2df9099be392a5b5655211ca81b38cd2b55
git branch --show-current: (empty: detached HEAD)
git diff --quiet 2b38fe70 HEAD -- src tests tools docs: no difference (the product files equal 2b38fe70)
```

Scope: `git diff 3ee521618615a9aaaf3e88ac28792608ba3a2a61 2b38fe70 -- src tests tools docs` (10 files, +260 / −42).

## Result: 2 findings, both MINOR (0 BLOCKER, 0 MAJOR)

### S18-R3CHK-V1 (MINOR, real input): P6 made a base assertion of tests/test_graph.py unable to fail (`'visible caption' not in hidden`)

- Class: test-oracle (an existing assertion became weaker, S18-Q9).
- Where: `tests/test_graph.py:580-583`. P6 assigns `hidden` again, at line 580 (`hidden = request(url, path=labelled_path)[2]`). Line 583 (`assert 'visible caption' not in hidden`) was base line 561. That line is not in the P6 list. It now reads the labelled path and no longer reads the selected path after the revocation.
- Expected: S18-Q9 says "weaken no assertion". The P6 instruction says "Scope: only the lines that S18-Q9 lists", and the sign-off pack says that no base assertion became weaker.
- Actual: the selected path holds the caption before the revocation, so the base line could fail. The labelled path (the content entity as the root, outgoing) never holds the caption, because a PR membership never holds its root. So line 583 now cannot fail.
- Reproduction: managed run `validator-20261223122840-14652`, with a probe that repeats the setup of the test (1 passed):
  ```
  PROBE before revoke: selected caption True FIRST False
  PROBE before revoke: labelled caption False FIRST True
  PROBE after revoke: selected root_unavailable caption False
  PROBE after revoke: labelled root_unavailable caption False
  ```
- Why MINOR: the product is correct (after the revocation the selected page holds no caption). The defect is a weaker owner check of the same class as P6 (MINOR). The statement for the sign-off pack is not correct until this is corrected.
- CORRECTION INSTRUCTION: keep the body of the selected path after the revocation for `'visible caption' not in ...`, and add a positive control (`'visible caption' in page` before the revocation). Read the labelled path into a separate variable for the `FIRST`/`SECOND` checks. Change only these lines of the test. No product change.

### S18-R3CHK-V2 (MINOR, synthetic, checker only): the R10 frontier count uses the reducer's own `replay.metas`, so the checker misses a policy page that is dropped when another target is still pending

- Class: test-oracle (the oracle uses the implementation's own state).
- Where: `tests/client/graph-state-check.mjs:533-535`. The expected frontier size is `before.state.replay.metas` (the reducer state) plus 1 for the finishing response. A policy page that is not the last event of the replay is counted only if the reducer has already recorded it.
- Expected (request: "positive oracle, not copied from the reducer"; contract line 167: "the R10 frontier count of a replay with no failed page includes each applied policy page"): the oracle counts the applied replay pages from its own model of the events.
- Actual: the summary mutation `S18-R3-C1` fails with R10, but only in the orders where the policy page ends the replay. I ran a narrower mutation of the same line. It drops the policy metadata only while another replay target is not done:
  `metas: Object.entries(replay.targets).some(([k, e]) => k !== key && !e.done) ? replay.metas : [...replay.metas, replayMeta(key, entry.pages.length, envelope)]`
  `check({module, firstOnly: true, depth: 8})` gave `[] 49349 23.674s`, and `depth: 10` (the default profile) gave `[] 464931 263.017s`. The checker found no violation.
- Mitigation: the product code is correct. The unit test `S18-R3-C1 E109 E110 a policy page in a replay is in the replay envelope` answers A (the policy page) before the seed, so it fails for this mutation. My probes for a seed `restart_required` page (first and last) also gave the `seed:0` entry and the earliest times.
- CORRECTION INSTRUCTION (non-binding beyond contract line 167): in the R10 oracle, count the applied replay pages for each target from the model's own record of the replay `response` events. That is each governed `ok`, `empty`, `restart_required` or `root_unavailable` page of a target that is still open. Do not use `before.state.replay.metas` for this count. Add the narrower mutation above to `R3FIX_MUTATIONS`; it must fail with R10. No product change.

## Checks with no finding

- **C1** (`graph-state.mjs:451-483`): `replayStep` has three outcome branches. The page branch and the policy branch both append `replayMeta`, with the index = pages applied before (`entry.pages.length` for the policy page). The failed branch fails the replay, as R10 requires. A policy page is applied only through `replayStep` in replay mode. The superseded `restart_required` page (`response`, R6) applies only removals, does not join the replay and has no meta. That is correct: it is not an applied replay page. `leaveReplay` filters metas by `target`, so a collapsed target takes its entries with it (confirmed by the control test). Branch keys contain `:`, and the oracle uses `lastIndexOf(':')`, which handles that. My probes: a seed `restart_required` page first or last gives `seed:0` with 00:00:00/00:00:30 and the branch entry. Contract R10 (line 94), AC15 (line 167) and client AGENTS.md agree with the code. `freshness.mjs`, the server and the `lease` effect are unchanged.
- **C6** (`graph.mjs:362-447`): `labels` gets entries only through `staticText`. All 22 `staticText` call sites (some in loops) are in the mount, before `render`, and none is in a render function. Every `text(` call in `renderFormStatus`, `renderStatus`, `renderHeader`, `renderTargets` and `renderList`, and the `textContent` writes of `renderCanvas`, are in a region that `render` empties first with `replaceChildren`. `render` runs on each locale change (the same as at the base). `labels` no longer grows at each render. `announcement` holds only counts and catalog keys. The inspector clears through `inspect` (UNAVAILABLE while withheld, and `inspect(null, null)` on close). Field errors and `filterStatus` were plain `textContent` at the base too, so this change adds no new defect there. Positive control: with the base `graph.mjs` in a scratch copy, the 3 new C6/C7 tests fail (`pass 0, fail 3`). On the tree, `tests/client/graph.test.mjs` passes 62 of 62.
- **C7**: the list heading is `graph.list.items` (EN "Entities and relationships", KO "엔티티와 관계"). `graph.list.seed` is only in the seed-member row span (`graph.mjs:828`, test: seed pages `members.entities`). The removed key `graph.list.relationships` has no reference. `node tools/check_client.mjs`: "Client catalogs passed: 2387 keys in EN/KO; 1089 references checked". The order, the 50-row slice and the row controls are unchanged (only the heading line changed). `graph.seed.title` ("Entity matches") is still the heading of the seed target section, which is correct. Contract P31/AC10, `docs/user-guide.md:1048` and client AGENTS.md agree. With the base catalogs and the base `graph.mjs`, the C7 test fails.
- **P6**: every listed line is changed. Base 528→543 (with a control without the observation filter, 541), 544→560-562 (`both`, with a control), 559/560→581/582 (labelled path, with the control at 575), 299→300 (seed page, with the control `json.dumps(...) in page`), 550→569, 540/543/554→555/560/573 (`supports()`). The only weaker check that I found is V1 (line 583, not listed).

Commands run: focused Node tests (`graph.test.mjs` 62/62; the 3 `S18-R3-C1`/round 3 tests of `graph-state.test.mjs` 3/3), `node tools/check_client.mjs`, two checker runs on a scratch mutation, one managed database probe. I did not run the full suite.
