## Reason-code registries

Each covered set of reason codes and failure codes has one registry module in the module that emits it. The registry defines each code one time as a plain `str` constant. It also defines a `frozenset` of all codes and the named subsets, built from the constants. Emitters raise, return and store the constants. Consumers import the registry module.

| Registry | Module | Sets |
|---|---|---|
| API error codes, retry kinds and next actions | `src/smi_review/api/codes.py` | `ERROR_CODES`, `RETRY_KINDS`, `NEXT_ACTION` (mapping), `NEXT_ACTIONS` |
| Ingestion wait codes | `src/smi_ingestion/codes.py` | `WAIT_CODES` and the `Literal` alias `WaitCode` |
| Cost codes | `src/smi_costs/codes.py` | `COST_CODES`, `REFUSAL_REASONS`, `PAUSED_REASONS`, `METER_FAILURE_REASONS`, `INVALID_COST_FIELDS` |
| Recent X codes | `src/smi_monitoring/recent/codes.py` | `RECENT_X_CODES` |
| Polling codes and statuses | `src/smi_monitoring/polling/codes.py` | `POLLING_CODES`, `POLLING_STATUSES` |

A code that the recent owner and the polling owner both emit is in the recent registry only. The polling owner imports it. `INVALID_COST_FIELDS` maps each field of the cost `text(value, field)` helper to its `invalid_cost_<field>` code. The helper takes the code from this mapping. An unmapped field raises `KeyError`. `operator.py` builds `REASONS` and `STATUSES` from individually named registry constants. A new registry code does not enter `REASONS` automatically.

The H3 contract lists the sets that have no registry and the reason for each set. Examples are the task failure codes, the HTML error map and the other `EvidenceError` codes of `smi_ingestion`.

### One spelling

In an owner module (the registry directory and every directory below it), no string literal is equal to a code of its registry. The same rule applies to the files that emit or consume the set and that the contract consumer table names. A literal that is equal to a code of another owner's registry is outside the rule for that file. Test files keep their literals.

`tools/registry_literal_exceptions.toml` lists the only permitted literals. These literals have the same spelling as a registered code but a different meaning. Each entry has exactly the keys `file`, `literal` and `reason`. The reason has at least one letter or digit. The agreement test fails for an entry that matches no literal in its file.

### Client registry

`src/smi_review/static/client/registry.mjs` is generated. Do not edit it. Make it again after a change to `src/smi_review/api/codes.py`:

```bash
uv run --locked python tools/generate_client_registry.py > src/smi_review/static/client/registry.mjs
```

The generator takes no argument. It reads the Python registry without an import, prints the module to stdout and writes no file. The same registry always gives byte-identical output. The equality test compares the tracked file with the output in memory.

### Agreement test

`tests/test_h3_registries.py` reads the source with `ast` and the client modules with a small lexer. It fails, with the file and line, when:

- a recognized slot holds a code that is not in its registry, or holds a code that is built at run time (an f-string or a concatenation);
- a literal breaks the one-spelling rule;
- a listed consumer does not give its documented fallback for an unknown code;
- a marked documented list is not equal to its registry set.

The recognized slots are:

- API: the `code` argument of `ApiFault` and of the router `reject`, and their defaults. The `retry_kind` argument of `ApiFault` and its default. The values of `NEXT_ACTION`. The `code`, `retry_kind` and `next_action` values of an error object in `static/client/api.mjs`.
- Ingestion waits: a `waiting=` keyword argument, and the `code` argument and default of a function with the name `wait`.
- Cost, recent X and polling codes: the code argument of `EvidenceError` and its subclasses and of `require(condition, code)`. A dict entry or a keyword argument with the name `reason`, `code`, `failure_code` or `blocked_reason`. An assignment to a name or attribute that ends in `reason`. A string of a literal tuple that a `for` statement binds to a name that ends in `reason` or `code`. The field argument of the cost `text(value, field)` helper.
- Polling statuses: a dict entry or a keyword argument with the name `status` in the polling owner.

In a slot, the test reads the slot expression and the string leaves of conditional, `or` and `and` expressions. A slot in the polling owner also accepts a recent X code. These forms are outside the slots: positional arguments of other helper functions, values from names, calls and `getattr`, and tuples that a `for` statement binds to other names.

### Documented lists

A documented list is the set of code spans between `<!-- registry: <name> -->` and `<!-- /registry -->`. Each marker is the only content of its line and is outside a fenced block. Each code span in the region is a code of the named set, and the region contains all codes of the set. A code can occur more than one time. A marker that is not closed, a nested marker or an unknown name fails the test. The names are `api-error-codes`, `api-retry-kinds`, `api-next-actions`, `ingestion-wait-codes`, `cost-codes`, `cost-refusal-reasons`, `cost-paused-reasons`, `cost-meter-failure-reasons`, `recent-x-codes`, `polling-codes` and `polling-statuses`.
