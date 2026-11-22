# H3 implementation-time confirmations — Answerer items

Context: the Implementor is implementing H3 against the final contract (.scratch/pilot-roadmap/contracts/H3-contract.md in the writer tree; the control copy /Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/contracts/H3-contract.md is the same text as of commit cd4f902). Two points need your confirmation; the Implementor proceeds with its stated reading meanwhile.

## K1 — four recent topic codes that the baseline builds by concatenation
The emission scan found four codes of the recent X set that the baseline creates by string concatenation at `src/smi_monitoring/recent/store.py:124` (`'invalid_monitoring_topic_' + field`): `invalid_monitoring_topic_cadence_minutes`, `invalid_monitoring_topic_window_minutes`, `invalid_monitoring_topic_max_records` and `invalid_monitoring_topic_retention_hours`. AC13 forbids a concatenation in a registered slot. The Implementor made them four registry constants, bound through a loop target named `code`, with the same emitted bytes, and lists them with their baseline site in Appendix A. The AC10 sentence about the field mapping names only the cost `text` helper.
Question: is the Appendix A entry (the codes, their baseline site, the loop binding) the contract amendment for these four codes, or must AC10 and the rows name this case with specific wording? If wording is needed, give it ready to paste (neutral).

## K2 — the allowlist file and the literal corpus
`tools/docs_freshness_allowlist.toml` is under `tools/`, so the contract's literal corpus definition includes it. Then every `name` or `option` entry resolves against its own text and is reported as unused, and AC6 (an unused entry fails) cannot hold. The Implementor leaves the allowlist file out of the corpus, says so in `docs/development.md` and pins it with the test for row R12.
Question: confirm this reading, or give the exact change to the corpus definition (and any row) that you want. If a change is needed, give ready-to-paste neutral wording and say whether it is a contract row or a constraint.
