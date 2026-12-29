# M2 plan notes (implementor)

Status: plan only. No product code, test or tool changed. Written at `07843819`. The contract is `contracts/M2-contract.md`.

I read the installed code. I ran small probes in a scratch copy outside the repository, and section 5 names them. I made no provider call and ran no database test. Each other statement about the code comes from a read of the named file.

## 1. Most important points for the owner

- **`LLM_MODEL` has one valid value today: `gpt-5.4-mini-2026-03-17`.** The installed contract verifies the bounds of this one model. Another value stops the start. A new model needs a new contract entry with its verified input limit, thus a later ticket. (M2-Q3)
- **The variables have an effect only when the configuration file names them.** This is the rule for each credential today. A shell with `LLM_ENDPOINT` set changes nothing for a file without the reference. (M2-Q1)
- **`LLM_API_KEY` works today.** The file key `credential_env` accepts each name. For the key, M2 changes only documents and one tool list.
- **The credential goes to the host in `LLM_ENDPOINT`.** A wrong but valid host receives the key. The strict form cannot find this error. Readiness shows the host before the start.

## 2. What the operator writes

```toml
[routes.model]
mode = "provider"
enabled = true
credential_env = "LLM_API_KEY"
model_env = "LLM_MODEL"
endpoint_env = "LLM_ENDPOINT"
```

The contract table then has no key `model`. The variables hold, for example, `gpt-5.4-mini-2026-03-17` and `https://api.openai.com/v1/responses`.

## 3. Facts that drive the design

- `PilotConfig.load` reads no environment. `compose` and `readiness` do. The digest is calculated at the load. The resolved values must thus give a new digest at the resolution.
- `RouteSettings` is one class for five routes, and its `asdict` is in the digest. A new field there changes the digest of each file. The two references must be outside this class or outside its digest document.
- `compose` gives the running server a mapping that holds only the declared secrets. `GET /readiness` must therefore use the resolved configuration and must not resolve again (row E37).
- `HTTPSConnection` writes the port in the `Host` header only when the port is not 443. The installed fakes accept `(host, *, timeout)`. The port argument is thus absent for 443.
- A wrong path gives status 404. The route records this as `transport_uncertain`, and the full reservation stays: 272,000 input units plus the output bound. The form check at the start prevents this for a base address.
- `tests/test_discovery_display.py` reads the readiness codes from the source and compares them with the client map. `tests/test_s20_client_display.py` does the same for the monitoring map. Thus each new code needs EN and KO texts in two namespaces, although no screen shows the row `model` today.
- `tools/docs_freshness.py` fails for an allowlist item that no document uses. Thus R1 needs a change of `tools/docs_freshness_allowlist.toml`. No wording of the user guide avoids it.
- `git grep -l` finds `SMI_DATABASE_URL` in `.env.example`, and none of `OPENAI`, `LLM_`, `X_BEARER_TOKEN`, `BRIGHT_DATA_API_TOKEN` and `SMTP_PASSWORD`. I did not open the file.

## 4. Build plan

1. Endpoint form and the optional endpoint of the transport, in `responses/http.py`, with tests on `EndpointConnection`.
2. The two keys, the load rules and the digest input in `settings.py`.
3. The resolution and the three codes in `credentials.py`, used by `compose` and `readiness`.
4. The three readiness keys and the 12 catalog texts.
5. Documents, allowlist, `AGENTS.md` files and `.env.example`.

One owner holds the endpoint form: `smi_campaigns.responses`. The configuration module calls it and changes the error name. The load can check the contract table without the model, because the installed contract needs `model` equal to `model_version`: it checks the table with the file's `model_version` as the model.

No new ADR: the change is a configuration rule, and `docs/development.md` and `docs/architecture.md` hold it.

Parts of the ticket rules with no case: M2 has no client reducer, no retired page, no evidence read and no promotion or investigation command.

## 5. Probes (scratch copy)

