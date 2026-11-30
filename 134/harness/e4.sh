. "$(dirname "$0")/lib.sh"
SB=$HOME/e4; FE=ord-156-currency-rule-in-order-api
echo "# E4 $FE"; date -u
seed e4 $FE
insb "$SB" $ORCH plan $FE
gen orders-api/src/main/java/com/acme/shop/orders/order/OrderService.java orders-api/src/main/java/com/acme/shop/orders/partner/grpc/PartnerOrdersService.java orders-api/src/test/java/com/acme/shop/orders/partner/PartnerOrdersCommitTest.java orders-api/src/test/java/com/acme/shop/orders/architecture/ServiceBoundaryTest.java .specs/system/data-flows.md
step $ORCH task $FE 1 --sandbox "$SB"
tier | sed "s|$BASE|\$R1PF|g"; kept; date -u
