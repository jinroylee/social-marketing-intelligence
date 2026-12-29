# M2 round 1 candidates

Review HEAD: `769909d8a1677194ab34a204585abc01ba13edc9`. Four reproduced classes; no duplicates across the hunter reports. L4 reported NO CANDIDATES. Baseline evidence is in `baseline-checks.md`. Each source reproduction below is preserved verbatim. No votes are included.

## C1

- Lens(es): L1
- Tag: spec-intent / C6.1
- Proposed severity: MINOR
- Primary file:line: src/smi_review/configuration/credentials.py:75
- PRE-EXISTING: no
- Baseline check: Part A introduces model references and resolve_model; git show of credentials.py at the part A base has only legacy credential/database resolution, with no model-setting reads. The analogous readiness path is new in part B. Legacy credentials were already read twice, but the candidate is specifically the newly added model/endpoint validation-to-resolution path.
- Decided-list check: no supplied decided point excludes this reproduced class.

# M2-R1-L1-1

- Class: spec-intent; C6.1 (the resolved configuration differs from the checked input).
- Severity: MINOR.
- Input: **synthetic-only reproduction**. A normal dictionary with the contract's real, accepted strings is instrumented to count reads. A second dictionary subclass deterministically supplies a changed value between validation and resolution. This represents a changing mapping; I did not establish a production path that changes this process's environment during startup. The severity is capped at MINOR under REVIEW.md.
- Location: `src/smi_review/configuration/credentials.py:75` (first read at line 31), reached from `src/smi_review/configuration/composition.py:128-129`. The same two-step pattern exists in `src/smi_review/configuration/readiness.py:51-54`.
- Expected: contract AC2 says `compose` resolves each model reference one time and checks declared-secret containment before accepting it. Contract AC6 keeps the credential out of the digest and readiness. `docs/development.md:540` explicitly says, “The start reads the two variables one time.” The value that passed those checks must be the value used in the resolved route.
- Actual: `resolve_secrets` calls `secret_errors`, which checks `environ.get(name)`. `resolve_model` then obtains a new value with `environ[name]`, without repeating the model/secret checks. Each model reference is read twice. In the deterministic changing-mapping probe, a model credential becomes the model value in `ResponsesRoute.configuration()`. An endpoint that becomes invalid between these reads is converted by `_endpoint` to null, then silently replaced with the default endpoint by `with_model_settings`. This violates the no-default-on-invalid rule as well as the one-read requirement.
- Instances: the model reference can bypass the name/declared-secret checks; the endpoint reference can bypass declared-secret containment or silently fall back on a newly invalid value. Startup and pre-start readiness share the same second-read helper. The provided reproduction exercises startup only, without a database or network request for the changed mappings.
- Decided-list status: not on the decided list.

