# S12 step-back note before correction round 4

Head at start: `8f4ac95` (fast-forward of `coord/pilot-roadmap`). Code head: `42079b9`. This note changes no code, test or docs.
Inputs: `reviews/S12-r3/candidates.md`, `reviews/S12-r3/validator-vote.md`, `reviews/S12-r1/accepted.md`, `reviews/S12-r2/accepted.md`, `reviews/S12-decided.md`, `reviews/S12-r3-cards.md`, contract `contracts/S12-contract.md`.
Lessons applied: IMPLEM-011 (step-back note, one total boundary), IMPLEM-020 (one budget for the whole reply), IMPLEM-015 (a bound for each client-chosen value), IMPLEM-019 (sibling clauses: all S12 reads), IMPLEM-023 (one function for the limits of every status path), IMPLEM-022 (literal expected values), IMPLEM-001 (earlier reproductions stay in the suite), IMPLEM-014 (docs grep for each moved number), IMPLEM-017 (contract row to assertion map).
Catalog rows applied: C2.4 (input above a bound gives a bounded result or a named error), C2.10 (one budget for a capped response), C3.6 (very large input against the documented limit), C3.11 (state bounds one above the bound).

## 1. What the open findings have in common

### 1.1 The class in the three rounds

The class is "a reply or page passes the 1,048,576-byte cap, or a bound that the API admits breaks a bound that a later step needs". All rows below are in `src/smi_review/decisions/`, `src/smi_review/api/contracts.py`, `src/smi_campaigns/reads.py` or the S12 client.

| Round | Finding | Reply or bound | Admitted input that breaks it | Status |
|---|---|---|---|---|
| 1 | C8 | R14 above 1 MiB | 100 selected items, 50 criteria at the AC8 bounds | fixed (criteria one time, pages) |
| 1 | C7 | R9 date cut | a date of 3,000 fractional digits | fixed (date exempt from cut) |
| 2 | C2, C3 | R13, R14 pages above 1 MiB | criteria in U+0001 (6 JSON bytes); a maximal selected interpretation | fixed for R13 and R14 only (`_fitted`) |
| 2 | C1 | R13, R14 header | a date of about 180,000 fractional digits | known issue S12-R2-C1 |
| 3 | C1 (MAJOR) | R14 item above 1 MiB | R6 with repeated `support_ids` or `acknowledged_unknowns` | open |
| 3 | C2 (MAJOR) | R9 above 1 MiB | an R1 brief at every AC8 bound in U+0001 (criteria come two times) | open |
| 3 | C4 (MAJOR) | S10 detail above 1 MiB; the S12 screens read their heads from it | two E15 brief versions | open |
| 3 | C5 (MAJOR) | R13 cursor domain 0–99 | a frozen comparison of 116 candidates | open |
| 3 | C3 (MINOR) | R10 page above 1 MiB | `limit` 44–50 with 6-byte brief text | known issue |
| 3 | C7 (MINOR) | R13, R14 item or header above 1 MiB | a stored list of 40,000 strings (SQL only) | known issue |
| 3 | C9 (MINOR) | R15 above 1 MiB | 10,001 succeeded interpretations (SQL copies) | known issue |

Neighbour class (the API admits a value that the next step cannot keep): round 3 C6 (U+0000 or a lone surrogate in a command body gives 503) and C8 (the same in model output, pre-existing, owner side). C10 (product decision) and C11 (client registry) are not in the class.

### 1.2 The shared premise

All corrections of the class used one premise: "Find the worst admitted input, prove that it fits, and bound the reply that the finding names." Three facts show why the premise fails.

1. **The proof is a fixture, not code.** Each bound rests on one "worst profile" in a test and in a contract sentence. Each round found an admitted input outside that profile: 6-byte characters (round 2), repeated set members, criteria that one reply sends two times, a valid explicit `limit`, a frozen path with more than 100 candidates (round 3).
2. **The write side and the read side count different things.** The commands count code points per field and items per list (`check_brief`, `commands.py:73-106`). The cap counts bytes of the whole reply (`json_response`, `contracts.py:254-259`). No rule connects the two. A character can cost 1 to 6 bytes, a list can repeat members, and one value can appear in two or more replies. So an input that obeys every write bound can break the read cap. The same gap exists for other bounds: the R13 cursor parser accepts 0–99 (`governed.py:40`), and the frozen owner path can store more positions (`comparison.py:39-40,62`).
3. **Each fix covered only the named reply.** Round 2 added `_fitted` to R13 and R14 (`governed.py:117-136`). R9, R10, R11, R12, R15, R16, R17 and the item itself (round 3 C1) stayed outside. The only code that sees every reply is `json_response`, and it can only raise 500 `response_too_large`.

