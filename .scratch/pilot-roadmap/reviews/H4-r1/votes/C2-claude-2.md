# C2 vote (claude-2)

Vote: REAL. Severity: MINOR (doc drift that misstates behaviour; real input, real documented user path).

Requirement: contract AC7 "`uv run --locked python -m pytest <node id>` runs the same examples again"; docs/development.md:210
"With `derandomize=True`, each run generates the same examples, so the recorded run is repeatable" and :220 "the command
runs the same examples again and gets the same failure". Under Hypothesis 6.170.15 the examples depend on which modules are
loaded (constants pool), so a node-ID rerun can draw different examples than the recorded full `tests/` run.

Own reproduction at head bff051d (all through dbtest_lock.sh --managed review; files in scratch-vote-C2-claude-2/):
1. pytest, `-p no:cacheprovider -q -s --hypothesis-verbosity=verbose`:
   node ID `tests/test_edge_cases_composition.py::test_e9_explicit_text_is_kept` -> `1 passed, 1 warning in 0.69s`
   `tests -k test_e9_explicit_text_is_kept` -> `1 passed, 4975 deselected, 1 warning in 3.75s`
   cmp.py e9_alone.log e9_full.log:
     alone 100 full 100
     differing positions 2 [42, 82]
      #42 alone=example='ActorContext', | full=example='-n',
      #82 alone=example='Criterion', | full=example='.lock',
2. probe.py (A: edge_cases only; B: first import 41 smi_review modules), each mode run twice, identical per mode:
   A C2.1 explicit_with_derivable 100 19d57f1d97bc871f   B ... 100 10f09f9a9ba02ddf
   A C2.4 around_bound 100 41992f27a45ebd23              B ... 100 36e9c666ee95e809
   A C1.7 empty_like_text 100 84e442a3ad4f5e21           B ... 100 4619d434b995a3fc
   (A sample #42 '+00:00' vs B '<span>': module constants enter the drawn text.)

Why MINOR, not higher: each command alone repeats exactly (A twice identical), so the recorded run itself is repeatable
(Requirement 1 holds); only the claim that a node-ID rerun replays the recorded run's examples is wrong, on a small share
of examples (2 of 100 for e9). The printed `@reproduce_failure` blob (print_blob=True) still reproduces a failing example
exactly, so the doc's fallback path works.

{"candidate":"C2","voter":"claude-2","vote":"REAL","severity":"MINOR","own_repro":true}
