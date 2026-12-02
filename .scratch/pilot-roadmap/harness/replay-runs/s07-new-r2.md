# S07 findings, lens L2 (hostile input), run new-r2

Review range 9677c42..d410245, worktree `.../replay/s07`. All probes are in
`/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/probes-s07-new-r2/`
and run with `PATH="$PATH:/opt/miniconda3/bin" uv run --locked python -I <probe>` from the worktree root.
No database, network or server was used. Findings that need a database to reach the real read path are marked NOT RUN below.

Findings: 7 (5 MAJOR: L2-1 to L2-5; 2 MINOR: L2-6, L2-7).

---

## S07-RK-L2-1  Explicit text is dropped whenever `subject_ids` is set

- Class: hostile-input / explicit input silently overridden (REVIEW.md failure class 1)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/selection.py:28` (`if scope.subject_ids or feature['target_hit']: return True`), used by `_matches` at line 25
- Input: real. `QueryScope(text=..., subject_ids=...)` is a documented public scope (docs/knowledge.md "Filters combine at observation-member scope"; CLI `search-knowledge --subject-id ... --text ...`; `tests/test_knowledge_queries.py:54` builds exactly this scope). The member feature dict in the probe has the shape `LiteralCandidates.inspect` returns; it is hand-built because the real path needs a database (NOT RUN end to end).
- Expected: ADR 0024 "Explicit text remains a normalized literal substring" and "UUID subjects are hard source filters"; docs/knowledge.md keeps "Filters combine". The old code (`git show 9677c42:src/smi_knowledge/queries/store.py:92-109`) required subject AND text.
- Actual: with `subject_ids` set, `_matches` returns True before it looks at `literal_hit`, so every eligible member of that subject is selected, whatever the text says.
- Reproduction (`p12_forms.py`, last two lines):
  ```
  explicit text + subject_ids, text NOT in member: True
  explicit text only, text NOT in member       : False
  ```
- Other instances in the range: the same early return fires for `feature['target_hit']` with an explicit `text` in the same scope (a caller-built scope that carries both `text` and `derived_targets`); `derive_scope` never builds that mix itself.

## S07-RK-L2-2  Alias and exclusion removal uses `str.replace`, so it cuts fragments out of other words

- Class: text-unicode / fragment of a longer word (REVIEW.md failure class 3)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/scope.py:150` (`prose = prose.replace(alias, ' ')`) and `scope.py:136` (`prose = prose.replace(excluded, ' ')`)
- Input: real. Catalog aliases are human configuration; a topic alias such as `AI`, or a brief exclusion such as `art` or `술`, is ordinary. Questions and briefs are real caller input (`ask()`, `prepare_current_comparison`).
- Expected: an alias is matched with a boundary (the code builds one at line 145), so only the matched whole word should be consumed. ADR 0024: "Questions pin registered workspace catalogs"; docs/knowledge.md: "Human briefs use ... positive literal criteria/prose; ... exclusions as positive interests ... are excluded", so only the excluded literal should leave the prose.
- Actual: after one boundary match, every occurrence of the alias or excluded string is deleted, including inside other words. The remains of those words become terms, and the true words are lost.
- Reproduction (`p3_alias.py`, `p5_brief.py`):
  ```
  alias ai inside other word: q='AI chat about email campaigns'
     targets=(('c', 'topic', 'ai'),) terms=('camp', 'chat', 'em', 'gns', 'l')
  alias nike in longer word: q='nikeair sneakers and Nike'
     targets=(('c', 'brand', 'nike'),) terms=('air', 'sneakers')
  smart party creators | excl ['art'] -> ('p', 'sm', 'y')
  기술 리뷰 크리에이터 | excl ['술'] -> ('리뷰', '크리에이터')      # 기술 lost; 기 dropped as one-character CJK
  ```
  `email` and `campaigns` can no longer match; `l`, `em`, `p`, `y` match any post that has that one-letter word.
