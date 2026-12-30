# Harness tools

The harness is the set of tools for work with several agent roles on this repository. The product does not use it. The harness uses the runner, the stage evidence and the bounded inputs of `tools/`, and no file in `tools/` or `src/` imports the harness.

Run each command from the repository root after `uv sync --locked`. The tools need Node.js 22 or newer. The full check and its records need PostgreSQL 16. The CI job of the product has a limit of 30 minutes and does not run the harness.

| Command | Use |
| --- | --- |
| `harness/tools/check_test_integrity.py` | The guard: it refuses a weaker test and a protected change without an approval |
| `harness/tools/check_record.py` | The recorder: it runs the full shared check and writes an immutable record |
| `harness/tools/manage_role_worktrees.py` | One worktree, environment and database for each role |
| `harness/tools/accept_role_worktrees.py` | The acceptance of a provisioned layout |

## Tests of the harness

The shared check does not run these commands. Run the two commands after a change in `harness/` or in one of the files of `tools/` that the harness imports:

```bash
uv run --locked ruff check harness
uv run --locked pytest -q -p xdist -n 2 harness/tests
```

The tests need no database. With two worker processes they take about 10 minutes. Without `-p xdist -n 2` they run in one process. `harness/ruff.toml` extends the lint rules of the project.

## Test integrity and recorded checks

After `uv sync --locked`, install the locked tools-only parser with `npm ci --prefix tools --ignore-scripts`. Acorn **8.15.0** parses ECMAScript 2022 and does not import the inspected modules. Files with the suffix .mjs or .js use module mode. Files with the suffix .cjs use script mode. The Python checks use `ast` and `tokenize`, also for encoding cookies and BOMs. A check does not download a parser.

`uv run --locked python harness/tools/check_test_integrity.py --base REV [--head REV]` inspects the selected direct comparison. The shared check `tools/check.py` does not start the guard. Use the complete flag names. An explicit `--base` overrides `SMI_CHECK_BASE`. If neither is set, the guard uses `HEAD~1`. Empty, missing or non-commit bases fail closed.

There is no implicit merge-base, no ancestry requirement, no automatic fetch and no fallback. Working-tree mode compares base to index and base to working tree separately. This includes nonignored new test files and protected files. Run the guard as a separate command before a review.

The guard compares existing executable Python and Node tests, imports, decorators, setup and helpers conservatively as ordered syntax. A change to existing non-code fixtures under `tests/` or `harness/tests/` needs exact approval. Independent additions and formatting with identical syntax stay permitted. These changes need review: duplicate or rebound existing test or assertion bindings, and changed assertions, exception expectations or parametrization. Actual suppression comments keep their associated statement or region. Quoted fixture strings are data.

The guard supports aliases from static imports and simple assignments. Equivalence through arbitrary dynamic aliases or eval is outside this check.

Static module and class bindings include these items: conditional definitions, targets of loop, with and assignment expressions, deletion, writes to class or fixture members and the replacement of a known assertion API. The guard also checks direct process exits at module level. These checks inspect syntax. They do not execute source, and they do not try a general runtime or eval analysis.

An ordinary constant or an ordinary import name that a change adds independently can repeat, in a new file or in an existing file. A narrow `except ImportError` import fallback is permitted. A repetition alone does not need approval. Duplicate tests, the recognized replacement of a test or assertion API and a new binding of a baseline name still need approval. New files stay subject to the rules for suppression, broad handlers and protected paths. A copy of a helper does not authorize the removal or alteration of its original.

The guard input limits are **8 MiB** for each monitored source or approval file, **32 MiB** in total and a depth of **64** for approval JSON. Logs have no product size cap. The JSON parser rejects duplicate keys, unknown fields, non-finite numbers and BOMs. The schema_version is the integer 1, not a boolean. Unsupported source grammar, encoding or resources return INPUT_INVALID, without source excerpts or tracebacks. Diagnostic paths are quoted as JSON, keep the exact Unicode and Git spelling and escape terminal controls.

Lines use the positions of the language parser. The guard removes duplicate diagnostic tuples and sorts them by path, numeric line and rule.

