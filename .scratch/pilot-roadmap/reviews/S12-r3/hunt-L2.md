# S12 round 3 — hunter L2 (hostile input)

Code head 42079b9 (worktree 22a2a4b). Correction range 6cc9225..42079b9 hunted first, then 5460afe..42079b9.
Probes: `OUT/probes/L2/`. DB probes ran one at a time through `dbtest_lock.sh --managed review` with
`PYTHONPATH=<tree>/tests ... pytest -q -s -p no:cacheprovider -c pyproject.toml --rootdir . -p conftest <probe>`.

Result for the correction range itself (`_fitted`, `encoded`, `read_data_budget`): no candidate. Three candidates on the
wider S12 surface, all MINOR.

---

## S12-R3-L2-1 — Brief and curation text that PostgreSQL cannot store gives 503 "unavailable", not a 400 refusal

- Class: text-unicode / hostile-input. Severity: **MINOR**. Input: **REAL** but rare. Any JSON client of the
  documented `/api/v1` command routes can send it: `JSON.stringify` writes a lone surrogate as `"\ud83d"`, for
  example after a JS `slice` cuts an emoji in half. The S12 browser form does not produce it.
- New in S12: the JSON command routes R1, R2 and R6 are new. I checked the base: `git grep "Route('POST'" 5460afe`
  lists only `/preferences/locale`. The owner `_digest` (`src/smi_campaigns/store.py:30-31`) is unchanged since the base.
- Where:
  - `src/smi_review/decisions/commands.py:73-106` (`check_brief`): it checks only lengths. A lone surrogate or U+0000
    passes the check and `Brief.from_document` (`text()` uses `strip()`).
  - Lone surrogate: `src/smi_campaigns/store.py:31` (`_digest`: `json.dumps(..., ensure_ascii=False).encode()`) raises
    `UnicodeEncodeError`. `owner_call` (`commands.py:54-61`) does not catch it, so `router.py:143` maps it to
    503 `unknown-external-response`.
  - NUL: PostgreSQL jsonb/text refuses it, which gives `psycopg.DataError` and then `unavailable()` 503 `same-read`.
- Expected:
  - AC8: "The API checks the whole brief document before an owner call". AGENTS (`src/smi_review/AGENTS.md`):
    "Parsers validate every path ID, query key and body field before an owner call".
  - AC3: 503 `unavailable` is `same-read` with reason null, for "a database error". It is not
    `unknown-external-response`/`inspect`.
  - An input that can never be saved should be a 400 `invalid_request` refusal (for example `invalid_brief.<field>`).
    Today the server reports a temporary unavailability that tells the person to retry or inspect. Every retry fails
    the same way. No row is written, so state is not damaged.
- Actual (probe `probes/L2/test_l2_hostile_text.py`, literal output):
  ```
  R1 objective        lone_high_surrogate  -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None} changed=[]
  R1 objective        nul                  -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None} changed=[]
  R1 objective        control_control      -> 200 None changed=['campaign_briefs', 'campaigns']
  R1 criterion_label  lone_high_surrogate  -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect' ...}
  R1 original_input   lone_low_surrogate   -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect' ...}
  R2 objective lone_high_surrogate  -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
  R2 objective nul                  -> 503 {... 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
  R6 reason lone_low_surrogate   -> 503 {... 'retry_kind': 'unknown-external-response', 'next_action': 'inspect', 'reason': None}
  R6 reason nul                  -> 503 {... 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
  R6 reason control_control      -> 200 {'status': 'confirmed', ...}
  ```
- Every instance found:
  - R1, R2: `objective`, criterion `label` and `original_input` were tested. The same path covers every brief string,
    because `_digest` runs on the whole document.
  - R6: selection `reason`.
  - Both kinds: lone high or low surrogate, and U+0000.
  - Control: U+0001 saves (200).

## S12-R3-L2-2 — An oversized but well-shaped stored value makes R13/R14 return 500 `response_too_large` (theme C)

- Class: hostile-input (C3.6/C3.7, stored values untrusted). Severity: **MINOR**. Input: **SYNTHETIC** (SQL tamper
  only). Through real routes each list is bounded: 100 members, 100 candidates, acknowledged ⊆ body unknowns.
- Where:
  - `src/smi_review/decisions/governed.py:117-136` (`_fitted`): it always keeps one item, even when that item alone passes
    the budget. It does not fit or guard the page header.
  - The loaders `_readable_candidate_body`, `_readable_coverage_assessment` and `_readable_codes`
    (`src/smi_campaigns/reads.py`) accept any list length.
- Expected:
  - Theme C (owner approval 2026-12-02) and catalog C3.7: the public read returns, and a broken stored value becomes
    unreadable, "nothing raises".
  - E23/E24: R14 200, `coverage_assessment` unreadable, "no 500".
  - The S12-R2-C2 rule ("one item and the page header must always fit") covers only valid input. This is new evidence
    beyond the decided C2/C3 and R2-C4: here the shape is readable, and the value is only large.
