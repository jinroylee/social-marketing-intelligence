# M2 round 1 focused check: Validator vote

**NO FINDINGS.** BLOCKER 0, MAJOR 0, MINOR 0. Two observations follow; they are not findings.

Step 0: `pwd` = the managed validator tree; `git rev-parse HEAD` = `0adadb7701fbd47db657cb3ee432a388f0298123` (the pinned SHA); `git branch --show-current` = empty (detached).
Scope: `769909d8..0adadb77 -- src tests tools docs`. Probes and outputs are in `probes/`. `scratch/reverted/` is a copy of the head with the ten changed product and document files of the base.

## C1: corrected

`read_references` (`src/smi_review/configuration/credentials.py:13`) makes one copy, and `compose` (`composition.py:127`) and `readiness` (`readiness.py:50`) use only this copy.

- `probes/p_c1.py`: 14 configurations through `compose` and `readiness`, with a mapping that counts lookups and gives another value from the second lookup on. The maximum is 1 lookup for each name.
- The cases include two routes with one credential variable, one variable for the two references, the database variable, a disabled route, an absent or empty variable, one reference only, and file F.
- Where `compose` succeeds with an enabled route, the route, the transport address, the digest and the credential have the first value. `composed.readiness()` makes 0 more lookups.
- The error codes are those of AC2. No error text or readiness document holds a value.

## C2: corrected

`probes/p_c2.py`: real loopback sockets, `timeout_seconds=1`, plain and TLS, the head beside the base.

| Replies | Head | Base |
| --- | --- | --- |
| Status line, one header, header lines, a series of 100, headers of a 100, headers of a 429, one header of a 302, chunk-size line, trailer (plain and TLS) | `TimeoutError` at 1.00 s | 3.23 to 3.27 s |
| Body bytes, chunk end, body with no length, no byte, a 429 that ends after the limit | `TimeoutError` at 1.00 s | 1.00 to 1.01 s |
| Complete 200 at 0.82 s (length, chunked), 429 at 0.80 s, one 100 and then a reply | returned, or `model_http_status_429` | the same |

- Each head case has 1 connection, 1 request and a closed connection.
- Classification: `probes/p_c2_diff.py` cuts four replies at many offsets (each byte with plain HTTP, each fifth byte with TLS) and sends 12 malformed or special replies. 496 cases, 0 differences in the result or in the exception class and text between base and head.
- Leaks: after 120 calls with the garbage collector off, file descriptors 4 -> 4, threads 1 -> 1, no `ResourceWarning`, no unraisable error.
- TLS records (`probes/p_tls_raw.py`): one encrypted record that arrives byte by byte stops at 1.00 s; the same reply in larger pieces is returned at 0.41 s.
- The clock is `monotonic`. There is no retry and no new reason code.

## C4: corrected

- The six sentences are gone. Each new sentence names the two marks and is true at `ResponsesRoute.document()`, `with_model` and `_verified` (`src/smi_campaigns/responses/__init__.py`).
- I searched `docs` and `src` for other sentences about the verified contract and the deadline. None became false.
- ADR 0008 keeps its status and its decision; one sentence changed. In `src/smi_campaigns/interpretation/AGENTS.md` only the sentence of M2-C7 changed.
- The new sentences do not have the four words of AC10. `tools/docs_freshness.py` and `tools/check_docs.py` exit 0.

## C3

No change was made for it.

## Tests

| Regression | Result with the fix reverted |
| --- | --- |
| C1, `test_ac2_each_model_reference_is_read_one_time` | 2 of 2 fail: `(2, 2) == (1, 1)` |
| C2 with TLS, the seven new `SLOW` entries | 7 of 7 fail (more than 5.5 s against the limit 2.5 s) |
| C2 with the database | I ran three of the seven new entries (status line, 429, trailer): 3 of 3 fail |
| C4, `test_m2_docs.py` and `test_m2_documents.py` | 9 of 9 new cases fail |

- `test_e68_the_deadline_applies_to_the_request_with_tls` and the three older `SLOW` entries pass on the base. That is correct: they pin installed behaviour, and the docstring of the first one says so.
- No existing test line changed outside the four M2 test files. One assertion line changed: `tests/test_m2_docs.py:92` now joins white space before the search. It is stricter, not weaker. The other removed lines are two imports and two ends of parameter lists.

Runs at the head: `test_m2_transport.py` 47 passed (managed run `validator-20261229213454-67290`); `test_m2_configuration.py`, `test_criteria_interpretation.py`, `test_ranked_recommendations.py`, `test_pilot_configuration.py` and `test_s29_configuration.py` 521 passed (`validator-20261229213840-95468`); `test_m2_docs.py`, `test_discovery_display.py`, `test_s20_client_display.py`, `test_s22_docs.py`, `test_s23_engagement_docs.py` and `test_s24_docs.py` passed. `ruff` on `src` and the four M2 test files, and `mypy` on the two changed packages, pass.

Two failures come from the managed checkout, not from the change:
- `test_m2_documents.py::test_e58_…`: `.env.example` is skip-worktree and absent in this tree (20 others pass).
- `test_s29_docs.py::test_e232_…`: `tools/node_modules` (Acorn) is not installed here (17 others pass).

## Observations (not findings)

1. **Possible flaky limit.** `test_e68_the_deadline_applies_to_the_full_reply` starts its clock before `attempt`, so the database setup is inside the 3.5 s limit. The normal time is 2.8 s, and the first case took 3.26 s here. A setup of more than 1.5 s fails a correct transport. The limit and the clock position are older than this correction, but seven more cases now use them. I saw no failure. Wrong code takes more than 5.5 s, so it cannot pass. Non-binding: use the limit 5 s. The TLS cases have no database setup and a margin of about 1 s.
2. **The clock starts before the connect, as installed.** With a limit of 1 s, a handshake of 0.7 s and then a reply that needs 0.41 s, base and head raise `TimeoutError` at 1.00 s (`probes/p_clock_*.txt`). The amendment in AC11 says that the limit covers the time from the first byte that is sent. I do not count this: AC3 says that the deadline does not change, M2-C8 puts the connect phase outside M2, and `execute_request` measures the full call too. The docstring "the limit starts at the first byte that is sent" of the TLS request test, and the amendment, are not exact about this. The coordinator can correct the wording.

## Limits of this check

- I did not run the full suite, `test_operator_commands.py` or the other reached tests of the contract. An attempt with `pytest -n 4` stopped before any test, because the validator database role has no CREATEDB.
- My C1 probe, the reverted C1 test and the document and display test files ran outside the managed wrapper. `readiness` with no database reference tries the default local address (127.0.0.1), for reads only. No write was made.
- `git archive` put a copy of the tracked `.env.example` into `scratch/`. I deleted the copy and did not open it.
- No host outside 127.0.0.1 was contacted. The source tree is unchanged.