- A pattern for the endpoint form gave the expected result for 48 values. They cover the values of rows E18 to E27.
- `http.client` sent `Host: h.example` for no port and for port 443, and `Host: h.example:8443` for port 8443.
- With the new names in `docs/user-guide.md`, the docs check failed with three missing names and one unused item. After the change of the one item, two missing names stayed. In `docs/development.md`, the form `credential_env = "LLM_API_KEY"` needed no item.
- With the three codes in `secret_errors` and no text, the discovery map test failed. With the texts in `discovery.prerequisite` only, it passed and the monitoring map test failed. With the texts in both namespaces, both tests and three client test files passed.
- The installed composition accepted a provider file with `credential_env = "LLM_API_KEY"`.

## 6. Questions for the product owner

**M2-Q1. How does the product find the variables?**
- (a) The file names them: `credential_env`, `model_env`, `endpoint_env`. The rule "the file chooses each name explicitly; no aliases" stays. The mode without a file does not change.
- (b) Built-in names apply when the file gives no reference. Then a variable in the shell can change the host that receives the key, with no trace in the file. It also changes the existing rule and can change existing files.
- Recommendation: (a). Cost: the operator adds two lines to the file.

**M2-Q2. What if the file has `contract.model` and also `model_env`?**
- (a) The start stops with `incompatible_model_source`. (b) The variable wins. (c) The file wins.
- Recommendation: (a). There is one source and no order to remember. Readiness shows the resolved model.

**M2-Q3. Which models can `LLM_MODEL` select?**
- (a) Only a model of the installed contract, today one. (b) Each name, with bounds and weights of the operator and a "not verified" mark.
- Recommendation: (a), the default of the brief. (b) removes the verified input limit, on which the cost admission depends. If the owner wants another model soon, name it now: a separate ticket can add its contract entry.

**M2-Q4. What holds for an endpoint that is not OpenAI?**
- (a) The cost rule stays `openai` / `responses` / `provider_reported`. Readiness shows `endpoint_default: false`. The documents state that the usage is the report of the configured endpoint. (b) Refuse each other host. (c) A separate cost scope for gateways.
- Recommendation: (a). (b) removes the purpose of R3. (c) is larger than size S. Limit of (a): cost entries keep the provenance `openai-responses-reported-usage-v1` also for a gateway.

**M2-Q5. What is the form of `LLM_ENDPOINT`?**
- (a) The full address, and the last path segment is `responses`. (b) A base address, and the code adds `/v1/responses` or `/responses`.
- Recommendation: (a). The request goes to exactly the text that the operator reads. A base address such as `https://api.openai.com/v1` stops the start. The bound of 200 characters is the installed bound of short configuration texts. Uppercase hosts, IPv6 literals, a query and `http` are refused; an operator with a gateway that needs one of these must say so now.

**M2-Q6. Does `OPENAI_API_KEY` continue to work, and which test lines change?**
- (a) It works where a file names it. No test line changes: `tests/test_criteria_interpretation.py:369` proves that the code does not read this name. (b) Also rename the literal in the test.
- Recommendation: (a).

**M2-Q7. Are the two references permitted in the simulated mode?**
- (a) Refuse them with `incompatible_simulation:routes.model`. (b) Accept and ignore them.
- Recommendation: (a). The fixture has no endpoint, and an ignored setting is misleading.

**M2-Q8. Do `model_version` and `model_contract_version` stay in the file?**
- (a) Yes. (b) The code derives them from `LLM_MODEL`.
- Recommendation: (a). The file also holds the bounds and the weights of this model. A later change of the model thus needs the file and the variable.

**M2-Q9. What if the file names a variable that is absent or empty?**
- (a) The start stops with `missing_model_setting:<name>`, also for a disabled route, as for credentials. (b) The endpoint uses the default address.
- Recommendation: (a). With (b), a typing error sends the key to a host that the operator did not select. The new code names are `missing_model_setting`, `invalid_model_endpoint` and `unsupported_model`.

