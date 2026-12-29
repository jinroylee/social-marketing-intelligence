# M2 round 1: Validator vote

Review head `769909d8a1677194ab34a204585abc01ba13edc9` (detached). Votes: 3 REAL (C1 MINOR, C2 MAJOR, C4 MINOR), 1 NOT REAL (C3), 0 PRODUCT DECISION.
The four candidates have four root causes, so each has its own instruction.
Probes and outputs are in `probes/` next to this file. No host outside 127.0.0.1 was contacted. The full suite was not run.

## C1: the model references are read two times. REAL, MINOR

**Evidence** (`probes/v_c1.py`, no database; real `compose` with file G and a counting mapping):

```text
compose reads {'LLM_API_KEY': 3, 'LLM_MODEL': 2, 'LLM_ENDPOINT': 2}
second model value is the credential: in configuration(): True
second endpoint value invalid: resolved is the default: True api.openai.com
change after compose has no effect: True
```

- First read: `secret_errors`, `src/smi_review/configuration/credentials.py:31`. Second read: `resolve_model`, `credentials.py:75`. `composition.py:128-129` calls both.
- `_endpoint` gives null for a value that is invalid at the second read, and the start then uses the default endpoint.

**Severity.** AC2 says "`compose` resolves each model reference one time", and `docs/development.md:540` says "The start reads the two variables one time". The double read occurs on each start. A wrong result needs a value that changes between the two reads. No file, caller or documented path in this repository does that, so the input is synthetic and MINOR is the limit. The rule of AC2 about a later change of the environment holds (last output line).

**Limits of the claim.** `readiness` has the same two reads (`readiness.py:51-54`), but AC2 and the document sentence name only the start. The repeated reads of the credential are older than M2.

**PRE-EXISTING:** no.

**Correction instruction**
- Behaviour (AC2, `docs/development.md:540`): during one `compose`, each variable that `model_env` or `endpoint_env` names is looked up in `environ` one time. The value that passed the checks of `secret_errors` is the value in the route, the transport and the digest. A checked endpoint never becomes the default endpoint.
- Test to commit first: `tests/test_m2_configuration.py::test_ac2_each_model_reference_is_read_one_time`.
  - Input 1: file G, environment V in a `dict` subclass that counts the lookups through `get` and `[]`. Expected: 1 for `LLM_MODEL` and 1 for `LLM_ENDPOINT`. Now: 2 and 2.
  - Input 2: the same mapping gives `CREDENTIAL` for `LLM_MODEL` and `x` for `LLM_ENDPOINT` from the second lookup on. Expected: the route has `gpt-5.5`, and `composed.config.model_endpoint` is base N.
- Scope: `credentials.py` and `composition.py`. Keep the codes, their order (E32), the errors without a value, and the four code literals inside `secret_errors` (`tests/test_discovery_display.py:187` reads that source). Do not edit an existing test.
- Non-binding: take one snapshot of the declared names at the start of `compose` and give it to `resolve_secrets` and `resolve_model`. The same snapshot in `readiness` removes the pattern there. One read of each credential is also non-binding.

## C2: the deadline does not stop a slow header or chunk framing. REAL, MAJOR

**Evidence** (`probes/v_c2.py`; real loopback server, real `HTTPConnection`, production transport, `timeout_seconds=1`; one piece each 0.4 s, 4 s in total):

```text
control: body with Content-Length     1.00 s  TimeoutError: timed out
control: whole chunks                 1.00 s  TimeoutError: timed out
status line                           4.04 s  TimeoutError: model_transport_timeout
one header line                       4.04 s  TimeoutError: model_transport_timeout
whole header lines                    4.06 s  TimeoutError: model_transport_timeout
100 Continue replies                  4.06 s  TimeoutError: model_transport_timeout
headers of a 429                      4.04 s  ResponseStatusError: model_http_status_429
chunk size line                       4.04 s  TimeoutError: model_transport_timeout
trailer lines                         4.05 s  TimeoutError: model_transport_timeout
```

One criteria interpretation with dripped headers (`probes/v_db.py`, managed run `validator-20261229181053-99204`):

```text
C2 attempt transport_uncertain model_transport_outcome_unknown dispatched 8.3 s with timeout_seconds=2 connections 1
```

- Cause: `remaining()` (`src/smi_campaigns/responses/http.py:80-91`) sets the socket timeout before `getresponse()` (`:99`) and `read1()` (`:106`). Each of these calls can do many socket receives, and the timeout starts again for each receive.
- More instances than the candidate lists: the status line, whole header lines, a series of `100 Continue` replies, and the headers of a refused status. A late 429 is also accepted as `model_http_status_429` after the deadline.

