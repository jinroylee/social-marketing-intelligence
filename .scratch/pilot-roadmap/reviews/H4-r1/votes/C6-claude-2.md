# C6 vote by claude-2

Vote: REAL
Severity: MINOR

Evidence (own probe at bff051d, OUT/scratch-vote-C6-claude-2/probe.py, run through dbtest_lock.sh --managed review; 3000 examples per strategy):
```
EMOJI 80 0x1f600 0x1f64f
generated non-space cps >0x2000 outside 1F600-1F64F: []
'🌸' True () () browse      '❤️' True () () browse      '🇰🇷' True () () browse
'👍🏽' True () () browse     '👨‍👩‍👧' True () () browse    '🚀' True () () browse
chars in valid generated paths: -/0123456789_abcdefghijklmnopqrstuvwxyz
'é/x' True  'café/x' True  'a.b/x' True  '.git/x' True  'a b/x' True  '~/x' True  'a+b/x' True  'a@b/x' True
```
Requirement text:
- Contract: "class:" states the domain of the generated values; "excluded:" names generated inputs that are left out, and the KL they belong to.
- H4-R0-1: keep each strategy to the class its row names "and state that limit in the row". H4-R0-2: exclude inputs "with the reason stated".
- E7 class: "strings of emoji that have no compatibility decomposition". The strategy generates only U+1F600-U+1F64F (80 code points); emoji outside that block (U+1F338, U+1F680, U+2764+VS16, flags, skin tones, ZWJ sequences) also have no compatibility decomposition (True above) and are never generated. Neither the row, the text.py comment nor the docstring states the range.
- E21 excluded: only "case, Unicode-form and backslash aliases (KL11)"; the row has no class: field. The generated valid names use only [a-z0-9_-], so NFC non-ASCII names, '.', space, '~', '+', '@' and dotted names are never generated, though `_path` accepts them (True above) and none of them is a KL11 alias. The hostile.py comment gives KL11 as the reason for the whole alphabet, which is not accurate for these.
Why MINOR: the strategies are subsets, not supersets, of the stated classes, so nothing wrong is asserted; the defect is an inaccurate class/excluded statement and a coverage gap. The out-of-range values I probed give the same results as the generated ones (browse / True), so no hidden product defect is masked. Fix is doc-level (state the range and the name alphabet in E7/E21 and the docstrings) or widening the strategies.

{"candidate":"C6","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
