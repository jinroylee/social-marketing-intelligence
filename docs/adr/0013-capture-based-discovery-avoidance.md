# Base discovery avoidance on captures and usable support

Status: accepted

An old response that the system imported recently can still be stale. Mapping UUIDs that did not change do not prove new evidence. This decision applies to the bounded offline keyword route. (Keyword discovery finds source posts and accounts through an explicit search query. See the [glossary](../../GLOSSARY.md).) For this route, record an immutable avoidance decision for each task. The decision uses the exact query, the input context, the mapper software and the explicit canonical-processing revision.

An operator configures an age bound. This bound applies to every original capture, also when the capture date is unknown or in the future. Import times, publication times and prior skip times never extend freshness.

Keep the history as references to source-owned evidence and to current usable publication links. Do not keep it as a cache of unrestricted source values or as an ownership receipt of a new task. Thus, a successful no-update retrieval can support a later avoidance when its exact complete support is already published. Excluded, failed, partial or empty processing cannot show that a whole query is reusable.

A permitted fresh repeat finishes without a source dispatch, a cost dispatch, a canonical admission or a new publication. The repeat explains the prior basis, and it keeps the exact original authority of the new task. Revisions of the reprocessing policy stay different from the actual versions of the mapper software. These revisions go into the existing canonical policy-version field.

This comparison is conservative on purpose. It does not do overlap deduplication or semantic deduplication. It does not give exactly-once retrieval across concurrent tasks. Changed queries, changed input or configuration and changed processing versions stay eligible. Stale or unknown captures and incomplete work also stay eligible.

Withdrawn matching input stays unavailable. The system does not reconstruct it from an old fixture. Historical outcomes and saved result pins stay exact, and current permissions control the use of evidence. There is no identity merge across providers, no automatic fallback and no guarantee for a live route.