**Severity.** AC11 says "The deadline applies to the full reply", and that sentence fails. The input is reachable, not synthetic: the operator can configure a gateway (M2-Q4), and the endpoint controls these bytes. It is not a BLOCKER in my judgement: each case of row E68 (slow body, slow chunks, no byte) stops in time, and the attempt keeps the correct status, the held reservation, one connection and no returned bytes. Only the duration is wrong. It is more than MINOR because the overrun has no useful limit (each receive can wait up to the time that remained at the start of the call) and the calling operation waits for all of it. A voter who gives more weight to how rare such an endpoint is could say MINOR.

**PRE-EXISTING:** yes, at the part A base. The same probe against `git show 5510b8e7:src/smi_campaigns/responses/http.py` gives 1.00 s for the two controls and 4.05 to 4.06 s for the seven other cases. M2 did not make the mechanism worse. M2 extends its reach, because the endpoint was only `api.openai.com` and can now be another service. An M2 criterion names the behaviour (AC11).

**Correction instruction**
- Behaviour (AC11, AC3): the time from the start of `create` to the end of the reply is limited by `timeout_seconds`, also when the status line, a header, a `100 Continue` reply, a chunk-size line or a trailer arrives in pieces. At the deadline the transport raises, closes the connection and returns no bytes. The attempt is `transport_uncertain`, `model_transport_outcome_unknown`, and the reservation stays held. A status that is complete only after the deadline does not give `model_http_status_<number>`.
- Test to commit first: new entries of `SLOW` in `tests/test_m2_transport.py`, which `test_e68_the_deadline_applies_to_the_full_reply` runs. Use `Loopback` and `timeout_seconds=2`, with a piece each 0.5 s for at least 5 s:
  - `'a header line each half second'`: `b'HTTP/1.1 200 OK\r\n'`, then `b'X-A: a\r\n'` for each step.
  - `'a part of one header line'`, `'a 100 Continue each half second'`, `'a part of a chunk size line'` (`b'2;'`, then `b'a'`) and `'a trailer line each half second'`.
  - `'the headers of a 429'`: `b'HTTP/1.1 429 Too Many Requests\r\n'`, then `b'X-A: a\r\n'` for each step.
  - Expected for each: the outcome `('transport_uncertain', 'model_transport_outcome_unknown', 'dispatched')`, 2 s to less than 3.5 s, 1 connection. Now: more than 5 s.
- Scope: `src/smi_campaigns/responses/http.py`. Keep E65 to E67 and E69, the byte limit, one connection, one request, the close, and the fake connections of the existing tests, which have `sock = None` or no real socket. No retry and no new reason code.
- Non-binding: set the remaining time before each receive, for example with a thin proxy around the connected socket. `probes/v_c2_fix.py` shows that this is possible: all nine cases stop at 1.00 s, and the five complete replies of E65 are returned. That prototype covers plain HTTP only; check the form with a TLS socket. A limit for the DNS, connect and TLS handshake phases is outside the sentence of AC11.

## C3: MR8 shows a damaged endpoint string. NOT REAL

I reproduced the output (`probes/v_db.py`, same managed run). The cited requirements do not make it a defect.

```text
C3 controversy endpoint not_an_endpoint -> 200 not_an_endpoint
C3 controversy endpoint None -> 200 {'state': 'unreadable', 'code': 'monitoring_value_unreadable'}
C3 controversy model_contract x -> 200 {'state': 'unreadable', 'code': 'monitoring_value_unreadable'}
C3 controversy input_weight abc -> 200 abc
C3 controversy execution_mode zzz -> 200 zzz
C3 python route controversy ('blocked', 'model_configuration_invalid') not_an_endpoint -> not_an_endpoint
C3 python route shift ('blocked', 'model_configuration_invalid') not_an_endpoint -> not_an_endpoint
```

- AC8 gives the closed form to one key only: "Another stored value of `model_contract` is the installed unreadable value." E55 tests the same key. The contract states no such rule for `endpoint`.
- `docs/local-review.md:689` speaks of a value "that the reader cannot read". The installed reader `text` is "A stored string" (`monitoring_reads.py:177`), and it reads this value. The twelve other `text` fields of `CONFIGURATION` have the same reader: `input_weight` = `abc` and `execution_mode` = `zzz` are also shown.
- `src/smi_review/AGENTS.md` makes a value unreadable when "its owner does not write" it. The owner does write such a string: when trusted Python code builds a `ResponsesRoute` with a wrong endpoint, the controversy and shift claims store it, and the row ends as `blocked`, `model_configuration_invalid`. MR8 then shows what was stored. The candidate says that no product command can write the value. That is correct for `compose`, but not for the owner.

