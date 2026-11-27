# S10 constraints (neutral; binding decisions of the plan gate)

- S10-L: Run S10 in the full lane.
- S10-Q1: A selection that the inspector opens is one comparison candidate, for frozen and for current-knowledge comparisons, and the client treats the selection id as an opaque value.
- S10-Q2: Retire only the old home page; the old campaign, comparison and shortlist pages stay unchanged.
- S10-Q3: Save one locale preference for each local actor through one new table and one command, and let a locale in the URL override it for that page only.
- S10-Q4: The campaign detail shows only source-free parts, and governed content is reachable only through the inspector.
- S10-Q5: Each owner returns an opaque digest of the current content-free state of the exact inputs as the frontier, the checked time is the owner's database time, and no table is added for the frontier.
- S10-Q6: The index accepts a limit from 1 to 100 with a default of 25 and pages with an opaque cursor over created time and id.
- S10-Q7: One inspector read returns at most 100 members with the exact total and a truncated flag.
- S10-Q8: The index also returns source-free counts of datasets and catalogs.
- S10-Q8b: The screen shows the "Load your evidence first" guidance when the dataset count or the catalog count is zero (this replaces the "when both are zero" wording of S10-Q8).

# Round 0 (gap examination decisions; the Answerer's rules, binding)

- S10-G3: One member is one observation; the limit of 100, the exact total and the truncated flag all count observations.
- S10-G1: A candidate with no support members returns a successful source-free response with the view state "empty" and all stored judgments unknown.
- S10-G2: When the member list is truncated, the body is withheld and the view states that it is withheld because the list is truncated.
- S10-G4: A metrics-only observation is listed as a member with no assertion id and no observed item.
- S10-G5: A member whose policy has expired, or expires during the request, counts as withdrawn with the source-policy-denied reason, and the view deadline comes only from permitted members.
- S10-G6: The view shows one availability by the order unavailable (all members blocked), partial (some blocked), review required (only superseded), available, and lists the reason of each member.
- S10-G7: A member whose interpretation is no longer supported is unavailable with the existing superseded-review-required reason.
- S10-G8: A selection that contains a synthetic member is withheld as a whole with the synthetic-evidence-excluded reason.
- S10-G9: A withheld envelope carries one closed, source-free reason field with the value restricted or unavailable.
- S10-G10: Add a loading state with its own text; the invalidated, navigation and closed states show no governed values and use the unavailable text; an error with a valid lease keeps its values.
- S10-G11: A withheld selection keeps only its kind and candidate id, with no account key and no origin.
- S10-G12: The human basis shows the exact brief criteria, and a generated criteria profile appears under the derived basis.
- S10-G13: Results are byte-bounded: each text value is cut at a fixed excerpt length with a truncated flag, and lists keep their count limits.
- S10-G14: The campaign detail uses a new source-free owner read that performs no governed read and no write.
- S10-G15: A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays.
- S10-G16: When a policy field that drives retention cannot be read, display is denied and nothing is purged.
- S10-G17: The limit accepts only plain decimal digits with no sign, leading zero, underscore or space, and any other spelling is refused as a bad request.
- S10-G18: Keep the installed link check: a source link is shown only when it is http or https with a host and no userinfo, the scheme is accepted in any letter case, and a loopback host is treated like any other host.
- S10-G20: An invalid locale in the command is refused as a bad request with the stored row unchanged, an invalid URL value is refused as today, an invalid stored value falls back to English, and a valid URL value applies to that page only.
- S10-G21: The page switches language at once, shows an "unsaved" notice when the save fails, and keeps drafts and ids; the same request id with a different value is a conflict and with the same value is a duplicate.
- S10-G22: The new index does not show the "Loaded evidence" dataset panel, and the docs state that it was dropped on purpose.
- S10-G23: The detail read lists the candidates of each comparison source-free, and the client opens the inspector from that list.
- S10-G24: The selected campaign and candidate ids live in the URL query, a bad or unknown id shows the not-found text, and Back follows the query.
- S10-G25: A well-formed cursor past the end returns an empty list with a null next cursor, and the client shows "no more", not the empty-campaign text.
- S10-G26: The router takes its "now" from the same database transaction as the owner read.
- S10-G27: A frozen dataset whose count differs from its manifest gives a withheld envelope with the unavailable reason.

# Round 0 follow-up (Implementor merge questions)

- S10-M1: Cut every source and human text value at 500 characters in the index and at 2,000 characters in the detail and inspector reads, give each object with a cut value a truncated-fields list of the cut keys, keep the existing too-large error for a response that is still over the bound, and document that case as a known limit.
- S10-M2: The index returns no campaign total, and the docs state this next to the dropped dataset panel.
- S10-M3: The body purge and the synthetic check use every support row of the candidate with no value read, so a retention loss or a synthetic member past the first 100 has the same effect as one inside the first 100.
- S10-GATE-P1: The page uses the checked time and the expiry list that each owner returns, checks each owner's values before it composes them, and withholds the page with the unavailable reason when any owner's value is broken (missing, naive or not a time, or an expiry at or before the checked time).
- S10-GATE-P1b: When a page reads from several owners, its checked time is the earliest of the owners' checked times and its expiry list is all owners' expiries together.
- S10-GATE-C1: The state of an observed field is shown as the stored value unchanged, and the list of allowed names becomes the four stored names (observed, not_returned, unavailable, removed).
- S10-GATE-C2: A stored preference row with a damaged locale returns a null locale with the row's version, and both values are null only when no row exists.
- S10-GATE-C3: An expected head of 0, like any integer below 1, is refused as a bad request.
- S10-R1-C2: A revoked or expired member is retention loss: the candidate's saved summary is purged and a later restored policy does not bring it back; a member with only display denied hides the summary, which returns after the restore; in both cases the member counts as withdrawn and availability is partial.
- S10-R1-C4: The dataset checks run for every candidate before the member checks: a zero-post candidate of a synthetic dataset or of a dataset whose count differs from its manifest is withheld with the same outcome as a candidate with posts; the source-free response applies only when the dataset passes both checks.
- S10-R2-Q1: A shown post's date is its stored value only when that value is text; any other stored value (number, list, object or missing) is shown as null.
- S10-R3-Q1: A post's stored date text stays a date value: the review screens show it in full, never cut it, never mark it as cut and never replace it with null.
