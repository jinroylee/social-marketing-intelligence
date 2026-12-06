# S17 round 3 correction verification

Review head: `7f6eba911ffa78dcf6b999001e16687ab8367856`.
Historical correction range: `29c0fa3b9fbfe7893b4c9de22811cbc3c72ce660..a3f86235f83c34549c51eb720d196a3cf3e915e4`.
Full implementation range: `d952b3da4ddb3351559a86db174db381552596ea..a3f86235f83c34549c51eb720d196a3cf3e915e4`.
There are no differences between historical correction head and pinned HEAD under src, tests, tools, docs, pyproject.toml or implementation-roadmap. Source remained read-only; `git status --short` is empty. No live providers or full suite were run.

## Verdicts

Counts: **6 FIXED, 0 NOT FIXED, 1 PARTIAL**. These are seven accepted correction items, not seven new findings.

| Item | Status | Verification at pinned HEAD |
|---|---|---|
| S17-R2-C1 — cap omitted IDs and share one response budget | **PARTIAL** | The specified ID-list correction is implemented across seed, branch, restart and unavailable-root results. The universal AC9 requirement that every admitted page answers HTTP 200 under 1 MiB still fails on public inputs: both capture-time fields can carry arbitrarily long valid fractional-second spellings outside the item/ID budgets. Details and reproduction below. |
| S17-R1-C1 — validation order | **FIXED** | `src/smi_knowledge/graph/pages.py:324` reads ordinal 0 before scan-bound validation at :330, cursor at :339, branch ID at :347. `docs/knowledge.md:468` and supplied contract AC1 agree. `tests/test_graph_pages.py:1456` passed: all three conflicting requests reject synthetic evidence first, then sanitize unreadable ordinal-0 coverage, with no rows written. |
| S17-R1-C2 — restart bounds | **FIXED** | Both callers pass `_limits` at `pages.py:423` and :492; `_restarted` at :552–558 uses those limits with zero actuals and false flags. `tests/test_graph_pages.py:1491` passed all four seed/branch × withdrawal/expiry cases. Docs :443 and contract AC7/E60 agree. |
| S17-R1-C3 — exact-source projection count | **FIXED** | Filtered `members` at `pages.py:479` feed actual count at :486. `tests/test_graph_pages.py:1519` passed counts 1 (O1 only), 3 (unfiltered), 0 (nonmatching observation), with corresponding permitted-member counts. Contract AC7/E01 and docs :433 agree. |
| S17-R1-C4 — original wrong-shaped query JSON instances | **FIXED for the accepted original cases** | `pages.py:254–269` guards owner-loader type/key/attribute failures, coverage object shape and list-of-string unknowns. `tests/test_graph_pages.py:1562` passed all 12 tamper shapes for both seed and branch; :1571 passed source-free HTTP; :1580 passed the unpinned continuation case. The separately decided S17-R2-C2 residuals remain known and were not re-reported or expanded. |
| S17-R1-C5 — repeated/unavailable ID lists | **FIXED** | All three lists pass through shared `budgeted` at `pages.py:571–578`; sorted full sets originate at :435, :422 and :490–491. Both tests at `tests/test_graph_pages.py:1626` and :1667 passed, including a near-cap item, seed withdrawal, and both unavailable lists (2,000 entity + 499 relationship IDs after the seed pair). Five-key metadata and current docs/contract agree. |
| S17-R1-C6 — table count/dictionary | **FIXED** | `docs/data-model.md:26` says 92; the exact schema/dictionary equality test at `tests/test_graph_pages.py:1822` passed, including the four previously missing rows and duplicate detection. Supplied contract E21 agrees. |

## S17-R2-C1: implemented parts and all list instances

`pages.py:43–49` fixes per-list cap 2,000, shared budget 2,500 and fixed order. `budgeted` at :200–213 consumes memberships first, then seed pairs, omitted, repeated, unavailable entities, unavailable relationships. It emits the full count and whether any member was hidden for **all five** truncation keys, including empty lists. There is one call in common `_result`, so seed, branch, restart and unknown-root results share it.

