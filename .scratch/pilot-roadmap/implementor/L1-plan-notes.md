# L1 plan notes (implementor)

Status: plan only. No product code, test or tool changed. Written at `d5cf0e3d`. The contract is `contracts/L1-contract.md`.

I read the installed code and the S28 branch (`git show`). I ran a trial change in a scratch copy outside the repository. The copy is `d5cf0e3d` plus the S28 branch at `79efeaa4`. Section 6 has the results. I made no provider call, and I did not look for the real rows.

## 1. Most important points for the owner

- **The correction is small.** The mapper reads `account_id` in place of `profile_username`, and its version becomes `v2`. No table, API, client file or capability entry changes.
- **The probe did not prove the checks that come after the handle check.** The mapper checks the four counts after the handle. Each matching row stopped at the handle. Thus we do not know if a real row has integers in `digg_count`, `comment_count` and `collect_count`. A text there gives `invalid_discovery_metric`, and again no post. The operator can answer this from the saved rows with one look at the types. (Q9)
- **A result with 10 requests holds 10 record prices.** The default limit of one task is also 10 requests. A snapshot that needs one more progress read ends with no result, and the 10 commitments stay. A longer delay is the cheapest correction. (Q7, Q8)

## 2. Facts that drive the design

- `TikTokKeywordMapper.normalize` compares `profile_username` with the handle in `url` (`adapters/tiktok_keyword/__init__.py:285-295`). An absent name gives `handle` `not_returned`, and the post is published.
- `CanonicalWriter.apply` keys a derivation by observation, mapper key and policy version (`canonical.py:78-85`). A new mapper key changes nothing until code maps the same observation again.
- No installed path maps an old observation of this route again. `runner.resume` takes only the pending observations of its own run. The CLI `replay` has no registration for this route (`adapters/registry.py:32-37`). Thus "no silent rewrite" needs no new code.
- The worker has one mapper for the route. An observation that was saved before the upgrade and not mapped gets the new mapper. The time between the two commits is short, but a stop of the process there is possible (row E21).
- `DiscoveryHistory.decide` compares the mapper key. The first equal query after the upgrade has the reason `retrieval_or_processing_context_changed`. The decision does not change, because a live result has no capture time and is never "fresh".
- `decide` returns the saved decision of a task. A task that was open at the upgrade thus keeps the key v1 in its history row, also when v2 maps its result. The derivation has the exact key. I propose no change.
- The content version of a member includes its mapping. An equal post is thus published one more time after the upgrade (row E18, measured).
- The mapper version is not in the pin of a task or a schedule. The capability digest is. A change of the capability entry stops each open task with `source_capability_changed` and each recorded schedule with `live_schedule_route_configuration_changed`, until a person activates it again.
- S28 and S27 select the detail target only when the keyword post has `handle` `observed` with the exact text of the approved profile URL (`plans/__init__.py:584-588` on the S28 branch). With v1 a real row cannot pass this check. With v2 it can.

## 3. Options that I did not take

- **A second mapper class beside the first.** It keeps v1 for old pending observations. It needs a saved choice of the version for each run. The only effect is on row E21, which has no result yet. I do not think that it earns its place.
- **Use the URL handle when `account_id` is absent.** The value is probably correct, but the assertion then names a field that did not return it. The installed rule is "not returned".
- **Accept `profile_username` as a second source of the handle.** The probe shows that it is a display name. An equal text does not prove a handle.
- **A new format version.** The format is in each manifest and in the digest of each schedule. A new value stops them, and the request did not change.

## 4. The billing question

Installed text:

- ADR 0014: "This rule is conservative: it reserves a commitment also for progress and download attempts. It does not assume undocumented free work, and it does not calculate a whole invoice from output rows."
- `docs/costs.md`: "The reason is that the response does not establish a final bill or a free retrieval contract."
- `docs/source-integrations.md`: "The count of delivered records does not prove the final charges."

What the brief adds: the price page states a price for each delivered record. A result needed 3 to 10 requests.

What is not known:

- if the provider charges a progress request or a download request
- if a second download of one snapshot is charged again
- if a snapshot that the product never downloads is charged
- if the invoice of the probe agrees with one record for each result.

The price page gives a unit. It does not say that the other requests are free. One invoice or usage page of the account for 2026-12-29 can answer all four points.

A smaller commitment has a cost: when the assumption is wrong, the ceiling does not stop the spend. The present rule has a cost also: with N requests, a ceiling permits only 1/N of the results. The operator can settle each commitment with final evidence, also with zero.

## 5. Questions

Each question has a recommendation. The contract uses it.

**Q1 — Do the display name, `profile_followers` and `region` become fields in L1?** (L1 §B1)
- A (recommended): no. L1 stores only the handle. The raw row keeps the values under its source policy. A later ticket can add them together.
- B: add the display name only, as `nickname`.
- C: add the three.
- Reason: B and C change the capability entry and its digest, so each open task and each live schedule stops one time. They also change the S28 choice of a detail step: a keyword row with the follower count makes a paid detail request unnecessary. This is a possible saving, and it is a good reason for a separate ticket. S08 needs a meaning for `region` (the country of the post, of the account or of the search), and the brief does not give one.