The rule IDs are ASSERTION_CHANGE, EXCEPTION_GUARD_CHANGE, PARAMETER_CHANGE, TEST_CHANGE, SUPPRESSION_ADDED, BROAD_EXCEPT_ADDED, PROTECTED_CHANGE, APPROVAL_INVALID and INPUT_INVALID. The guard exits 0 for a clean or approved result, 1 for violations and 2 for invalid input. If the guard reports a violation, restore the change or request exact approval from the product owner.

### Closed additive detection scope

The guard is a conservative trigger for review. It is not proof that additive code cannot weaken a test. Edits to existing tests or helpers, deletions and changes to protected files still need exact approval, independently of the list below. The guard does not represent supported dynamic code outside this list as statically proved safe.

The explicit Python star tables contain these items:

- The pytest/unittest root exports that the policy already lists.
- `_pytest.outcomes` skip/Skipped/xfail.
- `unittest.case` TestCase/skip/skipIf/skipUnless/expectedFailure/SkipTest.

The known async bases are `unittest.IsolatedAsyncioTestCase` and `unittest.async_case.IsolatedAsyncioTestCase`. This includes direct and aliased imports and subclasses or mixins in the same file. The guard does not discover unknown exports at runtime.

Exact lowercase suppression markers that contain a colon also match after CJK or other non-ASCII comment prose. The existing spacing rules apply, and there is no Unicode normalization. Longer words that look like markers and dialects in uppercase or without a colon are outside the required vocabulary. Literal computed members include valid cooked strings from templates with zero substitutions. Interpolated templates, concatenation and other computed expressions do not get support for member resolution.

Node definition overloads share one exact identity of test/it/describe/context or subtest. Mock APIs do not use that classifier. Known titles are these items:

- Strings.
- Untagged templates.
- + syntax that produces a string.
- Unchanged lexical const titles and const aliases.
- The specified unmodified simple variables from direct for-of/forEach calls on a literal string array.

Known callback references need a function declaration or a const function expression in the same file, without reassignment or redefinition. The guard does not infer the return types of members or calls. It does not trace array variables, and it does not compute title values. Unresolved first arguments stay options candidates. The guard inspects explicit argument-1 options, and a known title cannot clear true or unknown options.

Static resolution covers these items:

- Direct imports.
- `as` aliases.
- Simple assignment aliases in the same file.
- Literal member and subscript names.
- Known pytest/unittest star imports.
- Node namespace, named and destructured API or context bindings.

Python comprehension locals and JavaScript lexical blocks do not rebind baseline module names. The guard still checks Python module loop/with targets, walrus writes to an enclosing scope and actual mutation of outer variables. Equivalent imports of an API name that was absent before are permitted only when their canonical import target is the same. `unittest.mock` without `as` binds `unittest`. Assignments, different targets and added bindings of baseline names keep their approval requirements.

| Additive operation | Closed recognition boundary |
| --- | --- |
| Python suppression | pytest skip/importorskip/xfail, mark skip/skipif/xfail, pytestmark/param marks. unittest skip/skipIf/skipUnless/expectedFailure/SkipTest and skipTest on TestCase, IsolatedAsyncioTestCase, unittest.case.TestCase and subclasses/mixins in the same file. _pytest.outcomes skip/Skipped/xfail |
| Node suppression | test/it/describe/context skip/todo/only calls/options and context skip/todo/runOnly, also with literal computed members and destructured subtest callbacks |
| Binding/collection | The existing checks for assignment, annotated/augmented/destructuring assignment, update/delete, named expression, loop/with, conditional definition, duplicate test/class member and baseline fixture owner. Disabled module/class/test __test__ controls. Explicit global/nonlocal writes to baseline names from new bodies |
| Python mutation | Direct attributes/literal subscripts and __dict__. setattr/delattr with a literal name. vars(owner)[literal]. Recognized literal sys.modules entries. importlib.reload of a known test module. The guard inspects these listed writes through recognized APIs or baseline owners in added function/test bodies and also at module/class sites. Owners that are truly local or new stay independent. Ordinary CONFIG.update and other unlisted calls add no new mutation rule. The guard does not reject ordinary reloads as API mutation |
| Node mutation | Object.assign, literal Object.defineProperty/defineProperties, Reflect.set/defineProperty and literal computed/destructuring writes on recognized APIs or baseline owners, also in new function bodies |
| Termination/replacement | sys.exit, os._exit, raise SystemExit and os execl/execle/execlp/execlpe/execv/execve/execvp/execvpe. process.exit/reallyExit, also with literal computed/destructured aliases. The guard inspects these items conservatively: module/class branches, decorators, bases/metaclasses, annotations/defaults and class fields/static blocks. This also applies to the listed sites when they are nested in functions, and to JS parameter defaults that are not called |