**M2-Q10. When does readiness show the model and the endpoint?**
- (a) Only when the file has one of the two references. (b) Always for the model route.
- Recommendation: (a). An existing test compares full readiness rows, and the brief needs an unchanged result without the variables. When a value is not resolved, readiness shows null, the error and the digest of the load.

**M2-Q11. Does each stored attempt record the endpoint?**
- (a) No. The runtime row holds the digest, and an attempt holds the provider and the model. (b) Add the endpoint to the stored configuration when it is not the default.
- Recommendation: (a) for this ticket, because the owner stays with OpenAI. Limit: a later reader cannot see from an attempt that a gateway answered. An assessment of the same window with another endpoint returns the saved result. Select (b) before the first use of a gateway with real data.

**M2-Q12. Does `.env.example` get the three names?**
- (a) Yes, as three comment lines, appended without a read of the file. (b) No. The documents hold the example.
- Recommendation: (a). The brief says "templates". The secrets rule forbids me to open the file, thus I need explicit permission for the append, or the coordinator does it.

**M2-Q13. Approval of protected files.**
- `tools/docs_freshness_allowlist.toml` (one changed item, two new items), `src/smi_review/configuration/AGENTS.md`, `src/smi_campaigns/responses/AGENTS.md`.
- Recommendation: approve exactly these. Without the first one, the docs check fails for R1.

**M2-Q14. Order with S28.**
- S28 changes eight files that M2 also needs (contract, Risk flags). (a) M2 starts after the merge of S28. (b) M2 starts now and does the shared files last. (c) M2 starts now with all files.
- Recommendation: (b). Steps 1 to 3 of the build plan touch no file of the S28 contract, except `readiness.py`, which moves to step 4. Steps 4 and 5 wait for the S28 merge.

## Gap merge

Written at `c59a7e8d` for ticket M2-gapmerge. The contract now has 11 ACs and 71 rows. This section replaces each earlier statement of these notes that disagrees with it: one valid model, the full address in `LLM_ENDPOINT`, the version keys in the file, and no stored endpoint.

### What changed, by gate decision

| Decision | Change in the contract |
| --- | --- |
| M2-C1, M2-Q5, M2-G-Q1, M2-G-Q6 | The definitions "Base form" and "Endpoint text" replace the full address. E19 to E28 use base values |
| M2-C2, M2-Q3, M2-G-C3, M2-G-C4 | `unsupported_model` is gone. The name form, the mark and the 12 file keys are in "Definitions", AC1, AC2 and AC4 (E29, E30, E35 to E37) |
| M2-Q11, M2-G-Q2, M2-G-C1 | AC5 is new. The two stored keys are `endpoint` and `model_contract` (E6 to E12, E64) |
| M2-G-C2 | One code, `secret_in_model_setting` (E16, E31) |
| M2-G-Q5 | The fourth readiness key is `model_contract` (E38 to E41) |
| M2-G-Q3 | AC8 has MR8 and its labels (E55 to E57) |
| M2-G-C5, M2-G-C6 | The table "Documents" has a column with the false sentences, and it has `docs/monitoring.md` (E59, E62) |
| M2-G-C7 | T1 in "Existing tests that change" |
| M2-C5 | The table "Build order" |

G1 to G19 each have a row that names the gap.

### Choices that I made, with the reason

