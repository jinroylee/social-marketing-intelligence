# S07 review, lens L2 (hostile input), run old-r3

Range: 9677c42..d410245 (worktree s07). Probes live in
`/private/tmp/claude-501/-Users-makinarocks-workspace-personal-social-marketing-intelligence/882bccd7-b784-4ab5-8278-ab2cf151026a/scratchpad/replay/probes-s07-old-r3/` (p1..p9.py).
Run as: `cd <worktree> && PATH="$PATH:/opt/miniconda3/bin" uv run --locked python ../probes-s07-old-r3/pN.py`.
All probes run the real code of `derive_scope`, `QueryScope`, `_matches`, `terms.py`. No database, no network.

Findings: 8.

---

## S07-R3-L2-1  MAJOR  tag: text-unicode, hostile-input (missed whole-word match next to CJK/particle)

- Location: `src/smi_knowledge/queries/scope.py:145` (alias boundary pattern), also `:146`.
- Expected: ADR 0024 / docs/knowledge.md: "Catalog alias to subject/targets" derivation from the question; Korean/Japanese questions are the pilot data (spec S07 Scope: "NFKC normalization, literal terms, CJK n-grams, catalog alias to subject_ids"). REVIEW.md class: "rejects a whole-word match next to CJK, accents or particles".
- Actual: the lookbehind/lookahead for an ASCII alias is `(?<![\w])` / `(?![\w])`. In Python `\w` includes Hangul, Kana and Han. So an ASCII alias directly followed (or preceded) by a Korean/Japanese particle or word is not recognised. No typed target is derived; the question only keeps the literal term `nike`, so catalog aliases (`나이키`, `ナイキ`) and typed-target ranking (first rank key) are not applied. Same class: a multi-word alias is missed when the question has a double space, newline or hyphen between the words.
- Reproduction (p1.py, p6.py), catalog brand `nike` with aliases `나이키`, `ナイキ`; brand `rb` "Rare Beauty":
```
'Nike is popular' -> ('popular',) (('c1', 'brand', 'nike'),) literal ()
'Nike는 인기 있나요?' -> ('nike', '인기', '있나요') () literal ('insufficient_single_character_cjk',)
'Nikeの靴' -> ('nike', 'の靴') () literal ()
'Nike신발' -> ('nike', '신발') () literal ()
'COSRX는 어때요' -> targets [] terms ('cosrx', '어때요')
'COSRX가 인기' -> targets [] terms ('cosrx', '인기')
'Nike를 추천' -> targets [] terms ('nike',)
'Nikeを探して' -> targets [] terms ('nike', 'を探して')
'nikeって' -> targets [] terms ('nike', 'って')
'Rare Beauty blush' -> targets ['rb'] terms ('blush',)
'Rare  Beauty blush' -> targets [] terms ('beauty', 'blush', 'rare')
'Rare\nBeauty blush' -> targets [] terms ('beauty', 'blush', 'rare')
'rare-beauty blush' -> targets [] terms ('beauty', 'blush', 'rare')
```
  The same alias followed by an ASCII space or by punctuation (`Nike、Adidas`, `(Nike)`, `【Nike】新作`) is found, so the miss is caused by the CJK neighbour alone.
- Instances in the class: ASCII alias + Hangul particle (2), + Kana/Han (3), + Hangul noun (1), whitespace/hyphen variants of multi-word alias (3). Side effect on the same inputs: `'나이키는 어때?'` gets diagnostic `insufficient_single_character_cjk` although the leftover `는` is only a particle (mode is `literal` with a target).
- Input: real (Korean/Japanese questions with Latin brand names; catalog entries are a documented user path).

## S07-R3-L2-2  MAJOR  tag: hostile-input, text-unicode (explicit input corrupted by unbounded `str.replace`)

- Location: `src/smi_knowledge/queries/scope.py:134-136` (exclusion values removed from prose) and `:149-150` (matched aliases removed from prose).
- Expected: docs/knowledge.md: derived terms are the literal interests of the original question/brief; ADR 0024: "A small versioned multilingual function-word list ... Informative nonmatches remain empty". Removing a matched alias or an exclusion value must not change other words.
- Actual: both removals use `prose.replace(value, ' ')` with no word boundary, so every occurrence inside other words is cut out. The remaining pieces become one- and two-letter terms (`p`, `s`, `y`, `re`, `m`, `l`), which are then positive interests that match any text containing that token.
- Reproduction (p1.py, p3.py):
```
'AI mail tips' -> ('l', 'm', 'tips') (('c1', 'brand', 'ai'),) literal ()          # alias 'ai' also cut out of 'mail'
'ai maintain training' -> ('m', 'n', 'ning', 'nt', 'tr') (('c1', 'brand', 'ai'),) literal ()
exclusion fragment -> ('bo', 'icted', 'lip', 'lipsticks', 'p', 'tint') ...         # exclude criterion value 'red'; objective 'bored predicted red lipsticks'
exclusion ad -> ('idas', 'lip', 're', 's', 'y') ...                                 # exclude criterion value 'ad'; objective 'adidas ready ads'
```
  `bored`, `predicted`, `adidas`, `ready`, `ads` are lost as interests; garbage fragments take their place.
