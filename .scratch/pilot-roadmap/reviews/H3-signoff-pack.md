H3 SIGN-OFF PACK (docs freshness + registries) — product-owner decision needed
1. Loop: 6 review rounds, 28 accepted findings, all fixed except 2 known issues you deferred on 2026-11-24 (H3-R6-C1 plugin rejects `obj?.class`/`obj?.function`; H3-R6-C2 method/accessor/shorthand keys not counted as AC12 literals). Both synthetic; real client files clean. File: reviews/H3-known-issues.md.
2. Final head: integration 2a87ad2 (report head 51164c8). Product tests: 761 H3 tests; full suite 4098 passed; holdout 835/835; shared check record valid (record e1995b0) with only the 19 expected guard diagnostics.
3. Method change you ordered: client JavaScript is read by the locked Acorn 8.15.0 parser (tests/h3_js_scan.mjs; constraints 48, 49).
4. PROTECTED paths changed (need your exact approval), 17:
   AGENTS.md: src/smi_campaigns/interpretation, src/smi_costs, src/smi_ingestion, src/smi_knowledge/queries, src/smi_monitoring/{polling,recent,semantic}, src/smi_review/{api,configuration,static/client}, tools
   tools/: check_docs.py, docs_freshness.py (new), docs_freshness_allowlist.toml (new), generate_client_registry.py (new), h1/git_inputs.py, registry_literal_exceptions.toml (new)
5. Plus the two helper lines you approved earlier: tests/client/http-integration.mjs:10 and tests/client/task-coverage.mjs:10 (manifest binds the whole after-file; they differ from base only at line 10).
6. Approval request: branch approval/H3-signoff-2026-11-24, commit e827bc537e3e4ba02334238cacc75f26ef84232b (one file tools/check_approvals.json, parent 2a87ad2), manifest SHA-256 302c3e028c53cab580020f6c9f256138669547ecb3099ede051c1c1a8e52f2be. I checked hashes and modes of all 19 paths against the Git objects; the Implementor's synthetic guard run gave exit 1 without it, 0 with it, 1 after revoke.
7. To approve, add this object to "approvals" in /Users/makinarocks/workspace/personal/social-marketing-intelligence/.git/h1-trust/context.json (keep the H1, H2, S19 entries):
   {"approval_commit": "e827bc537e3e4ba02334238cacc75f26ef84232b", "manifest_sha256": "302c3e028c53cab580020f6c9f256138669547ecb3099ede051c1c1a8e52f2be", "decision_id": "H3-signoff-2026-11-24"}
8. After that (or when you tell me to) the Implementor runs the green record `H3-final`; your "approved" closes H3. Nothing is pushed.
9. Also pending from earlier tickets: protected-change requests in harness/retro/protected-change-requests.md (H1 4, H2 6, S19 4, H3 4).
