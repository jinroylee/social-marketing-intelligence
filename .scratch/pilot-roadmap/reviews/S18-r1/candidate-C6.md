# C6 — Back to no search leaves governed inspector values outside a lease

Baseline check: graph.mjs is absent at the baseline; the new renderInspector early return and graph popstate lifecycle have no baseline graph path.

Decided-list check: New inspector evidence after GF13 closes the search: canvas is hidden but entity/relationship evidence remains after focus and expiry with no read.

### Evidence S18-R1-L2-3

- Class: hostile-input (URL state), behaviour-change (C6.12/C6.13)
- Location: `src/smi_review/static/client/graph.mjs:842`
- Expected: contract AC2/S18-GF13 says Back to a URL with no search closes the search and shows the empty form. The spec's failure/recovery rule says no offline evidence cache; AC7 and AC5 R9 keep source values under the graph freshness lease, and the graph module's documented contract says governed DOM values exist only while governed.
- Actual: `renderInspector` returns without clearing the shared inspector when `state.search` becomes null. Back to `/knowledge/graph` closes the freshness view and hides the canvas, but the selected entity's label, identity, support, and source links remain in the inspector. A focus event and expiration do not remove them because the view that would revalidate/withhold them is closed.
- Reachability: ordinary documented Back/popstate path using real client modules, repository DOM shim, simulated valid responses and fake clock. The production pushState → route callbacks are mirrored. This is not a browser run, and no synthetic malformed value is needed.
- Instances: entity and relationship inspectors share this early return; the probe demonstrates both, including unchanged relationship inspector text after ten minutes. `close()` also resets state through the same return. On normal full navigation the document disappears; the harmful reachable instance is popstate to no search, where the document stays.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_lifecycle.mjs
```

Literal output:

```text
BEFORE graph_entity true
AFTER_BACK SEARCH null CANVAS_HIDDEN true INSPECTOR graph_entity LABEL_REMAINS true
AFTER_FOCUS_AND_EXPIRY INSPECTOR graph_entity LABEL_REMAINS true CALLS 2
RELATIONSHIP_AFTER_BACK SEARCH null INSPECTOR graph_relationship UNCHANGED true LABEL_REMAINS true
```