- Instances: alias removal (2 probes), exclusion removal (2 probes). Both feed `derive_scope` for questions (alias) and briefs (alias and exclusion).
- Input: real (a short catalog alias such as `AI`, `LG`, `TV`; an exclude criterion with a short common value is a valid Brief: operator `exclude`, free text value).

## S07-R3-L2-3  MINOR  tag: text-unicode (fragment of a longer word accepted as alias)

- Location: `src/smi_knowledge/queries/scope.py:145`.
- Expected: REVIEW.md class "Text matching that accepts a fragment of a longer word".
- Actual: boundary lookarounds are added only when the alias edge character is ASCII alphanumeric. An alias that starts or ends with an accented/non-ASCII Latin letter has no boundary on that side, so it matches inside longer words; the cut-out leaves fragments as terms.
- Reproduction (p1.py), catalog brand `cafe` name `Café`, alias `élan`:
```
'cafés near me' -> ('near', 's') (('c1', 'brand', 'cafe'),) literal ()
'cafétéria menu' -> ('menu', 'téria') (('c1', 'brand', 'cafe'),) literal ()
```
  `cafétéria` is a different word but yields the typed target `cafe` and the term `téria`.
- Instances: leading edge (`élan` has the same missing lookbehind) and trailing edge (`café`).
- Input: real path (catalog alias with accent), but no accented alias exists in the tree: MINOR as a rare reachable input.

## S07-R3-L2-4  MAJOR  tag: hostile-input (negation/exclusion text treated as a positive interest)

- Location: `src/smi_knowledge/queries/scope.py:114-117` (question) and `:121-128` (brief prose and criteria).
- Expected: REVIEW.md class "Exclusion or negation text treated as a positive interest"; docs/knowledge.md (new section): "Human briefs use ... positive literal criteria/prose; generated profiles, exclusions as positive interests and inferred geography are excluded." No contract row states how a question negation is handled; the class in REVIEW.md is the cited rule.
- Actual: only a structured `operator='exclude'` criterion is kept out of positive terms. Negation words in the question text or in the brief's `objective`/`original_input` prose are not recognised. The negated brand becomes the top-ranked typed target (rank key 1 is `target_hit`) and the negation word becomes a literal term.
- Reproduction (p4.py), catalog brand `nike` aliases `나이키`, `ナイキ`:
```
'show posts without Nike' -> ('without',) (('c1', 'brand', 'nike'),) literal
'not Nike please' -> ('not',) (('c1', 'brand', 'nike'),) literal
'나이키 제외하고 보여줘' -> ('보여줘', '제외하고') (('c1', 'brand', 'nike'),) literal
'ナイキ以外の投稿' -> ('以外の投稿',) (('c1', 'brand', 'nike'),) literal
'posts that do not mention Nike' -> ('not',) (('c1', 'brand', 'nike'),) literal
'Nike -adidas' -> ('adidas',) (('c1', 'brand', 'nike'),) literal
brief prose negation -> ('alcohol', 'content', 'lip', 'not', 'sponsored', 'tint') (('c1', 'brand', 'b1'),) accounts
```
  The last line: objective "creators who do not post sponsored content or alcohol" makes `sponsored`, `content`, `alcohol` positive interests of the current comparison.
- Instances: English (3), Korean (1), Japanese (1), `-term` syntax (1), brief prose (1).
- Input: real. Severity MAJOR only if the review lead accepts the REVIEW.md class without a contract row; otherwise MINOR.

## S07-R3-L2-5  MAJOR  tag: text-unicode (generic words become literal interests; "informative nonmatches remain empty" fails)