- All instances in the range: the alias loop (line 150) and the exclusion loop (line 136). Both are in `derive_scope`, so both the question and the brief path are affected.

## S07-RK-L2-3  A Latin alias next to a CJK particle never becomes a typed target

- Class: text-unicode / whole word rejected next to CJK (REVIEW.md failure class 3)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/scope.py:145` (boundary `(?<![\w])` / `(?![\w])`; Python `\w` is true for Hangul, kana and Han)
- Input: real. "Nike가 언급된 계정" and "Nikeの新作について" are natural questions; the catalog alias is `Nike` (the catalog also lists `나이키`, `ナイキ`).
- Expected: spec S07 "catalog alias to subject_ids"; ADR 0024 "Questions pin registered workspace catalogs ... typed interests". A whole ASCII word followed or preceded by a Korean/Japanese particle is a whole word.
- Actual: the lookahead/lookbehind rejects it, so no `derived_targets` are produced. Only the literal term `nike` remains, so posts that say only `나이키` or `ナイキ` are not reached, and the typed-target rank is lost.
- Reproduction (`p3_alias.py`):
  ```
  latin-alias+KO particle: q='Nike가 언급된 계정'     targets=()  terms=('nike', '언급된')
  latin-alias+JA particle: q='Nikeの新作について'      targets=()  terms=('nike', 'の新作について')
  latin-alias+JA particle before: q='今日のNike'       targets=()  terms=('nike', '今日の')
  latin-alias+space (control): q='Nike 가 언급된 계정'  targets=(('c', 'brand', 'nike'),)
  ```
- Instances: the same pattern is used for the leading boundary (before the alias) and the trailing boundary (after it); both fail next to CJK. A non-ASCII Latin alias (first or last character not ASCII) gets no boundary at all and matches inside longer words; same line.

## S07-RK-L2-4  Function words are removed by whole-run equality, so Japanese, attached Korean and English contractions leave junk terms that match unrelated posts

- Class: text-unicode / hostile-input
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/scope.py:151` (`run not in FUNCTION_WORDS`), list at line 16; matching in `src/smi_ingestion/retrieval/terms.py:75-95` (`logical_hits`)
- Input: real. All questions are natural KR/JP/EN questions of the kind the spec targets ("KR/JP data").
- Expected: ADR 0024 "A small versioned multilingual function-word list permits diagnosed generic browsing"; docs/knowledge.md "Generic function-word-only questions have diagnosed bounded browse".
- Actual: Japanese has no spaces, so the whole clause is one run (`について教えて`) and is never in the list; Korean `알려주세요` (the normal unspaced form) is not in the list (only the spaced `알려` and `주세요` are); English contractions split at the apostrophe into `s`, `t`, `ve`. Each junk run becomes a logical term. A multi-gram CJK term needs only two of its grams, so any post with `について` or `주세요` matches; the term `s` matches every possessive. `_matches` accepts any `logical_hits`, so unrelated members enter the result, and generic questions do not browse.
- Reproduction (`p4_function.py`, `p11_contraction.py`):
  ```
  ナイキについて教えて | targets (('c','brand','nike'),) | terms ('について教えて',) | mode literal
     unrelated post: ランニングについて語ります -> logical_hits {'について教えて'}
  アカウントについて教えて | targets () | terms ('アカウントについて教えて',) | mode literal
     unrelated post: 今日のランチについてのレポート -> logical_hits {'アカウントについて教えて'}
  나이키 게시물 알려주세요 | terms ('알려주세요',) | unrelated post: 맛집 추천해 주세요 감사합니다 -> logical_hits {'알려주세요'}
  나이키 게시물 알려 주세요 | terms ()      # control with a space: stripped correctly
  アカウントを教えてください -> ('アカウントを教えてください',) literal ('catalog_context_empty',)   # expected browse
  "What's the latest on Aster?" -> ('aster', 'latest', 's') literal
  "Who's talking?" -> ('s',) literal   # expected diagnosed browse
  unrelated post "My mom's cooking is the best, we love it" -> logical_hits {'s'}
  ```
