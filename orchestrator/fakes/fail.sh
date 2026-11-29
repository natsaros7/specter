#!/bin/sh
# Fake runner: fails without a report.
cat > /dev/null
echo "boom" >&2
exit 1
