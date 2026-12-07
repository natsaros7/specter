#!/bin/sh
# Fake builder: gen.sh's edit, and `chmod -x` on the executable fixture file run.sh (a mode slip, v160 task 3).
chmod -x run.sh
exec /bin/sh "$(dirname "$0")/gen.sh" "$@"
