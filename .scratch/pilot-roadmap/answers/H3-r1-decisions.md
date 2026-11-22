# H3 implementation-time confirmations K1 and K2 — intent decisions

Inputs read: the [items](../reviews/H3-r1-answerer-items.md), the [contract](../contracts/H3-contract.md) (control copy, commit `cd4f902`; R1–R147), the [plan gate](H3-plan-gate.md), the [round-0 decisions](H3-r0-decisions.md), the [constraints](../reviews/H3-constraints.md) (1–42) and the lessons `harness/playbook/answerer.jsonl`.

Both readings of the Implementor are confirmed. Each one also gets contract wording, because the contract text does not state it today. No H3 requirement changes. Constraints 1–42 stay binding and none is revised. New rows are R148 and R149. New constraints are 43 and 44.

Facts were read from the baseline `fb3552c` and from the writer tree at `ec4ccb7`, with no test run:

- The baseline has the four codes in one place only: `src/smi_monitoring/recent/store.py:124`. No baseline test and no other tracked file names them.
- The baseline operator `REASONS` holds none of the four codes.
- The writer tree has the four constants in `src/smi_monitoring/recent/codes.py` and the loop at `src/smi_monitoring/recent/store.py:124-128`. The fields keep the baseline order and the baseline limits.
- The writer tree leaves the allowlist path out of the corpus in `tools/docs_freshness.py`.

## 1. Conflict inside the contract

| ID | Statements in conflict | Governs |
|---|---|---|
| C10 | The definition *Resolution corpus* includes every listed file under `tools/`, so it includes `tools/docs_freshness_allowlist.toml`. With the AC4 Name and Option rules, each `name` and `option` item then resolves from the allowlist text. AC6 says that an entry exempts a failure and that an unused entry fails. Rows R12 and R19 expect a used `name` entry, and R20 expects that the name failure stays when the allowlist text holds the same word. | AC6 and the rows govern. The definition changes (K2). |

K1 shows no conflict. The contract already forbids the baseline form and already puts the four codes in the recent registry. Only the record was not complete.

## 2. K1 — four recent topic codes that the baseline builds by concatenation

**DECISION.** The Implementor's reading is confirmed. In scope.

- The four codes are codes of the recent registry by the AC10 table as written ("every code that `src/smi_monitoring/recent` emits at the baseline").
- The appendix entry is the correct record of the codes and of their baseline site. AC10 names the appendix for this. The appendix is not complete before the first review round, so the sentence "a code found later is added by a contract amendment" does not apply.
- The site takes each code from a registry constant and builds no code text. The loop form that binds each constant to a target named `code` is accepted. No mapping and no helper are added for these codes. The AC10 sentence about the field mapping and `KeyError` stays a rule for the cost `text` helper only.
- Each baseline input gives the baseline code. The fields keep the baseline order: `cadence_minutes`, `window_minutes`, `max_records`, `retention_hours`.
- Operator `REASONS` does not gain the four codes. `safe_reason` of each gives `operator_command_failed`, as at the baseline (R27 rule).
- Specific wording is added: one AC10 sentence, one row and one changed row. The appendix entry alone is not the full record, because no baseline test fixes the emitted text of these codes and no row has a concatenation in a slot.

**Contract text, ready to paste.**

AC10 — insert after the sentence "A field that is not in the mapping raises `KeyError`; no public interface reaches it.":

> The recent registry holds one constant for each `invalid_monitoring_topic_<field>` code that the baseline builds at `src/smi_monitoring/recent/store.py:124` (fields `cadence_minutes`, `window_minutes`, `max_records`, `retention_hours`). The site takes each code from its registry constant and builds no code text. The fields keep the baseline order. No mapping is added for these codes. The appendix lists the four codes with that baseline site.

Row R146 — changed (the expected output gets one more clause at its end):

