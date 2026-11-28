#!/bin/sh
# Fake runner: forks a background child (pid in "<report>.child") and hangs.
r=$(sed -n 's/^REPORT: //p' | head -n 1)
sleep 300 &
echo $! > "$r.child"
wait
