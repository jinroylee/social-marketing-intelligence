# C6 vote: claude-1

Vote: REAL. Severity: MINOR (the contract and docstring misstate the generated class, which is doc drift; no wrong product result). own_repro=true.

Requirement: docs/development.md:195 says "In the row, state the character class or value class of the generated input. Also state each excluded input and its known limit." H4-R0-1 says "state that limit in the row".
- E7 (contract row) gives the class as "emoji that have no compatibility decomposition". text.py:18 and the empty_like_text docstring (text.py:67) say the same. But text.py:20 generates only U+1F600-U+1F64F.
- E21 gives only "case, Unicode-form and backslash aliases (KL11)" as excluded, and it accepts `é/x` (NFC). hostile.py:32 limits names to `[a-z0-9_-]`, so it also drops NFC non-ASCII, `.`, space, `~`, `+` and `@`. The row does not state this limit.
- "Keep to the class" is not broken, because the generated set is a subset of the class. The defect is that the stated class is not the generated class.

Own probe (OUT/scratch-vote-C6-claude-1/probe.py, run through the managed wrapper at bff051d, run review-20261129154322-50941):
```
EMOJI 0x1f600 0x1f64f 80
So chars U+1F000-1FAFF no decomposition: 2199
'🌸' True False ((), (), 'browse')
'❤️' True False ((), (), 'browse')
'🇰🇷' True False ((), (), 'browse')
'👍🏽' True False ((), (), 'browse')
'👨‍👩' True False ((), (), 'browse')
chars in valid generated paths: -/0123456789_abcdefghijklmnopqrstuvwxyz
'café/x' True never generated
'a.b/x' True never generated
'.git/x' True never generated
'a b/x' True never generated
'~/x' True never generated
'a+b/x' True never generated
'a@b/x' True never generated
'.../x' True never generated
```
Columns: no decomposition, in EMOJI, scope. Paths: 2,000 examples of hostile_paths().

Why MINOR and not MAJOR: every input that is never generated gets the documented result today (`browse`, `_path` True). So the gap hides no wrong product result. It only overstates what the generated tests cover in E7 and E21. The fix is in the row and the docstring: state the block and alphabet limits, or widen the strategies.

{"candidate":"C6","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