| Growing list / location | Bound and evidence |
|---|---|
| `seed_query_results` | Used ordinals are in ascending order; budgeted at :572. Count/truncated preserved, including more than 2,000 pairs. Literal 2,100-pair test at tests :1797 passed. Each pair has one canonical UUID plus an integer ordinal; installed SQL integer bound keeps its JSON below the 67-byte budget allowance. |
| `omitted_oversize` | Sorted full IDs enter common result at :465/:518, capped at :572/:605; full evidence count retained at :594. Public 4,000-ID and 2,500-ID regressions passed. |
| `repeated_entity_ids` | Full sorted list at :435, capped at :573/:576, original 16,000-ID regression passed. |
| Both `unavailable_ids` lists | Full sorted differences at :422/:490–491, capped at :573–577. Restart and unknown-root paths call common result. Original 3,000-entity and 10,001-per-list regressions passed. |
| `memberships.*.entity_ids/relationship_ids` | Sorted complete page IDs at :515/:521–522; charged at :575 before other lists. Walk counts both returned and oversize nodes/edges toward the node/edge limits (:667–697), giving at most 99 + 50 = 149 IDs. The branch membership/uniqueness tests passed. Membership and omitted ID occurrences each consume budget, as specified. |
| `nodes`, `relationships`, and all nested lists (support, attributes, metrics, aliases, catalogs, source coverage, claim context, unknowns) | Every nested value contributes to canonical item size at :438/:675/:688. A returned first item is at most ITEM_CAP; later returned item sums cannot exceed byte_limit. Seed items are at most 100; branch returned/omitted items at most 149. The array/comma overhead is separate and finite. |
| `expiries` | :566–569/:608 uses only displayed observations in frontier states. At most 100 seed members or 1,000 branch projection members; datetimes serialize to finite ISO strings. The HTTP adapter consumes these into deadline calculation; the envelope does not echo a second expiry list (`src/smi_review/api/contracts.py:99–113,174–202`). |
| `traversal` filter lists | `src/smi_knowledge/graph/store.py:75–90`: six lists, at most ten values each; strings at most 100 characters; closed predicates/bases/kinds and UUID observations narrow these further. Copied at pages :606. |
| `result_statement.uncertainty` | :596 unions query-result unknown codes, whose public producer at `src/smi_knowledge/queries/store.py:117–123` uses five fixed strings. The more numerous per-member unknowns remain inside sized node items. |
| `limitations`, `result_statement.limits`, envelope `allowed_actions` | Five fixed limitations (:50–51/:598/:609), and no actions on this read. |
| Result-statement scope/time metadata | Source coverage scope is the fixed public-producer string (`queries/selection.py:94`). **Capture-time strings are not length bounded and are echoed at pages :591; this is the unresolved response-cap instance.** |

Issued IDs are updated **before** list truncation: seed `page_issued/issued` at `pages.py:453–454` contain returned, every omitted (including unlisted), and cut entities; branch `seen/seen_edges` at :679/:695 include every returned/omitted item. Manifest writes at :463/:513 occur before `_result`. Result capping does not mutate this state. This matches the supplied contract definition “Issued IDs,” AC2 and AC3. Seed cut-ID and earlier-ordinal behavior also have existing public tests (:417/:433/:1386).

Docs `docs/knowledge.md:435–437`, `docs/local-review.md:497` and supplied contract definition/AC2/AC6/AC7/AC8/AC9/E62/E63 consistently name the cap, shared order, five keys, full count, and flags. The arithmetic assurance at knowledge :437 remains false for the metadata counterexample below. API MAX_BYTES, ITEM_CAP, codes, registry and branch traversal were not changed in correction round 2.

## Unresolved verification evidence: capture-time metadata bypasses the response budget

**Candidate ID:** S17-R3-VERIFY-1. Class C2 composition-order / C3 hostile-input / C4 doc drift. **Recommended severity: MINOR**, because this is a rare but reachable public input with an unusually long, valid timestamp spelling. It is **not synthetic** under REVIEW.md: both `GraphScope` and the installed form parser admit it, and the source observation is written and published through public owners. No SQL fabricates facts or tampers stored JSON.

