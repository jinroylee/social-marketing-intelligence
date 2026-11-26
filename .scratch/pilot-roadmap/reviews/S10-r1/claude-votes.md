# S10 review round 1 — blind votes (interim Claude review lead)

Two fresh voters per candidate (claude-1, claude-2). Each voter saw only its candidate text and the neutral inputs. Votes are copied verbatim from `votes/`.

## C1 — claude-1

# C1 vote — claude-1

- Vote: REAL
- Severity: MAJOR (wrong result on a reachable input the contract covers: AC4 `observed` dates; spec "independent dates")
- Input: REAL (curated `jp-kbeauty` fixture, real `CampaignStore.prepare_comparison`, real `GET /evidence/candidates/{id}`)
- Own reproduction: yes

## Evidence

Code: `src/smi_campaigns/reads.py:349-352` reads only the member's support-row assertion IDs; `:369` looks for a `published_at`
assertion only in that result. `src/smi_campaigns/comparison.py:98-108` writes support rows only for `author_account`, the
first assertion (current mode fallback) and matched interpretation assertions (caption). No `published_at` support row is made.

Requirement: contract AC4 `observed`: each item has "the dates `published_at`, `captured_at`, `source_as_of`, `ingested_at` and
`derived_at`"; "A null date stays null" covers a date that is null in storage, not a stored observed date. Spec: "independent dates".
The contract fixture (M2 with a `published_at` support row, R39 "M2 `published_at` stays") shows the date is intended to be shown.

Command (from the source tree, probe `work-votes/C1-claude-1/test_vote_c1.py`):

```
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 \
  uv run --locked pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q <scratch>/test_vote_c1.py
1 passed, 1 warning in 1.63s   (run_id review-20261126144443-26392)
```

Literal output (`vote-out.txt`):

```
first candidate support fields=[{'field': 'author_account'}, {'field': 'caption'}]
first candidate stored published_at=[{'state': 'observed', 'value': '2025-09-12T04:07:52+00:00'}]
first candidate legacy evidence published_at='2025-09-12T04:07:52+00:00'
first candidate inspector observed=[{"field": "author_account", "published_at": null, "captured_at": "2026-10-05T04:15:22.231871+00:00"}, {"field": "caption", "published_at": null, "captured_at": "2026-10-05T04:15:22.231871+00:00"}]
candidates=17 observed_items=38 nonnull_published_at=0 members_with_stored_observed_published_at=19
```

All 19 members of the 17 real candidates have a stored observed `published_at`; all 38 inspector items return null. The legacy
`read_comparison` shows the date for the same observation. Not verified by me: the current-knowledge mode instance and the
client "Unknown" rendering (code reading only).

{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}

## C1 — claude-2

# Vote C1 — claude-2

- Vote: REAL
- Severity: MAJOR
- Input: REAL (curated `jp-kbeauty` fixture dataset, comparison made by the real `CampaignStore.prepare_comparison` through `tests/test_campaigns.py::comparison`)
- Own reproduction: yes

## Evidence

Requirement: spec lines 28 and 42, the inspector renders "independent dates". Contract AC4 `observed` (line 71): each item has "the dates `published_at`, `captured_at`, ...". Contract line 87: "A null date stays null" (null means the date is not stored, not that it is not cited).

Code: `src/smi_campaigns/reads.py:349-352` reads only the member's support assertion IDs; `:369` takes `published_at` only from those returned assertions. `src/smi_campaigns/comparison.py:98-108` writes support rows only for `author_account` and matched-claim (caption) assertions. Client `workspace.mjs:263-268` shows the unknown-date text for null.

Command (from the source tree; probe `work-votes/C1-claude-2/test_c1_vote.py`):

```
PATH="$PATH:/opt/miniconda3/bin" .../tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked pytest -p no:cacheprovider -c pyproject.toml --rootdir . -q <scratch>/test_c1_vote.py
1 passed, 1 warning in 2.01s   (run review-20261126144253-15392)
```

Literal output (`out.txt`, shortened):

```
"candidates": 17,
"observed_items": 38,
"published_at_null": 38,
"members_with_stored_observed_published_at": 19,
support fields of every candidate (all 200 "governed"): ["author_account", "caption"]
"legacy_first_evidence_published_at": "2025-09-12T04:07:52+00:00",
"first_item_dates": {"field": "author_account", "published_at": null, "captured_at": "2026-10-05T04:15:22.231871+00:00", "source_as_of": null, "ingested_at": "2026-11-26T05:42:57.041730+00:00", "derived_at": "2026-11-26T05:42:57.041730+00:00"}
```

All 38 observed items of all 17 real candidates have `published_at: null`, while all 19 members have a stored `observed` `published_at` assertion and the legacy `read_comparison` shows it. The contract fixture (M2 with a `published_at` support row, R39) is a shape that `build_comparison` does not make, so the tests do not catch it. No constraint or decided item accepts this limit.

Note: I did not reproduce the current-knowledge mode myself; `comparison.py:98-108` shows the same support fields for it.

{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}

## C2 — claude-1

# C2 vote — claude-1

- Vote: NOT REAL
- Severity if it were real: MINOR
- Input: REAL (`revoked` through `EvidenceStore.revoke`; an `expires_at` that passes)

## Evidence

The observed behaviour is as the hunter states. The cited requirement does not make it a defect.

Own probe (`work-votes/C2-claude-1/test_c2_vote.py`, one frozen candidate of 2 observations per case, policy of observation 1 changed, read, policy restored, read), run through `dbtest_lock.sh --managed review -- uv run --locked pytest -p no:cacheprovider -q ...` (run `review-20261126144310-18189`, 1 passed):

```
VOTE-C2 ('display_off', 'partial', 'withheld_member_unavailable', 'stored_null=False', 'restored:', 'available', 'shown')
VOTE-C2 ('revoked', 'partial', 'purged', 'stored_null=True', 'restored:', 'available', 'purged')
VOTE-C2 ('expired', 'partial', 'purged', 'stored_null=True', 'restored:', 'available', 'purged')
```

Why this agrees with the contract:

1. AC6 (contract line 76): `body_state` is "exactly one of, in this precedence: `purged` (stored body is null), ..., `withheld_member_unavailable` (a returned member is blocked), ...". `purged` wins when both apply.
2. AC5 (line 96) names the retention fields: "a policy field that drives retention (`can_retain`, `revoked`, `expires_at`)". Thus a revoked or expired member is a retention loss, not only a display withdrawal.
3. AC7 (line 120): "Retention loss of a member ... purges the candidate's copied body through the existing campaign purge on this read (`body_state: "purged"`). A later restored policy does not bring it back." The existing campaign purge at the base already purges on revocation: `tests/test_current_comparisons.py:76-79` (`stack[1].revoke(first.id)` then `body is None`), `store.py::_purge` on `can_retain` false.
4. Installed product rule: `docs/knowledge.md:212` "no longer permits retention. This includes expiry and revocation"; ADR 0022 "On retention loss or expiry, it permanently purges copied canonical values"; ADR 0024 "A retention loss, a revoke or an expiry permanently marks ...".
5. The AC7 "one member withdrawn" bullet lists what is absent (judgments and unknowns); they are absent in all three cases. Its parenthesis `withheld_member_unavailable` is the state before the AC6 precedence applies; for `revoked` and expired the retention-loss bullet also applies and `purged` takes precedence. Rows R55 and R59 (expired member) state no `body_state`; no row requires `withheld_member_unavailable` for a revoked or expired member (R39, R60, R71 use display withdrawal, support state and unreadable policy).
6. The other reading (do not purge on revoke or expiry in the inspector) would make the inspector keep a body that the legacy `read_comparison` of the same candidate purges on the same input.

