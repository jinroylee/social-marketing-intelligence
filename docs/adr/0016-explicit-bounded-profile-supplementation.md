# Bind supplementary profile reads to exact parent authority

Status: accepted

A keyword query and a mutable discovered handle cannot authorize arbitrary profile retrieval. (A handle is the @username of a social platform account. The account owner can change it. A profile is the public page of that account.) Thus, the supported nickname fill (`missing-nickname-v1`) requires these inputs. (The nickname is the display name on the profile.)

- An exact profile URL that a human approved.
- An expected stable native ID that the primary result corroborates.
- A value policy that an operator pinned.

The fill has a single profile-only operation. This operation shares the ingestion run of the parent, the original remaining limits and the explicitly shared declared spending allowance. On purpose, this design does not give automatic handle expansion, route fallback or profile-to-post transitions.

A matching native number establishes the target scope of this acquisition. It does not establish account equivalence between `brightdata:tiktok-posts` and `tiktok:public`. The support for the profile nickname keeps its own observation, its unknown original capture time and its provenance. Current KB support and source permissions constrain the initial selection. They also constrain dispatch after recovery.

A durable decision to stop keeps the useful primary publication when more retrieval has no value, permission, capability or budget. Pending, failed and lost supplementary responses keep their cost liability. They get no automatic poll and no paid retry. The final billing reconciliation cannot recover missing source evidence. See [the implemented contract](../tasks.md#one-missing-profile-nickname).

[ADR 0028](0028-finite-acquisition-plans.md) replaces the storage and the public path of this fill. Its request is now the detail step of an acquisition plan. The authority rules of this record stay.

Two more detail kinds are installed under the same authority rules, with the version `supplementary-detail-v1`: the profile counts and a bounded list of posts. The operator pins the kind, and the human approval covers it. A task still makes one detail request. The request for posts is a separate approved kind. It is not an automatic transition from the profile to its posts.
