. "$(dirname "$0")/lib.sh"
SB=$HOME/e2; FE=ord-152-duplicate-order-cancelled
echo "# E2 $FE: two tasks, the handoff (fresh BASE)"; date -u
seed e2 $FE
insb "$SB" $ORCH plan $FE
echo; echo "## today: task 2 before task 1"
step $ORCH task $FE 2 --sandbox "$SB"
echo; echo "## task 1 (generator touches the order service and its outbox IT)"
gen orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java orders-api/src/test/java/com/acme/shop/orders/outbox/OrderOutboxIT.java
step $ORCH task $FE 1 --sandbox "$SB"
grep -A3 '^### Risk tier' "$HOME"/.specter-run/runs/*/pr.md | sed "s|$BASE|\$R1PF|g"
echo; echo "## today: task 1 pushed, not merged, task 2 again"
step git -C "$SB" log --oneline -3
step git -C "$SB" branch --list 'orch/*'
step $ORCH task $FE 2 --sandbox "$SB"
echo; echo "## the handoff: simulate the maintainer's merge and the batch tick"
step sh "$R/examples/acme-shop/eval/merge-task.sh" "$SB" $FE 1
step git -C "$SB" log --oneline --graph -5
insb "$SB" $ORCH plan $FE
echo; echo "## task 2 on top of task 1 (generator touches the domain requirements)"
gen .specs/domains/orders-api/requirements.md
step $ORCH task $FE 2 --sandbox "$SB"
b=$(base_of 2)
echo "task 2 base: $b"
step git -C "$SB" merge-base --is-ancestor refs/heads/orch/$FE/task-1 "$b"
step git -C "$SB" diff --stat "$b" refs/heads/orch/$FE/task-2
step sh "$R/examples/acme-shop/eval/merge-task.sh" "$SB" $FE 2
insb "$SB" $ORCH plan $FE
step git -C "$SB" log --oneline -- .specs/features/$FE/done.md
echo; echo "## negative: merge-task refuses a ticked task and a non-sandbox"
step sh "$R/examples/acme-shop/eval/merge-task.sh" "$SB" $FE 1
step sh "$R/examples/acme-shop/eval/merge-task.sh" "$HOME" $FE 1
kept; date -u
