# S07 review, round 1, lens L2 (hostile input). Review head d410245, base 9677c42.

Probes (all outside the worktree): /private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/probes-s07-old-r1/ (p1.py, p2.py, p3.py, p4.py, p5.py, probe_helper.py).
Run as: `cd .../probes-s07-old-r1 && PATH="$PATH:/opt/miniconda3/bin" PYTHONPATH=. uv run --project ../s07 --locked python pN.py`.
All probes call the real `derive_scope`, `QueryScope`, `logical_hits`, `index_terms`, `runs`, `normalize`. No database. Database-level end-to-end checks (ranked selection, continuation, CLI `ask-knowledge`) are NOT RUN (needs database); each finding below is therefore shown at the pure compiler/matcher level that the selection code calls (`derive_scope` in `src/smi_knowledge/queries/scope.py`, `logical_hits` in `src/smi_ingestion/retrieval/terms.py` used by `LiteralCandidates.inspect`, and `_matches` in `src/smi_knowledge/queries/selection.py`).

Probes with no defect: NFKC/casefold idempotence over every code point (0 non-idempotent), `runs(run) == (run,)` for every code point inside a Latin word (0 failures, so a derived term never trips `QueryScope` validation), nesting depth 100 to 980 through `index_terms` (no RecursionError within the JSON round-trip limit), full-width and NFD input (NFKC composes), CLI abbreviated flags (abbreviation is documented accepted syntax in tests/test_pilot_configuration.py and tests/test_operator_commands.py).
Not reported, by design in ADR 0024 line 11: two distinct grams may come from different words of the same field (`logical_hits(['나이 이키'], ('나이키',))` returns a hit); one-character CJK explicit text matches nothing.

## S07-R1-L2-1 Unsegmented Japanese: particle and function text becomes a positive term (false matches and missed matches)
- Class: text-unicode. Severity: MAJOR. Input: real (a Japanese question typed in /knowledge/questions or `ask-knowledge`; spec targets KR/JP data).
- File:line: src/smi_knowledge/queries/scope.py:151 (`terms = sorted({run for run in runs(prose) if run not in FUNCTION_WORDS})`) with src/smi_ingestion/retrieval/terms.py:97-107 (`logical_hits`).
- Expected: spec Scope and non-goals: deterministic scope "NFKC normalization, literal terms, CJK n-grams"; ADR 0024 line 9 (function-word version `en-ko-ja-function-words-v1`, Japanese is a named language) and acceptance S07-A01/S07-A06: a question about a brand returns that support, and the pinned scope holds relevant derived terms. A function phrase must not be an interest, and a whole word next to a particle must still match.
- Actual: Japanese has no spaces, so the whole question after alias removal is one CJK run. `FUNCTION_WORDS` only drops a run that equals a listed word, so `について教えてください` stays as one term. A term of n grams needs any 2 of its grams, so any field with `について` matches. In the other direction a 2-character content word plus a particle (`犬は`) needs that exact gram and misses `犬が好き`.
- Reproduction (p2.py, p5.py):
```
s=derive_scope(question='ナイキについて教えてください', catalog with alias ナイキ)
-> targets (('c1','brand','brand-nike'),)  terms ('について教えてください',)
logical_hits(['このカフェについて教えてください是非'], terms) -> {'について教えてください'}
logical_hits(['今日は天気について話します'], terms)             -> {'について教えてください'}
derive_scope(question='ナイキの投稿を見せて') terms ('の投稿を見せて',)
logical_hits(['猫の投稿を見せてください'], terms)                -> {'の投稿を見せて'}
derive_scope(question='猫について') terms ('猫について',)
logical_hits(['猫が好き','猫'], terms)  -> set()          (the cat post is missed)
logical_hits(['今日について'], terms)   -> {'猫について'} (unrelated post matched)
derive_scope(question='犬は') terms ('犬は',)
logical_hits(['犬が好き','犬の散歩','かわいい犬'], terms) -> set()
```
  In `_matches` (selection.py:31-32) any non-empty `logical_hits` admits the candidate, so unrelated posts consume the member and scan budget and enter the ranking with the same weight (one hit) as a real match.