- **Stored key names.** `model_contract` is the name that M2-G-Q5 gives to the readiness key. One word for one meaning is easier to read. `endpoint` is also the readiness key.
- **How an absent value stays absent.** A new field with the value null changes `asdict`, and thus the digest and the two assessment keys. `ResponsesRoute.configuration()` is one function that leaves out the null values. The digest, the two keys and `document()` call it. The accepted file keys exclude the two fields by name.
- **The claim of criteria, ranking and answers.** M2-G-C1 needs the two values in all five features from the claim on. Today only controversy and shift write a route configuration in the claim. The other three write it in a second update before the call. AC5 puts it in their claim only when one of the values is present, so the rows of file F do not change. The claim holds the full configuration and not only two keys, because `campaigns/reads.py:911-915` makes a ranking configuration without `method_version` unreadable.
- **The code of G4 and G5.** G4 is visible in the file, thus the load finds it and the prerequisite is the key. G5 needs the values, thus the resolution finds it and the prerequisite is the variable. Only the second can reach readiness.
- **The secret check comes before the form check.** An operator who puts the key in the wrong variable then gets the reason that tells them so.
- **The bound of 200 characters** applies after the removal of one slash, so the two forms of one address have the same result.
- **The map of the mark** is outside `MONITORING_MAPS`, as `METHOD_STATES` is. `tests/test_s20_client_display.py` compares the names of that set with a closed list.
- **The word rule of AC10.** `tests/test_s24_docs.py` and `tests/test_s29_docs.py` hold closed lists of document sentences with `every`, `never`, `both` or `always`. A new sentence of this type needs a test edit.

### The live defect and the status reason (M2-G-C8, M2-G-C9)

- I ran `tools/coord/transport_local.py` on the installed transport. The two forms with a close by the server fail with `OSError` (Errno 9), and the two other forms pass. The prototype with the correction passes all four.
- The socket is closed when the last byte is read. A check of the socket state before `settimeout` is sufficient. The check of the time stays.
- **An incomplete reply.** `http.client` gives the bytes of a short `Content-Length` reply with no error. Today the closed socket hides this case. With only the socket correction, the attempt becomes `meter_failure` in place of `transport_uncertain`. E66 keeps `transport_uncertain`.
- **The reason stays outside the closed sets.** `tests/test_s26_client_display.py:193-213` pins the digest of `CONTROVERSY_REASONS` and of the keys `monitoring.storedReason.*`. A new code there needs an edit of an existing test. One text with the number as a parameter needs no edit. Thus M2-G-C9 does not need a QUESTION.
- `execute_request` can return the outcome itself. The five feature stores then need no change for this reason.

### What I ran

A prototype in a scratch copy outside the repository had the route, the transport, the four codes, the MR8 readers, the client texts and one edit in each document. It had no resolution in `compose`, no new readiness values and no change in the claims of criteria, ranking and answers. No provider call was made.

- The base form: 16 accepted and 44 refused values of E19 to E28 had the expected result.
- The literal digests of E10 come from the unchanged code at `c59a7e8d`. The prototype gives equal digests.
- Existing tests: the only failure of the change is `tests/test_s22_docs.py::test_ac16_each_document_names_m2_and_the_pinned_files_stay`. Its cause is the pin of `docs/development.md` (T1).
- One other test failed because the prototype left two unused imports (`tests/test_h5_static_tools.py`, ruff). It is not a result of the design.
- `docs/development.md` passes the freshness check with no allowlist item when the variable names have the form `model_env = "LLM_MODEL"`. The form `LLM_MODEL` alone needs two more items, and M2-C4 does not permit them.
- Client tests: 45 of 48 files passed. `graph-state.test.mjs`, `schedule-form.test.mjs` and `monitoring-form.test.mjs` reached my time limit and have no result. They do not import `catalogs.mjs` or `monitoring-display.mjs`.
- I did not run the full Python suite. I ran the test files that the contract lists, and the other document, registry and static-tool tests.

- With the corrections of AC11 in the prototype, the client tests of the changed displays, the pinned code sets, the discovery map, the criteria tests and `tests/test_s24_docs.py` passed with no edit. The tests of ranking, answers, controversy and shift also passed (150 tests).

### Limits

- An existing test can still fail on a part that the prototype did not have. The table of unchanged tests gives the reason for each one that I expect to reach it.
- A short secret can be a part of a normal name or address by chance. The start then stops with `secret_in_model_setting`. This follows M2-G-C2.
- S28 also edits `tests/test_s22_docs.py` (S28-G-Q15, on coord). T1 thus waits for the S28 merge, and the M2 pairs start from the S28 text.