The listed defaults include positional and keyword-only defaults of def and lambda at any nesting level. A lambda body is ordinary function-body code. Bare references to a decorator or metaclass API do not imply calls. The enumerated syntax for an explicit call or raise is necessary. Ordinary termination in a function body adds no new detection requirement if it is not at one of those listed definition or default sites.

The detector does not evaluate conditions. It does not exempt annotation or default sites because of the time of execution. The association of suppression with a whole region stays unchanged. Non-finite JavaScript numeric AST values keep a distinct tagged representation and cannot collide with null.

These new mechanisms are excluded:

- Arbitrary eval/exec and generated code.
- Nonliteral computed names.
- Dispatch through getattr.
- Runtime imports.
- Inference through helper calls or across procedures.
- Inference of external inheritance or exports.
- Arbitrary monkeypatch frameworks.
- Import hooks.
- Bytecode manipulation.
- More signal or crash APIs, for example abort/kill.

Source grammar that the parser does not support still fails with INPUT_INVALID. For a new evasion outside the list, do not add a detector and do not claim safety. Record it as outside the additive boundary of the guard.

### Human approval channel

Only the human product owner provisions `<git-common-dir>/h1-trust/context.json`. Agents can write requests in the repository, but they must never write this real trust store. The coordinator relays a human decision, but it does not create an approval. This is a supervised local operational boundary, not OS isolation from an administrator with the same UID. This design adds no signing infrastructure and no credentials.

The strict context schema is `{schema_version: 1, approvals: [{approval_commit, manifest_sha256, decision_id}], revoked: [decision_id]}`. Each reference is a full commit SHA. The guard reads the tracked `tools/check_approvals.json` blob from that immutable Git object, and the blob must match its lowercase 64-hex SHA-256. A missing context grants nothing, and a malformed context that is present fails closed. Candidate files, author-name strings, assertions of authority from the CLI or the environment and pending requests cannot grant approval.

The strict manifest schema is `{schema_version: 1, approvals: [{ticket, base_sha, paths: [{path, before_sha256, after_sha256, before_mode, after_mode, rules}]}]}`. Paths are exact canonical file paths relative to the repository, without wildcard, absolute or traversal scopes. Hashes cover the bytes of the whole file. Modes are Git mode strings. Absent sides have a null hash and mode. Renames need a deletion entry and an addition entry.

An approval binds to the exact base, path spelling, bytes, modes and listed rules. Any more byte edit needs new coverage for that file. The approval commit can be on an independent branch to prevent a self-hash cycle.

To grant an approval, the human reviews that immutable manifest and its patch. Then the human installs its reference, hash and decision ID into the external context through the channel that the human controls. To revoke the approval, the human adds its decision ID to revoked.

Neither the Answerer verdict nor a plan approves a protected patch. Thus pending protected changes fail with PROTECTED_CHANGE until the actual human sign-off. Do not create a bootstrap bypass. Trust changes make the reuse of records invalid.

Protected paths are names that match without regard to ASCII case. Approval matching uses the exact case. These paths are protected:

- Any AGENTS.md, CLAUDE.md or conftest.py component.
- `.github/`, `.claude/`, `.codex/`, `.cursor/`, `.agents/`.
- `.gitignore`.
- pytest.ini, .pytest.ini, pytest.toml, .pytest.toml, tox.ini, setup.cfg, ruff.toml and .ruff.toml.
- The complete tool.pytest/tool.ruff subtrees of pyproject.toml.
- In `tools/`: check.py, check_docs.py, check_client.mjs, ci_base.py, repository.py, stage_runner.py, stage_evidence.py, check_approvals.json and the package manifest and lock.
- `tools/docs_freshness.py`, `tools/docs_freshness_allowlist.toml`, `tools/registry_literal_exceptions.toml` and `tools/generate_client_registry.py`. `src/smi_review/static/client/registry.mjs` is not protected. Its equality test guards it.
- Each file under `harness/` (for example `harness/RULES.md`, `harness/review/REVIEW.md`, `harness/review/edge-case-catalog.md` and `harness/templates/validator-vote.md`), except `harness/tests/`, which has the rules for tests, and the runtime state in `harness/state/`.
- In `harness/state/`: holdout/.