> | R146 | real tree | clause (a) of the agreement test at the baseline before any site is edited, and at the H3 head | the report records the baseline result for each slot; at the H3 head the test passes; the `EvidenceError` codes of `src/smi_ingestion` outside the wait slots and the field-name tuples (`src/smi_costs/contracts.py:72`, `src/smi_costs/reconciliation.py:33`, `src/smi_monitoring/recent/store.py:123`) do not fail it; the baseline result includes the built codes at `src/smi_costs/contracts.py:13` (f-string) and `src/smi_monitoring/recent/store.py:124` (concatenation) | AC13 |

Row R148 — new:

> | R148 | C5.1 | `RecentMonitoring.configure` with settings that are valid except for one field, for each of `cadence_minutes`, `window_minutes`, `max_records` and `retention_hours`: the value `0`; the value one above the upper limit (`1441`, `10081`, `101`, `721`); the value `True`. Then settings in which all four fields are `0`. A synthetic copy of `src/smi_monitoring/recent` with `require(ok, 'invalid_monitoring_topic_' + field)`; with `for field, low, high, code in (('cadence_minutes', 1, 1440, 'invalid_monitoring_topic_new'),)`. `safe_reason` of each of the four codes | `EvidenceError` with `invalid_monitoring_topic_<field>` for that field, byte-identical to the baseline, and the code is a constant of the recent registry; `invalid_monitoring_topic_cadence_minutes` for the settings with four wrong fields; the agreement test fails for the two synthetic sites, with file and line; `operator_command_failed` for each (baseline), and operator `REASONS` holds none of the four codes | AC10, AC13, AC14 |

**CONSTRAINT 43.** Each `invalid_monitoring_topic_<field>` code of the baseline site `src/smi_monitoring/recent/store.py:124` is a constant of the recent registry. The site builds no code text. Each baseline input gives the baseline code, and the fields keep the baseline order. Operator `REASONS` does not gain these codes.

## 3. K2 — the allowlist file and the literal corpus

**DECISION.** The Implementor's reading is confirmed. In scope. The corpus definition changes; the change is contract text and a constraint.

- `tools/docs_freshness_allowlist.toml` is never part of the resolution corpus. This applies to the real tree and to each synthetic tree, by the path of the file.
- The file stays in the repository listing. A path span that names it resolves.
- No other file leaves the corpus. `tools/registry_literal_exceptions.toml`, `tools/docs_freshness.py` and the test support files stay in it. A copy of the allowlist text at another path is corpus text.
- `docs/development.md` states the rule.
- The R12 test stays as the Implementor describes it. R149 is added for the `option` kind, for the `reason` text and for the limit of the rule.

**Contract text, ready to paste.**

Definition *Resolution corpus* — insert after the sentence "Markdown files are never part of the resolution corpus.":

> The file `tools/docs_freshness_allowlist.toml` is never part of the resolution corpus. It stays in the repository listing. No other file under the corpus directories is removed from the corpus.

AC16 — append before the reference `[H3 §Req 6.]`:

> `docs/development.md` also states that the allowlist file is not part of the resolution corpus.

Row R149 — new:

> | R149 | C2.1 | a tree in which `gone_helper_xyz` and `--no-such-flag` are in no file other than the allowlist; `docs/x.md` has both spans and the allowlist has one entry for each (`name`, `option`). The same tree with the `name` entry only, whose `reason` holds the word `other_absent_name`, and with the span `other_absent_name` in `docs/x.md`. The span `tools/docs_freshness_allowlist.toml`. The first tree with the allowlist text also copied to `tools/copy.toml` | no failure line, no unused entry, exit 0 for the first; `Missing name … "other_absent_name"` and `Missing option … "--no-such-flag"` for the second, and the `name` entry is used; the path span resolves; with the copy, both items resolve and the two entries give `Unused docs freshness allowlist entry: …`, exit 1 | AC4, AC6 |

