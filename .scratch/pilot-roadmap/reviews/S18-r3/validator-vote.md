# S18 round 3: Validator vote

Activation output:
- `pwd`: /Users/makinarocks/smi-h2/sources/validator/6039700de48a4730a1585f4dede258ce/tree
- `git rev-parse HEAD`: 560e3546009ce1631f95d864cb803bcaa43f0309 (equal to the pinned SHA)
- `git branch --show-current`: empty (detached HEAD)

| ID | Vote | Severity | Input | Own reproduction |
|---|---|---|---|---|
| C1 | REAL | MINOR | real path; the visible effect needs a rare order of the server checks | yes |
| C2 | REAL | MINOR | synthetic population (2,000 held IDs) | yes |
| C3 | REAL | MINOR | synthetic population (2,000 held IDs) | yes |
| C4 | REAL | MINOR | real (documented X promotion) | yes |
| C5 | REAL | MINOR | real (filter panel) | yes |

I did not open another vote, a hunt file or a hunter probe. No two candidates have one root cause. My database probe is managed run `validator-20261223063744-544` (2 passed). The Node probes use the real client modules with the repository test harness. I did not run the full suite.

## C1: replay policy pages are not in the replay envelope

**Vote: REAL, MINOR.**

The requirement covers policy pages:
- R10: "the earliest `checked_at`, the earliest `display_valid_until` and a `frontier` map with one entry for each applied page".
- R5 and R9 use the word "applied" for policy pages: "An applied `restart_required` or `root_unavailable` page".
- S18-G14: "a frontier map of all page frontiers". Its card gives the rule "the lease is the minimum over all replay pages".

The code adds metadata only in the `outcome.page` branch of `replayStep` (`graph-state.mjs`). The policy branch adds none.

Reducer probe. The branch page has 00:00:00 and 00:00:30; the seed page has 00:00:05 and 00:00:35:
```
C1 root_unavailable true 2026-10-01T00:00:05+00:00 2026-10-01T00:00:35+00:00 ["seed:0..:0"]
C1 restart_required true 2026-10-01T00:00:05+00:00 2026-10-01T00:00:35+00:00 ["seed:0..:0"]
C1 ok (control) true 2026-10-01T00:00:00+00:00 2026-10-01T00:00:30+00:00 ["b:a7b2..:0","seed:0..:0"]
```
Mounted probe (`root_unavailable`; the gap is the time from the policy check to the seed check):
```
C1 mounted gap 5000 policy page true nodes withheld after ms 30000 expired
C1 mounted gap 5000 policy page false nodes withheld after ms 25000 expired
C1 mounted gap 200 policy page true nodes withheld after ms 30000 expired
C1 mounted gap 200 policy page false nodes withheld after ms 29800 expired
```
Real PR output of both policy statuses:
```
restart_required  checked_at ...49.710649  display_valid_until ...19.710649  expiries []
root_unavailable  checked_at ...49.783279  display_valid_until ...19.783279  expiries []
```

**Severity sentence:** AC5 R10 fails ("one entry for each applied page"), and a normal policy page reaches it, but the only result that a user can see is a later deadline in a rare order of the server checks, which is MINOR on the REVIEW.md scale ("wrong result on a rare reachable input").

Reasons for MINOR and not MAJOR:
- A policy page has no item, so `_result` in `pages.py` gives it no expiry. Its deadline is only its own check time plus the maximum age. It never carries an earlier source expiry.
- The owner gives `restart_required` only for a read with a cursor. Page 1 of the same target is then already in the envelope with an earlier check time. For this status the times are correct on the real server, and only the frontier entry is missing.
- A `root_unavailable` first page makes the deadline late only when the server checked it before every other page of the replay. The replay sends the seed read first and all first pages together. The error is the time between those checks. The 5 s of the candidate comes from its stub.
- The items that stay on the screen still obey the deadlines of their own pages. `freshness.mjs` requires a non-empty frontier and does not compare its entries.

**CORRECTION INSTRUCTION (C1)**
- Behaviour (binding: R10, S18-G14, S18-G15): the envelope of a replay with no failed page includes the `checked_at`, `display_valid_until` and `frontier` of each applied policy page (`restart_required` or `root_unavailable`, first or later page, seed or branch). Its key is `<target>:<page index>`, and the index is the number of pages that the replay applied for that target before it. The policy page still ends only its own target. A target that leaves the replay (S18-R1-C1) still takes its entries with it.
- Failing test first, in `tests/client/graph-state.test.mjs`: `S18-R3-C1 E109 E110 a policy page in a replay is in the replay envelope`.
  - Input: `new Session().start().expand('A')`, `revalidate`; answer A with a policy page that has 00:00:00, 00:00:30 and frontier `policy`; answer the seed with 00:00:05, 00:00:35 and frontier `seed`. Run it for `root_unavailable` and `restart_required`.
  - Expected: `replayResult.ok` is true, `checked_at` is 00:00:00, `display_valid_until` is 00:00:30, and the frontier has two entries, one with the key `<key of A>:0`.
  - Second case: A has two applied pages, and page 2 of the replay gives `restart_required`. Expected: entries `:0` and `:1` for A.
  - Control: collapse A after its policy page and before the seed page. Expected: only the seed entry.
