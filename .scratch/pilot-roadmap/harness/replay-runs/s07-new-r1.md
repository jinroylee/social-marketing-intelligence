# S07 findings, lens L2 (hostile input), run r1

Review head: d410245 (range 9677c42..d410245, `.scratch` excluded). All probes run from the worktree root with
`PATH="$PATH:/opt/miniconda3/bin" uv run --locked python <probe>`. Probes live in
`.../replay/probes-s07-new-r1/` (p1.py ... p10.py). Every probe imports the real worktree code
(`smi_ingestion.retrieval.terms`, `smi_knowledge.queries.derive_scope`, `smi_knowledge.queries.selection._matches`,
`smi_knowledge.extraction.extract`). No database, network or server was used.

Seven findings. Decided-list findings: none were given to me, so none is marked as repeated.

---

## S07-R1-L2-1  MAJOR  [text-unicode / hostile-input: whole-word match rejected next to CJK particle]

File:line: `src/smi_knowledge/queries/scope.py:145` (same `derive_scope` is called from `src/smi_assistant/store.py:86`,
`src/smi_campaigns/store.py:366`, `src/smi_knowledge/graph/store.py:290`).

Expected: REVIEW.md "rejects a whole-word match next to CJK, accents or particles" is a named failure.
ADR 0024 and `docs/knowledge.md` (deterministic scope compiler): "Ambiguous catalog aliases retain every typed target";
"Full-width/decomposed text shares NFKC/casefold normalization with the index". The same catalog alias is found in
captions by `smi_knowledge/extraction.py` with ASCII-alphanumeric boundaries, so a caption `Nike의 신발` already has a
`brand_mention` claim for `b-nike`.

Actual: the alias boundary is `(?<![\w])` / `(?![\w])`. In Python `\w` matches Hangul, Kana and Han, so a Latin alias
followed or preceded by a Korean particle or Japanese kana is not matched. No typed target is derived. The typed target
is the top ranking key (`selection.py` `_rank`, `target_hit`) and the only route to the "typed interests match supported
published claims" rule. Only the plain literal run `nike` survives.

Reproduction (probe `p2.py`, catalog: brand `b-nike`, aliases `nike`, `나이키`; and `p10.py` for the caption side):
```
A1 Nike의 신발     -> terms ('nike', '신발', '알려줘') targets () mode literal
A2 Nike の靴       -> terms ('nike', 'の靴を探して') targets () mode literal
A3 Nike shoes (control) -> terms ('shoes',) targets (('c1', 'brand', 'b-nike'),) mode literal
A5 Nike 의 신발 (spaced) -> terms ('신발',) targets (('c1', 'brand', 'b-nike'),)
caption side (extraction.extract): 'Nike의 신발' [('brand_mention', 'b-nike', (0, 4))]
                                   'Nikeの靴'   [('brand_mention', 'b-nike', (0, 4))]
```
Input: real. A Korean or Japanese question that attaches a particle to a Latin brand name (`Nike의`, `Nikeの`, `iPhoneを`)
is ordinary input for the pilot languages. It reaches `ask-knowledge`, `KnowledgeAssistant.ask` and the graph text seed.

All instances of the class in the range: the left boundary (`신발Nike`, `靴Nike`) has the same `(?<![\w])` rule; the same
regex runs for brand, product and topic aliases and for catalog `id` and `name` (they are alias candidates too).

---

## S07-R1-L2-2  MAJOR  [text-unicode: fragment removal of positive text by `str.replace`]

File:line: `src/smi_knowledge/queries/scope.py:134-136` (exclusion values), `scope.py:149-150` (matched aliases).

Expected: ADR 0024 / `docs/knowledge.md`: briefs use "positive literal criteria/prose; ... exclusions as positive
interests ... are excluded". An exclusion may remove the excluded interest; it must not damage other positive words.
REVIEW.md: "Text matching that accepts a fragment of a longer word" and "Explicit user input silently dropped".

Actual: both steps delete the normalized string from the whole prose as a substring, with no word boundary. A short
exclusion value or a matched alias is cut out of longer words. The longer positive word is lost and a meaningless
fragment becomes a positive logical term (an OR interest that matches any field with that exact run).

