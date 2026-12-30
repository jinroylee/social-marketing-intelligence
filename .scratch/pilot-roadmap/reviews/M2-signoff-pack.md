# M2 sign-off pack (2026-12-29)

## 1. Result

- The code of M2 is complete, reviewed and corrected at head `0adadb77`. No BLOCKER, MAJOR or MINOR finding is open.
- **M2 is closed (2026-12-30).** The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- The build and its tests made no live call to a model.
- You pre-approved the sign-offs on 2026-12-24. This pack lists the protected edits and what you must look at.

## 2. What M2 gives you

You can change the language model with an environment variable and no code change. The configuration file names the variables, and the environment holds the values:

| Variable | Content | Example |
| --- | --- | --- |
| `LLM_API_KEY` | The key of the provider | — |
| `LLM_MODEL` | The exact model name that the provider puts in its replies | `gpt-5.4-mini-2026-03-17` |
| `LLM_ENDPOINT` | The base address of the API. The product adds `/responses`. | `https://api.openai.com/v1` |

- The product uses a variable only when the file names it with `credential_env`, `model_env` or `endpoint_env`. A file with `OPENAI_API_KEY` continues to work.
- The endpoint must accept the OpenAI Responses format.
- M2 also corrects a fault that the live probe found: before M2, **each** complete live reply was lost, because the code used a closed connection.
- When the provider answers with an error status, the screen shows the status number.

## 3. What you must look at

### 3.1 Before you change the model

| Rule | Meaning for you |
| --- | --- |
| The mark `operator_declared` | The product checked the limits of one model only (`gpt-5.4-mini-2026-03-17`). For each other model it uses the limits and the weights of your file and shows this mark. You must check them. |
| Prices | The product does not know the prices of another model. Make a new cost scope with the prices of that model. |
| Exact name | If the reply names another model than `LLM_MODEL`, the call can have a cost, and the product stops each later call of this cost scope. You must reconcile the cost and recover the scope. Use the full name with the date, not a short name. |
| Missing usage data | The same stop occurs when the reply has no `cache_write_tokens` or no `service_tier`. An endpoint of another provider can have this problem. |
| New assessments | A window that was assessed with one model or endpoint is assessed again after a change. This has a cost. |

### 3.2 Known limits

- The time limit does not stop a slow start of the connection as such, but this time counts: the time that is left for the reply becomes shorter (M2-C8).
- A reply that stops inside its headers shows as a cost record fault, not as a lost connection. The reserved amount stays.
- The model details screen shows a damaged stored endpoint text as it is stored (review candidate C3, not accepted: 2 votes for, 3 against).
- An address of another provider is shown in a quality packet. Do not put a secret into the address.

## 4. Protected files and existing tests

| File | Edit and reason |
| --- | --- |
| `src/smi_campaigns/responses/AGENTS.md` | States the two marks, the endpoint form and the rule for a complete reply. |
| `src/smi_review/configuration/AGENTS.md` | States the two new keys, the error codes and the one-time read. |
| `src/smi_campaigns/interpretation/AGENTS.md` | One sentence: the contract is `verified` or `operator_declared` (M2-C7). |
| `.env.example` | Three comment lines with the names of the variables. No value. |
| `tools/docs_freshness_allowlist.toml` | One exception is removed. The check becomes stricter (M2-C6). |
| `tests/test_s22_docs.py` (T1) | Permits the exact new texts in `docs/development.md`. The rest stays fixed. |

T1 is the only edit of a test that existed before M2. **No assertion is removed or weaker.**

## 5. Review and test evidence

| Evidence | Head | Result |
| --- | --- | --- |
| Review round 1 | `769909d8` | 4 candidates. 3 accepted and corrected: 1 MAJOR (the time limit did not cover a slow header; the fault is older than M2), 2 MINOR. |
| Focused check of the corrections | `0adadb77` | The 3 corrections are complete. No new finding. A comparison of 496 cut or malformed replies with the old code gave no difference in the result. |
| Hidden acceptance tests | `0adadb77` | Browser 20 of 20, Python 286 of 286 |
| Selected Python tests | `0adadb77` | 11,048 of 11,052 passed. 67 files had a failure or a lost database in the first run and ran again alone. The 4 failures are also at the base of M2. |
| Selected browser-code tests | `0adadb77` | 841 of 841 passed |
| Changed-line coverage | `0adadb77` | 99.49 % (584 lines; the rule is 90 %) |

- **Review lead**: Codex Sol made the examination and part of the votes. Then its content filter stopped it, and Claude Opus made the other votes. The rule for this case is in `M2-r1/C3-vote-rule.md`.
- **Hidden tests**: I corrected four text patterns and one test stub. The reasons are in the manifest of the tests. No check of a product result changed.

## 6. Closed
- The full recorded check of the group is green (2026-12-30, 05:27 to 10:06, Python 3.13.9): 12,803 of 12,803 Python tests, 1,154 of 1,154 browser-code tests, changed-line coverage 99.23 %. Record: `harness/check-records/16331f58ea46-1798576029780440000-889cf14925484d6c9dcd8b8d08fac054.json`.
- Closure: `reviews/GROUP-1-closure-note.md`.
