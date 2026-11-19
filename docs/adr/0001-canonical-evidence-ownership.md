# Separate canonical evidence from business knowledge and decisions

Status: accepted

Ingestion owns the source observations and the canonical identities of accounts and content. Other modules own the semantic interpretations, the generated recommendations and the human decisions. Each of these owners has its own tables in the same PostgreSQL database. Downstream modules use explicit evidence interfaces. They do not use adapter schemas or a universal ingestion entity table. This decision keeps the source provenance. It also lets the monitoring workflows and the campaign workflows (the workflows that plan a marketing campaign, that is, a time-limited promotion of a brand or product; see [the glossary](../../GLOSSARY.md)) operate independently. A collector does not become responsible for business judgments.

The trade-off is that the owners use explicit references and interfaces between them, not convenient writes across modules. Product entities and decision revisions can change without a change to the semantics of source identity. A new evidence route must only satisfy the acquisition contract.