Before you use a future external holdout root, register it in this policy. This rule alone does not protect unrelated pyproject sections.

### Recorded full run

Use `uv run --locked python harness/tools/check_record.py [--repo PATH] [--base REV] [--label TEXT] [--rerun]` and cite the immutable JSON that it prints. It runs the shared check, not the guard. Thus a record does not show that the guard accepts the change.

The recorder keeps the known `check_record.py interim-v1` index rows and their matching SHA latest JSON as history. It never uses them again as schema-1 evidence. The first attempt of the repository recorder appends its new entry and keeps that byte prefix of the index. Unknown or inconsistent history still fails closed.

The recorder needs clean committed inputs, with no staged or unstaged tracked artifacts. It rejects nonignored untracked files. The exception is non-executable output artifacts under exactly implementor/ and check-records/ in `harness/state/`. Imports, help and a refusal because of a dirty tree create no output directories. Linked worktrees execute their own SHA, but they publish under `harness/state/check-records/` of the main repository.

The guard reads monitored working files also when their Git index entries are assume-unchanged or skip-worktree. The recorder refuses each of these flags with DIRTY_TREE, also for flagged inputs that are identical byte for byte. It uses the index metadata and does not open private contents. Neither tool clears the flags. Resolve them explicitly before you record.

The execution identity contains the full SHA, the resolved base, the full command and mode, the guard and record schema and the effective human approval context. Matching default requests serialize and check the evidence again after they get the lock. Use again only the latest completed matching attempt, also if it failed. Never search back for a green attempt. `--rerun` keeps a distinct attempt, also within one second. File locks release when the process exits.

Evidence that is corrupt or invalid for the match gives RECORD_INVALID. The recorder does not implicitly overwrite it or test again. An intact index can contain an attempt that is invalid because of a source change or a launch failure. In this case, restore clean inputs, and explicitly use `--rerun` to append a fresh attempt. The next default request can then use that newest valid attempt again.

Correct an invalid base, a malformed trust context or a corrupt index first. `--rerun` does not repair those inputs, and it does not discard history. Default requests and explicit rerun requests both validate the index format before they launch a child. The publication validates the format again under its lock. Corrupt logs or latest pointers still cannot be used again. A distinct attempt can be appended only with valid input and valid index infrastructure.

A valid failed check stays a reusable CHECK_FAILED. It is not evidence that is invalid for the match. The recorder atomically publishes the identity-specific latest file and the SHA-prefix latest file. It publishes them with append-only index entries and immutable attempt, log and frame files.

Schema_version **1** records sha, base_sha, approval_context, command, sanitation_policy, exit_code, valid, source_unchanged, duration_s, log, log_sha256, frames_file/frames_sha256, counts and stages. Duration uses monotonic seconds. Log and frame hashes cover the exact stored bytes. Index entries include the SHA-256 of the immutable attempt. A reuse cross-checks the latest, index, attempt, log and frame evidence, and it derives the counts again. A coordinated rewrite of all local artifacts by an administrator is outside this design.

The required Python counters are passed, failed, errors, skipped and xfailed. The supplemental Python counters xpassed/deselected and the Node counter cancelled are separate. The Node counters pass/fail are required. Completed known counts include zeroes. not_run stages have null counts. The recorder never invents zero success for interrupted or unparseable work.

Nonzero deselected/cancelled, absent mandatory summaries or zero collected tests cannot be a valid full success. Start, end and exit byte offsets that the runner owns attribute the terminal summaries. The recorder accepts the Node TAP summary style and the current Unicode summary style. It stores and hashes the raw stream without truncation, also when the stream contains invalid UTF-8. Replacement decoding is only for display and parsing.

The recorded child removes the inherited PYTEST_ADDOPTS, PYTEST_PLUGINS, PYTEST_DISABLE_PLUGIN_AUTOLOAD, PYTHONPATH, PYTHONHOME, NODE_OPTIONS and NODE_PATH. The recorder records only the sanitation policy `h1-runner-overrides-v1`, never the values of those variables. Locked dependencies and approved repository configuration stay. Pytest uses `--maxfail=0 --continue-on-collection-errors`, so ordinary collection errors do not hide other collectable failures. A prerequisite failure still skips the later stages. `--static` is not a full recorded run.

