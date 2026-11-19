# Allow automated shortlist persistence without human review

Status: accepted; deterministic and bounded model persistence implemented

An agent can save its ranked recommendation as a campaign shortlist without human review, confirmation or approval. (A campaign is a time-limited marketing promotion of a brand or product. A campaign shortlist is the saved, ordered list of creator accounts that the system recommends for it. A creator is a person, group or organization that publishes content and can promote a product. A creator is different from its platform accounts. See [the glossary](../../GLOSSARY.md).) A required human click only to keep an internal recommendation would block the requested workflow. Persistence does not execute a campaign. It also does not state that a person endorsed the result.

Record these items:

- The automated or human authorship.
- The ranking and method versions.
- The ordered account membership.
- The rationale, the gaps and the pinned support.

Optional human curation or review is different from a save. An automation actor must not fabricate it. When discovery completes, the system offers regeneration. It does not replace the saved results. External enrichment that starts from the assistant still requires its own approval. Chargeable work stays subject to the spending controls.

The local store implements this authority through `CampaignStore.recommend`. A deterministic comparison against the current KB and its ordered `generated` shortlist commit together. The commit includes the actual automation attribution and the version checks. An exact retry opens the original again and does not reassess it. Human draft and confirmation operations keep their separate human-only contract. Migration keeps their historical status and their unrecorded ordering. `CampaignStore.recommend_ranked` also saves a validated, bounded model order after the deterministic eligibility step. It uses durable claims, the shared monetary admission and a final fence on support and head. No transaction spans provider I/O. Failed or interrupted attempts stay visible, and the system does not reissue them or replace them with a successful fallback. [Constrained judgments](0009-constrained-supported-ranking.md) explain the grounding boundary. Richer optional curation stays [target work](../functional-requirements.md).
