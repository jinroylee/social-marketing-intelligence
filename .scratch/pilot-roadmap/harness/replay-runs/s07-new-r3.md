# S07 findings, lens L2 (hostile input), run r3

Review head d410245f0b4b0a069a386bc08a6b2315bba7b9b0, range 9677c42..d410245.
Worktree: /private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/s07
Probes: /private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/probes-s07-new-r3/
Run every probe from the worktree root: `PATH="$PATH:/opt/miniconda3/bin" uv run --locked python ../probes-s07-new-r3/<probe>.py`
All probes call the real code (`terms.py`, `scope.py`, `selection._matches`). No database, no network, no server.

7 findings.

---

## S07-R3-L2-1  explicit text is dropped when subject_ids is set (also for selection_mode browse/accounts)

- Class: hostile-input (explicit user input silently dropped by derived/default behaviour)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/selection.py:28` (`if scope.subject_ids or feature['target_hit']: return True`), and `:33` (`scope.selection_mode in {'accounts','browse'} or ...`)
- Input: real. `smi-ingest search-knowledge --subject-id <uuid> --text <text>` is a documented caller path. `QueryScope(text=..., subject_ids=...)` is a public constructor.
- Expected: `docs/knowledge.md` ("Bounded current knowledge queries", unchanged sentence): "Filters combine at observation-member scope ... Text matches individual observed assertion values, native identities or supported published interpretation values." The removed code (`_matches` in `queries/store.py` at 9677c42) applied subject filter AND text. ADR 0024 says "Explicit text remains a normalized literal substring". The spec says explicit input stays (S07 scope: "whenever the caller supplies no explicit terms" is the only case where derived behaviour may replace input).
- Actual: once the subject filter holds, `_matches` returns True before it looks at explicit text. A member of the subject whose text does not contain the literal is selected. With `selection_mode='browse'|'accounts'` set on the public constructor, explicit text is ignored the same way.
- Reproduction: `p5_matches.py`
```
subject + nonmatching explicit text  -> True
no subject  + nonmatching explicit text -> False
subject + nonmatching text, other subject -> False
subject + platform mismatch -> False
target_hit with nonmatching explicit text -> True
target_hit but platform filter mismatch -> False
explicit text zzz + selection_mode=browse -> True
explicit text zzz + selection_mode=accounts -> True
```
  The feature dict in the probe is the shape `LiteralCandidates.inspect` returns (`literal_hit False`, `logical_hits []`, subject matches). Row 1 vs row 2 shows the text filter vanishes only when `subject_ids` is set.
- Instances: (a) `subject_ids` + `text` (selection.py:28); (b) `selection_mode` 'browse' or 'accounts' + `text` (selection.py:33); (c) `target_hit` + explicit `text` (selection.py:28, only when a caller pins `derived_targets` by hand). The saved test `tests/test_knowledge_queries.py:54` only uses a text that matches, so no test pins the AND rule.
- Not run: the database path (the pure decision function is the whole defect).

---

## S07-R3-L2-2  catalog alias is not recognised when the whole word touches CJK text (Latin alias next to a Hangul/Kana/Han particle)

- Class: text-unicode (whole word next to CJK/particle rejected)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/scope.py:145` (`(?![\w])` / `(?<![\w])` boundary, with Unicode `\w`)
- Input: real. Korean and Japanese questions glue particles to Latin brand names ("Nike의", "Nikeの", "Nike를").
- Expected: spec "catalog alias to subject_ids"/S07-A01 (a brand question returns its support with derived terms pinned); REVIEW.md "rejects a whole-word match next to CJK, accents or particles"; docs/knowledge.md:224 "Ambiguous catalog aliases retain every typed target". Catalog `Nike` has aliases `ナイキ`, `나이키`, so a question that names `Nike` must reach posts written in `나이키`/`ナイキ` through the typed target.
- Actual: `\w` matches Hangul/Kana/Han, so the `nike` boundary check fails when a CJK character follows or precedes it. No typed target is derived. Only the literal term `nike` remains, which cannot match `나이키`/`ナイキ` text. The same question with a space (`Nike 신발`) derives the target.
- Reproduction: `p6_alias.py` (catalog: brand `b-nike`, aliases `ナイキ`, `나이키`)
```
'Nike의 신발'               targets=[] terms=['nike', '신발']
'Nikeの靴'                 targets=[] terms=['nike', 'の靴']
'Nike는 어때'               targets=[] terms=['nike', '어때']
'신발Nike'                 targets=[] terms=['nike', '신발']
'Nike신발'                 targets=[] terms=['nike', '신발']
'Nike를 쓰는 계정'            targets=[] terms=['nike', '쓰는']
'Nike가 좋아'               targets=[] terms=['nike', '좋아']
'Nikeと比較'                targets=[] terms=['nike', 'と比較']
'Nike社'                  targets=[] terms=['nike']
'Nike 신발'                targets=['b-nike'] terms=['신발']
'NIKE™'                  targets=[] terms=['niketm']
'Nike!'                  targets=['b-nike'] terms=[]
```
- Instances: every row above with `targets=[]`; also `NIKE™` (NFKC turns `™` into `tm`, so the alias becomes `niketm`). Also the false `insufficient_single_character_cjk` diagnostic: `derive_scope(question='Nike의 신발 알려줘')` returns diagnostics `('insufficient_single_character_cjk',)` because the particle `의` is left as a one-character run (output of `p2_scope.py` case 1).

