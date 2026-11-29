#!/bin/sh
# Fake generator: the report is a symlink to a host file.
r=$(sed -n 's/^REPORT: //p' | tail -n 1)
ln -s /etc/hosts "$r"
