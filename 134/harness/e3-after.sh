. "$(dirname "$0")/lib.sh"
SB=$HOME/e3; FE=ord-155-clock-rule
echo "# E3 $FE after the approved spec change (#134): rule only, lesson line proposed in the PR text"; date -u
seed e3 $FE
step grep -c "lessons.md" "$SB/.specs/features/$FE/design.md"
step grep -n "Touches" -A1 "$SB/.specs/features/$FE/design.md"
insb "$SB" $ORCH plan $FE
gen --lesson orders-api/src/test/java/com/acme/shop/orders/architecture/CodingRulesTest.java
step $ORCH task $FE 1 --sandbox "$SB"
echo; echo "## pr.md: Behaviour, Risk tier, Readiness"
for b in Behaviour "Risk tier" Readiness; do sed -n "/^### $b/,/^$/p" "$HOME"/.specter-run/runs/*/pr.md; done
step grep -c "^- Proposed lesson: .*Check: .CodingRulesTest.\.$" "$HOME"/.specter-run/runs/*/pr.md
step git -C "$SB" diff --stat "$(base_of 1)" refs/heads/orch/$FE/task-1
echo; echo "## the eval specs' citations, all five seeded into one sandbox (README, Approval)"
step sh "$R/examples/acme-shop/eval/sandbox.sh" "$HOME/all" --container
for f in ord-151-list-orders-page-tests ord-152-duplicate-order-cancelled ord-155-clock-rule ord-156-currency-rule-in-order-api ord-142-request-timestamp-validation; do sh "$R/examples/acme-shop/eval/seed-spec.sh" "$HOME/all" $f >/dev/null; done
insb "$HOME/all" python3 .specs/kit/scripts/spec_lint.py
insb "$HOME/all" python3 .specs/kit/scripts/spec_lint.py --cites
kept; date -u