**Q2 — What happens when `account_id` is absent or null?**
- A (recommended): publish the post, `handle` is `not_returned`. This is the installed rule for an absent name.
- B: refuse with `discovery_identity_conflict`.
- Reason: the post and the account have their native IDs. An absent value is not a conflict. The detail step stops by its own rule (row E24).

**Q3 — Is `account_id` equal to the URL handle with the letter case?**
- A (recommended): yes. `Example` and `example` are a conflict.
- B: compare without the case and store the text of `account_id`.
- Reason: 5 of 5 rows are equal with the case. S28 compares the published handle with the case. TikTok handles have no case as far as I know, but no retained source states it, so B is a safe later change if a real row shows it. The cost of A is one lost result.

**Q4 — Does a different `profile_url` cause a conflict?**
- A (recommended): no, the mapper does not read it.
- B: yes.
- Reason: requirement 1 names `url` only. A second comparison adds one more way to lose a paid result.

**Q5 — Is a URL with `/photo/` accepted?**
- A (recommended): yes, with the same post ID and handle checks.
- B: no, it stays a conflict.
- Reason: the observed row with `images` had `/video/`, so the other form is not observed on this route. The two other TikTok adapters accept both forms (`bright_data.py:424`, `tiktok_web.py:81`). The mapper does not store the URL.

**Q6 — Does the coverage name an absent `account_id`?**
- A (recommended): no change of the `unavailable_fields` list. The missing handle shows as `handle`, `not_returned` in `missing_fields`.
- B: replace `profile_username` with `account_id` in the list and in the capability entry, with a new digest.
- Reason: a test requires that the list of the collector is a subset of the entry, thus B changes the digest and stops open tasks and schedules (see Q1). When a later ticket does Q1 B or C, it can do this in the same change.

**Q7 — Which requests hold a commitment?** (L1 §B2)
- A (recommended): each request, as installed. The documents state the effect in numbers.
- B: only the start request.
- C: the start request and the download.
- Reason: section 4. B and C need a retained provider text or an invoice, and a change of ADR 0014. The longer delay of Q8 decreases the number of commitments and assumes nothing about the bill.

**Q8 — Is a delay longer than ten seconds better when the provider gives no `Retry-After`?** (L1 §B3)
- A (recommended): 30 seconds before a progress request. A new download request keeps ten seconds.
- B: keep ten seconds everywhere.
- C: 60 seconds.
- Reason: 3 to 10 requests are 1 to 8 progress reads. If the reads came each ten seconds, the waits were 10 to 80 seconds, and 30 seconds gives 1 to 3 reads, thus at most 5 requests. This is a calculation and not a measurement, because the brief does not give the times or say if the provider sent `Retry-After`. The direct Bright Data adapter already uses at least 30 seconds after a `running` reply (`docs/user-guide.md`, section 24.3). The message of the provider for a download that is not ready is "try again in 10s". The cost of A is up to 20 seconds more for a fast snapshot. `smi-runtime run` ticks each 60 seconds by default, so it sees little of the change.

**Q9 — Can the operator look at the types of `digg_count`, `comment_count`, `collect_count` and `play_count` in the saved rows before the build?**
- A (recommended): yes, only the types and no value. An integer or an absent value needs no change. A text needs an answer before the build.
- B: no. The build continues, and the next live call shows the result.
- Reason: section 1. The brief names `share_count` as a text beside `num_share_count` as an integer, so a text in another count is possible.

## 6. Trial in a scratch copy

The trial has the recommended answers of Q2 to Q8: five changed lines in `adapters/tiktok_keyword/__init__.py`. Database tests ran through the managed wrapper.

| Step | Result |
| --- | --- |
| Mapper only, no test edit: 7 files of the route | 163 passed, 24 failed. 22 failures have one cause: the helper `post()` has no `account_id`, so the detail step does not find the profile |
| Mapper and the edit of `post()`: 26 files that use the route | 14 failures: 2 in `test_live_discovery.py`, 3 in `test_s27_avoidance.py`, 1 in `test_s27_plans.py`, 8 in `test_s28_reads.py` |
| The delay of 30 s | 8 more failures: 3 in `test_live_discovery.py`, 2 in `test_live_schedules.py`, 2 in `test_s27_checkpoints.py`, 1 in `test_s27_reads.py` |
| All edits of the contract table | The changed files pass, with two limits below |

Limits of the trial:

- One run lost its database connection (`server closed the connection unexpectedly`, 1 failure and 13 errors). I did not stop a server. The same tests passed in a second run.
- With the last edits I ran only the changed tests of `test_s27_plans.py` and `test_s27_reads.py`, not the whole files.
- The client test `s28-plan.test.mjs` passed with the changed `plans.json` (9 tests). I did not run the full suite or `tools/check.py`.

Observed values from 17 small probes: a task with `max_requests` 2 or 3 and a pending snapshot ends with `request_limit_reached` and holds 2 or 3 units. A limit of 4 publishes. One v1 result and two v2 results of an equal post give `usable_update`, `usable_update` and `no_usable_update`; the v1 derivation stays active and its publication stays `available`. Not probed: rows E17, E21, E22, E25, E26 and E32. Their expected output comes from the code.

## 7. Order of the build

1. New files `tests/l1_support.py` and `tests/test_l1_keyword_handle.py`, with the rows that fail on the installed code.
2. The mapper and the delay.
3. The existing tests of the contract table, after the approval of the owner.
4. The documents and the `AGENTS.md`.