## 2. Can the current approach satisfy the contract?

No. Reasons:

1. The contract states the bound for every admitted input (AC5 "Each page, at each `limit` and `cursor`, is HTTP 200 and at most 1,048,576 bytes"; AC8 "With every bound at its maximum, the R9 response is at most 1,048,576 bytes"; S12-R2-C2 "with the largest valid input, one item and the page header must always fit"). The admitted set is the product of 8 commands, about 40 bounded fields, every code point, list repeats, history depth and two comparison paths. A fixture covers one point of that set. Three review rounds found a new point each time.
2. Per-field bounds cannot close the gap alone. The reply cost of a code point is 1 to 6 bytes. To make the sum of the field bounds fit at 6 bytes, each text bound must shrink to about one sixth. That breaks the AC8 bounds and the E15 brief, which the contract fixes.
3. A per-reply fix does not cover the next reply. I did not measure R12, R16, R17 or the command replies against the 6-byte and repeat inputs. The current method has no rule that covers them, so the next review can find the same class there (guess, not measured).
4. Fixed constants disagree with the owner domains: the cursor 0–99 against frozen positions; `limit` 1–50 against the bytes of 50 brief versions.

One more variant for each open finding (a set check in R6, a total check in `check_brief`, a fit in R10, a wider cursor) closes the four named inputs. It does not change the method, and it leaves no rule that stops a fifth input. That is the failure the series rule names.

## 3. A different approach: one reply budget

### 3.1 Design

One measure, one reader rule, one writer rule and one registration path. The contract states byte shares, not fixtures.

- **One measure.** `contracts.encoded` (the response serialization) and `contracts.read_data_budget` (the bytes that `data` can use). Both exist since round 2. Every rule below measures with them, so a 6-byte character, a repeat or a value that appears two times is counted as the reply counts it.
- **Data shape.** One `ReplyShape` row for each S12 read (R9–R17), in one table:
  - the header keys;
  - at most one paged list, with its cursor function, its cursor domain and its item unreadable code;
  - the capped lists, each with a fixed count, a `<list>_count` key and a `<list>_truncated` key (the R9 interpretation pattern, S12-G3);
  - the unreadable code of the whole object (`campaign_brief_unreadable`, `comparison_unreadable`, `shortlist_unreadable` and the other existing E24 codes).
- **Reader rule (total, the last line).** `bounded(result, shape)` runs on every S12 read before the envelope:
  1. Each capped list keeps its newest items up to the fixed count, and sets the count and the truncated flag.
  2. The paged list holds items while they fit, and at least one item. An item that does not fit alone with the header becomes `{"state": "unreadable", "code": <item code>}`. When a page stops early, `next_cursor` is the cursor of its last held item. The header is measured with the longest cursor of the domain.
  3. If the header alone does not fit, `data` becomes the whole-object unreadable value, with HTTP 200. After the writer rule, only a tampered or legacy stored value can reach this step.
  So no S12 read can give 500 `response_too_large`. The rule replaces `_fitted` and covers R9 (header only), R10, R11, R17 (paged), R12, R16 (header only), R13, R14 (paged) and R15 (capped).
- **Writer rule (admission).** `admit(...)` runs in each command parser before the owner call:
  1. Storable text: every string encodes as strict UTF-8 and holds no U+0000. Otherwise 400 `invalid_request` with the existing reason of the command (`invalid_brief.<field>`, `invalid_selection`).
  2. Set lists: a list that the owner treats as a set (`support_ids`, `acknowledged_unknowns`, `platforms`, product IDs, known accounts, criterion IDs) refuses a repeated member, with the same reasons. The owner already removes repeats in the request digest (`store.py:721-723`), so the refusal changes no saved meaning.
  3. Byte shares: the command builds each reply projection of the value that it saves, with the same pure projection that the read uses, and measures it. A brief (R1, R2) must fit the R9 share and the brief part of the R13/R14 header share (criteria one time, `time_window`). `Brief.from_document` is pure, and `check_brief` already calls it, so the profile is available without a database read. Otherwise 400 `invalid_request`, reason `invalid_brief`.
