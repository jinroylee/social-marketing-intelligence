# Constrain model ranking to supported criterion judgments

Status: accepted; implemented with simulated verification

The campaign owner lets a model order one bounded set of current-KB candidates that are deterministically eligible. (A campaign is a time-limited marketing promotion of a brand or product. In this system, a campaign is an internal planning record. The candidates are creator accounts, that is, social-media accounts whose owners publish content and can promote a product. See [the glossary](../../GLOSSARY.md).) Grounding needs more than a citation ID next to arbitrary prose. Such prose can invent facts and still cite a real caption (the text that a creator publishes with a post). Examples of invented facts are these:

- The audience (the people who follow or view the account).
- The fees (what the creator charges for a promotion).
- The availability of the creator.
- The effectiveness of the creator for a campaign.

Thus, the installed response contains an exact permutation of the candidates and one constrained judgment for each criterion. Each citation must point to the exact supplied support of that candidate for a satisfied or contradicted criterion. An unknown keeps a limited-evidence judgment without a citation. The server renders the explanation templates. Factual prose and fields that carry authority make the result invalid.

This decision limits the expressiveness to the relative fit over the installed provisional caption criteria. It admits supported accounts that are incomplete, and it keeps all explicit gaps. It keeps judgment separate from verified facts. It does not add one more model judge or a human approval gate. A richer semantic assessment needs a separately justified contract for evidence and validation. A looser schema is not sufficient.

One durable assessment claim pins the inputs and owns the retries before the provider dispatch. No transaction spans I/O. The existing accounting owner keeps the shared monetary admission and the reported consumption. The campaign owner also has an exact-input guard. After accounting contention, the guard opens each prepared candidate copy again. It checks these items:

- The process, display and retention policy of the copy.
- The health of the derivation.
- The health of the required interpretation.

The guard keeps the source locks until the dispatch commit. A refusal has no model call and no monetary liability. On retry, the refusal stays a durable blocked attempt. Finalization does all the input checks again and checks both campaign heads before automatic shortlist publication. (A shortlist is the saved, ordered list of creator accounts that the system recommends for a campaign.) An empty batch saves an outcome with no call. Failed, stale or interrupted assessments stay visible. They have no successful deterministic fallback and no blind paid retry. If the final save is lost, a paid claim can stay in progress. The recovery of a missing response is separate work, and cost reconciliation cannot infer it.

Governed copies of the assessed input and of the judgments share the support dependencies of the candidate. They also share the hiding by current policy and the retention purge. The permitted membership and order, and the source-free provenance, stay pinned. Retries never reconstruct purged explanations. This keeps the [automatic save authority](0003-automatic-shortlist-persistence.md) and the [current-policy support](0002-pinned-support-current-policy.md). It also makes the present analytical limit explicit.
