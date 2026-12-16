NO CANDIDATES

Probes run (source read-only at `86a5c8de3c1a6cfcdf0aa7c3b894f0eeffc7dc1b`):

- Read every staged input, `harness/REVIEW.md`, the edge-case catalog, and applicable tracked AGENTS.md. Inspected the correction range `0c57794b..HEAD` and checked pre-existing statements against `0c17ac1c..HEAD` without opening prohibited reports.
- `node --test tests/client/composer.test.mjs tests/client/conversations.test.mjs`

  Literal completion output:

  ```text
  ℹ tests 59
  ℹ suites 0
  ℹ pass 59
  ℹ fail 0
  ℹ cancelled 0
  ℹ skipped 0
  ℹ todo 0
  ℹ duration_ms 13242.78675
  ```

  This covers the real in-tree reducer/screen entry paths for C1/C2, exact resend bodies and draft versions, leave events during saves/sends, the K1 reason registry, and EN/KO display fallbacks. The run also printed:

  ```text
  ℹ CONVERSATION_DISPLAY walk: 35 code leaves, 1154 renders in EN and KO
  ✔ K1_REASONS: CONVERSATION_REASON_TEXT has the 22 reasons in contract order, equal to the server list when it exists
  ✔ E97: the JavaScript BLANK_CODE_POINTS equal the Python list when it exists
  ```

- `git grep -n -i -E '(immutable.{0,60}(query|manifest)|query.{0,60}immutable)' -- docs src/smi_knowledge/queries/AGENTS.md src/smi_assistant/AGENTS.md src/smi_review/AGENTS.md`, plus explicit tracked-path searches for `query_scope`, original/compiled query scope, expiry count limits and reapplication of the context byte bound. Compared all relevant hits with `KnowledgeQueries.remove_question_words`, `Conversations.expire`, `Candidate.counted_bytes`, `select_context`, and `_fix_context`. The correction states the 34-byte answer-ID reserve at send, no repeated byte cap at preparation, three bounded expiry sets, and the query-word-removal exception consistently. General original-manifest text in the answer documentation is accompanied by the S15 removal exception in the same section; no contradictory behavior was confirmed.
- Inspected the C4 marked `timestamptz` loader, `KnowledgeAssistant.read/remove_question`, K1 projection and turn-state consumers, and existing task/review callers. The new unreadable marker is projected at both answer time fields; damaged non-null removal time remains removed. No new public reason/status was introduced by these corrections. No DB reproduction was needed or run.
- A standard-library `python3 -B` symlink/status probe over the five applicable changed-owner AGENTS.md pairs printed:

  ```text
  src/smi_assistant/CLAUDE.md: symlink=True target=AGENTS.md
  src/smi_assistant/conversations/CLAUDE.md: symlink=True target=AGENTS.md
  src/smi_review/static/client/CLAUDE.md: symlink=True target=AGENTS.md
  src/smi_knowledge/queries/CLAUDE.md: symlink=True target=AGENTS.md
  src/smi_review/CLAUDE.md: symlink=True target=AGENTS.md
  source status: clean
  ```

- Used the staged check record/full-suite log without rerunning the full suite. No live provider call, source edit or cache write was made.