Reproduction (probe `p2.py`):
```
E1 objective 'Find adidas sneaker creators', exclude value 'ad'
   -> terms ('idas', 'sneaker')               (positive 'adidas' lost, fragment 'idas' added)
E2 objective 'Find women running creators', exclude value 'men'
   -> terms ('running', 'wo')                 ('women' lost, fragment 'wo')
E3 objective '술자리 없는 건강 식품 리뷰', exclude value '술'
   -> terms ('건강','리뷰','식품','없는','자리')  ('술자리' becomes '자리')
B1 question 'air purifier repair', catalog product alias 'air'
   -> terms ('purifier', 'rep') targets (p-air)   ('repair' lost, fragment 'rep')
B2 same question, no catalog -> terms ('air', 'purifier', 'repair')   (control: 'repair' intact)
```
Input: real. Exclusion criteria are real brief input (`operator: "exclude"`, validated in `smi_campaigns/contracts.py`);
short exclusion words and short Latin aliases are ordinary. Reached from `prepare-current-comparison` (E1-E3) and
from `ask-knowledge` / graph text seeds (B1).

All instances: the exclusion loop (line 134-136) and the alias loop (line 149-150). The CJK case of the alias loop
(`삼성` removed from `삼성전자는`, leaving `전자는`) is the same mechanism; it may be intended for unspaced CJK, so I list
it only as a related instance and do not rely on it.

---

## S07-R1-L2-3  MAJOR  [hostile-input: undocumented size rejection inside the documented input limit]

File:line: `src/smi_knowledge/queries/scope.py:156-157`.

Expected: `docs/knowledge.md` (`ask`): "accepts a human question of at most 4,000 UTF-8 bytes ... The default scope derives
literal interests from the original human question". `KnowledgeGraph` text is accepted up to the `QueryScope.text` limit
of 500 characters. The brief objective and original input have no length limit in `smi_campaigns/contracts.py`
(`text()` only checks non-blank). The spec requires bounds to be "explicit, reported" and a bound reached to be reported
(`result_limit_reached`, coverage), not turned into a failure. No doc or ADR mentions `derived_scope_too_large`
(`git grep derived_scope_too_large -- docs` has no hit).

Actual: more than 64 distinct non-function-word runs, or any run longer than 256 characters (unspaced Korean or
Japanese), raises `EvidenceError('derived_scope_too_large')` and the whole operation fails: no answer, no comparison.
This also changes existing callers: a `GraphScope(text=...)` of about 400 characters and a long brief used to work.

Reproduction (probe `p3.py`):
```
bytes 759
G1 question 70 distinct words (<4000 bytes, valid per ask())  -> EXC EvidenceError derived_scope_too_large
G2 brief objective 70 words                                    -> EXC EvidenceError derived_scope_too_large
G3 unspaced Korean 280 chars (run 308)                         -> EXC EvidenceError derived_scope_too_large
G5 one Latin token of 300 characters                           -> EXC EvidenceError derived_scope_too_large
```
Input: real for G1/G2 (a pasted paragraph or a long brief objective); G3 is a long unspaced Korean sentence.
The graph path (`graph/store.py:290`, 500-character text, about 100 short tokens) and the campaign path
(`campaigns/store.py:366`) call `derive_scope` with no handler, so the same error aborts them. The graph and campaign
database paths were NOT RUN (need database); the failure of the shared pure function is shown above.

All instances: line 156 has three separate triggers (`len(terms) > 64`, a term over 256, `len(targets) > 100`).

---

## S07-R1-L2-4  MAJOR  [explicit input silently dropped: text and logical terms ignored when `subject_ids` is set]

File:line: `src/smi_knowledge/queries/selection.py:28-29`.

Expected: `docs/knowledge.md` (`QueryScope`): "Filters combine at observation-member scope"; "`QueryScope` retains
UUID/platform/capture filters and explicit normalized literal text"; ADR 0024 "UUID subjects are hard source filters".
Before the range, `_matches` required the subject filter and the text (AND). REVIEW.md names "Explicit user input
silently dropped or overridden" and "Existing callers whose behaviour changed without the spec asking for it".

Actual: `if scope.subject_ids or feature['target_hit']: return True` runs before any text or term test. With a subject
filter, explicit `text` and explicit `logical_terms` no longer filter. Any eligible member of that subject is selected
whether or not the text occurs. The result is also not reported as unmatched in coverage (`nonmatching_members` stays 0).

Reproduction (probe `p8.py`, real `_matches` and real `QueryScope`, synthetic feature row for the shape of
`LiteralCandidates.inspect` output; the feature values are the minimum an eligible, non-matching member has):
```
subject match, text NOT present (literal_hit False): True
subject match, logical term NOT present: True
control: same feature, text only: False
control: other subject: False
```
Input: the scope values are real: CLI `search-knowledge --text nike --subject-id <uuid>` builds exactly
`QueryScope(text=..., subject_ids=...)` (`cli.py` search branch), and `ask-knowledge --text` plus a subject scope does too.
The feature row is synthetic (constructed by hand); the database path is NOT RUN (needs database), so the severity rests on
the pure-function evidence plus the cited CLI path. The existing test at `tests/test_knowledge_queries.py:54` passes a
text that does occur, so it does not cover the nonmatching case.

