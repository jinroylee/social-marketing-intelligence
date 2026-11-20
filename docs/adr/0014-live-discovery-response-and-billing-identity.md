# Preserve live discovery identity across response and billing uncertainty

Status: accepted

Use one Bright Data TikTok keyword route behind an explicit gate. (This route searches TikTok by keyword to find posts and the accounts that published them.) The route has a single cap on returned records. It uses the existing owners of tasks, source checkpoints, canonical publications and costs. A successful HTTP response is independent of a final provider charge, a source permission, an eligible canonical record and a usable publication.

Before dispatch, each HTTP attempt gets a shared, declared and bounded commitment. A response keeps that liability until explicit final evidence of the provider basis reconciles it. This rule is conservative: it reserves a commitment also for progress and download attempts. It does not assume undocumented free work, and it does not calculate a whole invoice from output rows.

A saved provider handle permits only a bounded GET progress or download request for that same operation, and only after the persisted not-before time of the handle. If the response is lost before the checkpoint commit, the response cannot establish a handle. Then the stable accounting identity of the dispatched request stops a blind paid reissue. Final accounting does not restore the response.

This is a tradeoff. The system loses automatic recovery from some transient failures, and in return it prevents duplicate uncertain charges. Provider idempotency or recovery of the response by an operator needs a separate verified contract.

Keep unknown capture times and measurement times as unknown, because the selected schema does not guarantee them. The download time or the import time cannot refresh source evidence. It also cannot certify a repeated query as fresh. A keyword result that has only documented URLs is truthful unavailable evidence. The system does not invent an account or a post from it. The full schema, the identity, the local query and time eligibility, and the current policy must pass normal ingestion and publication.

Live execution stays disabled by default. [Recorded schedule activation](0015-recorded-live-schedule-authority.md) extends these same boundaries for responses and billing. See [the source contract](../source-integrations.md#bounded-live-tiktok-keyword-discovery).