A normal child with a nonzero exit returns its numeric exit and CHECK_FAILED. DIRTY_TREE and RECORD_INVALID return 2 with distinct statuses. A child that did not start has a null exit_code, false validity and a sanitized launch_error. These conditions cannot become green: signals, a changed HEAD, changed inputs or trust, missing artifacts or artifacts with a wrong hash, incomplete writes and success evidence that cannot be parsed. Existing children must emit sanitized output. The recorder adds no general DLP for secrets that malicious child code prints deliberately.

Unit tests use synthetic trust stores and controlled children. They do not use the real trust store, credentials or live providers.

## Managed role worktrees

`uv run --locked python harness/tools/manage_role_worktrees.py` manages exactly `implementor`, `review` and `validator`. The coordinator does the handover of the writer branch and the activation of herdr routing. The protected Validator template stays unchanged. Appended task notes supply the effective pinned source, the exact external inputs and results and the herdr completion protocol. The tool supplies the integration handoff. It does not edit scripts, templates or roles.json that the coordinator owns.

The operator creates a dedicated external layout directory with an absolute path and a non-secret `layout.json`:

```json
{
  "schema_version": 1,
  "repo": "/absolute/control/checkout",
  "holdout": "/absolute/reserved/external/holdout",
  "roles_file": "/absolute/control/checkout/harness/state/roles.json",
  "roles": {
    "implementor": {"credential_env": "HARNESS_IMPLEMENTOR_DB", "label": "implementor"},
    "review": {"credential_env": "HARNESS_REVIEW_DB", "label": "review"},
    "validator": {"credential_env": "HARNESS_VALIDATOR_DB", "label": "validator"}
  },
  "inputs": {
    "review": {"required": ["docs/architecture.md"], "optional": [], "external": ["/absolute/control/checkout/harness/state/contracts/CONTRACT.md"]},
    "validator": {"required": ["docs/architecture.md"], "optional": [], "external": ["/absolute/control/checkout/harness/state/contracts/CONTRACT.md"]}
  }
}
```

Replace only the non-secret paths and reference names. Supply the three values privately in the caller environment. Each value must identify an existing separate local PostgreSQL database with an explicit host, port, dbname and user. No tool creates or drops a database, and no tool accepts an administrative credential. URI and keyword DSNs accept only host, port, dbname, user, password, connect_timeout, application_name and sslmode=disable. The host is localhost, a loopback address or an absolute local socket directory.

The tool refuses a remote, multihost, service or file fallback. It removes inherited PG variables, common or application DSNs and alternate bindings from managed children. It supplies the selected SMI_TEST_DATABASE_URL and a null-device PGPASSFILE privately. Metadata names are distinct ASCII environment names, not SMI_TEST_DATABASE_URL. Labels are 1–64 ASCII letters, digits, underscores or hyphens.

Metadata has a cap of 65,536 UTF-8 bytes and a container depth of 16, where the top container counts as 1. Strict JSON rejects duplicate keys, a BOM, nonfinite numbers and wrong schemas. The existing unversioned five-terminal herdr roles.json stays read-only. Input refusals exit 2. Operational refusals exit 1 with fixed classes, and they do not echo the rejected value or argv.

If the host gives ENAMETOOLONG for an absolute path that is otherwise valid, the tool exits 1 unsupported_path. This also applies to acceptance_incomplete with that reason. Paths that are malformed, that traverse or that have a forbidden symlink stay exit 2 invalid_input. The path-limit class also covers composed metadata paths, generation paths and run-output paths. The tool probes planned internal paths before it creates them. If an output path fails before the child starts, the tool releases the ownership that did not start.

Failure paths of a generation reseal the source parents, and readiness validates their placement permissions. Unsupported UTF-8 Git names refuse before checkout with unsupported_git_path. Unsupported encoding in an included durable document refuses with unsupported_document_encoding and the repository-relative name of the document, without content. Unsupported encoding during preparation refuses with unsupported_git_encoding. The tool cleans only that unpublished generation.

Managed commands propagate normal child exits 0–255 and map signal N to 128+N. In returned and persisted results, they use the fixed status child for normal exits and signal for signals. The origin field stays child or signal. Tool refusals and launch_failure stay distinct.

