# S10 step-back note before round 3

Goal: before round 3, decide how to correct S10-R2-C1 so that the source of an observed item's `published_at` cannot fail a third time. Inputs: `reviews/S10-r2/accepted.md` (S10-R2-C1, MAJOR) and `reviews/S10-r1/accepted.md` (S10-R1-C1). The round-2 MINOR findings are known issues and are not planned here.

Lessons applied:

- IMPLEM-011: a step-back on the second correction of one class, with one total boundary and the open points sent to the Answerer before handoff.
- IMPLEM-002: the replaced predicate's accepted and rejected inputs.
- IMPLEM-015: one hostile row per stored-JSONB boundary.
- IMPLEM-017: a row for each count or state.
- IMPLEM-019: sibling clauses of AC4.
- IMPLEM-020: caps of the owner read.
- IMPLEM-001: rerun the earlier reproductions.

## 1. What the open findings have in common

Both findings concern one fact: which stored date is the `published_at` of an observed item. Both are in the same two files.

| Round | What the code did | Why it was wrong |
| --- | --- | --- |
| Before R1 (S10 round 0) | `_values` took the first observed `published_at` among the member's **cited** assertions (`reads.py`). | Support rows cite content assertions, almost never the date assertion, so the date was null for every real candidate (S10-R1-C1). |
| R1 fix (`093622d`) | `IngestedEvidence.read(..., published_at=True)` takes the first observed `published_at` of the **whole derivation** (`ORDER BY id LIMIT 1`, no entity condition). `_values` copies that one value to every item of the member (`reader.py:330-333`, `reads.py:398`). | An observation can hold several subjects: an account and several posts (the TikTok web profile and Bright Data posts mappers do this). Every item then gets one post's date (S10-R2-C1). |

The common cause is the data shape, not a missing variant. Both versions model the date as a property of the **member** (the observation or derivation). The domain puts it on the **subject** (the canonical entity of the assertion). An observation is a bundle of subjects, and `published_at` is a field assertion of one subject. A member-level date has no correct value when a member holds more than one dated subject. So each member-level rule is right for one fixture shape and wrong for another:

- R0 was right only when the date was cited.
- R1 is right only when the observation has one dated subject.

The repository already has the correct rule three times, each a separate copy in a consumer:

- `smi_review.quality.sources.published_at(member, subject_id)`. It takes the observed `published_at` values of that subject, and gives null when there are none or when they differ.
- `smi_knowledge.graph.store._support` (the same rule, inline). It is pinned by `tests/test_graph.py:308` (`test_graph_publication_dates_belong_to_exact_content_subject_in_multi_post_observation`).
- The R1 code did not use either of them. I wrote a third, derivation-level rule.

Related instances of the same class in other owners exist at the base. They are not S10 findings, and I list them here only so that the coordinator can decide:

- `smi_knowledge/store.py:398` and `:464`: an interpretation's `published_at` is the first observed date among the member's assertions, with no subject condition.
- `smi_ingestion/retrieval/candidates.py:_within_publication_window`: the last observed date among the observation's items, with no subject condition.

These are a guess from reading the code. I did not run a reproduction against them.

## 2. Can the current approach satisfy the contract?

No.

- AC4 `observed` (as S10-R2-C1 states it binding) requires a date **per item**: "the stored value of the `published_at` field assertion with `state: "observed"` of the item's own subject". It also requires null "also when a sibling subject of the same observation has one".
- The current approach returns one value per member (`member['published_at']`), and `_values` cannot tell which subject that value belongs to. Any change that keeps a member-level value fails one of the two cases of the required test:
  - Picking any one date fails `both_dated`, because post-a and post-b need different dates.
  - Restricting the date to "the subject of the first cited assertion" fails a member whose cited assertions span several subjects. Support rows can cite assertions of more than one subject.
- `reads.py` cannot compute the date itself. It must not query `field_assertions` (foreign-owner SQL, S10-R1-C1). It also must not import the existing rule: contract I7 in `pyproject.toml` forbids `smi_campaigns` and `smi_ingestion` from importing `smi_review`, and `smi_review.quality.sources.published_at` lives there.
- Nominating the date assertions as extra support IDs would change support rows, which S10-R2-C1 forbids.

