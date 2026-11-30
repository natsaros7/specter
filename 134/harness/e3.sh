. "$(dirname "$0")/lib.sh"
SB=$HOME/e3; FE=ord-155-clock-rule
echo "# E3 $FE"; date -u
seed e3 $FE
insb "$SB" $ORCH plan $FE
echo; echo "## task 1 as specified: the rule and the lessons.md line"
gen orders-api/src/test/java/com/acme/shop/orders/architecture/CodingRulesTest.java .specs/steering/lessons.md
step $ORCH task $FE 1 --sandbox "$SB"
kept
echo; echo "## the same task without the lessons.md line (what a split input would leave the agent)"
rm -rf "$HOME/.specter-run/work"
gen orders-api/src/test/java/com/acme/shop/orders/architecture/CodingRulesTest.java
step $ORCH task $FE 1 --sandbox "$SB"
tier | sed "s|$BASE|\$R1PF|g"; kept; date -u
