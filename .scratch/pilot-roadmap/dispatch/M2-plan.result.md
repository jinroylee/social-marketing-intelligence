DONE
M2 contract and plan notes written. Plan only: no product code, test or tools/ file changed. Not pushed.

- head SHA: d7c94fc977bed43993051a7537d55b405e390f54 (integration/pilot-roadmap-b, fast-forwarded to 07843819 first; clean worktree)
- contract: .scratch/pilot-roadmap/contracts/M2-contract.md (lane full: credential path, live-provider endpoint, protected files)
- plan notes: .scratch/pilot-roadmap/implementor/M2-plan-notes.md
- counts: 9 ACs, 50 edge-case rows, 14 questions
- files modified: the two files above. Outside the repository: a short overview at /Users/makinarocks/.claude/plans/cd6a8b91-fd73-4708-8b8f-008ddeea05ed-drafts/plan-for-review.md
- checks: small probes in a deleted scratch copy (endpoint form, docs check, client map tests). No database test, no full suite, no provider call.

Points to see before the gate
- LLM_MODEL has one valid value today, gpt-5.4-mini-2026-03-17. Another value stops the start (M2-Q3).
- LLM_API_KEY works today through credential_env. For the key, M2 changes only documents and one tool list.
- R1 needs a change of tools/docs_freshness_allowlist.toml: the docs check fails for an unused item (M2-Q13).
- No existing test changes. The three new error codes need EN and KO texts in two client namespaces, because two installed tests read the codes from the source.
- Eight files are also in the S28 contract: configuration/readiness.py, client catalogs.mjs, and docs development, user-guide, costs, source-integrations, local-review, architecture (M2-Q14).

Questions (my recommendation is in the brackets)
1. M2-Q1 How the product finds the variables. [The file names them: credential_env, model_env, endpoint_env; no built-in names]
2. M2-Q2 The file has contract.model and also model_env. [Refuse the start: incompatible_model_source]
3. M2-Q3 Which models LLM_MODEL can select. [Only the installed contract, today one model]
4. M2-Q4 An endpoint that is not OpenAI. [Permit it, keep the cost rule, show endpoint_default false in readiness]
5. M2-Q5 The form of LLM_ENDPOINT. [Full https address, last path segment "responses", at most 200 characters]
6. M2-Q6 OPENAI_API_KEY where a file names it, and test lines. [It continues to work; no test line changes]
7. M2-Q7 The two references in the simulated mode. [Refuse: incompatible_simulation]
8. M2-Q8 model_version and model_contract_version. [They stay in the file]
9. M2-Q9 A named variable that is absent or empty. [Stop the start, no default]
10. M2-Q10 When readiness shows the model and the endpoint. [Only with one of the two references]
11. M2-Q11 A record of the endpoint in each stored attempt. [No in this ticket; needed before a gateway is used with real data]
12. M2-Q12 The three names in .env.example. [Yes, three comment lines; needs permission for an append without a read]
13. M2-Q13 Approval of the allowlist and two AGENTS.md files (smi_review/configuration, smi_campaigns/responses). [Approve exactly these]
14. M2-Q14 Order with S28. [Start now with the files that S28 does not name; the shared files after the S28 merge]