Residual, not a code defect: the AC7 parenthesis and `docs/local-review.md:531` ("A withdrawn member withholds the whole body") do not say that a revoked or expired member also purges; a clarifying sentence would be a MINOR documentation item.

{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}

## C2 — claude-2

# Vote C2 — claude-2

- Vote: PRODUCT DECISION
- Severity if real: MAJOR
- Input: REAL (`EvidenceStore.revoke` and a passed `expires_at` are documented paths)
- Own reproduction: yes. The behaviour is as the candidate says; the contract does not settle which result is correct.

## Evidence

Own probe `work-votes/C2-claude-2/test_vote_c2.py` (frozen candidate, 2 observations, policy of observation 1 changed, one inspector read), run from the tree:
`dbtest_lock.sh --managed review -- uv run --locked python -m pytest -c pyproject.toml --rootdir . -p no:cacheprovider -q -s <probe>` (run `review-20261126144403-23998`, 1 passed):

```
VOTE-C2: ('can_display_false', 200, 'governed', 'partial', 'withheld_member_unavailable', [('unavailable', 'source_policy_denied'), ('available', None)], 'stored_body_null=False')
VOTE-C2: ('revoked', 200, 'governed', 'partial', 'purged', [('unavailable', 'source_policy_denied'), ('available', None)], 'stored_body_null=True')
VOTE-C2: ('expired', 200, 'governed', 'partial', 'purged', [('unavailable', 'source_policy_denied'), ('available', None)], 'stored_body_null=True')
```

Reading A (the candidate): AC7 "One member withdrawn (`can_display = false`, `revoked`, or expired) ... the candidate's `judgments` and `unknowns` (`body_state: "withheld_member_unavailable"`)". Every retention-loss row (R7 case 2, R48, R106) uses only `can_retain=false`. Thus revoked or expired must withhold and keep the stored body.

Reading B (the code): the same contract makes a revoked or expired policy a retention loss.
- AC5: "a policy field that drives retention (`can_retain`, `revoked`, `expires_at`)".
- AC7: "Retention loss of a member ... purges the candidate's copied body through the existing campaign purge on this read (`body_state: "purged"`)"; AC4 puts `purged` first in the `body_state` precedence.
- The existing purge at the base already treats revoked and expired as no retention: base `store.py:638` purges when `can_retain` is false, base `policy_allows(..., 'retain')` is `not revoked and not expired and can_retain`; `tests/test_current_comparisons.py:76-79` (`revoke` then `read_comparison` gives `body is None`). `docs/adr/0024` line 94: "A retention loss, a revoke or an expiry permanently marks the observation `retrieval_purged`".
- Under reading A the legacy `read_comparison` would purge the same body on its next read anyway.

Constraints do not decide: S10-G5 fixes only the member reason (`source_policy_denied`) and the deadline, and both hold in the output above. No constraint says whether revoke or expiry of one member keeps or destroys the copied body. No source value leaks under either reading. No row R1-R110 states a `body_state` for a single revoked or expired member (R55, R59 do not).

If the owner selects reading A, this is MAJOR (permanent loss of the body on a reachable input, AC7). If reading B, the remaining defect is doc and contract wording (MINOR): AC7 and `docs/local-review.md:531` must say that a revoked or expired member purges the body.

{"candidate":"C2","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MAJOR","own_repro":true}

## C3 — claude-1

# Vote C3 — claude-1

- Vote: REAL
- Severity: MINOR
- Input: REAL but rare (a stored policy with `can_retain=false`, `can_display=true` and a near `expires_at`; the probe sets the policy with SQL as the existing S10 tests do). The effect is in the conservative direction (a shorter lease), so MINOR.
- Own reproduction: yes.

## Evidence

Requirement: contract AC5 Expiries: "The ingestion expiries are the policy `expires_at` values of the members whose policy permits display at `checked_at` (`available` or `review_required`). [S10-G5]"; constraint S10-G5: "the view deadline comes only from permitted members".

Code: `src/smi_ingestion/support/reader.py:235-237` adds the expiry when `flags['can_display']` alone is true; `src/smi_campaigns/reads.py:205-206` then reports the same member `unavailable` when `can_retain` is false (and `:207-208` when an interpretation is not supported). The expiry list is not filtered by the member state afterwards (`reads.py:302`, `_owner(validity)`).

Probe: `work-votes/C3-claude-1/test_vote_c3.py` (2 new observations per candidate through `big_candidate`; observation 1 gets `expires_at = now + 10 s` plus one flag set to false; the control sets `can_display=false`).

Command (from the source tree):

```
PYTHONPATH=tests PYTHONDONTWRITEBYTECODE=1 dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml --rootdir . -p no:cacheprovider -q -s <scratch>/test_vote_c3.py
```

Literal output (run `review-20261126144409-24531`):

```
VOTE can_retain=false, expires +10s: (200, 'governed', [('unavailable', 'source_policy_denied'), ('available', None)], 9.99)
VOTE can_display=false, expires +10s (control): (200, 'governed', [('unavailable', 'source_policy_denied'), ('available', None)], 30.0)
1 passed, 1 warning in 1.42s
```

The member is `unavailable` in both cases. With `can_display=false` the deadline is `checked_at + 30 s` (correct). With `can_retain=false` the deadline is the blocked member's expiry (9.99 s), which the contract parenthesis and S10-G5 exclude.

Not reproduced by me: the knowledge-blocked instance (hunter reproduction 2) and the read-time instance; both follow from the same code path by reading (`reads.py:207-208`, `:355-363`).

Note: `docs/local-review.md:542` says "returned members whose policy permits display", which matches the code and not the contract parenthesis for these members. This supports MINOR and not a higher severity.

