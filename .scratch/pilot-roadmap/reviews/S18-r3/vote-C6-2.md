REAL — MAJOR — own_repro=true
Head: 560e3546009ce1631f95d864cb803bcaa43f0309 (product equal to 3ee52161); branch: detached HEAD.
Requirement: S18 contract AC5 R9 says withhold after F11 “clears every governed value at once”; R1/S18-R2-C2 permits retaining only open branch-root values.
Code: src/smi_review/static/client/graph.mjs:363-364 registers every text closure; :823 captures a non-root entity value; :838 captures relationships/endpoints; :1061 calls every retained closure on locale change. The array is never cleared.
Independent reproduction: node OUT/probe-C6-2/repro.mjs (full output: OUT/probe-C6-2/repro.log).
Literal output:
Before withdrawal: non-root=true; connected=true; text="n@A, Platform: test; Namespace: public; Kind: Account; Native ID: n"
After withdrawal: reason=withheld; connected=false; rows=0
After locale switch: reason=withheld; connected=false; restored="n@A, 플랫폼: test; 네임스페이스: public; 종류: 계정; 원본 ID: n"; rows=0
The probe empties the detached name before changing locale, so the restored string demonstrates a retained governed-value closure, not merely old DOM text. n is not an open branch root.
The input and event path are real: tracked graph model fixture, Expand, a withheld freshness replay, and locale change, using the real client modules. The DOM shim limits browser/performance claims, but closure retention is independent of rendering.
This is a covered R9 failure on an ordinary path; no browser-visible exposure or measured browser performance failure is claimed. MAJOR follows the wrong-result-on-covered-reachable-input rule.
{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MAJOR","own_repro":true}
