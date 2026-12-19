# Vote C1 (voter claude-1)

Vote: REAL. Severity: MAJOR (the C3 correction is PARTIAL; REVIEW.md partial-correction rule applies). own_repro=true.

Evidence:
- Binding: S16-r2-accepted.md C3 scope "an edit made after a save was sent, while it is in flight, uncertain, or between its
  accepted/duplicate receipt and the first DR1 read applied after that receipt. A DR1 read never replaces such an edit, whether it
  is the read after the receipt or a timer, focus or shared read" and "R7 sets base_version to the receipt version"; contract
  line 122 (R7): "an edit made during the command stays".
- Cause at head 4fc773fc: `send()` (schedule-form.mjs:128) sets edited_since_send=false for any new command; `apply()` (:139)
  accepts a read with version >= stored.version (stored is still v1 after the receipt), ends the fact (:144) and resets
  base_version to the read version (:152). discovery.mjs:331 leaves the buttons enabled while the post-receipt read is pending
  (waiting is null for that read), so instance A is reachable from the UI; B needs a timer/focus read served before the commit.
- Own probe: node scratch-vote-C1-claude-1/probe.mjs (stored v1 cap 50; full output in probe.out):
  --- A tick
    accepted              {"cap":55,"dirty":true,"base":2,"stored":1,"ess":false} read:1
    edit                  {"cap":50,"dirty":false,"base":2,"stored":1,"ess":true}
    tick                  {"cap":50,"dirty":false,"base":2,"stored":1,"ess":false} command:r2
    loaded seq1 v2 cap55  {"cap":55,"dirty":false,"base":2,"stored":2,"ess":false}
  --- A activate: same final cap 55, and the activate body carries head1 (stale expected_head)
  --- B accepted
    accepted              {"cap":50,"dirty":false,"base":2,"stored":1,"ess":true} read:2
    loaded seq1 v1 cap50  {"cap":50,"dirty":false,"base":1,"stored":1,"ess":null}
    save                  {"cap":50,"dirty":false,"base":1,"stored":1,"ess":false} command:r2 head1
  --- B then post-receipt read
    loaded seq2 v2 cap55  {"cap":55,"dirty":false,"base":2,"stored":2,"ess":null}
- So the edit made after the send (50) is replaced by the post-receipt read (55), and in B base_version regresses 2 -> 1 against
  "R7 sets base_version to the receipt version". Inputs are real event orders (UI clicks; concurrent reads on a threaded server),
  not synthetic. Instance A's literal wording fits the binding scope exactly; B is arguable on "first read applied after the
  receipt" but the stale v1 read is older than the receipt, and the base regression is a direct contract miss.

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
