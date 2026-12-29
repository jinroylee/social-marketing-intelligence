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