So the method itself must change. A further derivation-level or member-level variant cannot satisfy AC4.

## 3. Different approach: one subject-date rule owned by ingestion

### Design

Data shape:

- The date belongs to the subject.
- With `published_at=True`, `IngestedEvidence.read` puts `published_at` on **each returned assertion entry**, keyed by that entry's `subject_id`.
- The member-level `published_at` key that R1 added is removed. It has one consumer, `reads.py`, and no other caller passes the keyword.

The rule is one pure function, owned by the owner of field assertions:

```python
# src/smi_ingestion/support/dates.py
def subject_published_at(assertions, subject_id):
    """The observed ``published_at`` of one subject: the common value of its observed
    ``published_at`` assertions, or None when it has none or they differ."""
```

The input is any sequence of assertion mappings with `subject_id`, `field`, `state` and `value`. This is the shape that `IngestedEvidence.read`, publications and the graph already use. The function is identical in behaviour to `smi_review.quality.sources.published_at` when a `subject_id` is given. It is exported from `smi_ingestion.support`.

Read path, in `IngestedEvidence.read`, keyword path only:

1. For each permitted reference, collect the subject IDs of its returned assertions. This set is bounded: at most 100 references × 1,000 assertions (IMPLEM-020: no LIMIT, no page; the bound is the input).
2. Run one query in the same transaction, under the same purpose check:
   `SELECT entity_id::text AS subject_id, field, state, value FROM field_assertions WHERE derivation_id=%s AND field='published_at' AND entity_id = ANY(%s::uuid[])`.
3. Set `entry['published_at'] = subject_published_at(date_rows, entry['subject_id'])` on each returned assertion entry.
4. A denied member stays a tombstone with no entries and no date (AC7).

Without the keyword the output is byte-identical for every existing caller (IMPLEM-002). The keyword adds a key only when it is passed.

Consumer: `src/smi_campaigns/reads.py:_values` sets each item's `published_at` from `assertions[assertion_id]['published_at']`. There is no member-level date any more. An item of a metrics-only member does not exist (S10-G4), so nothing else changes.

### Hostile stored value (C3.7, IMPLEM-015)

The new query reads stored JSONB `value`. psycopg decodes JSONB with `json.loads`, and `json.loads('1' * 5000)` raises `ValueError: Exceeds the limit (4300 digits)`. I measured this with `uv run --locked python`. So a tampered 5,000-digit integer in a `published_at` assertion would raise at the driver and give a 500.

The total boundary for this one read is to select the date only when it is a JSON string: `CASE WHEN jsonb_typeof(value)='string' THEN value #>> '{}' END AS value`. A non-string observed `published_at` then counts as "no date" for that subject. A tamper of nesting, a huge number, a boolean or an object gives null, and the read returns.

This is an open point for the Answerer, because "the stored value" in AC4 would become "the stored string value". My recommended default is a string only. The same exposure exists at the base for every assertion `value` that `read` returns. That is pre-existing and not planned here.

### Shared rule: migrate the copies, then delete them

After the new function exists, `smi_review.quality.sources.published_at(member, subject_id)` and `smi_knowledge.graph.store._support` call `smi_ingestion.support.subject_published_at`. This is behaviour-preserving. The quality function keeps its own `subject_id is None` single-subject branch, which is a quality-only decision, and delegates the rest. Their existing tests pin the behaviour: `tests/test_graph.py:308` and the quality source tests (`tests/test_operational_reviews.py`). Both modules already import `smi_ingestion`, so the import contracts allow it.

This step is optional within the S10-R2-C1 scope, which names only `read` and `_values`. It is the step that makes the rule one shared reader in place of three copies. I recommend it as a separate refactoring commit in round 3, and I will drop it if the coordinator keeps the scope strict.

The two pre-existing non-subject instances in `smi_knowledge/store.py` and `retrieval/candidates.py` change behaviour if migrated, so they stay out. They need their own finding.

### Files

