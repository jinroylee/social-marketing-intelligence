## S10-G18 — Source links
Situation: the installed link check drops userinfo links and links without host (src/smi_review/views.py:311). Open: a same-origin loopback link and an upper-case scheme.
Options: (a) keep the installed check; allow only http or https with a host and no userinfo; upper-case scheme accepted; loopback allowed as any host; (b) refuse loopback and upper-case.
Proposal: orchestrator: (a).

## S10-G20 — Locale values and precedence
Situation: values like fr, KO, ko-KR, empty can reach the command, the URL or a tampered stored row. The installed bootstrap answers 400 for an unknown locale.
Options: (a) command: 400, row unchanged; URL value invalid: 400 as today; stored value invalid: fall back to en; valid URL value wins for that page only; (b) any invalid value falls back to the stored value.
Proposal: orchestrator: (a).

## S10-G21 — Locale command that fails or repeats
Situation: the page may hold an old CSRF token (server restarted) or the database may be down. The same request id could arrive with two values.
Options: (a) the page switches language at once, shows an "unsaved" notice, and keeps drafts and ids; same request id with a different value is a conflict (409), same value is a duplicate; (b) the switch is refused until the save works.
Proposal: orchestrator: (a).

## S10-G22 — "Loaded evidence" panel of the old home page
Situation: the old home page also lists each loaded dataset (id, posts, accounts). Your S10-Q8 rule returns counts only.
Options: (a) drop the panel on purpose and say so in the docs; (b) the index also returns the dataset list (source-free ids and counts).
Proposal: orchestrator: (a), the dataset list is not part of the new screens' outcome.

## S10-G23 — How the marketer reaches a candidate
Situation: the detail read holds comparison ids but no candidate ids; the inspector needs a candidate id.
Options: (a) the detail read lists each comparison's candidates source-free (id, kind, account key if source-free, view hint); the client opens the inspector from there; (b) a link on the old comparison page.
Proposal: orchestrator: (a).

## S10-G24 — Reload, deep link and Back
Situation: all three screens are served by one URL. After a server restart a marketer must reopen the same campaign and candidate.
Options: (a) the selection lives in the URL query (campaign and candidate ids); a bad or unknown id shows the not-found text; Back follows the query; (b) memory only.
Proposal: orchestrator: (a).

## S10-G25 — Cursor outside the list
Situation: a well-formed cursor older than every campaign.
Options: (a) empty list and next cursor null; the client shows "no more", not the empty-campaign text; (b) 400.
Proposal: orchestrator: (a).

## S10-G26 — Database time ahead of the server clock
Situation: your S10-Q5 rule sets checked time to the database time; the router withholds a result checked after its own clock.
Options: (a) the router takes "now" from the same database transaction as the owner read; (b) a fixed tolerance of 5 seconds; (c) withhold with the unavailable text.
Proposal: orchestrator: (a).

## S10-G27 — Frozen dataset whose count differs from its manifest
Situation: the installed evidence-set reader raises evidence_set_incomplete.
Options: (a) the envelope is withheld with the unavailable reason; (b) 503.
Proposal: orchestrator: (a).