Partial-correction interpretation: the ID-list implementation is fixed; the wider binding AC9/S17-R2-C1 sentence “every page ... HTTP 200 ... at every byte_limit” is not fully fixed. The supplied round-2 acceptance records tally severity MINOR and Validator severity MAJOR. I have not silently converted the tally to MAJOR. If the review lead treats this as residual of an accepted MAJOR (including Validator severity), the protected partial-correction rule would retain MAJOR on this real input; later blind severity voting should decide that interpretation independently.

Expected: supplied contract AC9 and binding constraint S17-R2-C1 require HTTP 200 and raw body ≤ 1,048,576 bytes at every admitted byte_limit. Item admission and oversize skipping must continue to work.

Actual: `src/smi_knowledge/graph/pages.py:591` echoes raw `captured_from` and `captured_to` into result metadata outside all byte/ID accounting. The installed `GraphScope` delegates date validation at `graph/store.py:39–41` to `queries/scope.py:72–76`; `timestamp` at :22–26 accepts arbitrary fractional-second length through `datetime.fromisoformat`. `src/smi_review/graph_views.py:104–107` passes the form value through. A 300,026-byte timestamp with 300,000 fractional zeros parses to an ordinary instant. Beside an admitted 785,726-byte content item, even the page dictionary alone exceeds 1 MiB, before envelope bytes. The HTTP serializer at `src/smi_review/api/contracts.py:217–219` emits HTTP 500 `response_too_large`.

All instances exercised: **both date fields × seed and branch × byte_limit 4,096/default/786,432**. This is new evidence independent of the known SQL-tamper S17-R2-C2.

Literal output of managed public-producer probe `review-20261207005528-85140` (each row had owner_status ok, nodes 1, items_bytes 785726, date_bytes 300026):

| Date field | Page | byte_limit | Page dictionary bytes | Actual HTTP / error |
|---|---|---:|---:|---|
| captured_from | seed | 4096 | 1088919 | 500 / response_too_large |
| captured_from | seed | 262144 | 1088921 | 500 / response_too_large |
| captured_from | seed | 786432 | 1088922 | 500 / response_too_large |
| captured_from | branch | 4096 | 1089595 | 500 / response_too_large |
| captured_from | branch | 262144 | 1089597 | 500 / response_too_large |
| captured_from | branch | 786432 | 1089597 | 500 / response_too_large |
| captured_to | seed | 4096 | 1088919 | 500 / response_too_large |
| captured_to | seed | 262144 | 1088921 | 500 / response_too_large |
| captured_to | seed | 786432 | 1088922 | 500 / response_too_large |
| captured_to | branch | 4096 | 1089595 | 500 / response_too_large |
| captured_to | branch | 262144 | 1089597 | 500 / response_too_large |
| captured_to | branch | 786432 | 1089597 | 500 / response_too_large |

Rerunnable probe command (run from the managed review source; the wrapper supplies the private database binding):

```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -c '
import sys, tempfile, json
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "tests"))
from conftest import stack
from test_graph_pages import Builder, SERVER, get, source
from test_review import running
from smi_review import ReviewApp
from smi_review.graph_views import scope_from_form
from smi_knowledge.graph import GraphPageBounds
with tempfile.TemporaryDirectory(prefix="s17-r3-cap-") as tmp:
    fixture = stack.__wrapped__(Path(tmp))
    values = next(fixture)
    try:
        builder = Builder(values, catalog=None)
        builder.post([("near", "near-author", "n" * 784000)])
        with running(ReviewApp(builder.db)) as url:
            for key, year in [("captured_from", "2026"), ("captured_to", "2027")]:
                stamp = year + "-01-01T00:00:00." + "0" * 300000 + "+00:00"
                scope = scope_from_form({key: [stamp], "kinds": ["content"], "entity_limit": ["1"]})
                search = builder.graph.search(scope, SERVER, request_id="r3-long-" + key)["search_id"]
                for mode in ["seed", "branch"]:
                    root = source("account", "near-author") if mode == "branch" else None
                    for byte_limit in [4096, 262144, 786432]:
                        page = builder.graph.page(search, SERVER, root_id=root, bounds=GraphPageBounds(byte_limit=byte_limit))
                        query = "?byte_limit=" + str(byte_limit) + ("&root=" + root if root else "")
                        status, body, raw = get(url, "/api/v1/graph/searches/" + search + "/pages" + query)
                        print(json.dumps({"date_key": key, "date_bytes": len(stamp), "mode": mode, "byte_limit": byte_limit,
                            "owner_status": page["status"], "nodes": len(page["nodes"]), "items_bytes": page["bounds"]["bytes"]["actual"],
                            "page_json_bytes": len(json.dumps(page, ensure_ascii=False, separators=(",", ":")).encode()),
                            "http_status": status, "error_code": body.get("error", {}).get("code")}))
    finally:
        try:
            next(fixture)
        except StopIteration:
            pass
'
```

