. "$(dirname "$0")/lib.sh"
SB=$HOME/e5; FE=ord-142-request-timestamp-validation
echo "# E5 $FE"; date -u
seed e5 $FE
insb "$SB" $ORCH plan $FE
step $ORCH task $FE 1 --sandbox "$SB"
step $ORCH task $FE 2 --sandbox "$SB"
echo; echo "## state written: none expected (no work dir, no journal, no docker call)"
step ls -A "$HOME/.specter-run"
step test -e "$DOCKER_LOG"
kept; date -u
