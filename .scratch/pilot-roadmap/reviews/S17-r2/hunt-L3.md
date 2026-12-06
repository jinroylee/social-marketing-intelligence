## S17-R2-L3-1

- Class: composition-order (remaining response-cap instance of accepted S17-R1-C5).
- Severity: MAJOR.
- Location: `src/smi_knowledge/graph/pages.py:423` (oversize accumulation), `:449` and `:587` (uncapped result); accompanying false cap guarantee at `docs/knowledge.md:437` and `docs/local-review.md:497`.
- Expected: contract AC9 and binding S17-R1-C5 require every seed-page HTTP response to fit 1,048,576 bytes and answer HTTP 200 at every allowed byte limit. AC7/G07 requires oversized items to be omitted while other items are returned. The response envelope and its ID lists must compose within that cap.
- Actual: `omitted_oversize` grows independently of the item-byte budget and is not one of the lists `_result` caps. A legal seed page with one 785,362-byte item and 4,000 omitted IDs is already 1,056,433 bytes before its HTTP envelope. The actual route returns HTTP 500 `response_too_large`, losing the usable page.
- Input classification: real public-producer input, without SQL tampering or owner stubs. The probe uses `ObservationDraft`/`EvidenceStore.save`, `CanonicalWriter.apply`, `IngestedEvidence.select_run` and `KnowledgePublications.publish`; all stored rows are produced by those owners. Four observations each have 1,000 account subjects with one field per subject (within the documented support bound). Their admitted observation coverage has an 800,000-character `scope` string; `_support` copies that shared metadata into each projected node, making those 4,000 nodes oversized without a multi-gigabyte stored fixture. A fifth observation has one content subject with a 784,000-character caption. `GraphScope(member_limit=5, entity_limit=1)` and `GraphPageBounds(byte_limit=786432)` are valid. No source, provider or network acquisition runs.
- New evidence relative to decided C5: the repaired repeated/unavailable lists are empty here. This exercises the distinct, still-uncapped `omitted_oversize` list together with a permitted near-cap item through the actual HTTP route. The earlier repeated-list fixture and E62 do not exercise this combination.
- All instances found: the shared seed implementation for ordinal 0 and continued ordinals accumulates the uncapped list at `:423–425`, passes it at `:449`, and emits it at `:587`. Branch omission lists also use that serializer, but their node/relationship bounds constrain their size; this reproduction requires the seed path. The two documentation guarantees above make the same incorrect assumption that the capped repeated/unavailable lists exhaust the non-item response data.

Reproduction artifact: `L3-cap-probe.py::test_uncapped_omitted_ids`; full literal test output: `L3-cap-probe.log`. Run from SOURCE:

```sh
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- python -B -m pytest -c pyproject.toml -q -s -p no:cacheprovider --basetemp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L3-pytest-tmp /Users/makinarocks/smi-h2/outputs/review/6596588886a44f418fc28caa3d6d3599/dispatches/S17-r2-review/L3-cap-probe.py
```

Literal output (managed run `review-20261206221646-63171`):

```text
published group=0 subjects=1000
published group=1 subjects=1000
published group=2 subjects=1000
published group=3 subjects=1000
published group=4 subjects=1
owner status=ok nodes=1 omitted=4000 item_bytes=785362 page_bytes=1056433
HTTP status=500 bytes=360 error=response_too_large
E       AssertionError: AC9 every page response must stay within cap and answer HTTP 200
E       assert 500 == 200
1 failed, 1 warning in 17.55s
```
