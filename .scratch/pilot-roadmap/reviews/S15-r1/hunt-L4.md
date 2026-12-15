# L4 — contracts and drift

Review range: `0c17ac1c4cef7995c941dc4943cdbb42b757868c..0c57794b7de2189861dfd3aaf2c3a28e1443f584`; activated source HEAD `ad5dd2d9168dff3f1cd5dd7cdae7e17542cbc51b`.

## S15-R1-L4-1

- Class: `doc-drift` (C4.1, C4.2, C4.5).
- Severity: MINOR.
- Locations and all instances: `docs/development.md:448`; `src/smi_assistant/conversations/store.py:219` (public `expire` docstring). Both claim the limit bounds each returned count. Implementation: `src/smi_assistant/conversations/store.py:236`, `:255`, `:260`, `:268`.
- Expected: contract AC10 distinguishes at most N conversations, N remaining drafts and N **orphan** answers. Its `answers` return value includes the answers of removed conversations as well as orphan answers. AC17 and catalog C4 require the operational documentation to agree with that behavior.
- Actual: the operator guide says “`--limit N` (1–10,000) bounds each of the three counts,” and the owner docstring says “bounds each count.” One expired conversation with two answered turns yields `answers: 2` at `limit=1`. The implementation correctly removes both questions atomically with their conversation; the documented bound is false. An operator cannot use the advertised answer-count bound to constrain this work.
- Input classification: real. A user can create and answer two ordinary turns in one thread. SQL only moves the stored expiry date into the past, representing elapsed retention; there is no forged stored shape or unsupported caller.
- Reproduction: `probes-L4/test_contract_drift.py::test_expiry_answer_count` creates and prepares two turns through K1, moves expiry, then calls the public owner `expire(limit=1)`. The managed command below ran both probes. Literal output:

```text
EXPIRY limit=1 result={'conversations': 1, 'drafts': 0, 'answers': 2}
```

- Baseline/decision status: the method and the quoted operator-guide sentence are new in this range. This mismatch is not on `S15-decided.md`; it does not challenge the decided deletion/expiry behavior.

## S15-R1-L4-2

- Class: `doc-drift` (C4.1, C4.3).
- Severity: MINOR.
- Locations and all direct instances: `docs/adr/0024-governed-literal-retrieval.md:35` with its `logical runs` item at `:37`. The new conflicting behavior is implemented at `src/smi_knowledge/queries/store.py:186`–`:187`, called by `src/smi_assistant/store.py:171`.
- Expected: S15-G2 and contract AC10 require deletion and expiry to blank the question words of the saved query. Catalog C4 requires durable docs to state current behavior; repository `AGENTS.md` also requires documentation aligned with changes to persistence and module interfaces. The accepted retrieval ADR needs the S15 exception to its immutability statement, as `docs/knowledge.md:334` and `src/smi_knowledge/queries/AGENTS.md:3` now have.
- Actual: the accepted ADR still says “The immutable query scope pins these items” and lists logical runs without an exception. S15 intentionally changes the saved query's `logical_terms` after CC6. The unchanged query membership/reference does not make the scope's logical runs immutable.
- Input classification: real. A normal question and confirmed deletion through K1, with public `KnowledgeAssistant.read` before and after; no stored-value tamper and no model/provider call are needed.
- Reproduction: `probes-L4/test_contract_drift.py::test_saved_scope_immutability`. Literal output:

```text
SCOPE before={'text': '', 'logical_terms': ['after', 'cushion', 'jiyeon', 'rash']}
DELETE status='deleted'
SCOPE after={'text': '', 'logical_terms': []}
```

- Baseline/decision status: the ADR sentence is also present at the base commit. It became inaccurate when this range introduced question-word removal. `S15-decided.md` decides removal, but does not decide leaving this ADR inconsistent. This finding requests the documented exception, not a change to removal.

## Probe command and verification limits

After the lead allocated the DB slot, this command ran with the required managed wrapper (run ID `review-20261215170515-71997`):

```bash
/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- env PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:tests uv run --locked pytest -p no:cacheprovider -p conftest -s -q --basetemp=/Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L4/pytest-tmp-2 /Users/makinarocks/smi-h2/outputs/review/c8712ee104a64f9db92f61ca3461c9fc/dispatches/S15-r1-review/probes-L4/test_contract_drift.py
```

```text
2 passed, 2 warnings in 1.53s
```

The warnings were the disabled cache plugin's unknown `cache_dir` option and an unregistered `clock_sensitive` mark from the imported fixture module. No live provider calls or full-suite rerun occurred.

Additional probes:

- `probes-L4/registry_probe.py` used `git grep` separately for all 210 relevant owner/client code literals; the complete grep evidence is `probes-L4/literal-grep.txt`. Literal comparison output is `probes-L4/registry-output.txt`: 22 K1 reasons, 8 turn states, 3 conversation states, 3 draft states, 3 dispositions and 2 question states each have an empty symmetric difference between the owner and client maps.
- `env PYTHONDONTWRITEBYTECODE=1 python3 tools/check_docs.py` printed `Documentation links, physical ERD coverage and instruction symlinks passed.` and `Documentation freshness passed.` The initial `uv run --locked` attempt could not create the source-tree `.venv` (permission denied); the standard-library script was then executed directly. The structural docs check does not check the two semantic statements above.
- Read the staged check record and full-suite result. The known guard result and the earlier fixed client-literal failure are not findings. No claim is made that the full suite ran at the reviewed product head, or that every display leaf was dynamically exercised by these focused probes.
- `git status --short` remained empty. No source files were changed.
