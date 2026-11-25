#!/bin/bash
# The load: the parallel suite subset with -n auto in the background; meanwhile the two AC3 tests run 20 times.
set -u
uv run --locked pytest -q -n auto --tb=short tests/test_runtime_tick.py tests/test_runtime_maintenance.py tests/test_runtime_monitoring.py tests/test_h1_record.py tests/test_h3_registries.py tests/test_h3_docs_freshness.py > "$1/ac3-load-suite.log" 2>&1 &
load=$!
sleep 5
pass=0; fail=0
for i in $(seq 20); do
  if uv run --locked pytest -q -p no:randomly --tb=short \
      tests/test_h3_docs_freshness.py::test_c5_doubling_the_base_chain_depth_keeps_time_bounded \
      tests/test_h3_registries.py::test_h3r3_c4_doubling_the_template_depth_keeps_time_bounded >> "$1/ac3-repetitions.log" 2>&1; then
    pass=$((pass+1)); echo "run $i: 2 passed (load running: $(kill -0 $load 2>/dev/null && echo yes || echo no))"
  else
    fail=$((fail+1)); echo "run $i: FAILED"
  fi
done
wait $load; echo "load suite exit=$? : $(tail -1 "$1/ac3-load-suite.log")"
echo "AC3 repetitions: $pass of 20 passed, $fail failed"
