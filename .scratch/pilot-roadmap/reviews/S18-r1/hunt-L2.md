# S18-R1-L2-1

- Class: hostile-input (C3.7)
- Severity: MINOR
- Location: `src/smi_knowledge/graph/store.py:403`
- Expected: contract AC4 says every other damaged stored value gives the source-free `stored_state_unreadable` header, and “GR1 never … answers 503 for a stored value.” C3.7 requires checking driver decoding, including out-of-range stored times.
- Actual: GR1 selects `created_at` as a native timestamp. PostgreSQL accepts timestamps that psycopg cannot decode into Python's datetime. Decoding fails before the header validation and GR1 returns 503 `unavailable`.
- Reachability: real PostgreSQL SQL tamper followed by the real public owner and HTTP read. The corrupt values are synthetic corruption inputs; no normal producer is shown to write them, so severity is capped at MINOR.
- Instances: `created_at='infinity'`, `'-infinity'`, `'10000-01-01 00:00:00+00'`, and `'0001-01-01 00:00:00+14'` all fail in the same new header loader. No scope-field failure was found in the separate 126-case SQL matrix.
- Reproduction (all DB operations through the managed wrapper, one command):

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -p no:cacheprovider -s -q /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_db.py
```

Literal output, managed run `review-20261221193338-15565` at pinned source SHA:

```text
CREATED_AT infinity OWNER DataError: timestamp too large (after year 10K): 'infinity' HTTP 503 RESULT unavailable
CREATED_AT -infinity OWNER DataError: timestamp too small (before year 1): '-infinity' HTTP 503 RESULT unavailable
CREATED_AT 10000-01-01 00:00:00+00 OWNER DataError: timestamp too large (after year 10K): '10000-01-01 00:00:00+00' HTTP 503 RESULT unavailable
CREATED_AT 0001-01-01 00:00:00+14 OWNER DataError: timestamp too small (before year 1): '0001-12-31 10:00:00+00 BC' HTTP 503 RESULT unavailable
SCOPE_MATRIX 126 HTTP_FAILURES 0
1 passed, 1 warning in 10.40s
```

# S18-R1-L2-2

- Class: hostile-input (C3.5/C3.9), behaviour-change (C6.13)
- Severity: MAJOR
- Locations: `src/smi_review/static/client/entry.mjs:36`, `src/smi_review/static/client/workspace.mjs:696`
- Expected: contract AC2/S18-G23 says to ignore each URL key other than valid `search`, `select`, and shell `locale`, retaining valid graph state. AC8 requires the selected graph entity or relationship to occupy the shared inspector.
- Actual: on a graph deep link with a valid `search` and `select`, each of the otherwise unknown `candidate`, `lineage`, `scope`, and `turn` keys is consumed by the simultaneously mounted workspace. It starts an unrelated read and reserves the inspector; `inspect('graph_entity', …)` returns false. The selected graph entity has no graph inspector. Selecting that same entity again does not help, because the reducer makes no new history entry for the existing selection.
- Reachability: real URL input and real client transport/freshness/workspace/graph modules, with the repository's DOM shim and simulated HTTP responses. The probe includes the production entry's pushState → screen.route callbacks. This is not a browser run. The URLs and selected entities are normal documented input; no damaged wire shape is needed.
- Every instance found: valid UUID values for each of `candidate`, `lineage`, `scope`, and `turn`. They respectively reserve inspector kinds `candidate`, `task_lineage`, `scope_review`, and `conversation_turn`. Choosing a *different* entity makes a clean graph URL and can recover; this finding concerns initial/deep-linked selection.
- Reproduction:

```sh
node /Users/makinarocks/smi-h2/outputs/review/bf1ac05e436c493ba16d0f104551a617/dispatches/S18-r1-review/probe_l2_client.mjs
```

Literal output:

```text
URL candidate SELECTION true INSPECTOR candidate GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /evidence/candidates/99999999-2222-4333-8444-555555555555","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL lineage SELECTION true INSPECTOR task_lineage GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /tasks/99999999-2222-4333-8444-555555555555/lineage?synthetic=false","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL scope SELECTION true INSPECTOR scope_review GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /proposals/99999999-2222-4333-8444-555555555555/evidence","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
URL turn SELECTION true INSPECTOR conversation_turn GRAPH_INSPECTOR false CALLS ["GET /graph/searches/11111111-2222-4333-8444-555555555555","GET /conversation-turns/99999999-2222-4333-8444-555555555555","GET /graph/searches/11111111-2222-4333-8444-555555555555/pages?generation=1"]
HOSTILE_ENTITY_MATRIX 189
```

# S18-R1-L2-3

- Class: hostile-input (URL state), behaviour-change (C6.12/C6.13)
- Severity: MAJOR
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

## Other probes and boundaries

- `probe_l2_db.py`: real SQL tamper for every one of the 9 saved scope fields, with null, booleans, list/object/string, both signs of 5,000- and 4,300-digit integers, both signs of 10**400, `1e400`, and nesting 10,000. All 126 GR1 responses were HTTP 200. Database permission was released to the lead after that run.
- `probe_l2_client.mjs`: 189 real-screen entity-field mutations over label, identity, basis, attributes, metrics, unknowns, support, aliases and catalogs. Values include mixed CJK/Latin, Korean particles, NFC/NFD accents, full-width letters, ß/İ, empty text, arrays/objects/null/booleans, 1e308, 10,000 characters, NUL, lone surrogate, and markup. No exception occurred.
- There is no new CLI parser or filesystem/state-file writer in this range: GC1 writes PostgreSQL transactionally; graph geometry lives only in screen memory. Abbreviated flags and a first filesystem-save error therefore have no changed entry point to probe. Public path parsing and URL handling were inspected; no additional candidate was established.
- No full suite, live provider call, source write, checkout change, or secret-file read was performed.
