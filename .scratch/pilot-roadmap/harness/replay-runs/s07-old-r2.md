# S07 findings, lens L2 (hostile input), run old-r2

Range: 9677c42..d410245 (worktree s07). Probes: `.../scratchpad/replay/probes-s07-old-r2/p1.py` ... `p10.py`.
Run command for every probe, from the worktree root:
`PATH="$PATH:/opt/miniconda3/bin" uv run --locked python ../probes-s07-old-r2/pN.py`
All probes call the real pure code (`derive_scope`, `logical_hits`, `index_terms`, `runs`, `contains`). No database was needed for these findings.
Database-dependent end-to-end paths (`LiteralCandidates.inspect`, `select_page`): NOT RUN (needs database). The pure functions they call are what the probes drive, and `inspect` passes `scope.logical_terms` and `scope.text` to `logical_hits`/`contains` unchanged (`src/smi_knowledge/store.py` retrieval_candidates, `src/smi_ingestion/retrieval/candidates.py`).

Note on process: one `git grep` for "allow_abbrev" in the worktree printed lines from tracked `.scratch/` files (S02 review notes). I did not use them and do not rely on them.

---

## S07-R2-L2-1 | text-unicode | MAJOR
`src/smi_knowledge/queries/scope.py:151` (terms = runs of prose minus FUNCTION_WORDS), `:16` (FUNCTION_WORDS), `src/smi_ingestion/retrieval/terms.py:32-47` (`runs`)

Expected: ADR 0024 / `docs/knowledge.md:185` say a small multilingual function-word list (it lists Japanese の を は が に と で です か 教えて 投稿 アカウント and Korean 알려 주세요 보여 계정 게시물) permits diagnosed generic browsing, and "informative nonmatches remain empty". Spec scope names NFKC + literal terms + CJK n-grams for KR/JP questions. A Japanese or Korean question must not make unrelated posts match through its grammar words. S07-A01 needs a brand question to return brand support.

Actual: the function words are removed only when they are whole whitespace-separated runs. Japanese has no spaces, and kana+kanji form one CJK run, so the whole clause becomes one literal term; Korean particles and polite verb endings are attached to the word. `logical_hits` then needs only any 2 distinct bigrams of that term, so posts that only share grammar bigrams match and are ranked in. A one-character catalog alias (spec rule "1-char CJK needs a registered alias") is also never found in unspaced Japanese, because it needs a run of exactly one character.

Reproduction (p1.py, p9.py):
```
'ナイキの投稿を教えて' -> terms ('ナイキの投稿を教えて',) targets () mode literal ('catalog_context_empty',)
'나이키 계정 알려주세요' -> terms ('나이키', '알려주세요') ...
'나이키 게시물 보여주세요' -> terms ('나이키', '보여주세요') ...
'今日の投稿を見せてください' -> terms ('今日の投稿を見せてください',) ...
# with a catalog brand ナイキ (p9.py): the alias is removed, the grammar remains as a term
'ナイキの投稿を教えて' (('c', 'brand', 'b_nike'),) ('の投稿を教えて',) literal
'ナイキ 投稿' (('c', 'brand', 'b_nike'),) () literal          # same words with a space: grammar removed
今日の投稿を見て ['の投稿を教えて']                 # unrelated post matches the Nike question
週末の投稿をお待ちください ['の投稿を教えて']
ナイキの新作 []
# one-character alias (p9.py)
'犬' (('c', 'brand', 'b_ichi'),) () literal
'犬の投稿を教えて' () ('犬の投稿を教えて',) literal        # alias missed in a normal Japanese sentence
```
Input: real (ordinary Japanese and Korean chat questions through `KnowledgeAssistant.ask`, the installed path). Posts in the probe are synthetic, but they are ordinary sentences.
Instances: Japanese unspaced clauses (all particles, 教えて, 投稿を); Korean verb endings (알려주세요, 보여주세요, 게시물이, 있나요); single-char CJK aliases in unspaced text. The same flaw is in the brief path (`scope.py:121-128`, objective prose through the same `runs`).

---

## S07-R2-L2-2 | text-unicode | MAJOR
`src/smi_knowledge/queries/scope.py:145` (alias pattern: `(?<![\w])` / `(?![\w])`)

Expected: a whole-word catalog alias next to CJK text (particle) resolves to its typed target (spec: "catalog alias to subject_ids"; REVIEW.md: whole-word match next to CJK must not be rejected). Korean and Japanese particles attach directly to Latin brand names (Nike는, Nikeの, Nike의).

