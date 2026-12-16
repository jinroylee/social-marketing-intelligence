# S15-R3-L4 hunt: contracts and drift

SRC HEAD `158498aa2c6cfebb90b416acd2b9688802bb00f5`. Two candidates. PROBES = `/Users/makinarocks/smi-h2/outputs/review/34275e8a0c214b2a94772f05c4576b0d/dispatches/S15-r3-cont/l4-probes`.

## S15-R3-L4-1: a conflict action that finds the conversation gone does not clear the thread

- Class: registry-drift (the `CLEARING` states and reasons have one consumer that ignores them). Regression of the round 2 correction.
- Severity (proposed): MAJOR. A reachable path that AC13 covers gives the wrong result. The next timed CR2 revalidation corrects it (15 s in the probe).
- File: `src/smi_review/static/client/conversations.mjs:223` (`readStoredDraft`).
- Expected:
  - Contract AC13: "When a CR2 read or a command of an open screen returns `conversation_deleted`, `conversation_expired`, `conversation_not_found` or a CR2 `state` `deleted` or `expired`, the screen clears the thread (log, composer and sources) and shows the catalog text of that state."
  - Constraint S15-G32: an old tab clears a deleted thread at its next read or command.
  - `docs/local-review.md` (Conversation screen): "When a read or a command finds the conversation deleted, expired or not found, the screen clears the thread and shows the catalog text of that state."
- Actual: `readStoredDraft` does not look at `data.state` or the error reason. A body with `draft` null, or an error, becomes `logFailed`. The questions of the gone conversation, the box text and both conflict actions stay. No text says that the conversation is gone.
- REAL: tab A shows a draft conflict. Tab B deletes the conversation (CC6), or its retention ends. The person in A selects "Keep my text" or "Load the stored draft".
- Reproduction: `node PROBES/clear.mjs`. The transport is a stub: it gives the CR2 bodies of AC8 and AC9. Output:

```
{"end":"deleted","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"deleted","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"expired","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"expired","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"conversation_not_found","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
{"end":"conversation_not_found","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":3}}
```

- Control, the client before round 2 (`86a5c8de`): `node PROBES/clear-before-r2.mjs`. It clears at once in 6 of 6 cases:

```
{"end":"deleted","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"deleted","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"deleted","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"expired","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"expired","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"expired","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"conversation_not_found","action":"keep","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
{"end":"conversation_not_found","action":"load","before":{"state":null,"box":"Mine","conflict":true,"turnsShown":1,"cr2":1},"after":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2},"after_next_revalidation":{"state":"notFound","box":null,"conflict":false,"turnsShown":0,"cr2":2}}
```

- Instances: both conflict actions (proved). The CR2 read that a waiting save starts after a receipt uses the same function (`readLog` with `read`, `conversations.mjs:174`); this one is by reading only.
- Baseline `0c17ac1c`: the screen does not exist there, so the defect does not exist there.

## S15-R3-L4-2: the answer reason `cost_scope_not_found` has no catalog text

- Class: registry-drift (emitter against consumer). MINOR.
- File: consumer `src/smi_review/static/client/catalogs.mjs` (`CONVERSATION_ANSWER_REASON_TEXT`, 27 codes). Emitter `src/smi_costs/store.py:188`, through `execute_request` (`src/smi_campaigns/responses/__init__.py:140`) and `src/smi_assistant/store.py:156`, which stores the code as the `blocked` reason.
- Expected: contract row E38: "real owner output of every ... answer reason ...: catalog text at each leaf". AC13: `answer.reason` is a code leaf "with catalog text and a fallback". The fallback is for an unknown code (E35), but this code is an installed one.
- Actual: the screen shows "Reason: Unknown value" (KO "사유: 알 수 없는 값"). The near code `cost_control_missing` has its text. The person cannot see that the cost scope is not configured.
- REAL: the operator configures the model route, but did not run `configure-cost-scope` yet. `docs/user-guide.md:1126` describes this state ("Before setup, readiness reports `cost_scope_missing`"). A marketer then asks a question that has published support.
- Reproduction, owner (real PostgreSQL, through `dbtest_lock.sh --managed review`, run `review-20261216130648-39838`): `pytest PROBES/test_l4_probe.py`, 2 passed. Output:

