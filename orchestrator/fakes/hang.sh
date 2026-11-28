#!/bin/sh
# Fake runner: hangs and ignores SIGTERM, so only SIGKILL stops it.
cat > /dev/null
trap '' TERM
sleep 300