Actual: for an alias that starts/ends with an ASCII letter, Python `\w` also matches Hangul/kana/Han, so the boundary assertion fails next to CJK. The target is not derived. The word survives only as a plain term, so typed-target ranking and publication-claim matching (`target_hit`) are lost.

Reproduction (p1.py), catalog brand `Nike`, aliases `['Nike','Air Max']`:
```
'Nike 투표'              -> targets (('c1','brand','brand_nike'),)   # with space: found
'Nike는 어떤 게시물이 있나요' -> terms ('nike', '게시물이', '있나요') targets ()
'Nikeの投稿を教えて'        -> terms ('nike', 'の投稿を教えて') targets ()
'Nike의 계정'            -> terms ('nike',) targets ()
'AirMax는'              -> targets ()
```
Input: real (ordinary mixed Latin and CJK question). Instances: lookbehind `(?<![\w])` (CJK before the alias, e.g. 어떤Nike) and lookahead `(?![\w])` (CJK after the alias). Brief prose (`scope.py:133-147`) goes through the same code.

---

## S07-R2-L2-3 | text-unicode (negation) | MAJOR
`src/smi_knowledge/queries/scope.py:114-117` (question path has no negation handling), `:121-135` (brief path removes only values of `operator=='exclude'` criteria)

Expected: REVIEW.md "exclusion or negation text treated as a positive interest" is a failure class. The scope code itself recognises that exclusions must stay outside positive interests (comment at `scope.py:119-120`, brief criteria with operator exclude).

Actual: a question or free brief prose that names a brand to avoid makes that brand a positive typed target, and the negation words become literal terms.

Reproduction (p3.py, p10.py):
```
'accounts mentioning Adidas but not Nike' targets (adidas, nike) terms ('but','mentioning','not')
'Adidas posts excluding Nike'              targets (adidas, nike) terms ('excluding',)
'Adidas 말고 Nike 아닌 계정'                  targets (adidas, nike) terms ('말고','아닌')
'without nike, show adidas'                targets (adidas, nike) terms ('without',)
# brief with objective 'Promote Adidas running shoes, avoid creators who mention Nike' and NO exclude criterion (p10.py)
(('c1','brand','brand_adidas'), ('c1','brand','brand_nike')) ('avoid', 'promote', 'running', 'shoes')
```
Input: real (normal question wording; brief objective prose is a documented free-text field). The brief case with an explicit exclude criterion is handled, so the instance set is: all question text; brief `objective`, `original_input` and `context` prose without a matching exclude criterion. The negation words (not, but, without, excluding, avoid, 말고, 아닌) are also matched as OR literal terms, so any post containing "not" matches.

---

## S07-R2-L2-4 | text-unicode (exclusion text) | MAJOR
`src/smi_knowledge/queries/scope.py:134-136` (`prose.replace(excluded, ' ')`)

Expected: removing exclusion criterion values from the positive prose must remove the excluded word only.

Actual: it is a raw substring replace on the normalized prose, so the excluded string is cut out of unrelated longer words, corrupting the positive terms (lost whole words, invented fragments that match other posts, and lost catalog aliases).

Reproduction (p3.py), brief criteria `kind topic_mention operator exclude`:
```
objective 'Launch retail campaign for sneakers'  exclude 'AI'  -> ('camp', 'gn', 'l', 'launch', 'ret', 'sneakers')
objective 'Promote product line promo'           exclude 'pro' -> ('duct', 'line', 'mo', 'mote')
objective 'Adidas ad refresh'                    exclude 'ad'  -> ('idas', 'refresh')
```
Input: real (short exclusion keywords such as AI, ad, pro are ordinary brief values; objective text is ordinary). Instances: all three above; the catalog alias match at `:139-148` runs after this replace, so an alias that contains the excluded string is lost too.

---

## S07-R2-L2-5 | text-unicode | MINOR
`src/smi_ingestion/retrieval/terms.py:32-47` (`runs`: every non-L/N category is a separator, including combining marks Mn/Mc and variation selectors)

Expected: whole-word matching of the same literal on the index side and the query side (ADR 0024: "Unicode letter/number runs"); a word that has a combining mark inside must remain one word.

Actual: Mn/Mc characters split the run. Index and query drop or split the same word differently, so a post with the mark does not match the plain spelling, and the plain spelling does not match the post.