To create, inspect, refresh and remove roles, use `create`, `status`, `refresh`, `remove`, `--layout`, `--role` and an explicit full `--sha` for create/refresh. A writer create needs the matching tip of the writer branch, which must exist and be free. The value `writer_branch` of `harness/config.json` names this branch. A refresh is a clean fast-forward only. A writer removal or refresh refuses all tracked, untracked and ignored dirt and in-progress Git state. The tool does not read or delete an incidental file to clean the dirt. Stashes and refs stay intact.

Reader status, run and refresh refuse drift of source, index, profile or permissions, and they do not repair it. With valid input, run and refresh for an absent role exit 1 absent. Remove exits 0 absent. These operations create no layout artifacts and change no permissions. Admission and database leases fail fast. There is no queue and no reclamation that uses only age or PID.

Git ignores the files in `harness/state/`, except its README.md. Thus a new layout has none of them in its sources, and `required` and `optional` name tracked files only. Name a contract or a review file of that directory as an `external` input.

Readers use literal index projections for each worktree and do not change the shared Git configuration. Outside `harness/state/`, tracked public inputs stay present. In `harness/state/`, fixed private roots have priority over selected inputs. The projection includes public inputs that the guard monitors and spec, contracts and harness inputs. It also includes exact selected neutral files and finite role lessons. NFC plus casefold is only for comparison, and collisions refuse.

The finite set of reader secret names and the holdout root `harness/state/holdout/` stay absent, and the tool does not read their contents. Conflicts between monitored and excluded paths and missing required document targets refuse publication. The holdout path is reserved outside all worktrees and outside the layout, input, output, cache and state paths. The tool never creates or reads it. Managed writer revisions that contain tracked holdout tests refuse. They do not become sparse.

Every candidate tracked pathname must decode as strict UTF-8, including hidden and fixed-excluded entries. For every role, unsupported names cause exit 1 unsupported_git_path before checkout or publication. The tool can inspect Git tree metadata, but excluded blobs stay unread. A failed refresh preserves the previous ready assignment. The status and run of that assignment validate its own supported revision.

Writer create, refresh and status refuse tracked symlinks into the external reserved holdout or its descendants with exit 1 excluded_revision. Before publication or validation, the tool evaluates Git path and target metadata, supported host aliases and tracked link and directory chains. It never opens or reads holdout file contents. Public and unrelated outside writer links keep their existing behavior.

The tool traverses host symlinks before the parent components that follow them. Unrelated targets that are missing, inaccessible or too long, or that loop, do not cause the rejection of a writer revision. The configured checks of layout paths stay unchanged. A NUL byte in a tracked link target refuses before checkout with exit 2 unsafe_link.

The tool prepares locked dependencies for managed roles before it freezes the readers. It syncs them again one time after the freeze. Thus the first managed `uv run` finds them current and does not install them again into its log. Managed execution removes inherited import and runner overrides. It also removes the environment selection of the caller (VIRTUAL_ENV, CONDA_PREFIX, UV_PROJECT, UV_WORKING_DIRECTORY, UV_PYTHON, UV_PROJECT_ENVIRONMENT), because the tool selects the environment of the role. It also removes the entry for the `bin` directory of the inherited VIRTUAL_ENV from PATH and puts the `bin` directory of the role environment first. Thus a bare `python`, `python3` or `pytest` runs from the role environment and imports application modules from the source of the role. Other PATH entries keep their order, and the tool does not change an absent or empty PATH. The tool does not remove other inherited uv or tool variables, for example UV_FROZEN, UV_NO_PROJECT, UV_PYTHON_PREFERENCE, UV_NO_DEV, UV_CONFIG_FILE and RUST_LOG. Start the managed tools from a shell that sets none of them. It disables the uv dotenv lookup and supplies only the external cache redirect to pytest.

Run evidence frames must account for each stdout.log byte (the record validation is unchanged). Thus the managed setup leaves nothing for uv to report before the runner of tools/check.py starts. This is true for a shell that sets no other uv or tool variables. Output before the first frame of the runner makes the run evidence not valid, and the acceptance stays incomplete. The recorder sanitation policy is unchanged. These items are external: Python environments, bytecode, Ruff and pytest caches, probes, and reports and results that are specific to a generation or a dispatch. The tool installs Node dependencies outside the source, in an ancestor of the generation, and makes them read-only.

