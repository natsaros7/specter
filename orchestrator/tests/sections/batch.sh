if sect batch "slice 3 batches: formation (task 14), the plan comment and gate locks, verdict, task_start batch (task 15), v490 tasks 1 to 4"; then
ut=$(python3 -B "$O/tests/batch_test.py" 2>&1) || fail "batch: batch_test.py failed (v090 task 14): $ut"
ut=$(python3 -B "$O/tests/shared_state_test.py" 2>&1) || fail "batch: shared_state_test.py failed (v090 task 15): $ut"
ut=$(python3 -B "$O/tests/ready_test.py" 2>&1) || fail "batch: ready_test.py failed (v490 task 1): $ut"
ut=$(python3 -B "$O/tests/merged_test.py" 2>&1) || fail "batch: merged_test.py failed (v490 task 2): $ut"
ut=$(python3 -B "$O/tests/order_gate_test.py" 2>&1) || fail "batch: order_gate_test.py failed (v490 task 3): $ut"
ut=$(python3 -B "$O/tests/batch_loop_test.py" 2>&1) || fail "batch: batch_loop_test.py failed (v490 task 4): $ut"
fi