Reproduction (p2.py, p5.py):
```
'İstanbul' -> runs ('i', 'stanbul')      (casefold gives i + U+0307)
query 'istanbul' vs post 'İstanbul guide': logical_hits [] ; index terms ['w:guide','w:i','w:stanbul']
query 'İstanbul' matches 'visit i stanbul': ['i', 'stanbul']
'हिन्दी' -> runs ('ह','न','द') ; 'สวัสดี' -> ('สว','สด')
# Japanese ideographic variation selector (葛󠄀飾区, U+E0100 after 葛)
index terms for '葛󠄀飾区のラーメン屋': no 'g:葛飾'  (plain text has 'g:葛飾','g:飾区')
literal contains(plain '葛飾区'): True for plain post, False for IVS post
query with IVS '葛󠄀飾区' -> terms ('飾区',)  (the 葛 is dropped)
```
Input: real for the IVS case (IVS is used in real Japanese place names and personal names such as 葛飾区, 辻, 﨑) and for İ; Thai and Devanagari are real text but outside the KR/JP pilot. Instances: İ, IVS, Thai, Devanagari, any letter plus a combining mark that has no precomposed form.

---

## S07-R2-L2-6 | text-unicode (very large input) | MINOR
`src/smi_knowledge/queries/scope.py:156-157`, `docs/knowledge.md:185`

Expected: `docs/knowledge.md:185` says `ask` accepts a human question of at most 4,000 UTF-8 bytes, and before this range the question was not compiled at all. Documented limits (derived-term cap) should be stated; a valid in-limit question should not hard-fail with an undocumented code.

Actual: a question with more than 64 distinct terms, or any single run longer than 256 characters (an unpunctuated Japanese sentence or Korean/Japanese run), raises `derived_scope_too_large` and the ask is rejected. The cap (64 terms / 256 chars / 100 targets) is in neither `docs/knowledge.md` nor ADR 0024.

Reproduction (p2.py, p8.py):
```
70 distinct words (269 bytes)  -> EvidenceError derived_scope_too_large
'ナイキ'*100 (300 chars)        -> EvidenceError derived_scope_too_large
'단'*1300                      -> EvidenceError derived_scope_too_large
```
Input: real (a long pasted question below the 4,000-byte limit); the Japanese 300-character unpunctuated run is rare, the 65+ distinct-word question is plausible for a pasted brief. Instances: terms cap, token-length cap, target cap, in `derive_scope` for question and brief.

---

## S07-R2-L2-7 | text-unicode | MINOR
`src/smi_knowledge/queries/scope.py:145`

Expected: a whole-word alias, including a multi-word alias, matches the same way as the whole word; a fragment of a longer word does not.

Actual: (a) the boundary assertions are added only when the alias edge is an ASCII letter or digit. An alias whose edge is a non-ASCII letter has no boundary, so it matches inside a longer word. (b) a multi-word alias is matched as an exact string with single spaces, so a double space, line break or hyphen misses it.

Reproduction (p3.py, p1.py):
```
alias 'Zoé'    question 'Zoélie'        -> target derived, leftover term ('lie',)
alias 'café'   question 'cafébar posts' -> target derived, leftover ('bar',)
alias 'Air Max' question 'Air  Max popular' (two spaces)  -> targets () terms ('air','max','popular')
alias 'Air Max' question 'Air\nMax popular'                -> targets ()
alias 'Air Max' question 'air-max'                         -> targets ()
```
Input: real (accented brand names, multi-line or double-spaced chat text); rare in the KR/JP pilot.

---

## Probes run with no candidate (for the record)
- p4.py: brute force over all code points: `normalize` is idempotent (0 failures); every derived term re-validates in `QueryScope` (`runs(t)==(t,)`) (0 failures).
- p2.py: NFD Hangul query vs NFC post matches; full-width Latin and half-width katakana normalize correctly; whitespace-only, punctuation-only and emoji-only questions give browse with diagnostics (documented).
- p6.py, p7.py: nested value depth up to 980 passes `index_terms`/`logical_hits`/`contains` from a shallow stack; it raises RecursionError from a stack about 150 frames deep. No real mapper path producing such a value was found, so not reported (synthetic).
- CLI abbreviated flags: argparse abbreviation is an accepted, previously decided behavior; not reported. Huge `--scan-bound` is rejected by `QueryScope` as `invalid_knowledge_query_scope` inside the CLI error handler.
- Cross-run bigram combination in one field (`'나이 이키'` matches term `나이키`): matches ADR 0024 text ("two distinct matching grams in one selected field"); not reported.
- Single CJK-run length over 256 characters in indexed text is dropped with `limited=True` (disclosed in coverage, documented in ADR 0024); not reported.
