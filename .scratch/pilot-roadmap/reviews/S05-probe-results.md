# S05 live probe results (2026-12-29 and 2026-12-30)

Authorization: U1, granted by the owner on 2026-12-29 (`reviews/U1-grant-2026-12-29.md`); on 2026-12-30 the owner approved up to 15 more Bright Data keyword requests, and later on the same day up to 80 more for the S08 corpus only (not a part of this probe). The Orchestrator started each call. The full records stay outside the repository. This page has no source text, no address and no private value.

| Row | Outcome | Requests used / cap | Billing basis |
| --- | --- | --- | --- |
| Email (SMTP submission) | passed | 1 / 3 | none |
| Model (OpenAI Responses, `gpt-5.4-mini-2026-03-17`) | passed | 9 / 10 | provider-reported tokens; USD 0.00627525 known for seven results; USD 0.222 stays held for one result that is not known |
| Bright Data keyword | passed | 52 / 54 | USD 0.078 held (declared bound); no invoice was read: unknown |
| X recent | passed | 12 / 12 | USD 0.60 held (declared bound); no invoice was read: unknown |

## Email
One product notification: accepted, reply 250, one attempt, 2.1 s. The mailbox shows the message with an equal Message-ID.

## Model
- Before M2, one product request ended as `transport_uncertain` because of a product fault (corrected in M2). One diagnostic request outside the product succeeded. It used 223 input and 189 output tokens, about USD 0.001 by calculation; it is not in the cost records of the product.
- After M2, seven product requests: all succeeded, 1.6 s to 3.6 s, valid structured output, `cache_write_tokens` and `service_tier` present. The last one took the model name and the endpoint from the environment (`model_env`, `endpoint_env`).
- Quality, one example each and not a measurement: a cost limit was turned the wrong way round (two of two), "must" became a preference, makeup "coverage" was read as search coverage, a contradiction was not named. Input for S31.

## Bright Data keyword
- One post for each task. Ten tasks finished: four returned a post that matched the scope, six a post outside the scope (five: a word of the query was not in the caption; one: the publication date was before the approved window). Three of the four matching posts were refused by the old mapper v1; after L1 the repeated task published its post (`usable_update`).
- One task used 3 to 10 requests. The two tasks that ran completely with the 30 second delay used 3 and 4 requests and took less than 4 minutes each. (Corrected on 2026-12-30: the first version said 3 to 5 requests, and it named only the caption as the reason.)
- `account_id` holds the handle and `profile_username` the display name, in 10 of 10 rows.
- Ten rows, nine different posts, regions JP, KR and US. Present in 10 of 10: `post_id`, `profile_id`, `description`, `create_time`, `url`, `play_count`, `digg_count`, `comment_count`, `collect_count`, `share_count`, `num_share_count`, `profile_followers`, `region`. Present in part: `hashtags` 8, `video_duration` 6. No capture time.
- S28 candidate detail fields (S05-A03): the four count fields and `share_count` have a value in 10 of 10 rows of this keyword dataset. The two detail datasets of S28 (profile and post) were NOT called; their premises P1 to P4 stay provisional until S33.

## X recent
- 11 collected windows of 120 minutes, at most 10 posts each; one request ended with HTTP 402 before the account had credit.
- Saturation 4 of 11: 4 of 4 for a broad word, 0 of 7 for a narrow phrase. The ten posts of a broad window cover only its last 26 to 41 minutes.
- Receipt minus publication 14.7 to 18.4 hours (past windows). No capture time, no metric measurement time and no view count in 40 of 40 posts. Like, repost and reply counts in 40 of 40. The counts endpoint was not probed.
- Each activation has its recorded deactivation.
- U3 recommendation: (c) with (d), the installed default. W02 evidence: the receipt time is only an upper bound; an unsaturated page is a complete sample for the literal query; a saturated page supports only a lower bound.

## Limits
A pass of a row shows that the route works for these requests. It does not show market coverage, final charges, usefulness or permission for more calls. For S08: only one real post is published, because one task returns at most one post.