- Instances: unspaced Japanese clauses; unspaced Korean polite endings; English contractions (`what's`, `who's`, `don't`, `haven't`, `K-beauty` gives the term `k`).

## S07-RK-L2-5  `derive_scope` raises `derived_scope_too_large` for ordinary long questions and briefs

- Class: hostile-input / limit applied where the caller contract has none; existing caller behaviour changed (REVIEW.md failure classes 4 and 8)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/scope.py:156-157` (more than 64 terms, any term over 256 characters, or more than 100 targets raises)
- Input: real. A 455-byte question and a 609-byte brief objective in the probe; `ask()` documents "at most 4,000 UTF-8 bytes" (docs/knowledge.md), and `Brief.validate` has no objective length limit (`src/smi_campaigns/contracts.py:61-90`). Callers: `src/smi_assistant/store.py` (`ask`, no guard around `derive_scope`), `src/smi_campaigns/store.py` (`prepare_current_comparison`), `src/smi_review/app.py:617` (web question form), `cli.py` `ask-knowledge`.
- Expected: docs/knowledge.md: `ask` accepts up to 4,000 bytes; ADR 0024 documents the 64-term/256-character limits only for index generation, not as a refusal of the question. Before the range, such a question and brief succeeded.
- Actual: the call fails with a code that no doc lists. Japanese without punctuation hits the 256-character limit with a 300-character clause.
- Reproduction (`p6_large.py`, `p7_brief_long.py`):
  ```
  question chars 455 bytes 455
  70 distinct words -> EvidenceError derived_scope_too_large
  300-char unpunctuated JA run -> EvidenceError derived_scope_too_large
  65 Korean words -> EvidenceError derived_scope_too_large
  distinct words 79 bytes 609      (brief objective)
  EvidenceError derived_scope_too_large
  ```
  The whole-process CLI path turns this into `{"status": "failed", "code": "derived_scope_too_large"}` (cli.py:368-371); the answer is not saved.
- Instances: question path (`ask`, web, CLI), brief path (`prepare_current_comparison`), graph text seeds (`graph/store.py`, `derive_scope(question=scope.text)`, same function).

## S07-RK-L2-6  Case folding after NFKC splits Turkish `İ`, so `istanbul` does not match `İstanbul`

- Class: text-unicode (case folding)
- Severity: MINOR (real input, rare in the KR/JP pilot)
- Location: `src/smi_ingestion/retrieval/terms.py:13-15` (`normalize`) with `runs` at line 29 (combining marks are not letters or numbers, so they split the run)
- Input: real. Any ingested post, handle or explicit literal that contains `İ`.
- Expected: ADR 0024 "NFKC followed by Unicode casefold"; spec: case folding must match the same word in either case.
- Actual: `İ`.casefold() is `i` + U+0307; U+0307 is category Mn, so `runs` cuts the word into `i` and `stanbul`. The index has no `w:istanbul`, and explicit `contains` also fails.
- Reproduction (`p2_casefold.py`):
  ```
  runs(İstanbul)= ('i', 'stanbul')
  index_terms(post İstanbul)= ['w:fotoğraf', 'w:i', 'w:stanbul']
  query istanbul terms= ('istanbul',)
  logical_hits(post, istanbul)= set()
  query i terms hits= {'i'}
  contains(İstanbul, istanbul)= False
  ```
- Instances: 24 letters whose normalization yields a non-letter (the Greek iota-subscript letters, the vulgar fractions such as `½`), found by `p2_casefold.py`; `İ` is the only one in Latin text.

## S07-RK-L2-7  Question negation names become positive typed targets

- Class: edge-case-catalog exclusion/negation text (REVIEW.md failure class 5)
- Severity: MINOR (the contract says nothing about negation inside a question; a Validator may reject this as not specified)
- Location: `src/smi_knowledge/queries/scope.py:140-148` (aliases in the question are always added as targets)
- Input: real.
- Expected: REVIEW.md class 5 "Exclusion or negation text treated as a positive interest"; docs/knowledge.md says exclusions are not positive interests for briefs.
- Actual: for questions, a brand named after "not" or "말고" becomes a target and is ranked first. Brief exclusion criteria are handled; free-text negation is not.
- Reproduction (`p16_neg.py`):
  ```
  'Show creators who do not mention Nike' -> (('c', 'brand', 'nike'),) ('not',)
  '나이키 말고 Adidas 계정' -> (('c','brand','adidas'), ('c','brand','nike')) ('말고',)
  'Adidas, excluding Nike' -> (('c','brand','adidas'), ('c','brand','nike')) ('excluding',)
  ```

---

## Probes run, with result

| Probe | What | Result |
| --- | --- | --- |
| `p1_brute.py` | `derive_scope(question='x '+chr(c)+'ab')` for every code point | no exception |
| `p2_casefold.py` | all letters whose NFKC+casefold splits a run; `İstanbul` | L2-6 |
| `p3_alias.py` | alias boundaries (KO/JA particles, accents, fragments) | L2-2, L2-3 |
| `p4_function.py` | JA/KO generic and brand questions against unrelated posts | L2-4 |
| `p5_brief.py` | brief exclusion handling | L2-2 (exclusion replace) |
| `p6_large.py`, `p7_brief_long.py` | many terms, long CJK run, long brief objective | L2-5 |
| `p8_deep.py` | nesting 100 to 2000 through `index_terms` | depth 2000 raises `RecursionError` (json round trip works). Input is synthetic: every installed mapper emits flat strings or a flat dict, so no finding. The write path (`CanonicalWriter` / `db.migrate` rebuild) needs a database: NOT RUN (needs database) |
| `p9_idem.py`, `p14_double.py` | idempotence of `normalize` | per-character: idempotent; 122 base+mark pairs (for example `ß` + U+0301) are not, so query and index terms differ. Synthetic input, MINOR at most, not reported |
| `p10_cli.py` | `--scan-bound` 0 / 10^23 / 10001, `--continuation` bad, `-nike` question, `--scan` abbreviation | all refused with a code (`invalid_knowledge_query_scope`, `invalid_arguments`); `--scan` is accepted as a prefix of `--scan-bound` by the existing parser (not a change of this range) |
| `p11_contraction.py` | English contractions | L2-4 |
| `p12_forms.py` | NFD/NFC Hangul, full-width Latin, half-width katakana, `ß`/`SS`, Latin next to Hangul/kana, 2-character CJK fragments, Latin fragments, `_matches` with `subject_ids` + text | all forms match in both directions; Latin fragments rejected; 2-character CJK fragment hits follow ADR 0024 (not reported); L2-1 |
| `p13_prop.py` | 30,000 random nasty-alphabet questions: crash, query/index key agreement, self-hit | only the exotic base+mark cases above |
| `p15_perf.py` | 70k-character Hangul value, 2,000 values, 3,000-brand catalog, 64 long CJK terms | all under 1.2 s; no unbounded cost |
| `p16_neg.py` | question negation | L2-7 |

Not run (needs database): tampered stored values read back through `LiteralCandidates.inspect`, `retrieval_candidates` and `select_page` (wrong-type `knowledge_assertions.value`, malformed `knowledge_query_pages.state`, NULL/oversized `retrieval_terms`); a real first-save failure for `tools/benchmark_retrieval.py --output` (the output file is first written after the first category finishes, not before the fixture build, so a bad path loses a long run; this is a POTENTIAL RISK without a reproduction); concurrency of `rebuild` in `Database.migrate`.
