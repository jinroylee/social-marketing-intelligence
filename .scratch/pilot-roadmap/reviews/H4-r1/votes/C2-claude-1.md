# C2 vote (claude-1)

Vote: REAL
Severity: MINOR (doc drift that misstates behaviour. The input is real: the recorded check collects all of `tests/`, and the documented reproduction runs one node ID. The `@reproduce_failure` blob still replays the exact example, so this is not an AC failure.)
own_repro: true

Evidence:
- docs/development.md:210 "With `derandomize=True`, each run generates the same examples"; :220 "the command runs the same
  examples again and gets the same failure". Contract AC7 asks the doc to say this.
- Hypothesis 6.170.15 `providers` has `_get_local_constants` / `CONSTANTS_CACHE`. It reads a pool of constants from the
  local modules that are loaded, so the examples a derandomized test gets depend on which product modules are imported first.
- Probe: scratch-vote-C2-claude-1/probe.py. It runs `@given` under the smi-check profile on three library strategies.
  Mode A imports only `edge_cases`. Mode B first imports the 149 product modules (this is close to full `tests/` collection).
  I ran each mode through dbtest_lock.sh --managed review at least twice:
    A explicit_text   100 f5ac24fe781833fe   (A, 2 runs: same)
    B explicit_text   100 efdd583ede3c21df   (B, 3 runs: same)
    A empty_like_text 100 b25ea63f1b9991b4
    B empty_like_text 100 619cd28c82a931ac
    A/B around_bound  100 e6ff568ce2d97221   (no difference in my probe)
  Diff:
    explicit_text differing 1 of 100 first [87]
      A#87 'Z'
      B#87 '<mark>'          <- a string constant from product source
    empty_like_text differing 1 of 100 first [85]
      A#85 '😃😾'
      B#85 '\n '
- Each command repeats exactly. But a node-ID run can load a different set of modules than the full-suite run, so it can
  generate different examples. A failure that the full run found on a product-constant example (example #87 above) might
  not happen again when you rerun the node ID. The two doc sentences claim that it always does. Only the
  `@reproduce_failure` blob replays the example reliably.

{"candidate":"C2","voter":"claude-1","vote":"REAL","severity":"MINOR","own_repro":true}
