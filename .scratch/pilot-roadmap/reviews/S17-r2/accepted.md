# S17 round 2 accepted findings (reviews/S17-r2/)

Tally: `python3 tools/tally.py reviews/S17-r2` (2 Claude votes and 1 Validator vote for each candidate). Answerer decision of this round: answers/S17-r2-ans-decisions.md (card in reviews/S17-r2-cards.md). Binding line: reviews/S17-constraints.md (S17-R2-C1). Round 2 sends only MAJOR and BLOCKER findings to the Implementor (harness v2.1 4.2); an accepted MINOR becomes a known issue.

| ID | Tally | Tally severity | Validator severity | Result |
|---|---|---|---|---|
| C1 | ACCEPT (Answerer decided) | MINOR | MAJOR (SPREAD of 1 level) | fix; decided (a) |
| C2 | ACCEPT | MINOR | MINOR | known issue S17-R2-C2 (no fix in round 2) |

## C1 — seed `omitted_oversize` has no cap (reviews/S17-r2/candidates.md C1)
Answerer decision S17-R2-C1 (binding). RULE: On a seed page, cap `omitted_oversize` like `repeated_entity_ids` and `unavailable_ids`, with a count field and a "truncated" flag. Also give the three lists one shared ID budget for each page, so that the page response is always at most 1,048,576 bytes and the route answers HTTP 200. Fill the budget in a fixed, documented order, and document the cap and the flag.
Reproduction: public writers store 8 observations of 500 content/author pairs with coverage of 800,000 characters, plus one older near-cap observation (784,000 characters). `search(GraphScope(member_limit=9, entity_limit=1, kinds=('content',)))`, then a seed page and the GET route: 4,000 omitted IDs, 1,056,783 bytes, HTTP 500 `response_too_large`, also at the default `byte_limit`.
**CORRECTION INSTRUCTION C1 (Validator)**
- Behaviour (binding: AC9, S17-R1-C5): every seed page response, at every `byte_limit` from 4,096 to 786,432, answers HTTP 200 with `len(raw) <= 1_048_576`; oversize items are still not returned and the other items are still returned; consistent with the rule.
- Cap `omitted_oversize` (the first N of the sorted list) and add `list_truncation.omitted_oversize = {"count": <full number>, "truncated": <count > N>}`; consistent with the rule. Choose N so that the worst seed page fits; superseded: the Answerer rule sets one shared ID budget for the three lists, filled in a fixed documented order (the rule replaces the separate N for each list).
- Non-binding: keep `result_statement.evidence.omitted_oversize` as the full count; consistent with the rule.
- Put the cap in `_result` (`src/smi_knowledge/graph/pages.py`, with `_capped` and `ID_LIST_CAP` or a sibling constant); consistent with the rule.
- Docs and contract: fix the arithmetic sentence of the "ID-list cap" paragraph in `docs/knowledge.md`, the byte-rule sentence there and `docs/local-review.md:497`; amend contract AC2, AC7, AC8 and AC9 in a `chore(scratch)` commit; consistent with the rule.
- Test first, `test_r2_c1_seed_omitted_oversize_ids_fit_the_api_response_cap` in `tests/test_graph_pages.py`: the reproduction above must give status 200, `len(raw) <= 1_048_576`, `data.status == 'ok'`, the single `near` content node, the capped `omitted_oversize` list and its `list_truncation` entry with count 4000 and `truncated` true, at `byte_limit=786432` and at the default; plus a worst-case seed page (full repeated list, full omitted list, near-cap item) that fits; consistent with the rule.
- Scope: `pages.py` (`_seed`/`_result` and the constants), the two doc paragraphs, the contract rows and the new test; consistent with the rule. Do not change `api/codes.py`, `api/contracts.py` `MAX_BYTES`, `ITEM_CAP`, the byte-rule order (KL3), the client registry or branch traversal.

## C2 — stored query values still get past the fail-closed page contract (residual R1-C4)
Result: MINOR (all three votes; synthetic SQL-tamper input). It is a known issue (S17-R2-C2) and gets no fix in round 2. The three instances (a nested coverage count that is not a number, a wrong-typed known scope key, an unknown scope key that a seed page accepts) go to reviews/S17-known-issues.md at close.