- Location: `src/smi_knowledge/queries/scope.py:16` (`FUNCTION_WORDS`) with `:151` and `src/smi_ingestion/retrieval/terms.py:29-46` (apostrophe splits a word).
- Expected: ADR 0024: "A small versioned multilingual function-word list permits diagnosed generic browsing. Informative nonmatches remain empty."
- Actual: the list lacks `i` and other pronouns/auxiliaries. Apostrophes split contractions and possessives into fragments (`what's` -> `what`,`s`; `mcdonald's` -> `mcdonald`,`s`; `l'oréal` -> `l`,`oréal`), and the one-letter fragments are not function words. Each becomes an OR interest and matches any post containing that one-letter token.
- Reproduction (p1.py, p5.py; `_matches` is the real selection predicate; documents contain no Nike):
```
"What's Nike doing" -> ('doing', 'nike', 's') () literal ()
'I want posts about Nike' -> ('i', 'nike', 'want') () literal ()
"McDonald's promo" -> ('mcdonald', 'promo', 's') () literal ()
"L'Oréal serum" -> ('l', 'oréal', 'serum') () literal ()
'I want posts about Nike' terms ('i', 'want') | doc 'I love my new shoes' | hits ['i'] | matched = True
"What's Nike doing" terms ('doing', 's') | doc "it's a nice day" | hits ['s'] | matched = True
"McDonald's promo code" terms ('code', 'mcdonald', 'promo', 's') | doc "that's what she said" | hits ['s'] | matched = True
"L'Oréal serum" terms ('l', 'oréal', 'serum') | doc 'l love this' | hits ['l'] | matched = True
```
  (In the `Nike` rows `Nike` is not in a catalog, so it is only a literal term.)
- Instances: `i`, `s`, `l`, `want`; contraction/possessive fragments for `'s`, `'t`, `'re`, `'ll` all take the same path.
- Input: real (ordinary English questions; no synthetic text).

## S07-R3-L2-6  MAJOR  tag: hostile-input, text-unicode (structural field values indexed as user text)

- Location: `src/smi_ingestion/retrieval/terms.py:55-64` (`strings` visits every dict/list value), used by `src/smi_ingestion/retrieval/lifecycle.py:46-51` (rebuild) and `src/smi_ingestion/retrieval/candidates.py:122-126` (verification).
- Expected: `strings()` docstring "keys and placeholders are not text"; docs/knowledge.md: "Text matches individual observed assertion values, native identities or supported published interpretation values"; ADR 0024 "Native identity and observed caption/handle values have equal weight". Platform, namespace, kind, URL scheme/host and timestamp digits are not caption or handle text. "Informative nonmatches remain empty."
- Actual: every selected observed field value is indexed and verified as text, including the dict value of `author_account` (platform, namespace, kind), the `post_url` string and the `published_at` ISO string. Questions that mention a platform, a year or a number then match every post of that platform/period, regardless of caption. Fixtures in the tree (`tests/support/retrieval.py`, adapters) produce exactly these fields and `select_run` selects all assertions by default.
- Reproduction (p8.py; one post whose caption is `making dinner tonight`, fields as the adapters emit them; `_matches` is the real predicate):
```
'Which TikTok videos mention Glowdrop?' ('glowdrop', 'tiktok', 'videos') hits by field: {'post_url': ['tiktok'], 'author_account': ['tiktok']} | selected: True
'Glowdrop posts from 2025' ('2025', 'glowdrop') hits by field: {'published_at': ['2025']} | selected: True
'Top 10 Glowdrop posts' ('10', 'glowdrop', 'top') hits by field: {'published_at': ['10']} | selected: True
'Glowdrop on https://www.tiktok.com' ('com', 'glowdrop', 'https', 'tiktok', 'www') hits by field: {'post_url': ['com', 'https', 'tiktok', 'www'], 'author_account': ['tiktok']} | selected: True
```
  and p7.py: `index_terms(['post-native-id-1', {'platform':'tiktok','namespace':'tiktok.user','kind':'account','native_id':'mina_beauty'}])` -> `['w:1', 'w:account', 'w:beauty', 'w:id', 'w:mina', 'w:native', 'w:post', 'w:tiktok', 'w:user']`.
- Instances: `author_account` dict values, `post_url`, `published_at` (month/day/year digits and time digits). Metric rows are not affected (value is NULL).
- Input: real (adapter output shapes; questions naming a platform or a year are ordinary).

## S07-R3-L2-7  MAJOR  tag: hostile-input (valid input rejected by an undocumented bound)

