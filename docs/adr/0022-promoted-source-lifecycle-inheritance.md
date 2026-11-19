# Promoted source lifecycle inheritance

Status: accepted and implemented

Selected monitoring observations become normal ingested source support and knowledge publications. (A monitoring observation is a recent social post that market monitoring collected. Monitoring promotion copies selected observations into the knowledge base. See the [glossary](../../GLOSSARY.md).) Thus, every independent KB consumer must obey the original monitoring lifecycle, also when it does not first open a promotion page. Monitoring pushes the changes of parent policy, withdrawals and deadlines atomically through the ingestion-owned `SourceDependencies` public port.

Ingestion stores the parent identity and the earliest retain deadline. It enforces the current policy directly. On retention loss or expiry, it permanently purges copied canonical values. It knows no monitoring SQL and calls no higher-level owner. This prevents a dependency cycle, and it also prevents a lazy synchronization that only promotion does. The cost is an explicit composition of parent mutations and dependency tombstones that the source owns.

Promotion keeps one source and one publication for each exact original capture. It uses transient normal ingestion without another raw file or acquisition. It commits the mapping, publication and result receipts together. The permanent purge and the source-free historical receipts make retries honest after a withdrawal. A new request, a mutable fixture label or a permission recovery cannot recreate support.

The original source-as-of and the author or account stay unknown where they are absent. The topic and the URL are not evidence of entity association. See [the installed contract](../monitoring.md#selected-recent-evidence-promotion).
