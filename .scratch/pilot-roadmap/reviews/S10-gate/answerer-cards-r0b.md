## S10-G9 — Invalid metadata or policy withhold
Situation: both come over the wire as "withheld"; the client cannot tell restricted from unavailable. Your rule needs distinct text.
Options: (a) the withheld envelope carries one closed reason field (restricted or unavailable), source-free; (b) the client infers it from the status code.
Proposal: orchestrator: (a).

## S10-G10 — View state while loading or after a client event
Situation: the freshness helper withholds on open and on invalidated, navigation and closed; only five states have text.
Options: (a) add a loading state with its own text; invalidated, navigation and closed show no governed values and use the unavailable text; error with a valid lease keeps values; (b) show unavailable for all of them.
Proposal: orchestrator: (a).

## S10-G11 — Account name in a withheld selection
Situation: for a retrieved account the account key is the author's name from the observation. Your rule: no label leakage.
Options: (a) a withheld selection keeps only kind and candidate id; no account key or origin; (b) keep account key and origin as identity.
Proposal: orchestrator: (a).

## S10-G12 — Human basis when criteria were generated
Situation: a comparison can be prepared from model-generated criteria; stored judgments use those criteria, which may not exist in the brief.
Options: (a) human = the exact brief criteria; the generated profile appears under derived; (b) human = criteria that were executed.
Proposal: orchestrator: (a), model output is never labelled human.

## S10-G13 — Answer larger than the 1 MiB bound
Situation: the installed JSON response raises response_too_large (HTTP 500, "configuration required"). Objectives and captions have no length limit, so a record can become unopenable.
Options: (a) byte-bounded results: each text value is cut at a fixed excerpt length with a truncated flag; lists keep their count limits; (b) keep the 500 and document it as a known limit.
Proposal: orchestrator: (a).

## S10-G14 — Detail read and the stored campaign read
Situation: the stored campaign read reads every ranking assessment through the governed comparison read. That can raise (synthetic evidence) or write (purge).
Options: (a) a new source-free owner read for the detail; no governed read, no write; (b) use the stored read and map its errors.
Proposal: orchestrator: (a).

## S10-G15 — Tampered stored JSON in brief, candidate, body
Situation: a bad stored brief makes the installed index raise, so one bad campaign blocks the whole list.
Options: (a) the bad item is returned as unreadable (code stored_record_unreadable, no fields); the rest stays; (b) omit it; (c) fail the whole call.
Proposal: orchestrator: (a).

## S10-G16 — Tampered policy field that drives retention
Situation: an unreadable can_retain or revoked field could trigger the body purge, which cannot be undone.
Options: (a) unreadable policy: display denied, nothing purged; (b) treat as revoked and purge.
Proposal: orchestrator: (a), fail closed without destroying data.

## S10-G17 — Spellings of the limit
Situation: Python accepts +5, 05, 1_0, " 5". Your rule: limit 1 to 100.
Options: (a) strict decimal digits, no sign, no leading zero, no underscore or space, else 400; (b) accept what int() accepts.
Proposal: orchestrator: (a).
