## S17-G01
DECISION: a
RULE: A page request always uses the scan limit of the saved search, and a request that sets a different scan limit is refused.
WHY: The cursor and the digest depend on the saved limit, so a second value can only break them.

## S17-G02
DECISION: a
RULE: When caps cut matching entities from a seed page, the page reports the omission with a count and a "truncated" flag; later pages do not return those entities.
WHY: Pages stay bounded, the omission stays visible, and the client can start a narrower search.

## S17-G04
DECISION: a
RULE: An empty search, or one where all members are withdrawn, returns a normal answer with an empty-state status and a fixed policy marker for "nothing", not an error.
WHY: An empty result is a valid state, and no new error code is needed.

## S17-G05
DECISION: a
RULE: The page checks interpretation claims in batches of at most 10,000 IDs and combines the results into one deterministic policy marker.
WHY: A legal page must not fail because its members have many claims, and the member limit already bounds the work.

## S17-G07
DECISION: a
RULE: The page leaves out an item that cannot fit the API response cap, lists its ID in "omitted_oversize", and returns the other items.
WHY: One oversized item must not block the branch, and its omission stays visible.

## S17-G08
DECISION: a
RULE: When stored search data cannot be read, the whole page request fails closed with the fixed sanitized status "stored_state_unreadable" and shows no stored value.
WHY: A partly read search cannot prove that the page stays inside the evidence policy.