- Checker: in the R10 oracle of `tests/client/graph-state-check.mjs`, remove the exclusion of the two policy statuses from the expected frontier count. Add one mutation that drops the policy metadata and must fail with R10.
- Scope: the policy branch of `replayStep`, the tests and the oracle. No change to `freshness.mjs`, the server, the `lease` effect or the policy removals.

## C2: a client bound cuts a page in sorted ID order

**Vote: REAL, MINOR.**

R12: "applies its entities in page order up to the entity bound, then its relationships in page order whose two endpoints are held". `admit` goes through `parts.members`. For a branch, `pageParts` fills that from `memberships`, which `pages.py` sorts by ID. The items of a real page have traversal order:
```
C2 real page: nodes in membership order False, edges in membership order False, same sets True, 5 nodes, 8 edges
```
Reducer probe with one free place:
```
C2 entities page order 90002,90001 kept [ 90001 ] held 2000 bound true
C2 relationships page order 90002,90001 kept [ 90001 ] bound true
C2 chain root..->90002->90001: kept [ 90001 ] relationships kept 0 (page order would keep 90002 and its edge)
```
The chain case shows the effect: the screen keeps the far entity with no edge and drops the near entity that connects it. The seed is correct for entities, because `pageParts` takes its members from the items of the page.

**Severity sentence:** AC5 R12 fails ("in page order"), but only when 2,000 IDs are held, and no file or documented path in this repository produces that population, so the input is synthetic and MINOR is the maximum.

This is not S18-R2-C6: in the relationship case, every relationship has two held endpoints.

**CORRECTION INSTRUCTION (C2)**
- Behaviour (binding: R12): when a bound cuts a page, the kept entities are the first ones in the order of `data.nodes`, then the kept relationships are the first ones in the order of `data.relationships` with two held endpoints. This applies to ordinary pages and to replay commits, because both use `admit`.
- Membership IDs with no item in the page (`omitted_oversize`) stay in the membership as now. Non-binding: put them after the items of the page.
- Failing tests first, in `tests/client/graph-state.test.mjs`:
  - `S18-R3-C2 E21 R12 a cut page keeps its entities in page order`. Input: 1,999 held entities, then a page with `nodes` [90002, 90001] and a sorted membership. Expected: 90002 is held, 90001 is not, `bound` is true.
  - `S18-R3-C2 E115 R12 a cut page keeps its relationships in page order`. Input: 1,999 held relationships, then two relationships with held endpoints in the order [90002, 90001] and a sorted membership. Expected: 90002 is held.
  - Repeat the entity case through a replay commit.
  - Control: with no cut, the membership holds the same set as before.
- Scope: the order of `members` in `pageParts` (or the loops of `admit`) and the tests. Do not change the server order, the value precedence (S18-G11) or the known issue S18-R2-C6.

## C3: a Reload keeps the old cut flag

**Vote: REAL, MINOR.**

R14: `reload` "replaces the whole membership of the target with it; the user loads later pages with Load more". E108: "Load more offered when page 1 has a cursor". `applyPage` sets `bound: item.bound || admitted.cut` also when it replaces the membership.
```
C3 after cut: held 2000 bound true
C3 reload offered true
C3 after uncut Reload: held 52 pages 1 cursor c1 bound true loadMore false notice 1
C3 after the next good replay: bound false loadMore true
```
One more instance with an ordinary cause: a lost poll, then Retry, which reads page 1 again:
```
lost poll: retry offered true
after Retry of page 1: held 52 pages 1 bound true loadMore false
```
The screen then shows the client bound notice with only 52 held entities. `replaceWithReplay` calculates the flag again, so the next good replay corrects the state.

**Severity sentence:** AC5 R14 and row E108 fail ("Load more offered when page 1 has a cursor"), but the flag needs a cut at 2,000 held IDs, which only a synthetic population gives here, and the next good replay ends the wrong state, so it is MINOR.

**CORRECTION INSTRUCTION (C3)**
- Behaviour (binding: R7, R12, R14): when a page replaces the membership of a target, the cut state of the target comes only from that page. When a page is added to the membership, an earlier cut stays.
- Failing test first, in `tests/client/graph-state.test.mjs`: `S18-R3-C3 E108 R14 an uncut Reload ends the client bound of its target`.
  - Input: B holds 1,900 entities; A page 1 has 50 and page 2 has 60, so page 2 is cut; collapse B; `revalidate`, and A gives an error with the retry kind `new-human-request`; `reload` of A gives an uncut page 1 with a cursor.
  - Expected: `bound` is false, `loadMore` is offered for A, and `clientBoundNotices` does not name A.
  - Second case: the replay read of A is lost, then `retry`. Same expected result.
  - Controls: a Reload whose page 1 is cut has `bound` true and no `loadMore`; an uncut page added after a cut keeps `bound` true.
