#!/bin/sh
# Fake token_cmd: prints $HOME/tok.out, exits with $HOME/tok.rc (default 0).
cat "$HOME/tok.out"; exit "$(cat "$HOME/tok.rc" 2>/dev/null || echo 0)"