This is introduced by the new page result metadata; the baseline date acceptance is pre-existing, but no page route/result_statement existed at d952b3d. The same echo runs for other normal-result statuses; only seed/branch successful pages were reproduced, so no additional status failure is claimed.

## Byte-limit interval and staged execution evidence

The checked regression named “at_every_byte_limit” actually samples three limits (`tests/test_graph_pages.py:1722,1755`). I did not claim 782,337 database calls. For the near-cap regressions the returned item set remains the one near-cap node throughout the interval; oversized candidates and repeated IDs do not depend on byte_limit. Only bounded numeric text and the reached boolean change at the item-size transition. More generally the admission code proves item sum ≤ max(byte_limit, first-item size) ≤ 786,432. This supports the corrected list/item arithmetic across the interval, but cannot prove AC9 once metadata is unbounded. The counterexample page already exceeds the response cap at the shortest byte-limit representation, and its one returned node persists throughout 4,096–786,432; it therefore defeats the universal guarantee across the interval without brute force.

Focused command (managed wrapper, external test/cache paths, no bytecode):
```sh
PATH="$PATH:/opt/miniconda3/bin" PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY=/tmp/s17-r3-hypothesis /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider --basetemp=/tmp/s17-r3-verify-tests tests/test_graph_pages.py -k 'test_c1 or test_c2 or test_c3 or test_c4 or test_c5 or test_c6 or test_r2_c1 or test_ac3 or test_ac4' -q -s
```

Run `review-20261207005227-83816`, pinned source SHA verified by managed result: **33 passed, 147 deselected, 1 warning in 126.85s**. Warning: unknown pytest cache_dir option with cacheprovider disabled. Literal HTTP measurements:
```text
r2-c1 reproduction byte_limit=4096 status=200 bytes=923236
r2-c1 reproduction byte_limit=None status=200 bytes=923238
r2-c1 reproduction byte_limit=786432 status=200 bytes=923239
r2-c1 worst seed page byte_limit=4096 status=200 bytes=956670
r2-c1 worst seed page byte_limit=None status=200 bytes=956672
r2-c1 worst seed page byte_limit=786432 status=200 bytes=956673
```

Supplied historical evidence was read separately: `inputs/S17-full-suite.log` says **5,682 passed in 3540.48s** at a3f8623. `inputs/S17-r2-fix-check-record.json` is valid, source_unchanged true, **exit 1**, with Python/Node stages **not_run**. The supplied summaries attribute that guard stop to the two expected protected AGENTS.md changes; this is not a clean shared-check pass. No new full-suite or guard execution was substituted.

One local non-DB uv probe could not launch: uv tried to create .venv in the sealed source and received Permission denied. It wrote no source state; executable probes then used the managed wrapper. No secret files/environment values were opened or printed.

A final focused instance pass used the same managed wrapper and safety settings with `--basetemp=/tmp/s17-r3-verify-instances tests/test_graph_pages.py -k 'test_e45 or test_e46 or test_e51 or test_e52 or test_e19_e20 or test_e21 or test_gf1_seed_issued_ids or test_e58' -q`. Run `review-20261207005559-85611`: **8 passed, 172 deselected, 1 warning in 3.94s**. This checks permanent seed cap omissions, oversize branch endpoint membership, byte-rule omission behavior, installed documentation, earlier-ordinal issued IDs and continued-seed branch ownership. Total focused test results: **41 passed**, no failures.