- Scope: the `bound` value in `applyPage` and the tests. No change to `pageBound`, `offers` or the page bound of 8.

## C4: the promotion reason has no text

**Vote: REAL, MINOR.**

`RecentXMapper.normalize` always writes the reason `source_did_not_return_author` for `author_account`. `GRAPH_ATTRIBUTE_REASON_TEXT` has only three codes. I ran the real promotion, the real graph search and page, and the real display function:
```
C4 reasons [('author_account', 'not_returned', 'source_did_not_return_author'), ('published_at', 'observed', None), ('caption', 'observed', None)]
en: Field: Post author; State: the source did not return it; Value: None; ... Reason: Unknown value
ko: 필드: 게시물 작성자; 상태: 출처가 반환하지 않음; 값: 없음; ... 사유: 알 수 없는 값
```
In the tracked source, the other reasons that reach a displayed attribute are `absent_from_snapshot`, `invalid_source_value` and `missing_stable_id`. All three have a text. `parent_support_purged` belongs to purged support, which the graph does not show.

**Severity sentence:** AC12 asks for the display of "every visible leaf", and the documented X promotion reaches this input, but its list of code sets does not name the attribute reasons, no raw code shows, and the State text in the same record already says that the source did not return the author, so this is a lost explanation and MINOR.

**CORRECTION INSTRUCTION (C4)**
- Behaviour: the reason `source_did_not_return_author` shows its own text in EN and KO. A reason that no installed mapper writes still shows `graph.code.unknown`.
- Failing tests first, in `tests/test_graph_display.py`:
  - `test_s18_r3_c4_promoted_x_author_reason_has_its_text`. Input: the `prepared` flow of `tests/test_monitoring_promotion.py`, one promotion, a `KnowledgeGraph` search and page with `include_synthetic=True`, then `_show`. Expected: the entity text holds the new EN and KO texts and not "Unknown value" or "알 수 없는 값".
  - A set test for the prefix `graph.attributeReason.`: the map equals the reasons that the installed mappers write. `test_e46_each_graph_code_map_equals_its_owner_set` does not compare this map now.
- Scope: one entry in `GRAPH_ATTRIBUTE_REASON_TEXT`, the key `graph.attributeReason.source_did_not_return_author` in EN and KO, and the tests. No change to the mapper or to stored values.
- Non-binding text: "The source did not return the author".

## C5: the document gives the wrong rule for a blank filter

**Vote: REAL, MINOR.**

`docs/local-review.md:636` says: "A blank filter sends no key, so the saved default applies." AC6 says that with both limits blank the read sends the saved `neighbor_limit` and that value plus 1. In each other case a blank field sends no key, and the server default applies.
```
C5 filters {} -> query {"relationship_limit":"5","node_limit":"6"}
C5 filters {"node_limit":"8"} -> query {"node_limit":"8"}
C5 filters {"relationship_limit":"7"} -> query {"relationship_limit":"7"}
```
Real PR route, saved `neighbor_limit` 20:
```
C5 server traversal {'node_limit': 8} 8 50
C5 server traversal {'relationship_limit': 7} 51 7
C5 server traversal {} 51 50
```
Both parts of the sentence are wrong: two blank limits do send keys, and a missing key never gives a saved value. The code follows AC6.

**Severity sentence:** AC18 row E40 ("each file shows the new behaviour") fails for this sentence, and a normal use of the filter panel reaches it, which is "doc drift that misstates behaviour" and therefore MINOR.

**CORRECTION INSTRUCTION (C5)**
- Behaviour (binding: AC6, AC18): the document states the three cases. Both limits blank: the read sends the saved relationship bound and that bound plus 1. One limit blank: the server default applies to it (51 nodes or 50 relationships). Each other blank filter: no key, and the server default applies.
- Failing test first, in `tests/test_graph_docs.py`: add to the `docs/local-review.md` entry of the E40 table the removed text "A blank filter sends no key, so the saved default applies." and the required new sentences.
- Scope: that paragraph and its test. No code change.
- Non-binding, same wording in the client: `graph.filters.directionAny` ("Not set (the saved default)" and "설정하지 않음(저장된 기본값)", `catalogs.mjs:1992` and `:4381`). A saved search has no direction; the server default is `both`. The candidate does not name these texts, so the coordinator decides whether to include them.

```jsonl
{"candidate": "C1", "voter": "validator", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C2", "voter": "validator", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C3", "voter": "validator", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C4", "voter": "validator", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C5", "voter": "validator", "vote": "REAL", "severity": "MINOR", "own_repro": true}
{"candidate": "C6", "voter": "validator", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
{"candidate": "C7", "voter": "validator", "vote": "REAL", "severity": "MAJOR", "own_repro": true}
```