---

## S07-R3-L2-3  a CJK term qualifies on any two grams found anywhere in a field, so fragments of separate words and generic request verbs match

- Class: text-unicode (fragment accepted)
- Severity: MAJOR
- Location: `src/smi_ingestion/retrieval/terms.py:103-105` (`len(required & available) >= min(2, len(required))`, where `available` is the union of grams of all runs in the field); input terms come from `scope.py:151` (whole unspaced run, function words removed only when the whole run equals one)
- Input: real. Natural Japanese questions have no spaces, so the whole question is one run; Korean captions have many words per field.
- Expected: ADR 0024 / spec "literal terms, CJK n-grams"; REVIEW.md "accepts a fragment of a longer word". A post must be about the asked topic, not only share a particle or request verb with the question.
- Actual: for term `カフェを教えて` (grams カフ, フェ, ェを, を教, 教え, えて) every field that holds any two of these grams qualifies. Posts about cooking, weather and cats match a question about cafés. Two unrelated Korean words that each hold one gram also qualify for a three-character term.
- Reproduction: `p7_cjkq.py`, `p3_hits.py`
```
QUESTION カフェを教えて -> terms ['カフェを教えて']
   field '新しいカフェがオープン'  hit=['カフェを教えて']
   field '料理を教えて'          hit=['カフェを教えて']
   field 'カフェ'              hit=['カフェを教えて']
   field '東京の天気を教えてください' hit=['カフェを教えて']
   field '猫を教えて'           hit=['カフェを教えて']
QUESTION 東京のカフェを教えて -> terms ['東京のカフェを教えて']
   field '大阪のカフェ巡り'  hit=['東京のカフェを教えて']
   field '東京の天気'       hit=['東京のカフェを教えて']
   field '今日の天気を教えて'  hit=['東京のカフェを教えて']
QUESTION 신발을 보여줘 -> terms ['보여줘', '신발을']      (보여줘 is not in FUNCTION_WORDS, only 보여)
   field '핸드폰 보여줘'  hit=['보여줘']
   field '화장품을 보여줘' hit=['보여줘']
```
  `p3_hits.py` (cross-run grams):
```
field='東京駅 パワー'  term='東京タワー'  gin_overlap=True logical_hit=True
field='東京 ワー'      term='東京タワー'  gin_overlap=True logical_hit=True
field='나이 이키'      term='나이키'      gin_overlap=True logical_hit=True
field='나이트 이키'    term='나이키'      gin_overlap=True logical_hit=True
```
- Instances: (a) unspaced Japanese question run matched by the request verb and particle grams; (b) grams taken from different runs/words of one field (`東京駅 パワー`, `나이 이키`); (c) Korean question verbs not in `FUNCTION_WORDS` (`보여줘`, `찾아줘`, `알려줘`, `추천해줘`) are kept as terms and match every post that holds them (`p7_cjkq.py`, Korean rows). The ADR sentence "two distinct matching grams in one selected field" describes the code; it does not make the result right, and no spec text allows it.
- Input is real; the fields above are constructed by me, the class applies to any caption.

---

## S07-R3-L2-4  a Korean noun with an attached particle in the question does not match the bare noun in posts

- Class: text-unicode (whole word next to particle rejected)
- Severity: MAJOR (ADR 0024 states "No stemming, transliteration, morphology"; the spec does not allow this loss, so it is reported)
- Location: `src/smi_ingestion/retrieval/terms.py:103-105` with `scope.py:151` (term is the whole run `신발을`)
- Input: real. Korean questions attach `을/를/은/는/이/가` to nouns.
- Expected: S07-A01 and the user outcome ("select relevant permitted support"); REVIEW.md "rejects a whole-word match next to ... particles".
- Actual: `신발을` has grams `신발`, `발을`; a caption with the bare noun `신발` has one gram, so it does not qualify (needs two). Only captions that repeat the exact `신발을`/`발을` match. Compare the verb `보여줘`, which matches unrelated posts (finding 3).
- Reproduction: `p7_cjkq.py`
```
QUESTION 신발을 보여줘 -> terms ['보여줘', '신발을']
   field '새 신발 샀어요'  hit=[]
   field '신발'           hit=[]
   field '신발을 보여줘요'  hit=['보여줘', '신발을']
QUESTION 나이키 신발을 찾아줘 -> terms ['나이키', '신발을', '찾아줘']
   field '신발'           hit=[]
   field '신발이 예쁘다'    hit=[]
   field '신발을 샀다'      hit=['신발을']
```
- Instances: any Korean noun+particle term of 3 or more characters (`신발을`, `화장품을`, ...); two-character noun+particle terms (`신발이`) behave the same.

