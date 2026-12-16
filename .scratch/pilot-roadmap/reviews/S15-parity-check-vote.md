# S15 parity check: Validator vote

Step 0: `pwd` = `/Users/makinarocks/smi-h2/sources/validator/c67906ac03814c2f91853885cabd82c8/tree`; HEAD = `c5e1fa16432628bfa47177ccfffe6529a612458f`; `git branch --show-current` = empty (detached HEAD).
Scope: `git diff 0c17ac1c 0844f71a -- src tests docs`.

Counts: BLOCKER 0, MAJOR 1, MINOR 4.

## P1 - MAJOR - The answer no longer names its findings (AC15, E54 "finding fields"). New in S15.

**Base.** `answer_views.py:40-41` shows each finding as `<h3>LABEL · KIND</h3>`. LABEL is the assertion field, the interpretation predicate or the metric definition (`finding['detail']`).
**Now.** `src/smi_review/conversation_reads.py:58` (`FINDING_KEYS`) has no label key, and `_governed` cuts each finding to these keys. CR3, CR4, the display schema (`catalogs.mjs`, `RESEARCH_DISPLAY.evidence.fields.findings`) and `renderAnswer` (`workspace.mjs:188-232`) have no label.

**Reproduction** (`scripts/test_parity_probe2.py`, `logs/probe2-full.log`): a real answer that selects four metrics.

| Retired page label | Value | What CR4 and the EN display text give |
| --- | --- | --- |
| `tiktok.web.views.v1` | 13100 | Kind: Metric; Value: 13100 |
| `tiktok.web.shares.v1` | 0 | Kind: Metric; Value: 0 |
| `tiktok.web.comments.v1` | 1 | Kind: Metric; Value: 1 |
| `tiktok.web.likes.v1` | 94 | Kind: Metric; Value: 94 |

The four findings have the same observation, publication, capture time and freshness. Only the support ID and the number are different. The words "views" and "likes" are not in the body or in the shown text. The final assertion of the probe fails for this reason ("4 findings have no name in CR4"). `scripts/test_parity_probe.py` gives the same result for two assertions of one account: `display_name` = "Aster" and `brand_claim` = "Aster" show as two equal findings.

**Effect.** The marketer cannot know what a number or a short text means. This is the main content of the answer.
**Workaround.** The linked page `/knowledge/results/{id}` shows the label beside the support ID. The person must compare UUIDs by hand.
**Contract.** AC15 and E54 need a place or a drop decision for the finding fields. I found no decision that drops the label. The projection definition (contract line 59) does not exclude it. It says that `findings` has the exact support IDs and the governed values of `KnowledgeAssistant.read`.
**Test gap.** `tests/test_conversation_parity.py` (E54) compares `kind`, `value`, `observation_id`, `captured_at`, `source_as_of` and `freshness`. It does not compare the label, so it passes.
**Related, pre-existing.** S14 AR5 uses the same key list (`research_reads.py`). It is outside this ticket.

Correction instruction:
- Behaviour: each finding of CR3 and CR4 gives its label (assertion field, interpretation predicate or metric definition), and the two answer views show it. It stays inside the governed read. The reply budget and the text cut also apply to it.
- Regression test first: in E54 use one observation with at least two metrics. Expected: each finding has the label of `finding['detail']` from the owner read, and the EN and KO display texts have it. A missing label must fail the test.
- Scope limit: no change to the owner read, the selection or the result page. The key name and the label text are free (not binding).

## P2 - MINOR - Fixed notes of the retired pages have no place and no drop decision (AC15, E53, E54). New in S15.

| Base line | Missing fact | State now |
| --- | --- | --- |
| `answer_views.py:21` | Budget note: 5,000 inspections, at most 20 members, 100 exact facts, 30 days | Not on the screen. Only the `DROPPED` map of the parity test drops it. E53 names a drop decision only for the `text` filter. The values are in `docs/local-review.md:431`. |
| `answer_views.py:17` | The 4,000-byte limit, visible before the person types | The label is "Your question". The limit shows only after the text is too long (`conversation.composer.tooLong`). |
| `answer_views.py:29` | "Reopening never reissues the model call" | The `interrupted` text is "Preparation stopped before the end". It gives no such note and no next step. |
| `enrichment_views.py:14` | No-gap note: a model, configuration or accounting failure needs its own recovery | The screen shows the gap as "None". The answer reason text names the cause, but not the recovery. |