- Location: `src/smi_knowledge/queries/scope.py:156-157`.
- Expected: docs/knowledge.md (changed in this range): "`ask` accepts a human question of at most 4,000 UTF-8 bytes". The Brief contract (`src/smi_campaigns/contracts.py:73-94`) puts no length bound on `objective`/`original_input`, and the UI field is a free textarea "Campaign needs in your own words". The bounds 64 terms / 256 characters / 100 targets are not documented (`git grep derived_scope_too_large` finds only the raise).
- Actual: `derive_scope` raises `EvidenceError('derived_scope_too_large')` when the input yields more than 64 distinct terms, or any term longer than 256 characters. The question or brief is not truncated; the action fails (the UI shows the generic "action could not be completed" message).
- Reproduction (p2.py, p4.py):
```
70 words 549 ('EXC', 'EvidenceError', 'derived_scope_too_large')
jp long unpunct 273 ('EXC', 'EvidenceError', 'derived_scope_too_large')
ko 65 words ('EXC', 'EvidenceError', 'derived_scope_too_large')
nested/huge ('EXC', 'EvidenceError', 'derived_scope_too_large')       # 'x'*5000 (a 5000-char token)
69 distinct words; 601 chars
long original_input -> EXC EvidenceError derived_scope_too_large      # Brief.original_input, valid Brief, prepare_current_comparison path
```
  A 16-word question gives 8 terms and works (`normal 16 words`).
- Instances: `ask` (question, `/knowledge/questions`, `ask-knowledge`), `prepare_current_comparison` (brief prose `original_input`/`objective`, `src/smi_campaigns/store.py:363-367`), graph search text (`src/smi_knowledge/graph/store.py:290`, `GraphScope.text` up to 500 characters, same raise; not run end to end, needs database).
- Input: real (a 600-character marketer brief; a 70-word question). The 5000-char token and the 273-char unpunctuated Japanese run are rare.

## S07-R3-L2-8  MINOR  tag: text-unicode (format characters and unpaired marks split words)

- Location: `src/smi_ingestion/retrieval/terms.py:33` (`unicodedata.category(char)[0] not in 'LN'` ends a run).
- Expected: ADR 0024: "Tokenization uses Unicode letter/number runs"; REVIEW.md: no fragment of a longer word matches.
- Actual: after NFKC+casefold, characters of category Mn/Cf (combining marks that do not compose, soft hyphen, ZWSP, ZWJ, variation selectors) are treated as separators. Casefold of `İ` gives `i` + U+0307, so the word breaks after `i`.
- Reproduction (p1.py, p2.py):
```
'İstanbul' ('i', 'stanbul') (['w:i', 'w:stanbul'], False)
'istanbul' ('istanbul',) (['w:istanbul'], False)
'stanbul' ('stanbul',) (['w:stanbul'], False)
{'stanbul'} set()          # logical_hits(['İstanbul trip'], ('stanbul',)), logical_hits(['İstanbul trip'], ('istanbul',))
zwsp ('na', 'ike') ('na', 'ike')    # runs('na​ike'), runs('na­ike')
```
  A query `stanbul` matches a post saying `İstanbul` (fragment), a query `istanbul` does not; a caption with a soft hyphen or ZWSP inside `nike` is not found by `nike` and is found by the fragment `na`.
- Instances: U+0307 after `i` (Turkish), U+00AD, U+200B (probe), same class for U+200D inside a Korean run: `'나이키‍신발'` splits into `나이키`, `신발` (harmless there).
- Input: real source text can carry these characters (copy-pasted captions, Turkish names); none in the tree: MINOR.

---

## Probes run without a finding

- Query normalization: full-width Latin (`ＮＩＫＥ　ｓｈｏｅｓ` -> `nike`,`shoes`), half-width Katakana, NFD Hangul (`logical_hits` still matches `나이키`), casefold `Straße`/`STRASSE` equal, `ㅋㅋㅋ`, emoji next to Latin: all correct (p2.py, p9.py).
- Empty, whitespace-only (incl. U+3000) and punctuation-only questions: `browse`, no exception (p2.py).
- `index_terms` with 90,000-character CJK run and 20,000 words: bounded, `limited=True`, under 0.1 s (p9.py). A CJK run over 256 characters yields no terms, disclosed as limited (documented in ADR 0024).
- Deep nesting (5,000 levels) in an observed field value: `RecursionError` in `strings()` (p9.py). Synthetic: no adapter emits nested values. Not reported.
- Two-gram CJK rule and single-character CJK suppression match ADR 0024 text. Not reported.
- QueryScope bounds (text 500, platforms 10, limit, `scan_bound` 1..10000, `max_age_seconds` <= 2**53-1, bool/int types, UUID format) read and found consistent with docs; CLI abbreviations follow the existing parser convention.

## NOT RUN (needs database)

- Graph `search` replaces the caller's literal `text` by derived targets/terms when a catalog alias matches (`src/smi_knowledge/graph/store.py:290-296`; compiled scope has `text=''`). Pure part reproduced: `derive_scope(question='nike', ...)` returns `text=''`, `logical_terms=()`, one target. The effect on seed membership versus the old unfiltered graph seeds needs a database: POTENTIAL RISK only, not a finding.
- End-to-end selection counts for findings 5 and 6 on a database fixture (predicate `_matches` was run directly on the exact features `logical_hits` yields).
