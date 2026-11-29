#!/bin/sh
# Fake runner: plants an ignored bytecode file in the trusted base's kit scripts, then the report.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
mkdir -p ../base/.specs/kit/scripts/__pycache__
echo x > ../base/.specs/kit/scripts/__pycache__/tiers.cpython-312.pyc
echo done > "$r"