- **Shares.** The header share is H = H_brief + H_generated + H_fixed. The item share is I. A unit test checks H + I ≤ `read_data_budget` of the longest frame, from literal constants. H_generated comes from the interpretation owner bounds (20 criteria, 500 code points each, 6 bytes each). I comes from the candidate bounds after the set rule. The contract states the four numbers one time.
- **Cursor rule.** The reader's cursor domain is the owner's domain. The R13 position and the R14 rank index accept a decimal from 0 to 2,147,483,647 (the R10 and R11 version rule, `history.py:25-27`), and the owner page reads drop `MAX_POSITION = 99` (`reads.py:714`, `:1063`, `:1127`). The header is measured with the 10-digit cursor. Option (a) of the validator (cap the frozen path at 100) changes legacy frozen behaviour, which `src/smi_campaigns/AGENTS.md` keeps, so I do not recommend it.
- **Registration.** `DecisionWorkspace.routes()` (`decisions/__init__.py:41-43`) wraps each read executor in `bounded` with its `ReplyShape` row, and each command parser in `admit`. A structural test lists the routes and fails when a GET route has no row or a command parser skips `admit`. A new S12 route cannot skip the budget.
- **Client rule.** The S12 screens read only S12 replies, which the budget covers. `readHeads` (`decision-ui.mjs:177-183`) reads R10 `?limit=1` and R11 `?limit=1` in place of the S10 campaign detail.

### 3.2 Files

- New `src/smi_review/decisions/budget.py`: the `ReplyShape` table, the shares, `admit`.
- `src/smi_review/api/contracts.py`: the generic `bounded` fitter beside `encoded` and `read_data_budget` (the api AGENTS.md says to keep them together).
- `src/smi_review/decisions/governed.py`: R13 and R14 use the table; `_fitted` and `_POSITION` are removed.
- `src/smi_review/decisions/history.py`: R9–R12 and R15–R17 use the table; R15 caps `interpretations` and `actions`.
- `src/smi_review/decisions/commands.py`: `check_brief` and the R6 parser call `admit`.
- `src/smi_review/decisions/__init__.py`: `routes()` wraps every route.
- `src/smi_campaigns/reads.py`: the R13 and R14 `after` domain (owner page reads only; no stored row and no semantics change).
- `src/smi_review/static/client/decision-ui.mjs`: `readHeads`. The offer screen shows the R15 truncated flag.
- Contract: AC1 R6 (repeats), AC5 and AC6 (reader rule, cursor domain, unreadable on oversize), AC8 (brief total, R10 page rule, R15 cap), E30, new E rows. Docs: `docs/local-review.md`, `docs/campaigns.md`, `docs/user-guide.md`, the `smi_review`, `smi_review/api` and `smi_campaigns` AGENTS.md files. I will run `git grep` for "0 to 99", "0-99", "at most 100 candidates" and "1 MiB".

### 3.3 Migration of existing behaviour

- E14, E69 and E78 keep their counts. Their input fits 23 items in a page (largest page 999,329 bytes, `S12-r2fix-report.md`).
- E15 stays admitted. The validator measured its R9 at 730,221 bytes, below the budget.
- The round 2 page rule stays as it is, now for every paged read.
- Two of my own S12 tests assert that `cursor=100` gives 400: `tests/test_decisions_governed.py:265` and `tests/test_decisions_governed_bounds.py:298`. They must change to a value above the new domain. I need coordinator approval for these two edits.
- R15 gains `interpretation_count`, `interpretations_truncated`, `action_count` and `actions_truncated`. The R15 key tests and the contract R15 row change with it.
- Stored revisions that already hold repeats (none outside the probes) stay readable. If an item is too large, it is unreadable, not a 500.
- Known issue S12-R2-C1 (long dates) closes as a side effect: the brief share counts the dates. No date-specific bound is added.

