# L1 — Live keyword posts: the creator handle and the request charge

Status: ready for a plan after S28 and M2 part A. Source: the S05 live probe of 2026-12-29 (5 real rows of the dataset `gd_lu702nij2f790tmv9h`).

## User outcome
A live TikTok keyword task publishes a matching post of a creator whose display name differs from the handle.

## Facts (observed, not from a document)
- `profile_username` holds the display name (for example, invented: `試験 スタジオ`). `account_id` holds the handle (invented: `example`). The handle in `url` and in `profile_url` equals `account_id` in 5 of 5 rows.
- `TikTokKeywordMapper` compares `profile_username` with the handle in `url` (`adapters/tiktok_keyword/__init__.py:285-295`). Each of the 3 matching posts failed with `discovery_identity_conflict`. The other 2 rows were outside the query scope. No post was published.
- A row also has `profile_followers`, `num_share_count`, `region` (`JP`, `KR`), `is_verified`, `post_type` (`video`, `images`) and `timestamp` (the provider's collection time). The installed schema names none of these.
- A result needed 3 to 10 HTTP requests (one start, several progress reads, one download). The product books one record price for each request. The price page states a price for each delivered record.

## Requirements
1. The handle comes from `account_id`, and it must agree with the handle in `url`. The display name is not a handle and causes no conflict.
2. Retained rows and results of the installed mapper keep their meaning (a new mapper version, no silent rewrite).
3. Each fixture that has a handle in `profile_username` stays valid for the version that it names; new fixtures have the real field shape with invented values.

## Questions for the plan
- Is the display name stored as a field? Do `profile_followers` and `region` become fields of this route (it affects the default fields of S28 and the filters of S08)?
- Does a progress read commit a record charge, or only the start request?
- Is a longer delay between progress reads better than ten seconds?

Out of scope: a second page, more than one post, a new provider.