Probes with the actual worker identity for ordinary overwrite, create, rename and unlink must fail before publication. Environments with unsupported permissions refuse readiness. This is a local boundary for ordinary writes. It is not a boundary against an administrator with the same UID, and it does not give confidentiality for shared Git objects. Managed verification never makes the source permissions less strict.

Sparse readers keep the `DIRTY_TREE` refusal to record. The clean full writer/control checkout produces the product record. A specifically scheduled `uv run --locked python harness/tools/accept_role_worktrees.py --layout ... --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA` supplies the separate real evidence for the lock and the paired full check. It runs after provisioning, exact protected approval and coordinator activation. The two actual Python and database stages must overlap. Full commands, logs, events and counts and an unchanged source are required.

The overlap witness accepts only the environment interpreter of that role in the process group of each reader run. The interpreter must have a bin-directory name python, python3 or python3.X, and it must run `-m pytest`. The witness must observe it live while the two Python frames are open. Provisioned acceptance needs a layout path in ASCII. With a path that is not ASCII, the witness can fail to match, and the acceptance stays incomplete with a nonzero exit. The lifecycle commands keep their support for paths that are not ASCII. No reduced suite or reused record can replace this evidence.

Default unit tests use controlled connections and processes. They add no database provisioning and no skip, xfail or deselection. Missing provisioned acceptance is a blocker, not a unit result that passes. The existing commands and the 30-minute CI job limit stay unchanged.

In `harness/state/reviews/`, the tool applies NFC normalization and casefold to each path component and then splits it on ASCII hyphen, underscore and dot. An exact vote, votes, voter or voters token makes the path fixed-excluded, also when it is selected. Neutral names without those tokens stay eligible under the other profile rules. Public templates and replay outside that root are not affected. The coordinator must not copy or relabel private votes into neutral or external inputs. The tool supplies no content classifier.

The tool rejects obvious PostgreSQL URI tokens, also case variants and the driver spellings psycopg/psycopg2/asyncpg. It also rejects password assignments and options that end in password at argv or path boundaries. Ordinary pytest node IDs, for example `tests/test_x.py::test[password=1]`, stay literal safe arguments. Literal ID and name spans in brackets keep their contents across scripts. The check still screens supported credential forms outside those spans. This finite check does not scan arbitrary secret content.

The checks of operation syntax, required SHA format and command tokens occur before layout access. Valid syntax still goes through the existing repository and resource checks.

### Reconfiguring a managed role

1. Save the old configuration as non-secret metadata outside the source. Keep the outputs and the source evidence of the role.
2. Wait until the role is idle. Then `remove` the role with the old configuration that is still installed in layout.json. Active or stale leases continue to refuse the retirement.
3. Edit the exact required/optional/external inputs, the label or the credential-reference name of the role in layout.json.
4. `create` the role at the explicit supported full SHA. The tool assigns a new generation and keeps the earlier outputs.

If you changed the configuration too early, first restore the saved old configuration. Validate the old generation. Then do the remove/edit/create sequence above. Status, run, acceptance, refresh and removal intentionally refuse configuration drift. A changed configuration never authorizes the use or the deletion of the old source. This procedure applies to the bindings of each role and to the input declarations of each reader, and there is no automatic reconfiguration command.

Dispatch artifacts use `outputs/<role>/<generation>/dispatches/<dispatch_id>/request.txt` and `result.md`. Execution artifacts use `outputs/<role>/<generation>/runs/<run_id>/stdout.log`, `result.json` and `events.jsonl`. Equal identifier strings are valid across namespaces. Duplicate run IDs in one generation refuse.

The execution result.json is command evidence. The result.md is the worker completion that the coordinator routes. A dispatch can cite many command results. Command success alone never completes a dispatch.

Direct managed runs persist `lock_probe` in result.json for normal, signal and launch-failure results. If the helper is lost or drift occurs after the run, the Refused result carries the observed receipt, and the tool keeps recovery ownership. These refusals do not promise a result.json for the direct run. Acceptance copies observed receipts into its evidence, also for nonzero refusal or launch outcomes. This includes output-setup errors and sibling errors after the helper is ready. Before any observation, the receipt stays absent.

A receipt identifies these items:

- Its attempt and the requesting role.
- The non-secret binding references and labels.
- The observation ID and time.
- Three held acquisitions of the same key.
- The fourth review connection as a negative control.
- The outcomes of the probe cleanup.