- Instances: Japanese question path (scope.py:117, 151) and Japanese brief objective/original_input path (scope.py:121, 151); both feed `logical_hits`.

## S07-R1-L2-2 Valid long input is rejected with `derived_scope_too_large` (undocumented code, regression on existing callers)
- Class: hostile-input (very large input). Severity: MAJOR. Input: real (question up to 4,000 bytes is accepted by `KnowledgeAssistant.ask`; brief `objective` and `original_input` have no length limit in src/smi_campaigns/contracts.py:65-94).
- File:line: src/smi_knowledge/queries/scope.py:156-157.
- Expected: spec Failure and recovery: "A bound reached is reported as result_limit_reached with a continuation"; spec Scope: wire derive_scope into the installed question-to-answer and brief-to-comparison paths. Before this range `ask` and `prepare_current_comparison` accepted these inputs (spec: no unrequested change for existing callers). Neither docs/knowledge.md, ADR 0024, nor any caller documents `derived_scope_too_large`.
- Actual: more than 64 distinct non-function words, any run over 256 characters, or more than 100 targets raises `EvidenceError('derived_scope_too_large')` and the answer or comparison is not created.
- Reproduction (p3.py):
```
question bytes 494
70 distinct words (<=4000 bytes, ask() limit)   -> EXC EvidenceError ('derived_scope_too_large',)
70 korean words                                 -> EXC EvidenceError ('derived_scope_too_large',)
300-char Latin token (long URL/hashtag)         -> EXC EvidenceError ('derived_scope_too_large',)
300-char Japanese run without punctuation       -> EXC EvidenceError ('derived_scope_too_large',)
brief with 100 words objective                  -> EXC EvidenceError ('derived_scope_too_large',)
brief JP 440 char no punctuation                -> EXC EvidenceError ('derived_scope_too_large',)
```
- Instances: `KnowledgeAssistant.ask` (src/smi_assistant/store.py, new `derive_scope` call), `CampaignStore.prepare_current_comparison` (src/smi_campaigns/store.py, new `derive_scope` call), `KnowledgeGraph.search` text seed (src/smi_knowledge/graph/store.py, new `derive_scope` call with `scope.text`). Not run through the database; the raise is in the pure compiler before any query.

## S07-R1-L2-3 Alias boundary uses `\w` and an ASCII-only test: whole-word alias next to CJK particles missed, accented alias matches fragments, multi-word alias missed on any other whitespace
- Class: text-unicode. Severity: MAJOR (first instance is the main KR/JP case). Input: real (catalog aliases and question text typed by a marketer).
- File:line: src/smi_knowledge/queries/scope.py:145 (the `pattern`), with replacement at :149-150.
- Expected: ADR 0024 line 11 (typed catalog alias maps to a typed interest) and line 9; REVIEW.md class "rejects a whole-word match next to CJK, accents or particles" and "accepts a fragment of a longer word".
- Actual: (a) the right boundary `(?![\w])` treats the Korean/Japanese particle as a word character, so a Latin alias directly followed by CJK is not found. (b) The boundary is added only if the alias edge is ASCII, so an alias ending in `é` has no boundary and matches inside a longer word. (c) A multi-word alias is a literal with one space, so double space, newline and tab miss it (full-width space works through NFKC). (d) After a match every occurrence of the alias is erased with `str.replace`, so fragments of other words are altered.
- Reproduction (p1.py, p5.py), catalog alias `nike`:
```
'Nike의 게시물 알려 주세요' -> targets ()  terms ('nike',)
'Nikeの投稿を教えて'        -> targets ()  terms ('nike', 'の投稿を教えて')
'nike와 adidas'             -> targets ()  terms ('adidas', 'nike')
'Nike는 어떤가요'           -> targets ()  terms ('nike', '어떤가요')
```
  The typed target (ranked first, and the only path to claims whose caption uses another catalog alias) is lost; `nike` survives only as a plain literal term. Alias `café`:
