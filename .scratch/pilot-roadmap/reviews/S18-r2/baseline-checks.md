# Baseline checks by review lead

Baseline: `6ae04fc7d86b72dc17950848e80fb9cbfa996219`.

- `git show <baseline>:src/smi_review/static/client/graph.mjs` and `git show <baseline>:src/smi_review/static/client/graph-state.mjs` both report that the path does not exist in the baseline. Baseline `entry.mjs` mounts no graph screen. The ordinary-page lease, detached-root recovery, and nested list-button handler behaviors belong to the new S18 client and are not PRE-EXISTING instances.
- Baseline `src/smi_review/graph_views.py:176–177` uses `if not graph['relationships']` before the empty-relationships notice. A branch with one relationship does not meet it. The new one-neighbor empty-notice defect is not PRE-EXISTING.
- Baseline `src/smi_knowledge/graph/pages.py:246–258` has `_owner` catching only `(ValueError, RecursionError)`. Baseline `queries/store.py:139` selects `*` from `knowledge_query_results` and decodes its timestamp. The queried_at driver-error instance is PRE-EXISTING. This is distinct from the expressly decided `KnowledgeGraph.read.created_at` instance.

These were read-only `git show` checks. Missing paths above are expected baseline evidence, not failed review tests.
