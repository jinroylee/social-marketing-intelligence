REAL — MAJOR — own_repro=true

Evidence:
- Activated at `/Users/makinarocks/smi-h2/sources/review/1989800833cc4a98ab2d28b78a8e5e5e/tree`; HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; branch output empty.
- S18 contract P31 retains `graph.list.seed` as the heading for seed rows; P71 moves reached entities into the list, and P42 retains “Filters select matches; immediate neighbors retain their own identities and may have other kinds or namespaces.”
- `src/smi_review/static/client/graph.mjs:788` combines all visible entities and relationships; `:806` places the Entity matches H3 over every one of those rows. Entity row names at `:825` have no seed/reached state.
- Independent command: `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-vparity/probe-C7-1/probe.mjs` (exit 0).
- Literal output:
```text
en: seed=["B","A"]; after Expand entities=["B","n","m","A"]; reached=["m","n"]; relationships=2
en: list H3=["Entity matches"]; reached row names=["m@A, Platform: test; Namespace: public; Kind: Account; Native ID: m","n@A, Platform: test; Namespace: public; Kind: Account; Native ID: n"]
ko: seed=["B","A"]; after Expand entities=["B","n","m","A"]; reached=["m","n"]; relationships=2
ko: list H3=["엔티티 일치 항목"]; reached row names=["m@A, 플랫폼: test; 네임스페이스: public; 종류: 계정; 원본 ID: m","n@A, 플랫폼: test; 네임스페이스: public; 종류: 계정; 원본 ID: n"]
```
- Reachability is the documented `docs/user-guide.md:1048` Expand path, exercised through the tracked screen harness. The owner distinguishes `_seed` matches (`pages.py:434`) from `_branch` traversal members (`:506–521`), so a reached node need not match the original search. This is ordinary traversal, not a malformed or synthetic-only input.
- The wrong classification affects the EN and KO list after any expansion introducing a non-seed entity, including relationship rows under the same heading; paginating the combined rows retains it.

{"candidate":"C7","voter":"claude-1","vote":"REAL","severity":"MAJOR","own_repro":true}