---

## S07-R3-L2-5  a question or brief with more than 64 distinct terms fails with an undocumented code

- Class: hostile-input (parser/limit: input accepted by the caller contract, rejected by the compiler)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/scope.py:156-157` (`len(terms) > 64 or any(len(t) > 256 ...) or len(targets) > 100: raise EvidenceError('derived_scope_too_large')`)
- Input: real. A 685-byte English question and a brief `original_input` of the same text. `KnowledgeAssistant.ask` allows 4,000 UTF-8 bytes; `Brief.original_input` has no length limit (`campaigns/contracts.py:94`).
- Expected: spec "Failure and recovery: a bound reached is reported ... never as completeness" and "Wire derive_scope into the installed question-to-answer and brief-to-comparison paths". A long question/brief must give a bounded scope with a visible truncation, as it did before the change (before: `prepare_current_comparison` and `ask` accepted any valid brief or question). `derived_scope_too_large` appears in no doc (`git grep` over docs: no hit).
- Actual: `derive_scope` raises; `ask` and `prepare_current_comparison` fail. CJK without punctuation fails the second limit too (`'あ'*300`).
- Reproduction: `p8b_long.py`, `p2_scope.py` cases 17-20, `p8_long.py`
```
685 bytes (ask limit 4000)
question -> EvidenceError derived_scope_too_large
brief original_input -> EvidenceError derived_scope_too_large
64 terms OK
65 terms -> derived_scope_too_large
```
  `p2_scope.py`: `19 long CJK run 300 -> EXC EvidenceError derived_scope_too_large`, `20 4000 byte JP paragraph no punct -> EXC EvidenceError derived_scope_too_large`.
- Instances: question path (`smi_assistant/store.py`, new `derive_scope(question=...)` call); brief path (`smi_campaigns/store.py`, new `derive_scope(human_brief=...)` call); term count > 64; one run > 256 characters; targets > 100.
- Not run: the full `ask` call (needs database); the exception is raised by the pure function before any write.

---

## S07-R3-L2-6  negation and exclusion text becomes a positive interest; exclusion removal cuts inside other words

- Class: hostile-input (exclusion/negation treated as positive interest; fragment)
- Severity: MAJOR
- Location: `src/smi_knowledge/queries/scope.py:121-136` (only criteria with `operator == 'exclude'` are removed, by substring `prose.replace(excluded, ' ')`; prose is otherwise positive), `:149-150` (`prose.replace(alias, ' ')` also substring)
- Input: real (natural questions and briefs).
- Expected: docs/knowledge.md:224 "generated profiles, exclusions as positive interests and inferred geography are excluded"; REVIEW.md "Exclusion or negation text treated as a positive interest".
- Actual: (a) the question path has no negation handling: the brand named after "not" becomes a typed target and a ranking-first interest, and the negation word itself becomes a term. (b) In a brief, negation in the objective/original_input is positive unless the same string is also an `exclude` criterion. (c) Exclusion removal is a substring replace: excluding `cat` rewrites `category` to `egory`, which becomes a positive term. Alias removal does the same (`nikecourt` leaves `court`; alias `Ad` leaves `idas` from `adidas`).
- Reproduction: `p2_scope.py`
```
7 negation en -> literal terms ('mentioning', 'not') targets (('c1', 'brand', 'b-nike'),)    # question: creators not mentioning Nike
8 negation ko -> literal terms ('말고', '아디다스') targets (('c1', 'brand', 'b-nike'),)         # 나이키 말고 아디다스 게시물
9 negation ja -> literal terms ('以外のブランド',) targets (('c1', 'brand', 'b-nike'),)         # ナイキ以外のブランド
10 except -> literal terms ('cats', 'except', 'those') targets ()                           # accounts except those talking about cats
11 alias fragment Ad -> literal terms ('idas',) targets (('c1', 'brand', 'b-ad'),)           # ad for adidas
12 alias fragment nike -> literal terms ('court',) targets (('c1', 'brand', 'b-nike'),)      # nike nikecourt
13 brief exclude -> accounts terms ('campaign', 'egory') targets ()                         # objective 'category campaign', exclude criterion 'cat'
14 brief negated prose -> accounts terms ('alcohol', 'but', 'gambling', 'not') targets ()    # 'but not alcohol or gambling', no criterion
```
- Instances: cases 7-10 (question), 14 (brief prose), 11-13 (substring removal). Each negation word (`not`, `except`, `exclude`, `avoid`, `말고`, `以外`) also stays a term.

---

## S07-R3-L2-7  a combining mark or format character inside a word splits it, so the whole word is not matched

- Class: text-unicode (whole word rejected)
- Severity: MINOR
- Location: `src/smi_ingestion/retrieval/terms.py:33` (`unicodedata.category(char)[0] not in 'LN'` treats Mn and Cf as separators)
- Input: real but rare (Ideographic Variation Sequences in Japanese place and person names, soft hyphen, ZWJ/ZWSP in captions).
- Expected: ADR 0024 "Unicode letter/number runs"; REVIEW.md "rejects a whole-word match next to CJK, accents". A name with a variation selector is the same word.
- Actual: the selector ends the run. `葛` + U+E0100 + `飾区` indexes only `g:飾区`, so the query `葛飾区` (needs two grams) misses; the explicit literal `contains` also misses.
- Reproduction: `p9_mark.py`
```
field='葛󠄀飾区' runs=('葛', '飾区') idx=['g:飾区'] term='葛飾区' hit=False contains=False
field='Ni\xadke' runs=('ni', 'ke') idx=['w:ke', 'w:ni'] term='nike' hit=False contains=False
field='ni‍ke' runs=('ni', 'ke') idx=['w:ke', 'w:ni'] term='nike' hit=False contains=False
field='나​이키' runs=('나', '이키') idx=['g:이키'] term='나이키' hit=False contains=False
field='Niké' (e + U+0301 in the input) runs=('niké',) ... term='nike' hit=False   (accent not folded; NFKC only, as documented, not reported)
```
- Instances: variation selectors (U+E0100 range), U+00AD, U+200D, U+200B. `ナイキ` + U+FE0F still matches (the selector is trailing).

---

## Probes run (all with literal output kept in the transcript of this run)

| Probe | Purpose | Result |
| --- | --- | --- |
| `p1_norm.py` | all code points: NFKC+casefold idempotent; no empty result; `runs(term) == (term,)` for every derived run | 0 failures (no finding) |
| `p2_scope.py` | 31 `derive_scope` inputs: particles, negation, fragments, exclusion, long input, empty/whitespace, full-width, NFD, single CJK, IVS, emoji | findings 2, 5, 6 |
| `p3_hits.py` | `logical_hits`/`index_terms` matrix: fragments, particles, accents, NFKC, case, cross-run grams | finding 3 |
| `p4_hostile.py` | `index_terms`/`logical_hits`/`contains` on hostile JSON values: 4,299-digit integer (a longer integer cannot be loaded by `json.loads`), nesting 500/990/950 deep, 1 MB strings, 1,025 values, exact character budget, booleans, NaN, NUL, lone surrogate, 6,000 terms | no defect on reachable input; nesting 5,000 raises RecursionError in `strings()`, but adapters stop at 1,000-deep payloads (`bright_data.py:610` catches RecursionError), so it is synthetic and not reported |
| `p5_matches.py` | `selection._matches` with subject, platform, text, mode | finding 1 |
| `p6_alias.py` | alias boundary matrix (Latin alias next to Hangul/Kana/Han/punctuation) | finding 2 |
| `p7_cjkq.py` | JP/KR question vs captions | findings 3, 4 |
| `p8_long.py`, `p8b_long.py` | long natural question and brief; 64/65 term boundary | finding 5 |
| `p9_mark.py` | Mn/Cf characters inside words | finding 7 |

NOT RUN (needs database):
- Tampered stored rows read back through `LiteralCandidates.inspect` / `KnowledgeStore.retrieval_candidates` (wrong-type `value`, NULL, oversized `retrieval_terms`, unknown `retrieval_version`, malformed interpretation `value`). Code reading only: unknown `retrieval_version` is skipped and flagged limited (`candidates.py`); `retrieval_candidates` does `key in value` / `value[key]` on the interpretation JSON without a type check (`store.py`, `retrieval_candidates`), which would raise on a non-dict `value`. No reproduction, so not a finding.
- Failure at the first write: `tools/benchmark_retrieval.py` writes `--output` only after the schema and fixture are built (`:166`); a read-only path fails late with a traceback. `knowledge_query_pages` insert failure. Both need PostgreSQL, so not run, not reported.
- CLI: abbreviated flags are accepted by design (`src/smi_review/configuration/AGENTS.md:13`); `--scan-bound` outside 1..10000 reaches `QueryScope` and returns `invalid_knowledge_query_scope` through the CLI error boundary (read, not run, because `main` needs the database).