Missing, unsuccessful or mismatched receipts make acceptance incomplete, also when the child commands succeed. Receipts contain no DSNs or credential values. Controlled unit receipts are not provisioned acceptance evidence.

### Commands and terminal paths

All lifecycle and execution commands use the repository entry point. For the other managed roles, replace review with implementor or validator. The creation of the implementor needs the free-branch handover from the coordinator.

```sh
uv run --locked python harness/tools/manage_role_worktrees.py create --layout /absolute/external/layout --role review --sha FULL_COMMIT_SHA
uv run --locked python harness/tools/manage_role_worktrees.py status --layout /absolute/external/layout --role review
uv run --locked python harness/tools/manage_role_worktrees.py refresh --layout /absolute/external/layout --role review --sha FULL_COMMIT_SHA
uv run --locked python harness/tools/manage_role_worktrees.py remove --layout /absolute/external/layout --role review
uv run --locked python harness/tools/manage_role_worktrees.py run --layout /absolute/external/layout --role review --run-id UNIQUE_RUN_ID -- COMMAND
uv run --locked python harness/tools/accept_role_worktrees.py --layout /absolute/external/layout --base FULL_TICKET_BASE --sha FULL_CANDIDATE_SHA
```

| Tool role | herdr terminal key | Source | External generation output root |
| --- | --- | --- | --- |
| implementor | implementor | `<layout>/sources/implementor/<generation>/tree` | `<layout>/outputs/implementor/<generation>` |
| review | review_lead | `<layout>/sources/review/<generation>/tree` | `<layout>/outputs/review/<generation>` |
| validator | validator | `<layout>/sources/validator/<generation>/tree` | `<layout>/outputs/validator/<generation>` |

Status reports the current terminal handle, where and agent from the roles.json that the coordinator owns. The review lead and its children share the review assignment. Orchestrator and answerer stay control roles. The common source pattern is `sources/<role>/<generation>/tree`. Environments use `environments/<role>/<generation>`, ownership records use `state/<role>.json` and active ownership uses `leases/<role>.active.json`. These paths are relative to the external layout root.

Dispatch and execution paths use the distinct namespaces above. All emitted lifecycle responses use schema_version 1. Bindings contain credential_env names and non-secret labels, never values.

Readers are detached at the selected full SHA and are read-only. Under the actual worker identity, ordinary overwrite, append, truncate, creation of files or directories, rename and unlink fail. Refresh and removal need an idle role. Separate verified role databases can run concurrently only after the coordinator activates routing. The review pool shares one database lease, also for its lead, hunters and voters. Unconfigured jobs keep the legacy serialization of the shared database, and the tool does not universally disable that lock.

### Stale ownership and source drift

The coordinator first stops the routing to the affected role. It keeps the source evidence, the outputs and `leases/<role>.active.json` of that role. Before you explicitly remove the stale active record of that role, verify that each recorded process group is stopped. This includes the descendants and the database helper.

A database_starting record with no group is uncertain. Before recovery, identify and verify the helper that is in flight. A missing PID does not permit reclamation, and elapsed age also does not permit it. Do not change the records of other roles.

For source drift, keep the evidence. Under the control of the coordinator, restore the declared HEAD, index, profile, dependency identity and permissions. If the old configuration was edited too early, first restore it. Keep the role out of service until `status` validates the complete declared state. If retirement is necessary, then use remove/create on the idle validated role. The tool supplies no force removal and no silent repair.

Sparse recording still refuses DIRTY_TREE. After exact protected approval, use the unchanged product recorder from the clean full writer/control checkout.

The coordinator owns the rollback. For a rollback, do these steps:

- Verify that the managed process groups are stopped.
- Keep the outputs.
- Remove only validated idle roles.
- Restore the legacy routing.

Operator databases and holdout resources stay intact. The protected validator-vote.md template stays unchanged. Appended task notes supply the effective source and the external completion paths.

External status holds the shared admission protection for its complete readiness observation. Contention of lifecycle operations for the same role returns exit 1 busy during preparation, publication and cleanup. Status creates no artifacts. Stable managed runs keep their ownership lock observable and permit source inspection. Stale or uncertain ownership keeps its recovery refusal. The tool constructs internal lifecycle responses under their existing admission and does not get the admission again.