**CONSTRAINT 44.** `tools/docs_freshness_allowlist.toml` is not part of the resolution corpus. It stays in the repository listing. No other file under the corpus directories is removed from the corpus. `docs/development.md` states this.

## 4. For the merge

- Contract status line: the constraints are 1–44, and this file is one more merged decision source.
- AC10: one inserted block (K1). Definition *Resolution corpus*: one inserted block (K2). AC16: one appended sentence (K2).
- Rows: R146 changed; R148 and R149 added.
- Constraints file: add 43 and 44. Constraints 25 and 36 stay as they are.

## 5. Rationale

**K1.** The ticket requires that each emitter takes its codes from the registry and that product behaviour stays byte-identical. The AC10 table already covers every code that the owner emits at the baseline, and the AC13 sentence about a concatenation in a slot already refuses the baseline form. Thus the Implementor's change is what the contract requires, and the appendix is the place that AC10 names for the list. Three things were missing from the record:

- The AC10 text describes one built family only (the cost `text` helper). A reader of AC10 can conclude that the recent owner has no built code. Lesson ANSWER-005 asks for a contract statement when the way to implement a sentence changes.
- No baseline test names these four codes, and no row asked for them. A wrong constant in one tuple, or a changed field order, would pass every existing test and the golden test. R148 closes this with one row.
- R138 has an f-string in a slot. No row had a concatenation in a slot, although AC13 names both forms.

A mapping such as the cost one is not required here. The cost helper is called from many sites with a field argument, so a mapping is its single definition. The recent site is one loop with four fixed fields. Constants in the loop tuple are the simplest form, and they add no `KeyError` surface. The target name `code` puts the tuple in a recognized slot of AC13, so a literal that someone adds there later fails the agreement test.

The round-0 rationale for G38 said that the baseline has one site that builds a code. That statement was not correct: there are two sites in covered slots (`src/smi_costs/contracts.py:13` and `src/smi_monitoring/recent/store.py:124`). The changed R146 records both. A third built code, `'provider_snapshot_' + …` at `src/smi_ingestion/adapters/tiktok_keyword/__init__.py:215`, is in the `EvidenceError` vocabulary of ingestion. AC11 excludes that vocabulary and it is outside the ingestion slots, so it stays unchanged. My search for built codes read the `require(` and `EvidenceError(` lines of the five owner directories at the baseline. The Implementor's emission scan (R146) is the complete record.

**K2.** The round-0 decisions made a name resolve by a whole token of the corpus text, and kept every listed file under `tools/` in the corpus. Together these two statements make each `name`, `option` and name-based `symbol` entry of the allowlist resolve from its own `item` text, and also from words in a `reason`. Then no such entry can be used, and AC6 fails each of them as unused. AC6 comes from the ticket (an allowlist with a reason for each entry), and rows R12, R19 and R20 expect that the allowlist text does not resolve an item, so the definition is the statement that changes. This was a defect of the round-0 corpus definition. The Implementor's exclusion is the smallest correction.

The exclusion is by path and for this one file only. The other files under `tools/` do not list items for the check, so they cause no such loop. A wider exclusion would hide real tokens and would add a rule that the ticket does not need. The file stays in the repository listing because the documents name its path, and AC16 requires that they do. The copy case of R149 fixes the limit of the rule: the exclusion is not a content rule.

## 6. ESCALATE

None. No spec requirement changes.

## 7. Counts

- Items: 2. Confirmed as the Implementor reads them: 2 (K1, K2). Changed readings: 0.
- Contract conflicts named, with the governing statement: 1 (C10, for K2).
- Contract text: 1 block inserted in AC10, 1 block inserted in the definition *Resolution corpus*, 1 sentence appended to AC16.
- Rows: 2 added (R148, R149), 1 changed (R146), 0 removed.
- Constraints: 2 new (43, 44), 0 revised.
- Corrections of an earlier statement of mine: 1 (round-0 rationale for G38; the decision for G38 does not change).
- Escalations: 0. Spec requirement changes: 0.
