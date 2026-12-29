# L1 constraints (they win over the contract)

Decided by the coordinator on 2026-12-29 with the recommended option of the plan author (owner rule of 2026-12-13). Each one is listed in the sign-off pack.

- **L1-Q1**: the display name, `profile_followers` and `region` do not become fields in L1. A separate ticket can add them.
- **L1-Q2**: an absent or null `account_id` publishes the post; `handle` is `not_returned`.
- **L1-Q3**: `account_id` and the URL handle are compared with the letter case.
- **L1-Q4**: `profile_url` causes no conflict.
- **L1-Q5**: a `/photo/` URL is accepted with the same post ID and handle checks.
- **L1-Q6**: the `unavailable_fields` list does not change.
- **L1-Q7**: each HTTP request keeps its own commitment. The charge of a progress read or a download is not known.
- **L1-Q8**: with no `Retry-After`, 30 seconds before a progress request; a new download request keeps 10 seconds. Measured basis (probe of 2026-12-29, 8 tasks): the second request started 73 to 101 s after the first; the later requests started 13 to 15 s apart; the last request of the 5 finished tasks started 87 to 184 s after the first. The estimate "at most 5 requests" of the plan notes is not a contract value: at 30 s the slowest observed task needs about 6. No document states a number of requests as a promise.
- **L1-Q9**: answered. In 5 of 5 real rows `play_count`, `digg_count`, `comment_count` and `collect_count` are integers. No change is necessary.
- **L1-C1**: no file of the repository gets a real handle, name or post text from the probe.

## Gap decisions (reviews/L1-contract-gaps.md; 12 gaps, all accepted)

- **L1-G1**: E22 names the worker configuration and has two cases: authorized (no second POST to the posts dataset; the nickname request needs a third reply) and not authorized (step 2 `stopped`, `profile_supplementation_authorization_required`, no POST).
- **L1-G2**: E36 searches for the sentence "the delay is ten seconds", not for "ten seconds".
- **L1-G3**: AC2 has the exception: a withdrawn v1 source gives `skip`, `prior_support_unavailable`, no request. Add the row.
- **L1-G4**: E19 says "byte-equal reply". Add the row with another `timestamp`: `usable_update`, one new member. The content version does not change in L1.
- **L1-G5**: add the row with the same bytes under v1 and v2 (display name equal to the handle): one new member.
- **L1-G6**: a valid `ready` progress reply does not read `Retry-After`: absent, `0`, empty text, a date, `60` and `3601` all go to the download with no delay. The snapshot is already paid. The check of the header stays for the 202 replies and for `starting` and `running` (installed result for an invalid value).
- **L1-G7**: add the row (E21 with an approved profile target): published, step 2 `stopped` with `approved_profile_not_discovered`, no detail request.
- **L1-G8**: the source field `profile_username` is a display name on the screens. Change its text in the conversation and the graph catalog, EN and KO (EN "Account display name"; KO "계정 표시 이름"). The four texts change in `catalogs.mjs`; no key and no other text changes. The writer traces each test and recorded value that pins these texts and lists each edit. "No client file changes" is removed from the contract.
- **L1-G9**: E17 also compares `discovery_history`, `ingestion_issues`, `knowledge_publication_support` and the plan rows. "Before" is the content of the JSON file.
- **L1-G10**: E26 names `live_schedule_route_configuration_changed` as the code that must not occur, and adds the near miss (a changed capability entry gives this code).
- **L1-G11**: add the row (known post, daily allowance used: `known_refreshes`, `used` stays).
- **L1-G12**: each row of the table "Documents" gets its literal old text, or "stays". E35 tests this column. The ADR row leaves the table.
- **Two readings (section 3)**: take the reading of the code at each item. AC5: the `Retry-After` sentence is for the 202 replies, `starting` and `running`. E33 names the run that ends the task. AC2: "the first task that is decided after the upgrade". E21 says how the test makes the state. AC4 and "Out of scope" have one list of fields. Documents are cited by text and not by line.
- **Documents (section 4)**: add all six rows. Text states the probe of 2026-12-29 as it was: five returned rows, no published post, charges not known.