- `src/smi_ingestion/support/dates.py` (new) and `src/smi_ingestion/support/__init__.py` (export).
- `src/smi_ingestion/support/reader.py`: the keyword path and the docstring at `reader.py:249-253`.
- `src/smi_campaigns/reads.py`: `_values`.
- Optional: `src/smi_review/quality/sources.py` and `src/smi_knowledge/graph/store.py` (delegation only).
- `docs/local-review.md:527`: "the observation's" becomes "the item's subject's", and the string rule is stated.
- `.scratch/pilot-roadmap/contracts/S10-contract.md`: the AC4 `observed` sentence, R111 amended, and new rows from R124.
- `src/smi_ingestion/support/AGENTS.md` should name the keyword and the shared rule. This needs the product owner's approval, so I will ask with a QUESTION before I edit it, or leave it and record it.

### Test plan

Each test is committed failing before the fix, run through the managed wrapper and the shared entry points (IMPLEM-003).

| Row | Input | Expected |
| --- | --- | --- |
| R124 | `test_multi_post_observation_items_carry_their_own_post_published_at[both_dated]`. One current-knowledge observation with an account (`handle`) and posts `post-a` and `post-b`, each with `author_account`, `caption` and an observed `published_at` (`2025-01-01T00:00:00+00:00`, `2026-06-06T00:00:00+00:00`). The observation is published and prepared, and the candidate that holds it is inspected. | The post-a items are `2025-01-01…`, the post-b items are `2026-06-06…`, and the account `handle` item is null (a sibling date is never borrowed). |
| R125 | The same test, `[second_not_returned]`: post-b's `published_at` is `not_returned`, with value null. | post-a `2025-01-01…`; post-b null; account null. |
| R126 | The same subject has two observed `published_at` assertions with different values (two locators). | null. Control: two equal values give the value. |
| R127 | C3.7 tamper with SQL on post-a's `published_at` value: a 5,000-digit integer (control 4,300 digits), `1e400`, `true`, an object, nesting depth 5,000. | 200. Post-a's items have `published_at` null. Other items and members are unchanged. Nothing raises. This depends on the Answerer accepting the string-only rule. |
| R111 control | `test_real_candidate_observed_items_carry_stored_published_at[frozen\|current]`. | Passes unchanged, because the cited subject carries the date in both fixtures. |
| R128 | Existing callers. `IngestedEvidence.read` without the keyword on the multi-post observation. | No `published_at` key on the member or on any entry. The output equals the output before the change (IMPLEM-002). |
| Shared rule | `subject_published_at` unit table: none; one value; equal duplicates; different duplicates; only `not_returned`; another subject's date; a `published_at` with the state `unavailable`. | None / value / value / None / None / None / None. If the migration is done, `tests/test_graph.py:308` and `tests/test_operational_reviews.py` pass unchanged. |
| AC7 | The post-a observation at `can_display=false`. | No items and no date for that member. The other members are unchanged. |

IMPLEM-001: before handoff, rerun the earlier reproductions (R1 rows R111 to R123, the GF1 to GF5 tests and the S10-r1 rows) in the focused set. Then run one full serial managed suite after all rows exist.

### Cost in rounds

- One round (round 3), with the open string-rule point answered first. Expected commits:
  - The failing test for R124 and R125, then the fix (rule, read and `_values`, with docs and contract).
  - The failing test for R126 and R127, then the fix. These can be in the same commit pair if the Answerer decides before I start.
  - Optional: one refactoring commit for the migration, proved by the unchanged existing tests.
- Run cost is the same as round 1: a focused set (about 12 minutes), the recorder, and one full serial suite (about 60 minutes).
- Risk is low:
  - The keyword has one caller.
  - The default output is unchanged.
  - The rule already holds in two owners, with a pinned test.

## 4. Recommendation

Change the method. Move the subject-date rule into the ingestion owner as one pure function, `smi_ingestion.support.subject_published_at`. Return the date per assertion entry, keyed by its `subject_id`, from `IngestedEvidence.read(..., published_at=True)`. Remove the member-level date. Read only string dates, so that a tampered value gives null. Migrate the two existing consumer copies (quality, graph) to the shared function in a separate behaviour-preserving commit.

Open points for the Answerer before round 3 (IMPLEM-011):

- Q1. Is a non-string stored `published_at` value "no date" (null)? Recommended: yes.
- Q2. Is the migration of the quality and graph copies inside the round-3 scope? Recommended: yes, as a separate refactoring commit. If not, it is a follow-up.
- Q3. Is approval given to name the keyword and the rule in `src/smi_ingestion/support/AGENTS.md`? If not, docs only.