Reproduction command (from the pinned source tree):

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/l1-venv/bin/python /Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/probe-L1.py
```

Literal output:

```text
endpoint form: accepted and refused vectors pass
transport: 5 complete forms, 5 incomplete forms, exact/over byte bounds pass
transport: 8 additional non-200 statuses preserve only status and one request
composition: unusual allowed model names and endpoint label/path controls pass
stored projection: 6 damaged/unknown marks and absent legacy fields pass
model reference reads: {'LLM_MODEL': 2, 'LLM_ENDPOINT': 2}
changed model: credential admitted into configuration: True
changed endpoint: invalid address silently becomes default: True
T1: literal text pairs each occur once and reconstruct exact base document
```

The probe uses only the authorized `tests/m2_support.py` loopback server for transport checks. It makes no database connection, reads no actual process-environment value, and prints no credential or variable value. The probe environment was created offline under OUT with `uv run --offline --locked --no-editable`; no source or control virtual environment was used.

Other reviewed obligations: the two scoped diffs were compared with AC1–AC11, E1–E71, constraints and document/test changes. The pure probe additionally exercises the installed complete/incomplete transport forms and bounds, eight statuses beyond the new test vectors (102, 103, 205, 301, 307, 308, 418, 503), valid unusual model names and endpoint labels/paths, and damaged/unknown stored marks. The T1 literal pairs each occur once and reconstruct the exact pinned base document. No database tests or full suite were run. No timing-based candidate is reported.

## C2

- Lens(es): L2
- Tag: hostile-input / C3.6 / PRE-EXISTING
- Proposed severity: BLOCKER
- Primary file:line: src/smi_campaigns/responses/http.py:99 and :106
- PRE-EXISTING: yes
- Baseline check: Part A base http.py:42-64 sets an idle timeout with remaining() before getresponse()/read1() and checks the absolute deadline only between those calls. It therefore contains the same uninterruptible internal framing-read mechanism. Retained with PRE-EXISTING because M2 AC11 explicitly requires the full-reply deadline and changes this adapter; this is not a decided limitation.
- Decided-list check: no supplied decided point excludes this reproduced class.

# M2-R1-L2-1 — Full-reply deadline does not interrupt HTTP framing reads

- Class: hostile-input (C3.6); severity: BLOCKER (AC11 deadline failure).
- Input: real. A configured endpoint can send an HTTP header, chunk-size line or chunk trailer in small pieces. The reproduction uses only the authorized real loopback server, real `HTTPConnection` and the production transport.
- Location: `src/smi_campaigns/responses/http.py:99` and `:106` (`remaining()` at `:80`–`:91`).
- Expected: M2 contract AC11: “The deadline applies to the full reply.” AC3 and M2-G-C8 preserve the finite deadline. With `timeout_seconds=1`, receipt of occasional framing bytes must not extend the operation beyond that deadline.
- Actual: `remaining()` sets an idle socket timeout before `getresponse()` or `read1()`, but those methods can perform multiple socket reads internally. A new framing byte resets the idle timeout without checking the absolute deadline. The operation stays pending through six deliberate server waits of 0.25 seconds and is interrupted only after the server completes the framing line. This can keep the synchronous call and its unresolved reservation pending much longer than its configured deadline.
- Every reproduced instance: (1) response header line during `getresponse()`; (2) chunk-size line during `read1()`; (3) trailer line after the zero chunk during `read1()`. Each uses one connection and one request. This is a server-controlled sequence, not a performance conclusion inferred from a slow machine.
- Reproduction:

```sh
/Users/makinarocks/smi-h2/environments/review/754e443bca48412aa66e717c789191f6/bin/python -B /Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/probe_l2_deadline.py
```

Literal output:

```text
response header: after six deliberate 0.25-second server waits, request_finished=False
response header: final=['TimeoutError: model_transport_timeout'], connections=1, requests=1
chunk size: after six deliberate 0.25-second server waits, request_finished=False
chunk size: final=['TimeoutError: model_transport_timeout'], connections=1, requests=1
chunk trailer: after six deliberate 0.25-second server waits, request_finished=False
chunk trailer: final=['TimeoutError: model_transport_timeout'], connections=1, requests=1
```

The new E68 tests send slow body pieces and an idle body; neither exercises a slowly completed header or chunk-framing line. This is not one of the decided limitations.

## C3

- Lens(es): L2
- Tag: hostile-input / C3.7
- Proposed severity: MINOR
- Primary file:line: src/smi_review/monitoring_reads.py:260
- PRE-EXISTING: no
- Baseline check: Part A base monitoring_reads.py:254-257 has no endpoint reader. The newly added field uses the generic text reader. Damage is synthetic SQL input, so proposed severity is capped at MINOR.
- Decided-list check: no supplied decided point excludes this reproduced class.

# M2-R1-L2-2 — MR8 treats damaged endpoint strings as recorded addresses

- Class: hostile-input (C3.7), text-unicode; severity: MINOR.
- Input: synthetic SQL damage, as required by the hostile stored-value lens. A product command cannot write these endpoint strings.
- Location: `src/smi_review/monitoring_reads.py:260`.
- Expected: AC5 defines stored `endpoint` as the endpoint text; the contract Definitions bound that text to the canonical HTTPS base form and 200 characters. AC8 exposes it in MR8. `docs/local-review.md:689` specifies the unreadable marker for unreadable stored values, and `:691` describes this field as the non-default base address. The producer itself rejects these values through `ResponsesRoute._stored_values()` and `endpoint_text()`.
- Actual: MR8 validates `endpoint` with the generic `text` predicate, which checks only `isinstance(value, str)`. Arbitrary text, a userinfo-bearing address, a Unicode hostname and a 1,000-character string are returned as the endpoint fact. The neighboring `model_contract` field correctly becomes unreadable for unknown or damaged values.
- Every instance: MR8 controversy and semantic-shift assessments use the same `CONFIGURATION` projection and have the same failure. Wrong-type and null endpoints are correctly unreadable; damaged string forms evade that check.
- Reproduction: `probe_l2_stored.py` creates a real successful assessment for each method, replaces one JSONB field with SQL, and reads it through the real `/api/v1/monitoring/assessments/{method}/{id}` route. Each case restores the original configuration before its mutation. Run only with the serial DB slot and the required wrapper:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -c 'import sys; sys.dont_write_bytecode=True; sys.path.insert(0,"/Users/makinarocks/smi-h2/sources/review/754e443bca48412aa66e717c789191f6/tree/tests"); import pytest; raise SystemExit(pytest.main(["-p","no:cacheprovider","-p","conftest","-q","-s","/Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/probe_l2_stored.py"]))'
```

Managed run: `review-20261229175109-64356`, exit 0. Literal relevant output:

```text
controversy endpoint wrongtype 200 {"state": "unreadable", "code": "monitoring_value_unreadable"}
controversy endpoint null 200 {"state": "unreadable", "code": "monitoring_value_unreadable"}
controversy endpoint unknown 200 "not_an_endpoint"
controversy endpoint userinfo 200 "https://password@host/v1"
controversy endpoint unicode 200 "https://\ucfe0\uc158.example/v1"
controversy endpoint oversize 200 {"length": 1000, "prefix": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"}
.shift endpoint wrongtype 200 {"state": "unreadable", "code": "monitoring_value_unreadable"}
shift endpoint null 200 {"state": "unreadable", "code": "monitoring_value_unreadable"}
shift endpoint unknown 200 "not_an_endpoint"
shift endpoint userinfo 200 "https://password@host/v1"
shift endpoint unicode 200 "https://\ucfe0\uc158.example/v1"
shift endpoint oversize 200 {"length": 1000, "prefix": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"}
```