{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C3 — claude-2

# C3 vote — claude-2

- Vote: REAL
- Severity: MINOR (rare reachable input; the lease only becomes shorter, the conservative direction; one contract sentence and the docs disagree)
- Input: REAL (rare). `SourcePolicy` holds `can_retain`, `can_display` and `expires_at` as independent fields; a superseded interpretation on a source with a near expiry needs no tampering.
- Own reproduction: yes (retention case). Knowledge case: by code reading only.

Evidence:

Requirement. Contract AC5 Expiries: "the policy `expires_at` values of the members whose policy permits display at `checked_at` (`available` or `review_required`)". Constraint S10-G5: "the view deadline comes only from permitted members".

Code. `src/smi_ingestion/support/reader.py:235-237` adds an expiry when `can_display` alone is true. `src/smi_campaigns/reads.py:205-208` then reports the same member `unavailable` when `can_retain` is false or an interpretation is not `supported`. The expiry list is not filtered afterwards (`reads.py:302`, `_owner(validity)`).

Own probe: `work-votes/C3-claude-2/test_c3_vote.py::test_control_and_retention` (frozen candidate with 2 observations; then observation 1 gets `can_retain=false` and `expires_at = database time + 10 s`; observation 2 has no expiry). Command, from the source tree:

```
dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q --rootdir . -c pyproject.toml <scratch>/test_c3_vote.py::test_control_and_retention
VOTE control(no expiry): governed available [('available', None), ('available', None)] deadline-checked=30.0
VOTE retain=false,+10s: governed partial [('unavailable', 'source_policy_denied'), ('available', None)] deadline-checked=9.987843
1 passed, 1 warning in 1.65s
```

The blocked member is the only source of the 10 s deadline; by the AC5 parenthesis the result must be `checked_at + 30 s`.

Limits of this vote:
- My second probe (interpretation `withdrawn`) used a candidate with one member, so the read was withheld and showed no deadline. I did not rerun it. For that instance I rely on the code path above and on the hunter's Q1 output.
- The main clause of the AC5 sentence ("whose policy permits display") and `docs/local-review.md:542` match the code; only the parenthesis and S10-G5 "permitted members" do not. This is why the severity is not higher.

{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C4 — claude-1

# C4 vote — claude-1

- Vote: PRODUCT DECISION
- Severity (if real): MINOR
- Input: REAL for the synthetic-dataset instance (a marketer-known account with no post in a synthetic frozen dataset; candidate row inserted by SQL in the shape of `tests/test_workspace_inspector.py:594`). The manifest-mismatch instance needs a damaged dataset row (synthetic input).
- Own reproduction: yes. The behaviour is as the candidate says; the open point is which rule has precedence.

Evidence:

Command (from the source tree, through the managed wrapper):
`dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q --rootdir . -c pyproject.toml -o pythonpath="tests src" <scratch>/test_vote_c4.py` (run `review-20261126144517-27558`, 1 passed)

```
VOTE baseline zero: 200 source_free sel_keys=['account_key', 'campaign_id', 'candidate_id', 'comparison_id', 'kind', 'origin'] reason=None excl=None human=True
VOTE baseline supported: 200 governed sel_keys=[... same six keys ...] reason=None excl=None human=True
VOTE synthetic zero: 200 source_free sel_keys=['account_key', 'campaign_id', 'candidate_id', 'comparison_id', 'kind', 'origin'] reason=None excl=None human=True
VOTE synthetic supported: 200 withheld sel_keys=['candidate_id', 'kind'] reason=restricted excl=synthetic_evidence_excluded human=False
VOTE manifest-mismatch zero: 200 source_free sel_keys=[... same six keys ...] reason=None excl=None human=True
VOTE manifest-mismatch supported: 200 withheld sel_keys=['candidate_id', 'kind'] reason=unavailable excl=None human=False
```

Cause: `src/smi_campaigns/reads.py:262` (`if order:`) skips both owner validity calls when the candidate has no support row; `:339-340` returns `empty`.

Two readings, not settled by the spec, the contract or the constraints:

1. Member-level reading (the implementation). S10-G1: "A candidate with no support members returns a successful source-free response". S10-G8: "A selection that contains a synthetic member is withheld". AC7: "a synthetic member and `synthetic` not `true` (one synthetic member is enough ...)". S10-M3: the synthetic check "use[s] every support row of the candidate". A zero-member candidate contains no synthetic member and has no support row, so G1 applies and the result is correct. R51 has this result for a non-synthetic dataset.
2. Dataset-level reading (the candidate). R94: "Frozen-dataset candidate of a synthetic dataset, `synthetic` absent -> withheld". R95 and S10-G27: "A frozen dataset whose count differs from its manifest gives a withheld envelope". These rows do not have a member condition, so each candidate of such a dataset is withheld, and S10-G11 then removes `account_key` and `origin`. The pre-S10 `read_comparison` refuses the whole comparison.

No requirement gives the precedence between G1 and R94/R95/G27 for a candidate that is in the two classes. The values returned are human input only (account reference from the brief, stored unknown judgments, brief basis); no source value is shown, so the severity is MINOR in the two readings. Instance 3 (current-knowledge result) was not run.

{"candidate":"C4","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C4 — claude-2

# C4 vote — claude-2

- Vote: PRODUCT DECISION
- Severity (if real): MINOR
- Input: REAL shape (a marketer-known account with no post in the dataset, the R51 shape), but the state was forced by SQL in both the hunter's probe and mine (candidate row inserted, `evidence_sets.synthetic` / `manifest` updated). The fixture has no natural zero-support candidate. No source value is returned in any case; the response holds human input only.
- Own reproduction: yes. The behaviour is as the candidate says. Whether it is a defect depends on intent.

## Evidence

Probe: `work-votes/C4-claude-2/test_c4_vote.py`, run from the source tree at 27e777f:

```
dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q \
  --rootdir . -c pyproject.toml -o pythonpath="src tests" <scratch>/test_c4_vote.py
VOTE-PROBE ('natural zero-support candidates in fixture', 0)
VOTE-PROBE ('synthetic', 'zero', 200, 'source_free', None, None, ['account_key', 'campaign_id', 'candidate_id', 'comparison_id', 'kind', 'origin'], 'judgments')
VOTE-PROBE ('synthetic', 'supported', 200, 'withheld', 'restricted', 'synthetic_evidence_excluded', ['candidate_id', 'kind'], None)
VOTE-PROBE ('manifest', 'zero', 200, 'source_free', None, None, ['account_key', 'campaign_id', 'candidate_id', 'comparison_id', 'kind', 'origin'], 'judgments')
VOTE-PROBE ('manifest', 'supported', 200, 'withheld', 'unavailable', None, ['candidate_id', 'kind'], None)
1 passed
```

Cause: `src/smi_campaigns/reads.py:262` (`if order:`) skips both owner validity calls when there is no support row; `:339-340` returns `empty`.

Reading A (the code is correct):
- S10-G1: "A candidate with no support members returns a successful source-free response with the view state 'empty'". No exception for the dataset state.
- S10-G8: "A selection that contains a synthetic member is withheld". S10-M3: "the synthetic check use[s] every support row of the candidate". Zero rows means zero synthetic members.
- R51 is exactly a frozen-dataset zero-member candidate and requires 200 `source_free`.
- S10-G11 limits only a withheld selection; this one is not withheld.

Reading B (the code is wrong):
- R94: "Frozen-dataset candidate of a synthetic dataset, `synthetic` absent -> withheld `restricted`". R95 / S10-G27: "A frozen dataset whose count differs from its manifest gives a withheld envelope". Both are keyed on the dataset, not on the members.
- Two candidates of the same comparison get different answers, and the pre-S10 `read_comparison` refuses the whole comparison (`synthetic_evidence_excluded`, hunter output; not rerun by me).

The contract and the constraints do not rank G1 against R94/R95 for the zero-member case, and no row tests the combination.

{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}

## C5 — claude-1

# Vote C5 — claude-1

- Vote: REAL
- Severity: MINOR
- Input: REAL for `document.platforms[]` and `document.known_accounts[].namespace` / `.native_id` (legacy brief form parser `brief_from_form`, then `CampaignStore.start` / `revise_brief`; `Brief.validate` requires only non-empty text). The sizes are extreme and rare. SYNTHETIC for judgment `reason` and `unknowns[]` (not reproduced by me).
- Own reproduction: yes.

## Evidence

Requirement: contract Definitions, Excerpt bound: "every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut to ... its first 2,000 characters in the detail and inspector reads. Each JSON object that holds a cut value has the key `truncated_fields`". `docs/local-review.md:521` says the same and does not state that strings inside lists are not cut. Only the `excerpt` docstring (`src/smi_review/workspace.py:39-40`) states it.

Code: `workspace.py:42-43` recurses into list items, and a string item returns unchanged at `:44-45`. `:49-50` skips each key in `_EXEMPT` (`platform`, `namespace`, `reason`, ...) and each `*_id` key, whatever the value is.

Probe: `work-votes/C5-claude-1/test_vote_c5.py` (form parser, real PostgreSQL, `GET /api/v1/campaigns/{id}` through `ReviewApp.api.handle`). Command, from the source tree:

`dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q -s <scratch>/test_vote_c5.py`

Literal output (`work-votes/C5-claude-1/out.log`):

```
VOTE A status 200 objective 2000 platforms [9, 3599] account {'kind': 7, 'platform': 6, 'namespace': 2500, 'native_id': 2500} truncated_fields ['objective']
VOTE B 3 revisions x 400KB in platforms -> 500 response_too_large
VOTE B 3 revisions x 400KB in objective -> 200 ok
1 passed, 1 warning in 0.93s
```

Reading: the same free Korean text of 3,600 code points is cut to 2,000 in `objective` and returned whole (3,599) as a `platforms` entry, with no `truncated_fields` entry for it. Three revisions with a 400 KB platform entry give 500; the R67(b) control of the same size in `objective` gives 200. Thus the known limit S10-M1 ("still over 1 MiB after the cut") does not cover this case, because no cut is applied.

Weak point of the claim: a platform name, a namespace and a native ID are code-like or identity-like by design, and the contract exempts IDs and codes. However, the form accepts free text for them, the response bound of S10-G13 depends on the cut, and the list exemption is not in the contract or the operator doc. The effect is limited to one campaign detail read on a rare input, so MINOR.

{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C5 — claude-2

# Vote C5 — claude-2

- Vote: REAL
- Severity: MINOR
- Input: REAL for `document.platforms[]` and `known_accounts[].namespace` / `.native_id` (legacy brief form `POST /campaigns`, `smi_review/app.py:63-72`, `:676-682`; `Brief.validate` requires only non-empty text). SYNTHETIC for the judgment `reason` and `unknowns[]` instances (not reproduced by me).
- Own reproduction: yes.

## Evidence

Requirement: contract Definitions, Excerpt bound: "every source and human text value (JSON string that is not an ID, code, enum value or date) that an S10 read returns is cut to ... its first 2,000 characters in the detail and inspector reads." S10-G13: "Results are byte-bounded: each text value is cut". The contract has no exemption for strings inside lists ("Lists keep their count limits" only); `workspace.py:42-43` returns every list string whole and `:49-50` skips keys by name, whatever the value is.

Probe: `work-votes/C5-claude-2/test_vote_c5.py` (real form parser `brief_from_form`, `CampaignStore.start` / `revise_brief`, real PostgreSQL, `GET /api/v1/campaigns/{id}` through `ReviewApp.api.handle`).

Command (from the source tree):
`dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q -s <scratch>/test_vote_c5.py`

Literal output (`work-votes/C5-claude-2/run.out`):
```
VOTE A status 200 objective 2000 platforms [6, 3000] account {'kind': 7, 'platform': 6, 'namespace': 3000, 'native_id': 3000} truncated_fields ['objective'] account_tf None
VOTE B 3x400KB platforms: status 500 error {'code': 'response_too_large', 'phase': 'request', 'retry_kind': 'configuration-required', 'next_action': 'configure'}
VOTE C 3x400KB objective: status 200 error None
1 passed, 1 warning in 0.90s
```

Reading:
- A: a 3,000 code point free-text platform entry and 3,000-character account namespace/native ID come back whole, with no `truncated_fields`; the objective in the same document is cut to 2,000.
- B against C: the same size (3 revisions x 400 KB) gives 200 in `objective` (R67(b)) and 500 in `platforms`. The known limit S10-M1 covers a response "still over 1 MiB after the value cuts"; here no cut is applied, so the decided list does not cover it.

Severity reasoning: `platform`, `namespace` and `native_id` are code or identity fields by intent, and the contract exempts IDs and codes. The store does not validate them, so the form path can put free human text there; the wrong result needs about 1 MiB of text in those fields, which is a rare reachable input. A 3,000-character value alone only returns uncut text. MINOR. `docs/local-review.md:521` also does not state the list-string exemption that the `excerpt` docstring states (doc drift, MINOR).

{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 — claude-1

# Vote C6 — claude-1

- Vote: REAL
- Severity: MINOR (synthetic input; REVIEW.md caps it at MINOR)
- Input: SYNTHETIC. The nested value is written with SQL into `campaign_briefs.document`; no documented caller writes it.
- Own reproduction: yes (own probe, different key and shape from the hunter: `document.product_ids` as nested arrays).

## Evidence

Requirement: S10-constraints.md:30, S10-G15: "A stored item that cannot be read is returned as unreadable with its code and no fields, and the rest of the result stays." Contract AC3 (S10-contract.md:53): a brief whose stored document or profile cannot be read has exactly `id`, `version`, `unreadable`. `src/smi_campaigns/reads.py:5-6` states that deep nesting becomes a documented `unreadable` item.

Cause: `reads._decode` (:41-48) and `_readable_brief` (:55-59) accept the document; `workspace.excerpt` (:35-57) recurses with no depth bound; `api/router.py:129` (`except Exception`) turns the `RecursionError` into 503 `unavailable`, `same-read`.

Command (from the source tree, probe `work-votes/C6-claude-1/test_c6_vote.py`, runner `run.sh`):
`dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests uv run --locked pytest -c pyproject.toml --rootdir . -p conftest -p no:cacheprovider -q -s <probe>`

Literal output (`work-votes/C6-claude-1/run.out`):
```
VOTE depth=500 try=1 status=200 error=None brief_keys=['document', 'executable_profile', 'id', 'recorded_at', 'recorded_by', 'version'] readable=True excerpt=ok
VOTE depth=2000 try=1 status=503 error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'} brief_keys=None readable=True excerpt=RecursionError
VOTE depth=2000 try=2 status=503 error={'code': 'unavailable', 'phase': 'request', 'retry_kind': 'same-read', 'next_action': 'retry-read'} brief_keys=None readable=True excerpt=RecursionError
VOTE depth=10000 try=1 status=200 error=None brief_keys=['id', 'unreadable', 'version'] readable=False excerpt=-
VOTE index status 200
1 passed, 1 warning in 1.31s
```

At 2,000 levels the whole detail read is lost with 503 and the retry gives the same 503; at 10,000 levels the brief is `unreadable` as designed; the index stays 200. I reproduced only the brief-document instance (instance 1). I did not rerun instances 2 (`executable_profile`) and 3 (`judgments[].reason`); they pass through the same unbounded `excerpt` by code reading.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C6 — claude-2

# Vote C6 — claude-2

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC. `Brief` (`src/smi_campaigns/contracts.py:70-93`) accepts only flat fields (`context: dict[str, str | None]`, tuples of strings), so no documented caller can store a value nested about 1,000 levels. Only direct SQL writes it. REVIEW.md line 32 caps the severity at MINOR.
- own_repro: true (the real `reads.read_campaign_overview` and `ReviewWorkspace.campaign` on a fake connection; the 503 mapping is from code reading, not from an HTTP run; the inspector `judgments[].reason` instance was not run by me).

## Evidence

Requirement: contract R21 says "nothing raises [S10-G15]"; AC3 says a brief that cannot be read is `{id, version, unreadable}`; `reads.py:5-6` says deep nesting becomes a documented `unreadable` item.

Cause: `_decode` (`reads.py:41-48`) catches `RecursionError` only from `json.loads`, which fails only above the C decoder limit. `_readable_brief` checks named keys only, and the profile check is only "is a dict" (`reads.py:147`). `excerpt` (`workspace.py:35-57`) then recurses in Python with no depth bound (limit 1000). `router.py:129` `except Exception` gives 503 `unavailable` with `same-read` for a GET. The stored value does not change, so a retry cannot succeed.

Command (from the source tree; probe at `work-votes/C6-claude-2/probe.py`):

```
dbtest_lock.sh --managed review -- python <scratch>/probe.py
```

Literal output (run review-20261126144438-26032):

```
recursionlimit 1000
document.context nested 900 -> OK brief keys ['document', 'executable_profile', 'id', 'recorded_at', 'recorded_by', 'version'] None
document.context nested 1200 -> RAISED RecursionError maximum recursion depth exceeded
document.context nested 3000 -> RAISED RecursionError maximum recursion depth exceeded
document.context nested 10000 -> OK brief keys ['id', 'unreadable', 'version'] campaign_brief_unreadable
executable_profile nested 1200 -> RAISED RecursionError maximum recursion depth exceeded
executable_profile nested 10000 -> OK brief keys ['id', 'unreadable', 'version'] campaign_brief_unreadable
```

The band between the Python recursion limit and the JSON decoder limit raises out of `ReviewWorkspace.campaign`; below and above it the read behaves as designed. The claim holds as stated.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C7 — claude-1

# Vote C7 — claude-1

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC (only a patched owner port can return an aware time near `datetime.min`/`datetime.max`; the real owners return database `now()` and policy expiries)
- Own reproduction: yes

## Evidence

Requirement (S10-contract.md:103, AC5 Invalid metadata): "A missing or non-UTC-convertible `checked_at`, an empty frontier or a deadline at or before `checked_at` gives `content_state: "withheld"` with `data.reason: "unavailable"`".

Code (`src/smi_review/api/contracts.py`): `owner_metadata_valid` (:74-83) accepts every aware `datetime`; `compose_governed` then calls `utc(...)` at :97 and :98 and `checked + timedelta(seconds=300)` at :100 with no guard. `ReviewWorkspace.evidence` (`workspace.py:167`) returns the call directly. `api/router.py:129` (`except Exception`) turns the error into a 503 `unavailable` error envelope, so the response is an error and not the withheld envelope. Not at the base: `compose_governed` is new in the range.

Probe: `work-votes/C7-claude-1/probe.py` (calls `compose_governed` with one owner; no database access). Command, from the source tree:

```
dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python <scratch>/probe.py
```

Literal output (run `review-20261126144246-14183`, exit code 0):

```
expiry max -14 | valid = True -> RAISED OverflowError date value out of range
checked min +14 | valid = True -> RAISED OverflowError date value out of range
checked max utc, no expiry | valid = True -> RAISED OverflowError date value out of range
naive checked (control) | valid = False -> withheld
```

The second case is the literal contract case (an aware `checked_at` that cannot be converted to UTC). The first and third cases are the same class on an expiry and on the default deadline.

Severity: the failure is closed (503 `unavailable`, no source data leaves), the client shows the `unavailable` view for both outcomes, and the input is synthetic. REVIEW.md limits this to MINOR.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C7 — claude-2

# Vote C7 — claude-2

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC (only a patched owner port can return an aware datetime at the edge of the `datetime` range; real owners return the database `now()` and UTC-converted policy expiries)

## Evidence

Requirement (S10-contract.md:103, AC5 Invalid metadata): "A missing or non-UTC-convertible `checked_at`, an empty frontier or a deadline at or before `checked_at` gives `content_state: "withheld"` with `data.reason: "unavailable"`".

Code at head a44155c: `owner_metadata_valid` (src/smi_review/api/contracts.py:74-83) accepts every aware `datetime`; `compose_governed` then calls `utc(...)` at :97-98 and `checked + timedelta(seconds=300)` at :100 with no guard. `ReviewWorkspace.evidence` (src/smi_review/workspace.py:167) does not catch it; the router's `except Exception` (src/smi_review/api/router.py:129) turns it into a 503 `unavailable` error envelope, not the withheld envelope.

Own probe (`work-votes/C7-claude-2/probe.py`, no database access; calls `owner_metadata_valid` then `compose_governed` with one owner), run from the source tree:

`dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 uv run --locked python <scratch>/probe.py` (run_id review-20261126144554-28919)

```
expiry max -14 -> RAISED OverflowError date value out of range
checked min +14 -> RAISED OverflowError date value out of range
checked max utc, no expiry -> RAISED OverflowError date value out of range
naive checked -> valid False -> withheld
```

All three hunter inputs reproduce; the control (naive `checked_at`) withholds as the contract requires. The result still fails closed (503, fixed vocabulary, no source data), and the input is synthetic, so MINOR per REVIEW.md. `compose_governed` and `owner_metadata_valid` are new in this range, so the finding is not pre-existing.

{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C8 — claude-1

# Vote C8 — claude-1

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC (SQL tamper of `campaign_briefs.document`; the exact input of contract row R69, second case)
- Own reproduction: yes

## Evidence

Requirement (S10-contract.md:273, R69): "second case sets `document.criteria` to `"x"`" -> "index 200: B item = `{campaign_id, unreadable: "campaign_brief_unreadable"}` ...; detail of B 200 with that brief as `{id, version, unreadable}`". AC1 (contract:36): "A campaign whose current brief document cannot be read has exactly the keys `campaign_id` and `unreadable`".

Code: `src/smi_campaigns/reads.py:108` tests only `_strings(document, 'objective', 'brand_id', 'target_market')`; the detail (`:147`) and inspector (`:193`) use `_readable_brief` (`:55-59`), which also checks `catalog_id` and `criteria`.

Probe: `work-votes/C8-claude-1/test_vote_c8.py` (one campaign; tamper in sequence; read the port `campaign_page`, HTTP `GET /campaigns`, HTTP `GET /campaigns/{id}`). Command, from the source tree:

```
dbtest_lock.sh --managed review -- uv run --locked pytest -c pyproject.toml --rootdir . -p no:cacheprovider -q -s <scratch>/test_vote_c8.py
```

Literal output (`vote-out.txt`; `1 passed`):

```
criteria="x": port_index_keys=[['brand_id', 'brief_version', 'campaign_id', 'created_at', 'objective', 'owner_id', 'shortlist_version', 'target_market']] http_index_keys=[['brand_id', 'brief_version', 'campaign_id', 'created_at', 'objective', 'owner_id', 'shortlist_version', 'target_market']] detail_brief_keys=[['id', 'unreadable', 'version']]
catalog_id=1: port_index_keys=[[... same 8 keys ...]] http_index_keys=[[... same 8 keys ...]] detail_brief_keys=[['id', 'unreadable', 'version']]
objective=1 (control): port_index_keys=[['campaign_id', 'unreadable']] http_index_keys=[['campaign_id', 'unreadable']] detail_brief_keys=[['id', 'unreadable', 'version']]
```

The index returns the full readable item for the R69 second-case input, and the detail of the same campaign marks the brief unreadable. The contract row states the index result for both cases, so the behaviour differs from the contract. The control (`objective` damaged) gives the contract item, which shows that the probe is sound. The input exists only through direct SQL tamper, so the severity is MINOR at most (REVIEW.md).

{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C8 — claude-2

# C8 vote (claude-2)

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC (direct SQL tamper of `campaign_briefs.document`; it is the exact input of contract row R69, second case)
- Own reproduction: yes

## Evidence

Requirement (S10-contract.md R69): "SQL deletes `objective` ...; second case sets `document.criteria` to `"x"` [S10-G15]" ->
"index 200: B item = `{campaign_id, unreadable: "campaign_brief_unreadable"}`, A unchanged; detail of B 200 with that brief as `{id, version, unreadable}`".
AC1: "A campaign whose current brief document cannot be read has exactly the keys `campaign_id` and `unreadable`".
The expected result applies to both cases of the row; no input in S10-constraints.md or S10-decided.md limits the index to the three displayed keys.

Code (src/smi_campaigns/reads.py): the index uses `_strings(document, 'objective', 'brand_id', 'target_market')` (line 108);
the detail and inspector use `_readable_brief(document)` (lines 55-59, 147, 193), which also checks `catalog_id` and `criteria`.

Own probe: work-votes/C8-claude-2/test_vote_c8.py (workspace fixture, HTTP `GET /api/v1/campaigns` and `/campaigns/{id}` after each tamper).
Command (from the source tree):
`dbtest_lock.sh --managed review -- uv run --locked python -m pytest -p no:cacheprovider -q --rootdir . -c pyproject.toml <scratch>/test_vote_c8.py` -> `1 passed`
(run_id review-20261126144527-28078). Literal output (out.txt):

```
criteria="x": index keys=['brand_id', 'brief_version', 'campaign_id', 'created_at', 'objective', 'owner_id', 'shortlist_version', 'target_market'] unreadable=None | detail brief keys=[['id', 'unreadable', 'version']]
catalog_id removed: index keys=['brand_id', 'brief_version', 'campaign_id', 'created_at', 'objective', 'owner_id', 'shortlist_version', 'target_market'] unreadable=None | detail brief keys=[['id', 'unreadable', 'version']]
objective removed (control): index keys=['campaign_id', 'unreadable'] unreadable=campaign_brief_unreadable | detail brief keys=[['id', 'unreadable', 'version']]
```

The index returns the full readable item for the R69 second-case input, and the detail marks the same brief unreadable. The control (first case) behaves as the contract says.
Severity: the input is reachable only through a direct SQL tamper, so MINOR at most (REVIEW.md). No data loss or exposure: the index shows only three string fields that are readable.

{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 — claude-1

# Vote C9 — claude-1

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC (the server emits only `available`, `partial`, `review_required` on a governed envelope; `unavailable` goes out as a withheld envelope, and a zero-member response gives `empty` before the availability is read. No file or documented path in the tree produces another value.)
- Own reproduction: yes

## Evidence

Code, `src/smi_review/static/client/workspace.mjs:89-92`:

    export function governedState(data) {
      if (data.total_members === 0) return 'empty';
      return ['partial', 'review_required'].includes(data.availability) ? data.availability : 'available';
    }

`render` (line 272-273) passes this name to `state(name)` directly; `available` has no recovery text (AC9).

Own probe (`work-votes/C9-claude-1/probe.mjs`, no database), command `node probe.mjs`:

    "available" -> available
    "partial" -> partial
    "review_required" -> review_required
    "unavailable" -> available
    "future_code" -> available
    null -> available
    undefined -> available
    7 -> available
    codeText unknown is fallback fn: function

Requirement text:
- `docs/local-review.md:544`: "Every view state, body state, member reason and code has one entry in the finite maps of `src/smi_review/static/client/workspace.mjs`, and an unknown code shows the unavailable text."
- Contract AC9 item 6: "`partial`, `review_required` or `available` — a governed response, from its `availability`." AC9 Member reasons: "An unknown code shows `inspector.state.unavailable` text". R30 (C5.2) applies this to an unknown body state also, so the contract reads "unknown code" wider than the member reason list.

Assessment: the other maps (`codeText` for member reason, body state, codes; `withheldState` for a withheld reason) fall back to the unavailable text. Only the governed availability falls back to the good state, with no text. The doc sentence is not true for this value. Limit of the claim: AC9 does not name the availability value explicitly in the unknown-code sentence, and no row tests it; the divergence is from the doc sentence and from the R30 fail-closed intent. Synthetic input only, so MINOR at most (REVIEW.md line 32).

{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C9 — claude-2

# Vote: C9 (voter claude-2)

- Vote: REAL
- Severity: MINOR
- Input: SYNTHETIC

## Evidence

Own probe (`work-votes/C9-claude-2/probe.mjs`, imports `governedState` from the review-head `workspace.mjs`, `total_members: 2`):

```
$ node .../work-votes/C9-claude-2/probe.mjs
"available" -> available
"partial" -> partial
"review_required" -> review_required
"unavailable" -> available
"future_code" -> available
null -> available
undefined -> available
```

Code, `src/smi_review/static/client/workspace.mjs:89-92`: every value other than `partial` and `review_required` returns `'available'`. The other maps (`codeText`, line 72) and `withheldState` fall back to the unavailable text; this function does not.

Requirement: `docs/local-review.md:544` says "Every view state, body state, member reason and code has one entry in the finite maps ..., and an unknown code shows the unavailable text." AC9 item 6 derives the view state "from its `availability`" and says `available` has no recovery text. An availability value outside the list thus shows the good state with no text (fail open), which differs from the documented fallback. R30 and R96 test only member reason, body state and unreadable codes, so no contract row covers this value.

Why synthetic: `src/smi_campaigns/reads.py:214-222` (`_availability`) returns only `None`, `unavailable`, `partial`, `review_required`, `available`. `None` occurs only with no members (outcome `empty`, `total_members` 0, which `governedState` maps to `empty`). `unavailable` occurs only when all members are unavailable, and `reads.py:298-299` returns a withheld envelope in that case before a governed envelope is built. No server path at this head sends a governed envelope with a value that `governedState` maps wrongly. REVIEW.md: a finding that reproduces only on synthetic input is MINOR at most.

{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C10 — claude-1

# Vote C10 — claude-1

- Vote: REAL
- Severity: MINOR (REVIEW.md line 31: "doc drift that misstates behaviour"; no AC fails, AC13 asks only for a link to the detail)
- Input: REAL (the documented journey of docs/user-guide.md:295 with any saved campaign)
- Own reproduction: yes (static probe at code head a44155c19661; no database needed)

## Evidence

```
$ git grep -n "Open the campaign from" a44155c19661 -- docs
docs/user-guide.md:295: ... Open the campaign from `/` and inspect the frozen comparison. Then try
  **Compare current knowledge** and **Recommend and save automatically**. ...
$ git grep -n -E "/campaigns/\{|campaigns/\$" a44155c19661 -- src/smi_review/static
workspace.mjs:187:  const response = await api.read(`/campaigns/${id}`);          (API read, not a link)
workspace.mjs:200:  ... {href: `/campaigns/${id}/edit`}
workspace.mjs:201:  ... {href: `/campaigns/${id}/planning`}
$ git show a44155c19661:src/smi_review/static/client/workspace.mjs | sed -n 164p;  ... sed -n 223p
  link(index, `/?campaign=${item.campaign_id}`, ...)
  link(detail, `/?campaign=${id}&candidate=${candidate.candidate_id}`, ...)
$ git grep -c -E "Compare current knowledge|Recommend and save automatically" a44155c19661 -- src
src/smi_review/views.py:4                                  (legacy pages only; none in static/client)
$ git show 8761748e...:src/smi_review/views.py | grep -n 'href="/campaigns' | head -2
129: cards += f'''<a class="campaign-card" href="/campaigns/{e(campaign['campaign_id'])}">...
```

- Head `views.workspace_index()` (views.py:123-128) holds only the static mount points and a `/campaigns/new` link.
- So at the head, a campaign opened from `/` gives the client detail. It has no link to `/campaigns/{id}`, `/comparisons/{id}` or `/shortlists/{id}`, and neither named action. At the base the card linked to `/campaigns/{id}`, which holds both actions; the doc sentence was true there and is unchanged, so the change made it false.
- The legacy page is reachable from `/` only indirectly: detail -> planning -> back link (`planning_views.py:18`, `href="/campaigns/{id}"`), or a typed URL. The page itself is unchanged, so S10-Q2 holds.
- Limit of the claim: "inspect the frozen comparison" is partly possible in the new detail (comparison entry with "Frozen dataset" mode and candidate inspector links). The false part is the two actions, and the lost direct path.
- `docs/local-review.md:104` (step 5) stays true for `/campaigns/{id}`; it only omits how to reach that page from the new index. The diff for `docs/` does not touch `docs/user-guide.md`.

{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C10 — claude-2

# Vote C10 — claude-2

- Vote: REAL
- Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"). No AC fails: AC13 asks only for "a link to its detail", and the legacy pages are unchanged (S10-Q2, R37).
- Input: REAL (the documented journey of docs/user-guide.md:295, any saved campaign).
- Own reproduction: yes (static probes at review head 27e777f, run from the source tree).

Evidence:

```
$ git grep -n "Open the campaign from" -- docs
docs/user-guide.md:295: ... Open the campaign from `/` and inspect the frozen comparison. Then try **Compare current knowledge** and **Recommend and save automatically**. ...
$ git diff 8761748e049098b66ea1279e871ea9cefd6d027e a44155c19661 -- docs/user-guide.md | grep -c '^[+-]'
0                                  # the guide is not touched by S10
$ git show 8761748e...:src/smi_review/views.py | grep -n 'campaign-card'
129: cards += f'''<a class="campaign-card" href="/campaigns/{e(campaign['campaign_id'])}">...   # true at base
$ git grep -n -E 'href' -- src/smi_review/static/client/workspace.mjs   (link targets only)
164: link(index, `/?campaign=${item.campaign_id}`, ...)
200: {href: `/campaigns/${id}/edit`}
201: {href: `/campaigns/${id}/planning`}
223: link(detail, `/?campaign=${id}&candidate=${candidate.candidate_id}`, ...)
287: {href: item.source_reference, target: '_blank', ...}          # external source link
$ git grep -c "Compare current knowledge\|Recommend and save automatically" -- src
src/smi_review/views.py:4          # both actions exist only on the legacy campaign page
$ git grep -n href -- src/smi_review/planning_views.py
18: <a href="/campaigns/{e(campaign_id)}">← Campaign and shortlist history</a>   # only indirect path
```

- views.py:123-128 (`workspace_index`) holds only the `/campaigns/new` link and the two client mount points.
- workspace.mjs:215-229 shows a comparison as a date, a mode label and candidate links; shortlists are a count only (`campaigns.shortlists`). No element links to `/campaigns/{id}`, `/comparisons/{id}` or `/shortlists/{id}`.
- Result: the reader who follows line 295 opens the source-free detail and finds neither named action. The sentence was true at the base and S10 made it false. Root CLAUDE.md requires docs/ to stay aligned with the implementation.
- Limit of the finding: the legacy page is still reachable (planning page back link, typed URL), so this is doc drift and a lost direct path, not a lost function. docs/local-review.md:104 stays true for `/campaigns/{id}` but gives no path from `/`.

{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C11 — claude-1

# Vote C11 — claude-1

- Vote: REAL
- Severity: MINOR (REVIEW.md: "doc drift that misstates behaviour"; no runtime effect)
- Input: REAL (tracked doc `docs/local-review.md` at code head a44155c19661)
- Own reproduction: yes

## Evidence

Requirement: S10 spec line 38 "Update docs/local-review."; repo CLAUDE.md "Keep `docs/` aligned with ... the current implementation ... Distinguish implemented behavior from accepted future design."

```
$ sed -n '644,648p' docs/local-review.md      (review head 27e777f; file equal to a44155c for this path)
S04 shipped source-free endpoints and a tested governed controller ... S10 adds the public owner validity
ports for checked time, expiry and frontier (`IngestedEvidence.validity`, ...) and unconditional integration tests. ...
| Later consumer | Inherited integration obligation |
| --- | --- |
| S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses. Keep the locale across navigation, and keep the draft and selection continuity. Retire replaced legacy routes after parity |

$ git show 8761748e...:docs/local-review.md | sed -n '602p'
| S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses. ... |   (identical row)

$ git diff 8761748e... a44155c19661 -- docs/local-review.md | grep "^[-+].*S10"
-... Before its first inspector response that contains source data, S10 must add or mirror the required public owner ports ...
+S04 shipped ... S10 adds the public owner validity ports ...   (paragraph rewritten; table row below it not touched)
```

Instance 1 (table row, :648) is confirmed. The change rewrote the paragraph directly above the table to say that S10 has added the ports, but the table still lists S10 under "Later consumer" with "Add public metadata ports before governed responses" as an open obligation. The two adjacent statements now contradict each other, and the row names the shipped ticket as pending work.

Instance 2 (:634, "connect future governed consumers") is weak. The sentence is unchanged from base line 588 and is still true for S12 and S15. It is incomplete only because the S10 shell is now an installed consumer (`src/smi_review/static/client/shell.mjs:23` calls `createFreshness`). It does not change the vote; instance 1 alone carries the finding.

The row was true at the base, so the defect is new in this change and is not pre-existing.

{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C11 — claude-2

# C11 vote — claude-2

- Vote: REAL
- Severity: MINOR (REVIEW.md:31 "doc drift that misstates behaviour")
- Input: REAL (tracked doc `docs/local-review.md` at head a44155c19661)
- Own reproduction: yes

## Evidence

```
$ sed -n '634p;644p;646,648p' docs/local-review.md        (head; trimmed)
634: ... Its read, show and withhold callbacks connect future governed consumers. ...
644: S04 shipped source-free endpoints ... S10 adds the public owner validity ports for checked time,
     expiry and frontier (`IngestedEvidence.validity`, ...) and unconditional integration tests.
     Later governed consumers use or extend these ports. ...
646: | Later consumer | Inherited integration obligation |
648: | S10 workspace/inspector | Use D1–D4. Add public metadata ports before governed responses.
     Keep the locale across navigation, and keep the draft and selection continuity.
     Retire replaced legacy routes after parity |

$ git show 8761748e...:docs/local-review.md | sed -n '588p;598p;602p'   (base; trimmed)
588: ... connect future governed consumers. ...            (identical to head 634)
598: ... Before its first inspector response that contains source data, S10 must add or mirror
     the required public owner ports ...                  (rewritten by this change -> head 644)
602: | S10 workspace/inspector | Use D1–D4. Add public metadata ports ... |  (identical to head 648)

$ git diff 8761748e... a44155c19661 --stat -- src | grep -i 'fresh\|workspace'
 src/smi_review/static/client/freshness.mjs |  16 +-
 src/smi_review/static/client/workspace.mjs | 356 +++
 src/smi_review/workspace.py                | 215 +++
```

- Instance 1 (:648) is real. The change rewrote line 644 to say S10 adds the ports, but left the table row
  that lists S10 as a "Later consumer" that must still "Add public metadata ports". The two statements, four
  lines apart, contradict each other; the row was true at the base and is stale at the head.
- S10-spec.md:38 requires "Update docs/local-review.md"; the repo CLAUDE.md requires docs aligned with the
  current implementation.
- Instance 2 (:634) is weaker: S12/S15/S18/S20 are still future governed consumers, so "future governed
  consumers" stays partly true. It does not carry the finding on its own.
- Part of the row is not fully discharged (constraint S10-Q2 retires only the old home page), so the fix is
  a rewrite of the row, not a plain deletion. This does not change the vote.
- No runtime effect; doc only. MINOR.

{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C12 — claude-1

# C12 vote — claude-1

- Vote: REAL
- Severity: MINOR
- Input: REAL (`GET /`, the default S10 landing page, with locale `ko` or `en`)
- Own reproduction: yes (no database)

## Evidence

Probe: `work-votes/C12-claude-1/probe.py` (loads `src/smi_review/views.py` only, renders `views.page('Campaign workspace', views.workspace_index(), 'local-marketer')`, the same call as `app.py:478` for `path == "/"`).

```
$ PYTHONDONTWRITEBYTECODE=1 python3 <scratch>/probe.py
<p class="legacy-notice" data-i18n="shell.legacyNote">This workflow is currently in English. Your original inputs and source text stay unchanged.</p>
keys in lang=en wrapper: ['campaigns.eyebrow', 'campaigns.title', 'campaigns.create']
mounts in wrapper: ['data-workspace-index', 'data-workspace-detail']
```

- `views.py:91`: the notice and `<div class="legacy-content" lang="en">{content}</div>` are unconditional in `page()`.
- No client code removes or hides them: `git grep -i "legacy" -- src/smi_review/static` finds only the catalog keys, CSS and AGENTS.md. `i18n.mjs:58-59` `applyLocale` sets `documentElement.lang` and the text of each `[data-i18n]` node, so in KO the Korean `campaigns.title` text is a child of the `lang="en"` wrapper. `workspace.mjs:123` sets `lang` only on the index, detail and inspector mounts, not on the static heading block.
- Requirement: `docs/local-review.md:568` "Legacy bodies stay explicitly `lang="en"`"; `:570` "The notice states that existing feature bodies stay in English"; `src/smi_review/AGENTS.md:79` "untranslated feature bodies remain identified as English"; S10 contract line 9: index, detail and inspector "in EN or KO". The `/` body is translated S10 content, so the notice text is false there and the heading block has the wrong language mark (assistive technology reads Korean text as English).
- Not at the base: at `8761748` `/` rendered the untranslated `views.home` (base `app.py:472`), for which the notice and wrapper were correct. S10 replaced the body (AC13) and kept the wrapper.

Severity: wrong copy and wrong `lang` mark on one screen; no data, governance or function loss. MINOR.

{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C12 — claude-2

# C12 vote — claude-2

- Vote: REAL
- Severity: MINOR
- Input: REAL (`GET /`, the default landing page; any marketer who selects KO)
- Own reproduction: yes (no database)

## Evidence

Probe `work-votes/C12-claude-2/probe.py` renders `views.page('Campaign workspace', views.workspace_index(), ...)`, the same call as `app.py:478` + `app.py:148`. It loads `views.py` alone (stdlib imports only). Run from the source tree at the review head:

```
$ PYTHONDONTWRITEBYTECODE=1 python3 <scratch>/probe.py
notice: <p class="legacy-notice" data-i18n="shell.legacyNote">
i18n keys inside lang="en" wrapper: ['campaigns.eyebrow', 'campaigns.title', 'campaigns.create']
mounts inside wrapper: ['data-workspace-index', 'data-workspace-detail']
```

- `views.py:91`: the notice and `<div class="legacy-content" lang="en">{content}</div>` are unconditional for every page, including the new index.
- `i18n.mjs:58-59` (`applyLocale`) sets the text of every `[data-i18n]` node, so in KO the heading becomes `근거를 검토된 후보 목록으로.` (catalogs.mjs:173) while its ancestor stays `lang="en"`. The notice becomes `이 워크플로는 현재 영어로 제공됩니다.` (catalogs.mjs:143) above a screen that is in Korean.
- `workspace.mjs:123` sets `lang` only on the index, detail and inspector mounts. The static heading block (eyebrow, h1, create link) has no override. No client code hides the notice or changes the wrapper (`git grep legacy-notice|legacy-content` finds only views.py, review.css and one test that asserts the wrapper exists).
- Requirement text: `docs/local-review.md:568` "Legacy bodies stay explicitly `lang="en"`"; `:570` "The notice states that existing feature bodies stay in English"; `src/smi_review/AGENTS.md:79` "untranslated feature bodies remain identified as English". Contract AC13: the legacy `views.home` body is removed and `GET /` returns the new index, so this body is not a legacy body. Spec: the index screen has EN/KO catalog keys.
- Baseline: the template line is at the base (base `views.py:91`), but there `/` was the untranslated legacy home, so the notice was correct. The defect starts with this change.

Severity reason: the copy is wrong and the language mark is wrong for assistive technology on the three static nodes, but no data, state or action is affected, and the dynamic mounts have the correct `lang`. MINOR.

{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## C13 — claude-1

# C13 vote — claude-1

- Vote: REAL
- Severity: MINOR
- Input: REAL but rare. `SourceReference.original` (`src/smi_ingestion/contracts.py:14`) is an unchecked `str`, so an imported snapshot can store the value; no file in the tree holds one. MINOR under either reading.
- PRE-EXISTING rule gap (the base `views.py` check has the same `netloc` test); `workspace.py:66` is a new instance in S10 code.

## Evidence

Requirement text:
- Contract AC4 (S10-contract.md:88): "`source_reference` is the stored reference when it is a string whose scheme is `http` or `https` in any letter case, with a non-empty host and no user name or password; otherwise null."
- Constraint S10-G18: "a source link is shown only when it is http or https with a host and no userinfo".
- `docs/local-review.md:534`: "Source links are HTTP(S) with a host and no user information".

Code: `src/smi_review/workspace.py:66` tests `bool(parsed.netloc)`, not `parsed.hostname`. `workspace.py:163` puts the result in `source_reference`, and `static/client/workspace.mjs:286-287` renders it as an `href`.

Own reproduction (no database; the probe executes the literal `source_link` definitions from the tree files, because the package import needs psycopg and the tree is read-only for a venv):

```
$ python3 -I -B work-votes/C13-claude-1/probe2.py src/smi_review
'http://:80/p' | hostname None | new 'http://:80/p' | legacy link
'https://:443' | hostname None | new 'https://:443' | legacy link
'HTTPS://:8443/x' | hostname None | new 'HTTPS://:8443/x' | legacy link
'https:///p' | hostname None | new None | legacy none
'https://example.com/p' | hostname 'example.com' | new 'https://example.com/p' | legacy link
'https://@example.com/p' | hostname 'example.com' | new None | legacy link
```

A reference with a port and an empty host is returned as a link, against the "non-empty host" text. The S10-G18 known limit covers loopback hosts only. The effect is a dead link from a rare stored value, never fetched or embedded, so MINOR. The last row also confirms that the new and legacy checks differ on an empty user name.

{"candidate":"C13","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}

## C13 — claude-2

# C13 vote — claude-2

- Vote: REAL
- Severity: MINOR
- Input: real but rare (borderline synthetic). `SourceReference.original` (`src/smi_ingestion/contracts.py:13`) is a plain `str` with no URL check in the dataclass, so an imported snapshot can hold `http://:80/p`; no file in the tree holds such a value. MINOR on either reading.
- Tag: PRE-EXISTING rule gap (base `views.py` `source_link` has the same `parsed.netloc` test); `workspace.py:66` is a new instance in S10 code.

## Evidence

Requirement text:
- Contract AC4 (S10-contract.md:88): "`source_reference` is the stored reference when it is a string whose scheme is `http` or `https` in any letter case, with a non-empty host and no user name or password; otherwise null."
- docs/local-review.md:534: "Source links are HTTP(S) with a host and no user information".
- Constraint S10-G18: "Keep the installed link check: ... http or https with a host and no userinfo".
- S10-decided.md known limit for S10-G18 covers loopback hosts only, not an empty host.

Code: `src/smi_review/workspace.py:66` tests `bool(parsed.netloc)`; for `http://:80/p` the netloc is `:80` (truthy) and the hostname is `None`. The client renders any non-null value as `href` (`src/smi_review/static/client/workspace.mjs:286-287`).

Own reproduction (pure function probe, `work-votes/C13-claude-2/probe.py`, run `review-20261126144341-22389`):

```
dbtest_lock.sh --managed review -- uv run --locked python -B <scratch>/probe.py
'http://:80/p' -> 'http://:80/p' | hostname None
'https://:443' -> 'https://:443' | hostname None
'https://example.com/p' -> 'https://example.com/p' | hostname 'example.com'
'https://user:pw@example.com/p' -> None | hostname 'example.com'
'https:///p' -> None | hostname None
```

The first two rows have no host and are returned, contrary to AC4 "non-empty host" and the doc. Impact is low: the link is never fetched, it opens only on a user click with `noopener noreferrer`, and a browser cannot navigate a hostless URL to a useful target. S10-G18 asks to keep the installed check, which has the same gap, so the defect is contract/doc drift against behaviour plus a rare wrong result: MINOR.

Not independently checked: the hunter's side note that the new and legacy checks disagree on `https://@example.com/p`.

{"candidate":"C13","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}

## All votes

```jsonl
{"candidate":"C1","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C1","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C2","voter":"claude-1","vote":"NOT REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C3","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-1","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C4","voter":"claude-2","vote":"PRODUCT DECISION","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C5","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C7","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C8","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C9","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C10","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C11","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C12","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C13","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
```