```
PROBE {"case": "no cost scope", "state": "unavailable", "status": "blocked", "reason": "cost_scope_not_found"}
```

- Reproduction, screen: `node PROBES/codes.mjs`. Output (reason lines):

```
{"probe":"reason","locale":"en","reason":"cost_scope_not_found","lines":[["context_byte_limit","Reason: The context byte limit was reached"],["cost_scope_not_found","Reason: Unknown value"]]}
{"probe":"reason","locale":"en","reason":"cost_control_missing","lines":[["context_byte_limit","Reason: The context byte limit was reached"],["cost_control_missing","Reason: No cost control is configured for the model route."]]}
{"probe":"reason","locale":"ko","reason":"cost_scope_not_found","lines":[["context_byte_limit","사유: 맥락 바이트 한도에 도달함"],["cost_scope_not_found","사유: 알 수 없는 값"]]}
{"probe":"reason","locale":"ko","reason":"cost_control_missing","lines":[["context_byte_limit","사유: 맥락 바이트 한도에 도달함"],["cost_control_missing","사유: 모델 경로에 구성된 비용 통제가 없습니다."]]}
```

- Instances: `cost_scope_not_found` (proved). `cost_measurement_conflict` (`src/smi_costs/admission.py:172`) is also absent from the map; it needs a final reconciliation with other units while the call runs, and it is by reading only.
- Baseline: the owner stores the same code there, but the retired page printed the raw code. The missing text is new in this change.

## Considered and not reported

- A CC2 exact replay always gives `state: "accepted"`, also for a `complete` or `cancelled` turn; the CC3 and CC4 replays give the current state. The same DB run shows it:
  `PROBE {"case": "cancelled", "cr2_state": "cancelled", "cc2_replay": {"status": "duplicate", ..., "state": "accepted"}, "cc3": [409, "conversation_turn_cancelled"]}`.
  Not a finding: `docs/local-review.md:100` says that a replay "returns the original receipt", and the catalog text says "This is the original result". On the screen the only effect is a refused CC3 with the correct text ("A person stopped this turn. It gets no answer.").
- `docs/knowledge.md:397` says "0 to 16,384 item bytes", and the send bound counts 34 more bytes for a turn with no answer. Lines 415 to 417 of the same document state the rule correctly.
- No test names the rows E112 to E118. Tests for their behaviour exist under other titles (checked by reading). This is traceability only.

## Probes run

1. `git rev-parse HEAD` and `git status --short`: the correct commit, clean.
2. `node tests/client/composer-check.mjs` (default budget): exit 0, 665,482 states, `"violations":{}`.
3. `PROBES/clear.mjs` at HEAD (6 cases) and `PROBES/clear-before-r2.mjs` at `86a5c8de` (6 cases): finding 1 and its control.
4. `PROBES/test_l4_probe.py` (PostgreSQL, 2 tests): the CC2 replay state, and the answer reason with no cost scope.
5. `PROBES/codes.mjs`: the reason text on the screen in EN and KO, and the resend of a cancelled turn.
6. `PROBES/parity.mjs`: 285 EN and 285 KO `conversation.*` keys, equal placeholders. The only equal text is `missing.field` (`{field}: {state}`). I read both languages side by side and found no difference in meaning.
7. `AGENTS.md`/`CLAUDE.md` pairs: every tracked `AGENTS.md` has the correct symlink.
8. Installed tables: 97 distinct `CREATE TABLE` names in `src`, and `docs/data-model.md` says 97.
9. By reading: `K1_REASONS` (22) against the catalog, docs and contract; turn, draft, conversation, disposition, question and receipt codes against the client maps and the `schema.sql` CHECKs; missing-information fields and states of the adapters against `CONVERSATION_SOURCE_FIELD_TEXT` (with `tiktok_oembed`); ERD columns against `schema.sql`; the eight operator commands; configuration ranges; the 34-byte reserve in `model.py`, `store.py` and docs; AR3 reads against AC13; draft versions and texts in CC2 and CC5 against AC14 and E112 to E118.

## Not checked

- Finding 1 in a real browser against a real server (the transport was a stub).
- The full suite and the Node test files: not run by me. I did not open the staged check record or the full-suite log.
- The `RESEARCH_*` limitation, limit and answer-status maps against their emitters: not traced code by code.