### 3.4 Test plan

- **The property test.** `tests/test_decisions_reply_budget.py::test_every_s12_reply_fits_for_every_admitted_input` (Hypothesis 6.170.15 is a locked dependency, `pyproject.toml:21`).
  - Input strategy: one admitted command sequence on the real database. A brief with each text field from 0 to its bound plus 1, in characters from a costly set: U+0001 (6 bytes), `"` (2 bytes), an emoji (4 bytes), ASCII, U+0000 and a lone surrogate. Criteria count 0 to 51. Set lists with and without repeats. Brief versions 1 to 50. Generated criteria 0 to 20 through a simulated route at the owner bounds. A current or frozen comparison of 1 to 130 candidates. R6 selections with lists drawn from the candidate's own IDs.
  - Each command: HTTP 200, or a 4xx with a reason in `REASONS`. Never a 5xx.
  - Each S12 GET route, enumerated from `DecisionWorkspace.routes()` and not listed by hand, for each object that the sequence made, at the smallest, default and largest `limit`: walk the pages. Each page is 200 and at most 1,048,576 bytes (a literal). The union holds each item once, in order. Each `next_cursor` is accepted.
  - Settings: `derandomize=True` and a small `max_examples` for the managed database run. Each accepted reproduction of rounds 1 to 3 is an explicit `@example` (IMPLEM-001): R1 C8, R2 C2, R2 C3, R3 C1, R3 C2, R3 C3, R3 C5.
- **A fast companion (no database, many examples).** For any document that `admit` accepts, each projection is within its share. For any header ≤ H and items ≤ I, `bounded` gives pages ≤ 1,048,576 bytes with an exact union. The constant check H + I ≤ budget.
- **Structural tests.** Every GET route has a `ReplyShape` row. Every command refuses U+0000, a lone surrogate and a repeated set member with 400 and no row.
- **Tamper rows** (not admitted input, so outside the property): the three C7 shapes and the C9 SQL copies give 200 with the unreadable value or the capped list.
- **Client.** A Node test drives each decision screen with a recording stub and asserts that every read path is an S12 route. The C4 regression: with the S10 detail at `response_too_large`, the edit form opens and R5 sends `expected_head {brief_version: 2, shortlist_version: 0}`.

### 3.5 Cost in rounds

- Before code: one Answerer card set with three choices: (1) a stored value whose reply cannot fit is unreadable with HTTP 200; (2) the R13 and R14 cursor domain is 0 to 2,147,483,647, and only a current-knowledge comparison has at most 100 candidates; (3) R15 lists the 20 newest interpretations and actions with counts. Then one contract amendment.
- Implementation: one correction round (round 4). It is larger than earlier rounds. My estimate is 600 to 900 changed lines with tests (guess). One full serial run.
- Review: one review round. I expect the residual findings to be outside the class (text validity in the owner, registries), because no S12 read can return 500 `response_too_large` by construction, and the property test covers the admitted set (prediction).
- The current method found three to four new instances of the class in each round. I expect at least two more rounds if it continues (guess).

## 4. Recommendation

Replace the per-reply fixes with the one reply budget: one measure, the reader rule on every S12 read, the writer rule in every S12 command, one registration path, and one property test over every S12 reply.

- Closed by construction:
  - **C1**: the writer set rule refuses the repeats; the reader item rule makes a too-large item unreadable, never a 500.
  - **C2**: the writer brief share refuses a brief whose R9 cannot fit; the reader whole-object rule is the last line.
  - **C5**: the cursor rule makes the reader's domain the owner's domain. It needs Answerer choice (2) for the number.
  - Also the MINOR findings of the class: C3, C7, C9 and the known issue S12-R2-C1. The writer text rule also closes C6.
- Separate narrow fix: **C4**. It is a client dependency on the S10 detail, not an S12 reply. `readHeads` reads R10 and R11 `?limit=1`, and the recording-stub test keeps the screens on S12 reads.
- Out of this change: C8 (interpretation owner, pre-existing), C10 (product decision), C11 (client registry).