This is not one of the decided limitations.

Additional probes completed without candidates: `probe_l2_forms.py` ran real configuration/transport validators for mixed CJK/Latin, NFC/NFD accents, full-width text, case-folding examples, empty and whitespace text, NUL, a surrogate, oversized names, printable negation-like model names and the 43 hostile endpoint examples. Output: `15 Unicode, empty, whitespace, control and oversized model forms refused; 7 printable model controls preserved; 43 hostile endpoint forms refused`. The SQL probe also covered nulls, lists, 1,000-level nesting and 5,000-digit numbers in the two added stored keys; the routes returned HTTP 200. No newly changed path saves a filesystem file, so the first-filesystem-save-failure row does not apply. No source-tree file was written, and no external host was contacted.

## C4

- Lens(es): L3
- Tag: doc-drift / C4.1 / C4.3 / C4.8
- Proposed severity: MINOR
- Primary file:line: src/smi_campaigns/responses/__init__.py:40
- PRE-EXISTING: no
- Baseline check: Part A base ResponsesRoute.document():71-76 refuses any provider model/bounds outside the installed verified contract; the quoted route docstring and ADR are true at that base. M2 part A admits operator_declared bounds, newly making those blanket statements false. The route owner file is changed by M2. The unchanged ADR instance is retained only as new behavioral evidence caused by the part A expansion, not as an independent old defect. The user-guide sentence is already stale at the part B base, which includes part A; that instance is PRE-EXISTING relative to part B, although the class originates in part A. No separate candidate is raised for that instance.
- Decided-list check: no supplied decided point excludes this reproduced class.

# M2-R1-L3-1

- Class: `doc-drift` (C4.1, C4.3, C4.8)
- Severity: MINOR
- Input: **real**. File G is the contract's provider-file path; its `model_env` selects `gpt-5.5` and its admitted `max_input_tokens` is 12345. These are producible through the documented TOML and environment configuration.
- Location: `docs/adr/0008-generated-criteria-preserve-human-constraints.md:9`.
- Expected: M2-C2 and contract AC4 permit a model selected through the environment with operator-declared bounds. Such a route has `operator_declared`, not a product-verified input contract. The repository engineering guidance requires the corresponding durable ADR to stay aligned in the same change; C4.3 requires old-mode rules to state their condition.
- Actual: the accepted ADR still states, without a condition, “Provider dispatch pins a verified contract for model input and context, and standard-tier output bounds.” A composed provider route accepts the unverified input bound of 12345. The class also remains at `src/smi_campaigns/responses/__init__.py:40` (“Provider mode instead pins a verified model input cap”) and `docs/user-guide.md:1494` (the file path operates through “an explicitly simulated fixture model or the verified provider contract that exists”). These statements describe only the installed verified mode and omit the newly shipped operator-declared mode. No decided finding covers this claim.

Reproduction, from the source cwd (no database or provider connection):

```sh
UV_PROJECT_ENVIRONMENT=/Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/l3-venv PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/uv run --offline --locked python /Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/l3_probe.py
```

Literal output:

```text
mode: provider
model: gpt-5.5
model_contract: operator_declared
max_input_tokens: 12345
docs/adr/0008-generated-criteria-preserve-human-constraints.md:9: Provider dispatch pins a verified contract for model input and context, and standard-tier output bounds.
src/smi_campaigns/responses/__init__.py:40: tokenization estimate. Provider mode instead pins a verified model input cap.
docs/user-guide.md:1494: It does this through an explicitly simulated fixture model or the verified provider contract that exists.
```

The probe is in `l3_probe.py` beside this file. It composes `file_g(contract={'max_input_tokens': 12345})` using the synthetic environment V and calls the real route's `document()`; it does not invoke a model.

Additional verification:

```sh
UV_PROJECT_ENVIRONMENT=/Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/l3-venv PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/uv run --offline --locked pytest --noconftest -p no:cacheprovider -q tests/test_m2_endpoint.py tests/test_m2_docs.py
```

```text
106 passed in 1.45s
```

```sh
UV_PROJECT_ENVIRONMENT=/Users/makinarocks/smi-h2/outputs/review/754e443bca48412aa66e717c789191f6/dispatches/M2-r1-review/l3-venv PYTHONDONTWRITEBYTECODE=1 /opt/homebrew/bin/uv run --offline --locked pytest --noconftest -p no:cacheprovider -q tests/test_m2_transport.py -k 'complete_reply_is_returned or incomplete_reply_gives_no_bytes or byte_limit_is_the_length'
```

```text
15 passed, 9 deselected in 1.58s
```

The passing document tests demonstrate that their old-sentence list misses these surviving statements; this is the same prose finding, not a separate test-style candidate. I traced the changed claim/finalization paths of all five stores, the default-vs-resolved digest/key inputs, partial readiness resolution, client additions, the T1 literal restoration pairs, and both before/after diffs. I found no additional composition or regression candidate with a reproduction. No database command ran.
