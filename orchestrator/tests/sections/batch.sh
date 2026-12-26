if sect batch "slice 3 batch formation: Touches overlap, adjacent checkbox lines, max_agents (v090 task 14)"; then
ut=$(python3 -B "$O/tests/batch_test.py" 2>&1) || fail "batch: batch_test.py failed (v090 task 14): $ut"
fi
