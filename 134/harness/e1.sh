. "$(dirname "$0")/lib.sh"
SB=$HOME/e1; FE=ord-151-list-orders-page-tests
echo "# E1 $FE"; date -u
seed e1 $FE
insb "$SB" $ORCH plan $FE
gen orders-api/src/test/java/com/acme/shop/orders/order/rest/OrderControllerIT.java
step $ORCH task $FE 1 --sandbox "$SB"
tier | sed "s|$BASE|\$R1PF|g"; kept; date -u
