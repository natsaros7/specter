if sect o12 "seeded property tests (tests/prop.py; PROP_SEED=<seed> replays a red run)"; then
python3 "$O/../tests/prop.py" && sh "$O/../tests/live_limits.sh" || fail "o12: a property or the live-check test failed (PROP_SEED replays)"
fi