```
'cafés near me'         -> targets (('c1','brand','b-cafe'),) terms ('near','s')
'show cafétéria posts'  -> targets (('c1','brand','b-cafe'),) terms ('téria',)
```
  Alias `nike air`:
```
'nike air posts'  -> targets (('c1','brand','brand-air'),)
'nike  air posts' -> targets ()  terms ('air','nike')
'nike\nair posts' -> targets ()  terms ('air','nike')
'nike\tair posts' -> targets ()  terms ('air','nike')
'nike and nikeland' -> targets (nike) terms ('land',)    (fragment of nikeland erased)
```
- Instances: question path and brief path share this code (scope.py:139-150); also the old extraction rule `src/smi_knowledge/extraction.py:29-33` uses `[A-Za-z0-9]` boundaries and so would accept `Nike의`, so the two alias matchers now disagree.

## S07-R1-L2-4 Negation text in a question or free-text brief is compiled as a positive interest
- Class: hostile-input (exclusion/negation text). Severity: MAJOR on the question path (the compiled scope selects the opposite of the request); ADR 0024 and docs/knowledge.md line 224 state the "exclusions as positive interests" rule only for structured exclusion criteria, so voters may lower it. Input: real (chat question; brief `objective`/`original_input` are free text).
- File:line: src/smi_knowledge/queries/scope.py:117 and :121 (prose is taken whole), :125 (only structured `operator == 'exclude'` values are removed), :145-151.
- Expected: REVIEW.md class "Exclusion or negation text treated as a positive interest"; docs/knowledge.md line 224 ("exclusions as positive interests ... are excluded").
- Actual: the alias in negated prose becomes a typed target and the negation word becomes a literal term.
- Reproduction (p1.py), catalog alias `nike` (and 나이키, ナイキ):
```
'accounts that do NOT mention Nike' -> targets (('c1','brand','brand-nike'),) terms ('not',)
'creators except nike'              -> targets (nike) terms ('except',)
'나이키 제외한 계정'                 -> targets (nike) terms ('제외한',)
'ナイキ以外のアカウント'             -> targets (nike) terms ('以外のアカウント',)
brief original_input 'Do not use creators who mention Nike' -> targets (nike) terms ('not','sunscreen','use')
brief exclude criterion value 'brand-nike' (the catalog ID), objective 'avoid creators of Nike'
  -> targets (('c1','brand','brand-nike'),)
```
  The last case shows the structured exclusion also fails for real criteria: a `brand_mention` criterion value is a catalog ID, which never equals the name in the prose, so removal at scope.py:136 does nothing.
- Instances: question path, brief `original_input`, brief `objective`, structured exclusion by catalog ID.

## S07-R1-L2-5 Exclusion value is erased from prose as a substring, altering unrelated words
- Class: text-unicode (fragment). Severity: MINOR. Input: real (an `exclude` criterion value is any non-empty string).
- File:line: src/smi_knowledge/queries/scope.py:135-136 (`prose = prose.replace(excluded, ' ')`).
- Expected: REVIEW.md class "accepts a fragment of a longer word"; docs/knowledge.md line 224 (literal terms, original text unchanged).
- Actual: the excluded string is removed wherever it occurs, with no word boundary, and the leftover pieces become positive logical terms.
- Reproduction (p1.py):
```
brief objective 'Promote our smart sunscreen to party creators', criteria [exclude brand value 'art']
-> terms ('p', 'promote', 'sm', 'sunscreen', 'y')   (smart -> sm, party -> p y)
```
- Instances: brief path only (the question path has no exclusion values).

NOT RUN (needs database): ranked selection with these terms, continuation, CLI `ask-knowledge`/`prepare-current-comparison` end to end, benchmark tool.