If the tally still accepts it, the limit is MINOR, because the reproduction of the candidate is synthetic SQL damage.

**PRE-EXISTING:** no.

**Correction instruction (only if accepted; its behaviour is beyond the contract rows, so all of it is non-binding)**
- Behaviour: in MR8, `configuration.endpoint` is the stored text only when `endpoint_text(value) == value` and it is not `DEFAULT_ENDPOINT`. Another value is the unreadable value.
- Test to commit first: `tests/test_m2_client_reads.py::test_e55_mr8_gives_an_unreadable_endpoint_for_a_damaged_value`, for `controversy` and `semantic_shift`. Input: the stored `endpoint` is `not_an_endpoint`, `https://password@host/v1` or 1,000 characters. Expected: `{'state': 'unreadable', 'code': 'monitoring_value_unreadable'}`; base N stays readable.
- Scope: the entry `endpoint` of `CONFIGURATION` in `src/smi_review/monitoring_reads.py`, with `endpoint_text` and `DEFAULT_ENDPOINT` from `smi_campaigns.responses`. Do not change `text` or the other fields. The blocked rows of a wrong Python route then also show the unreadable value.

## C4: texts that name only the verified contract. REAL, MINOR

**Evidence** (`probes/v_c4.py`, no database; file G with `max_input_tokens` 5000 and environment V):

```text
{'execution_mode': 'provider', 'model': 'gpt-5.5', 'max_input_tokens': 5000, 'model_contract': 'operator_declared', 'model_contract_version': None}
```

A provider route passes `document()` without a verified contract, so these sentences are false. The first three are in the candidate. I found the last three with `git grep`:

| Place | Sentence |
| --- | --- |
| `docs/adr/0008-generated-criteria-preserve-human-constraints.md:9` | "Provider dispatch pins a verified contract for model input and context, and standard-tier output bounds." |
| `src/smi_campaigns/responses/__init__.py:39-40` | "Provider mode instead pins a verified model input cap." |
| `docs/user-guide.md:1494` | "an explicitly simulated fixture model or the verified provider contract that exists" |
| `docs/local-review.md:507` | "Only an explicit `enabled=True` provider configuration with verified model bounds can dispatch." |
| `docs/costs.md:114` | "It extends this ledger [...] with verified model input and output bounds." |
| `src/smi_campaigns/interpretation/AGENTS.md:5` | "Provider dispatch requires [...] the verified snapshot contract/input cap" |

**Severity.** This is "doc drift that misstates behaviour", which is MINOR. The rule is E59 and M2-G-C6 ("The six documents of section 4 that become false are in scope") and the root `CLAUDE.md` (update the durable ADR in the same change). The input is real: the documented file with `model_env`. No criterion check fails, because the table "Documents" does not list these six sentences.

**PRE-EXISTING:** no. The first three sentences and those of `docs/local-review.md` and `docs/costs.md` are in the part A base, where they were true. M2 part A made them false.

**Correction instruction**
- Behaviour (AC4, E59): each sentence is gone, or it names the two marks: a `verified` route has the installed contract, and an `operator_declared` route has the bounds of the file, which the product did not check.
- Tests to commit first, each with the sentence as input and "the sentence is not in the text" as the expected result:
  - `tests/test_m2_documents.py::test_e59_a_false_sentence_is_gone`: new parameters for `user-guide`, `local-review` and `costs`.
  - `tests/test_m2_docs.py::test_e59_a_false_sentence_is_gone`: new parameters for the ADR, `src/smi_campaigns/responses/__init__.py` and `src/smi_campaigns/interpretation/AGENTS.md`. Compare text with its white space joined, because the docstring sentence can wrap.
- Scope: only these sentences. The new text does not have the words `every`, `never`, `always` and `both` (AC10). Keep the decision and the status of the ADR. `tools/docs_freshness.py` and `tools/check_docs.py` pass.
- Approval: `src/smi_campaigns/interpretation/AGENTS.md` is not in the list of protected edits of M2-C4. The coordinator must permit that edit first. Without it, correct the other five and record this one.
- Non-binding: the class docstring of `ProviderOperationAdapter` (`src/smi_costs/admission.py:182`) and `docs/data-model.md:1724` use "verified" in a general sense. I do not count them as false.

```jsonl
{"candidate":"C1","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
{"candidate":"C2","voter":"validator","vote":"REAL","severity":"MAJOR","own_repro":true}
{"candidate":"C3","voter":"validator","vote":"NOT REAL","severity":null,"own_repro":true}
{"candidate":"C4","voter":"validator","vote":"REAL","severity":"MINOR","own_repro":true}
```
