# S16 round 3 — hunt L2 (hostile input)

Tree: HEAD 0b1e4925 (product head 4fc773fc). Range b1220cd7..4fc773fc. Probes are in `scratch-L2/`.

---

## S16-R3-L2-1 — A DR1 read that started before the receipt and arrives after it ends `edited_since_send`, so the next read replaces an edit back to the stored value

- **Class tag:** hostile-input (the order of reachable events: a timer, focus or navigation DR1 read that is in flight during a save). This is the same class as the accepted S16-R2-C3 (R7).
- **Severity:** MAJOR. The edit is lost with no notice, and the form shows as clean. This is the same effect as S16-R2-C3, which was accepted as MAJOR. The trigger is narrower: the reducer must also get a DR1 read that the server answered before the save committed, and that read must arrive after the receipt.
- **Input:** real. A freshness revalidation (timer, focus, `pageshow` or navigation) dispatches `readStarted`. A DR1 GET does not take the schedule lock and reads a REPEATABLE READ snapshot, so the server can answer it with v1 while the DC1 transaction is still open. The browser can then deliver that answer after the DC1 receipt. No tampered data is needed.
- **Location:**
  - `src/smi_review/static/client/schedule-form.mjs:139` (`apply`). This read is not "older", because `seq >= last_read_seq` and `read.version >= stored.version`. The reducer does not compare it with the receipt version, which it already knows (`base_version` 2).
  - `schedule-form.mjs:144`. `edited_since_send = null` on the first applied read with no command open, even when that read is older than the receipt.
  - `schedule-form.mjs:142-152`. The stale read is "clean" because `equal` holds against v1, so `base_version` goes back from 2 to 1.
  - The checker has the same model (`tests/client/schedule-form-check.mjs:23`, `:132`: "it ends ... at the first DR1 read applied while no command is in flight or unknown"), so E79 cannot find this order.
- **Expected:**
  - r2-accepted C3, binding AC11 R7, R1 and S16-G3: "A DR1 read never replaces such an edit, whether it is the read after the receipt or a timer, focus or shared read during the command".
  - The same text: "R7 sets `base_version` to the receipt version".
  - AC11 R1/R6: an older DR1 result never replaces a newer one. Here the receipt has already shown that version 2 exists.
- **Actual:** the operator sets the cap to 55, saves, and edits the cap back to 50 while the save is in flight. After the receipt, the stale v1 read is applied. It ends the "edited since send" fact and moves `base_version` back to 1. The post-receipt v2 read (cap 55) then replaces the edit. The form shows 55 and is not dirty, so the operator's last value (50) is gone with no notice.
- **Reproduction:** `node scratch-L2/p1-stale-read-after-receipt.mjs`. It runs the real reducer from the tree. Output:
  ```
  edit         {"cap":55,"base":1,"ess":null,"dirty":true,"stored":1} []
  save         {"cap":55,"base":1,"ess":false,"dirty":true,"stored":1} ["command:r1"]
  readStarted  {"cap":55,"base":1,"ess":false,"dirty":true,"stored":1} ["read:1"]
  edit         {"cap":50,"base":1,"ess":true,"dirty":false,"stored":1} []
  accepted     {"cap":50,"base":2,"ess":true,"dirty":false,"stored":1} ["read:2"]
  loaded       {"cap":50,"base":1,"ess":null,"dirty":false,"stored":1} []
  loaded       {"cap":55,"base":2,"ess":null,"dirty":false,"stored":2} []
  FINAL edited.daily_allowance = 55 dirty = false
  ```
  (`ess` = `edited_since_send`.) Event list: `initialForm(read v1 cap 50)`, `edit daily_allowance '55'`, `save r1`, `readStarted` (seq 1), `edit daily_allowance '50'`, `accepted {version 2}` (read seq 2), `loaded seq 1 (v1 cap 50)`, `loaded seq 2 (v2 cap 55)`.
- **Other instances of the class:**
  - The same result with a `duplicate` receipt (same code path, `schedule-form.mjs:329-337`).
  - The same result when the stale read started before the save click, because it has the same seq rule.
  - Every document field of the REVERT_ROWS class (timezone, daily_at, integer fields, keyword key, query and subject_ids, add or remove of a row), because `apply` treats all fields the same way.
  - Without an edit after the send, only the `base_version` regression (2 to 1) stays. It ends at the post-receipt read.
- **New evidence against the decided list:** S16-R2-C3 was fixed for the post-receipt read and for a read during the flight. This order (an applied read older than the receipt version, between the receipt and the post-receipt read) is not in the r2 regression tests or the checker model.

---

## S16-R3-L2-2 — Each DR1 revalidation rebuilds every settings input, also while the operator types (focus, caret and IME composition are lost)

