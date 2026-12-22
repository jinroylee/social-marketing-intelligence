NO CANDIDATES

Probes ran against pinned HEAD `560e3546009ce1631f95d864cb803bcaa43f0309`; source status stayed clean.

1. Real GC1/GR1 public read paths, serial managed PostgreSQL run:

   `/Users/makinarocks/workspace/personal/social-marketing-intelligence/.scratch/pilot-roadmap/tools/dbtest_lock.sh --managed review -- uv run --locked python -B -m pytest -q -s /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l2/test_hostile_gr1.py --basetemp=/Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l2/tmp -o cache_dir=/Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l2/pytest-cache`

   Literal output (full copy: `l2/managed-db.log`):

   ```text
   GR1 scope tamper cases: 81 non-200: []
   GR1 stored producer_id length 0 http 200 data_status stored_state_unreadable
   GR1 stored producer_id length 5000 http 200 data_status ok
   GR1 stored producer_id length 1100000 http 200 data_status ok
   GR1 stored method_version length 0 http 200 data_status stored_state_unreadable
   GR1 stored method_version length 5000 http 200 data_status ok
   GR1 stored method_version length 1100000 http 200 data_status ok
   GC1 exact replay over four damaged scope shapes: duplicate
   GC1/GR1 Unicode and negation passthrough cases: 21 byte-identical
   .
   1 passed in 9.20s
   ```

   SQL tampering covered every saved-scope field with JSON null, list, object, boolean, string and signed `10**400`; all three numeric bounds with signed 4,300/5,000-digit integers and `1e400`; depth 17, 5,000 and 10,000; empty and oversized producer/method values. Reads used the real new registered routes, owner and PostgreSQL connection. Exact command replay was tested over JSON null, list, object and unknown string scope. DB permission was released after this run.

2. Real client functions, display schema and mounted screen over synthetic wire inputs:

   `node /Users/makinarocks/smi-h2/outputs/review/1989800833cc4a98ab2d28b78a8e5e5e/dispatches/S18-r3-review/l2/hostile-client.mjs`

   Literal output (`l2/hostile-client.log`):

   ```text
   Forms: 22 Unicode/negation texts unchanged; 8 hostile numeric spellings rejected; 500/501 emoji boundary; long and malformed URL search keys rejected.
   Display totality: 489 schema entries x 12 hostile values x EN/KO, no exception.
   Mounted Unicode labels: 22 distinct IDs retained, every label exact; fragments and NFC/NFD stay separate.
   Mounted screen hostile entity fields: 108 no uncaught exception.
   ```

   Text cases included CJK/Latin in both directions and Korean particles, `aster`/`asterisk`, NFC/NFD `Café`, `cafe`/`caféine`, full-width `ＡＳＴＥＲ`, `straße`/`STRASSE`, Turkish `İ`, one-character CJK, empty/space/punctuation/emoji, and `-aster`/`not aster`/`without aster`. Hostile numbers included leading zeros, exponent form, full-width digits, 5,000 digits and one million digits. URL search probes included traversal, one million characters, NUL and a lone surrogate. Mounted wrong-type probes covered label, identity, basis, attributes, metrics, unknowns, support, catalogs and aliases. Text is displayed/passed through in this change, rather than newly matched by a client predicate.

No new CLI or filesystem persistence path exists in this product diff; geometry is screen memory only, so abbreviated CLI flags and first filesystem-save failures are not applicable. Retired-page parity was excluded as assigned.
