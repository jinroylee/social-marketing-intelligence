# Record live schedule authority separately from process enablement

Status: accepted

A manifest switch or a process enablement must not silently change an existing offline keyword schedule into paid recurring authority. (A scheduled keyword is a recurring discovery query that an operator authorizes. See the [glossary](../../GLOSSARY.md).) Require an explicit save by a configured human operator. Pin the exact live route, version, manifest, limits and policy of that save in an immutable schedule configuration. Also pin them in each acknowledged occurrence.

Later saves affect only future occurrences. Existing tasks keep their original authority. Runtime credentials, source-use and operation authorization, the current policy and spending admission stay independent gates. This is a tradeoff: the system does not adopt a configuration automatically, and in return it gets auditable bounded authority without a new scheduler.

When the shared new-post allowance for the day of the occurrence is exhausted, stop new live POST work. (The new-post allowance is the shared daily limit on unique new posts that the scheduled keywords can admit.) A successful consumption of a post still commits only together with its canonical effects. Thus, competing requests that already started can return and then be excluded. The system does not reserve capacity for an unknown response.

After the post cap is exhausted, allow a GET recovery (progress or download) of a snapshot that the system already dispatched. Every existing gate still applies: the monetary, request, byte, runtime and not-before gates. If the system discards a known handle, it loses the response, but the unknown billing liability of that response stays. Recovery never creates another POST, and it never silently releases that commitment. See [the live schedule contract](../tasks.md#recorded-live-keyword-schedule-activation), [atomic post admission](0012-atomic-scheduled-post-admission.md) and [billing/response identity](0014-live-discovery-response-and-billing-identity.md).