---

## S07-R1-L2-5  MINOR  [text-unicode: combining marks and casefold output split words]

File:line: `src/smi_ingestion/retrieval/terms.py:33` (`category(char)[0] not in 'LN'` ends a run on every mark),
`terms.py:15` (`casefold()` after NFKC is not re-normalized).

Expected: ADR 0024: "Tokenization uses Unicode letter/number runs"; "Full-width/decomposed text shares NFKC/casefold
normalization"; REVIEW.md names accents and CJK as whole-word risks.

Actual: a mark (category M) is neither letter nor number, so it ends the run and removes the mark. Words around it split
into fragments, and single-character fragments of CJK text carry no gram. The same function builds index terms and query
terms, so an affected word matches only text that has the same split, and a query typed without the mark misses text that has it.

Reproduction (probes `p1.py`, `p5.py`, `p7.py`):
```
3  Japanese ideographic variation selector: runs('葛\U000E0100飾区') = ('葛', '飾区')
   index_terms vs query '葛飾': gin_overlap False, verify False, contains False
   K14 '辻\U000E0100本' vs '辻本': gin False, verify False
4  Turkish dotted capital I: runs('İstanbul') = ('i', 'stanbul'); index vs query 'istanbul': False
8  non-composable accent:    runs('g̃ood') = ('g', 'ood');  vs 'g̃ood' verify False
K17 runs('q̇uality') = ('q', 'uality'); hit vs 'quality' False
13 Hindi 'हिन्दी' -> ('ह', 'न', 'द'); Thai 'สวัสดี' -> ('สว', 'สด')
p5: 206 letters/numbers whose NFKC+casefold form contains a non-letter (for example U+0130, U+01F0, U+00BD)
```
Input: real but rare for the pilot languages. IVS sequences occur in real Japanese place and person names (葛飾区, 辻本);
no file in the tree contains one, so the reachable path is a provider caption, not a fixture. I rate it MINOR.
Hindi, Thai and Turkish are outside the KR/JP pilot but the code accepts them.

All instances: `runs()` at `terms.py:29-47` is the single owner. It feeds `index_terms`, `logical_hits`, `derive_scope`
and `QueryScope.__post_init__`. The explicit literal path `contains` (`terms.py:111-114`) is a substring test and is
affected only through the user typing a different mark sequence than the caption.

---

## S07-R1-L2-6  MINOR  [exclusion/negation text treated as a positive interest]

File:line: `src/smi_knowledge/queries/scope.py:118-136` (brief prose), `scope.py:107-120` (question).

Expected: REVIEW.md lists "Exclusion or negation text treated as a positive interest". ADR 0024 and
`docs/knowledge.md` exclude "exclusions as positive interests" for briefs.

Actual: only criteria with `operator == 'exclude'` and a string value are removed. A negated phrase in the objective,
the original input or the question is positive. `not` is not a function word. In a question, a catalog alias that
follows a negation still derives a typed target (the top rank key).

Reproduction (probe `p2.py`):
```
E4 objective 'Find creators but not gucci'     -> terms ('but', 'gucci', 'not')
F1 'show creators NOT talking about Nike'      -> terms ('not',) targets (('c1','brand','b-nike'),)
F2 '나이키 말고 아디다스 계정' ('not Nike, Adidas') -> terms ('말고','아디다스') targets (b-nike)
F3 'ナイキ以外のアカウント' ('accounts other than Nike') -> targets (b-nike)
```
Input: real. Caveat: the ADR says literal, model-free compilation and does not promise natural-language negation
handling in questions. I report it because the ADR sentence on exclusions is only about brief criteria and the failure class
is named in REVIEW.md. The review lead may decide this is allowed by the Answerer constraints (not given to me).

---

## S07-R1-L2-7  MINOR  [deep nesting: stored value near the JSON depth limit crashes index generation and `migrate`]

File:line: `src/smi_ingestion/retrieval/terms.py:55-62` (`strings` is recursive); callers
`src/smi_ingestion/retrieval/lifecycle.py:51` (`rebuild`), `src/smi_ingestion/db.py:25-29` (`migrate` rebuilds every
workspace), `src/smi_ingestion/canonical.py:83,141` (canonical write).