The base assertions on the budget numbers in `tests/test_assistant.py` (base lines 165-167) went away with the form. The contract permits the change of that test, but no other test now checks that the person sees these limits.

## P3 - MINOR - The token usage of an answer is not shown (AC15, E54 "usage"). New in S15.

**Base.** `answer_views.py:43` shows `answer['usage']`, for example input 100, output 40, total 140, cached 20, reasoning 12.
**Now.** No K1 field has it. The comment at `workspace.mjs:216` and the E54 test say that the cost page has the usage. The real cost page of the operation gives only the weighted total (`units` 175, `amount` 0.175). It has none of the token counts (`logs/probe2-full.log`, "cost page").
No decision drops the token counts. The parity test checks only that the link text exists.

## P4 - MINOR - The words of a private question are readable by another person through the result page. The page is pre-existing; the private thread is new.

S15-G6 makes the answer of a thread private: for another human CR4 gives 404. The same question words stay in the `Filters` line of `GET /knowledge/results/{query_result_id}` (`query_views.py:50`), which has no requester check.

**Reproduction** (`scripts/test_parity_probe.py`, `logs/probe.log`): person A sends "Jiyeon rash after cushion". With person B as the actor, CR4 is 404, and the result page is 200 and has the words `jiyeon` and `rash`.

**Limits.** B must know the result UUID. No list that I opened (`/costs`, `/knowledge/search`, `/knowledge/graph`, `/knowledge/publications`) names it. `/inbox` answered 503 in this fixture, so I did not check it. By code reading only, the agent tool `knowledge.read` opens the same saved result and also has no requester check (`tools/__init__.py:222-223`).
**Contract.** S15-G6 names only the single-answer page, so this does not break a row. Whether the result page must follow the same rule is a PRODUCT DECISION.
After deletion the words are gone from this page (E79 passes). Before the next command or CLI run, an expired conversation still shows them there. That is the known limit S15-Q5, so I do not count it.

## P5 - MINOR - A second person who reads an old answer sees a wrong "unavailable" message. New in S15.

**Base.** `app.py:310` shows the follow-up block only when the requester is the current person.
**Now.** `openAnswer` (`conversations.mjs`) always reads AR3. For a second human, CR4 is 200, but AR3 is 503 `configuration_required` with the reason `answer_requester_required` (reproduced in `logs/probe2-full.log`). By code reading, the screen then shows "The follow-up status cannot be shown now." The state is permanent and correct for this person, so "now" is wrong. No data is shown.

## Checks with no finding

**Secrecy and access**
- The K1 projection has no credential, path, rate or route value. It gives the seven configuration keys of the contract.
- Findings are only in a governed read. Every other reply has `findings` `[]`.
- CR1, CR3 and CR4 of an expired conversation changed no row (probe). The focused tests also cover CR2.
- Deletion and expiry remove the question words from the answer and query rows (E79 passes).
- The 1 MiB reply rule: the reply budget tests pass, and each K1 route registers through `reply.read` or `reply.command`.
- Agent tools: the change touches no file in `src/smi_review/tools`. No tool writes a conversation. `proposal.approve` is human-only, and `enrichment.submit` needs a saved approval.
- Context port: at most 10 items and 16,384 item bytes, with one canonical encoding for size and digest. Without context, the request document is built as before.

**Existing tests**
- I read each changed line of the 13 changed pre-S15 test files. The changes are in the contract Risk flags or rule S15-Q10. I found no other weaker or empty assertion.
- Each retired page has a parity test: E53 for the form and E54 for the answer page. P1, P2 and P3 show what these tests do not check.

## What I ran
- Two probe files through the managed wrapper. The first: 3 passed. The second: 1 passed, 1 failed; the failure is the intended assertion of P1. Two earlier runs of the second file passed but gave an empty answer, so I do not use them as evidence.
- Focused tests (parity, retirement, reply budget, reads, retention, journeys, command order, agent tools): 99 passed (`logs/focused.log`).
- Not run: the full suite, the Node client tests, a browser and a live provider.
