. "$(dirname "$0")/lib.sh"
SB=$HOME/e2gap; FE=ord-152-duplicate-order-cancelled
echo "# E2 gap: task 1 ticked but not merged, then task 2"; date -u
seed e2gap $FE
gen orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java orders-api/src/test/java/com/acme/shop/orders/outbox/OrderOutboxIT.java
step $ORCH task $FE 1 --sandbox "$SB"
echo; echo "## tick task 1 by hand, no merge"
step sed -i.bak 's/^- \[ \] 1 /- [x] 1 /' "$SB/.specs/features/$FE/tasks.md"
rm -f "$SB/.specs/features/$FE/tasks.md.bak"
step git -C "$SB" -c user.name=t -c user.email=t@t commit -qam "tick task 1 without its merge"
gen .specs/domains/orders-api/requirements.md
step $ORCH task $FE 2 --sandbox "$SB"
b=$(base_of 2); echo "task 2 base: $b"
step git -C "$SB" merge-base --is-ancestor refs/heads/orch/$FE/task-1 "$b"
step git -C "$SB" grep -c "r1-preflight touch" "$b" -- orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java
kept; date -u