- **Class tag:** text-unicode (CJK IME composition in the keyword query and subject fields).
- **Severity:** MAJOR. Every 15 s by default (also on focus and navigation revalidations), the element under the operator's cursor is removed from the document. Keystrokes typed after that go nowhere until the operator clicks the field again. A Hangul syllable that is still being composed is cut off. The values that reached `edited` are kept, so stored data is not lost. The lead can lower this to MINOR if it decides that focus loss is S25/S35 checklist material. I did not observe the focus or IME effect in a browser. I inferred it from the replaced DOM node: browsers move focus to `body` when the focused element is removed.
- **Input:** real. It needs only the default freshness revalidation of DR1 (`data-revalidation-interval-seconds` 15) while the operator types. The server document stays unchanged.
- **Location:**
  - `src/smi_review/static/client/discovery.mjs:652`. Freshness `show` calls `adopt(seq, read)`. `adopt` returns true for every newer read with the same or a higher version (`discovery.mjs:124`).
  - `adopt` then calls `renderSchedule()`, which always calls `renderForm()` (`discovery.mjs:182-184`).
  - `renderForm` calls `p.fill(...)` (`discovery.mjs:323`), which replaces every `input`, `select` and `textarea`.
  - The guard `formChanged` (`discovery.mjs:155-156`, comment "an edit only updates its error marks, so the typed text and the caret stay") covers only the `dispatch` path. It does not cover the `adopt` → `renderSchedule` path.
- **Expected:**
  - Spec §Failure and recovery and S16-Q6/G3: edits are preserved while a read revalidates.
  - The module's own rule (`discovery.mjs:155`): the caret stays while the operator edits.
  - client AGENTS.md: "Locale changes patch text/safe attributes ... preserving controls". S15 sets the precedent for the shared client: composer text, caret and IME composition stay across reads.
- **Actual:** after one revalidation with an unchanged DR1 body, the query input that the operator was typing in is no longer in the document. A new element with the same value replaces it.
- **Reproduction:** `node scratch-L2/p3-revalidation-rebuilds-input.mjs`. It runs the real `mountDiscovery`, `createFreshness`, `createApi` and the test DOM stub `tests/client/dom.mjs`, with the KO locale. Output:
  ```
  after typing: same element = true  edited query = "선크림 리뷰 ㅊ"  DR1 reads = 1
  after revalidation: DR1 reads = 2  same element = false  old element still in the tree = false  query inputs in the tree = 1  new value = "선크림 리뷰 ㅊ"
  ```
- **Other instances of the class:**
  - Every form control of `renderForm` is replaced the same way: the timezone select, `daily_at`, `lookback_days`, `daily_allowance`, and each keyword `key`, `query` and `subject_ids` textarea.
  - A post-receipt read (`perform`, `discovery.mjs:160-161`) and a recovery read do the same. Those reads follow an explicit operator action, so they matter less.

---

## Probes that found no defect

- **`stored.bounded_loads`** (pure; `scratch-L2/p2_bounded_loads.py`, run with the locked environment in a scratch venv).
  - Inputs:
    - a string that holds `[[[\"{{`
    - a string that ends in a backslash
    - two depth-70 siblings
    - an object key made of 10,000 `[` characters beside a depth-10,000 value
    - a CJK key and a CJK string with brackets beside a depth-5,000 value
  - Result: the strings decode exactly. Only the too-deep field is unreadable. No exception.
- **DB tamper through the real owner reads** (`scratch-L2/probe_l2_db.py`, managed run `review-20261220045955-57817`, 2 passed).
  - A stored keyword query and a subject that hold `[[["{{\ ]}` and Hangul, beside a `lookback_days` that is nested 70 deep. DR1 `owner.read` and DR2 `read_configuration` give only `lookback_days` as the unreadable value, and the strings stay exact. Output: `DR1 document: {... "lookback_days": {"state": "unreadable", ...}, "keywords": [{"key": "k", "query": "[[[\"{{\\ ]}", "subject_ids": ["브랜드:선크림", "[[[\"{{\\ ]}"]}]}`.
  - The allowance fallback with no day row and a string `daily_allowance` gives `limit` and `remaining` as the unreadable value.
- **First write fails with a real database error** (same managed run).
  - DC1 at head 2,147,483,647: the insert of version + 1 raises `NumericValueOutOfRange` (psycopg), and `tables()` are unchanged (rollback, no lost state).
  - The adapter (`command_call`) lets it reach the router as 503 `unknown-external-response`, as documented, and the client then offers the exact resend. This is synthetic, so I do not report it.
  - The changed code writes no file, so the filesystem first-write probe does not apply.
- **Reducer integer parser and text fields.** The full-width `５０`, Arabic-Indic digits, `1e1`, `0x10` and leading zeros are refused with no coercion (the existing test covers these).
- **Subject lines.** `U+3000`-only and space-only lines are kept by the client and refused by the owner with `invalid_keyword_schedule`. This is the owner rule from before S16 (PRE-EXISTING; not reported).
- **Request parser** (`schedule_reads.py`).
  - The `parse_json` depth bound and the key ban run before the D1 parser.
  - The DR2 path regex `[1-9][0-9]{0,9}` refuses full-width digits.
  - `readable_zone` catches `OSError`, `ValueError` and `ZoneInfoNotFoundError` (directory names and path traversal).
- **`_live_authority` / `scheduled_live_authority`** with a bounded live-shaped object: only a dict comparison, so no crash.