- Actual (probe `probes/L2/test_l2_oversized_tamper.py`; each value is a list of 40,000 strings, about 1.2 MB):
  ```
  untampered                         GET comparisons                  -> 200      7957B governed
  (a) candidate[0].observations big  GET comparisons                  -> 500       374B source_free response_too_large
  (a) candidate[0].observations big  GET comparisons cursor=0         -> 200      6919B governed
  (b) coverage_assessment ids big    GET shortlists                   -> 500       374B source_free response_too_large
  (b) coverage_assessment ids big    GET shortlists  limit=1          -> 500       374B source_free response_too_large
  (c) selection.acknowledged big     GET shortlists                   -> 500       374B source_free response_too_large
  (c) selection.acknowledged big     GET shortlists  limit=1          -> 500       374B source_free response_too_large
  ```
- Every instance found:
  - (a) `comparison_candidates.body.observations`: the R13 page that holds that candidate returns 500. The first page
    fails, so the comparison screen cannot open.
  - (b) `shortlist_revisions.coverage_assessment.inputs.candidate_ids`: this value is in the header, so every R14
    page returns 500.
  - (c) `shortlist_selections.acknowledged_unknowns`: every R14 page that holds the item returns 500, which includes
    `readAllSelected` and the curation dialog.
  - The same holds for any other unbounded list in a candidate body (`unknowns`, `source_dates`, judgment
    `support_ids`).

## S12-R3-L2-3 — A model interpretation whose generated text PostgreSQL cannot store stays `in_progress` forever after a metered call

- Class: hostile-input (external provider output) / text-unicode. Severity: **MINOR**.
- Input: external provider output (the Responses route). No file in the tree produces it, and a real model emits U+0000
  or a lone surrogate escape only rarely. Treat it as rare. It is SYNTHETIC if provider output does not count as a
  documented input path.
- PRE-EXISTING, checked: `git show 5460afe:src/smi_campaigns/store.py` has the same final `UPDATE` at line 233, and
  `interpretation/__init__.py:45` has the same validation. Base `src/smi_review/app.py:693` (the legacy form) reached
  it. S12 makes it reachable through the new R3 route, and R9/R17 show its state.
- Where:
  - `src/smi_campaigns/interpretation/__init__.py:45` checks only type and length (≤ 500). It accepts U+0000 and lone
    surrogates.
  - `src/smi_campaigns/store.py:231-235`: the outcome `UPDATE` (`Jsonb(executable_profile)`) is outside the `try`. The
    PostgreSQL refusal escapes. The claim row stays `in_progress` and `owner_call` gives 503.
- Expected:
  - Spec §Failure and recovery: "Model/configuration/usage failure is visible".
  - AC4 R3 statuses: model output that cannot be stored should end as `invalid` (`model_output_invalid_or_unsupported`),
    as other invalid output does.
- Actual (probe `probes/L2/test_l2_model_text.py`, literal output):
  ```
  'Glow \x00 routine'      R3 first         -> 503 {'code': 'unavailable', 'phase': 'command', 'retry_kind': 'same-read', 'next_action': 'retry-read', 'reason': None}
  'Glow \x00 routine'      R3 retry-new-id  -> 503 {... 'same-read' ...}
  'Glow \x00 routine'      R3 replay-same-id -> 200 {'status': 'duplicate', 'interpretation_id': 'b7b0aa4b-...', 'reason': None}
  'Glow \x00 routine'      interpretation rows: [('in_progress', None), ('in_progress', None)]
  'Glow \x00 routine'      cost operations (entry kinds): ['usage', 'usage']
  'Glow \x00 routine'      model calls: 2
  'Glow \x00 routine'      R17 -> 200 [('in_progress', None), ('in_progress', None)]
  'Glow \ud83d routine'    (same five results)
  'Glow \x01 routine'      R3 first -> 200 {'status': 'succeeded', ...}   (control)
  ```
- Every instance found: generated criterion `label`. The same check covers `id` and `value`.
  - Each new R3 makes another metered model call (one `usage` entry each), and its outcome is lost.
  - A replay with the same ID returns `duplicate` for the stuck `in_progress` row.

---

## Probes with no candidate

- `probes/L2/fitted_property.py` (pure, no DB): 300 random trials through the real `envelope` and `json_response`.
  - Inputs: items and headers of CJK, emoji, `\x01`, `"`, `\`, NFD `é`, half-width katakana, U+2028, U+FEFF and
    CJK Ext-B text; item sizes 1 to 40,000 code points; header sizes up to about 600,000 bytes; frontier up to 5,000 bytes.
  - Checks: every page ≤ 1,048,576 bytes; at least one item; the page is maximal (one more item would pass the bound);
    `next_cursor` is the position of the last item, or null when all items fit.
  - Output: `trials=300 failures=0`.
- Read of the R13/R14 query parsers (`governed.py:39-69`, `history.py:26-53`): ASCII-only regex with `fullmatch`, so
  full-width digits, a leading `+` or `0`, 4,300-digit values and a `%FF` byte are refused before the owner. No candidate.
- Client (`decision-briefs.mjs`, `decision-results.mjs`): every lookup by criterion ID uses `Map`, so `__proto__` or
  `constructor` IDs are safe. Code-point hints use `[...s].length`, the same count as the server's `len`. Pagers follow
  `next_cursor` and do no offset arithmetic. No `innerHTML`. No candidate.
- NFC/NFD, case folding, CJK-attached terms: the S12 changes match no text. The comparison and caption matching are
  S07 code and unchanged. Platform matching is exact and case-sensitive, but it is unchanged since the base (free-text
  field at base `views.py:179`), so I do not report it.
- First-write failure (theme C): the S12 code saves only PostgreSQL rows and no file, so the filesystem probe does not apply.