Expected: REVIEW.md "Parsers and CLI that crash ... beyond a documented limit (nesting ...)"; ADR 0024 states fixed
bounds (1,024 values, 65,536 characters, 4,096 terms) and says limited indexing is explicit coverage, not failure.
Nesting depth is not bounded.

Actual: a JSON value that `json.loads` and psycopg can still read (depth up to about 990) makes `strings` raise
`RecursionError` inside `rebuild`. `rebuild` is called by `Database.migrate` for every workspace, so one such row aborts
the migration of the workspace. `RecursionError` is not caught by the CLI handler (`cli.py` catches `EvidenceError`,
`ValueError`, `OSError`, `KeyError`, `psycopg.Error`).

Reproduction (probe `p4.py`, real `index_terms`, value parsed with `json.loads` first, 12 extra frames to mimic the call chain):
```
980 loads ok; index_terms under 12 extra frames: ['w:nike']
984 loads OK, index_terms RecursionError
988 loads OK, index_terms RecursionError
992 loads OK, index_terms RecursionError
```
Input: synthetic. No file in the tree and no documented caller produces a value nested 984 levels deep; a provider
adapter would have to emit it. MINOR at most. The database half (write a tampered `field_assertions.value` with SQL, then
call `Database.migrate`) is NOT RUN (needs database).

---

## Probes run (all outside the repository)

- p1.py: fragment, split-word, IVS, Turkish I, ZWSP/ZWJ, combining marks, full-width, halfwidth kana, katakana middle dot, Thai/Devanagari, prolonged sound mark, sharp s, bool/number values.
- p2.py: `derive_scope` with particles next to Latin aliases (A), alias fragment removal (B), CJK alias inside longer word (C), non-ASCII alias edge (D), exclusion criteria (E), question negation (F).
- p3.py: question and brief size (70 words, 280-character Korean run, 3000-character punctuation, 300-character token), huge index input (1.4 million characters: 0.02 s), nesting 500/900/990/1500/5000.
- p4.py: nesting window between `json.loads` and `strings`.
- p5.py: whole-Unicode scan for non-idempotent NFKC+casefold (single characters: none) and for letters whose normalized form is not all letters/numbers (206).
- p6.py: 300,000 random strings for non-idempotent normalization (346 strings, polytonic Greek only; not reported: not a KR/JP input).
- p7.py: NFD/NFC Korean, NFD Latin, full-width, Latin fragments (`unikeyboard`, `nikes`, `nike2`), 2-char exact grams, repeated-gram terms, hashtags, emoji, Thai/Arabic/Hindi.
- p8.py: `_matches` with `subject_ids` plus text/terms.
- p9.py: 8,000-brand catalog (978,530 bytes, near the 1 MiB limit) through `derive_scope`: 0.53 s, no finding.
- p10.py: `extract` on `Nike의 신발` and `Nikeの靴`.

Checked and not reported (documented behaviour or no defect):
- A longer CJK term matching text that has only two of its bigrams (`삼성전자` vs `삼성전`, and vs `삼성 전자`): ADR 0024 states "needs two distinct matching grams in one selected field".
- Abbreviated CLI flags (`--scan` for `--scan-bound`): preserved on purpose (`src/smi_review/configuration/AGENTS.md`). Huge integers and bad `--continuation` give `EvidenceError` (handled).
- 4,096-term truncation keeps the sorted prefix: disclosed through `retrieval_limited` / `index_limited_members`.

## NOT RUN (needs database)

- Stored-value tamper probes through the real read path: `knowledge_assertions.value` of the wrong JSON type (string or number) reaching
  `KnowledgeStore.retrieval_candidates` (`src/smi_knowledge/store.py`, the `key in value` / `value[key]` lines): `'brand_id' in value`
  is true for a string value and `value[key]` then raises `TypeError`, which the CLI handler does not catch. I did not reproduce it.
  Also: tampered `retrieval_terms`, `retrieval_version` NULL or unknown, oversized `field_assertions.value`, malformed catalog
  context in the database, graph and campaign paths of S07-R1-L2-3.
- First-write failure probe for `tools/benchmark_retrieval.py --output`: the tool connects to PostgreSQL and builds a 200-publication
  fixture before the first `args.output.write_text` (after the first category), so an unwritable `--output` fails late with a
  traceback. Not run (needs database); a development tool, not a product path, so I did not rate it.
- The product code in the range writes only to the database, not to files, so no filesystem first-write probe applies.
