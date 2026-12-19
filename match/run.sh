#!/bin/bash
# Run the replay harness over $MATCH_DIR/configs.json → $MATCH_DIR/results.json.
set -e
cd /home/user/ExTemporeCreare/engine
cp crates/bridge/src/paint.rs /tmp/claude-0/-home-user-ExTemporeCreare/0c65912c-202e-50e7-995f-a6731e287188/scratchpad/match/paint.rs.orig
cat "$MATCH_DIR/harness.rs" >> crates/bridge/src/paint.rs
CARGO_PROFILE_DEV_OPT_LEVEL=1 CARGO_PROFILE_DEV_DEBUG=0 CARGO_TARGET_DIR=/tmp/claude-0/etc-target-rel cargo test -j 2 -q -p etc-bridge replay_match 2>&1 | grep -E "^error|panicked|test result" | head -5 || true
cp /tmp/claude-0/-home-user-ExTemporeCreare/0c65912c-202e-50e7-995f-a6731e287188/scratchpad/match/paint.rs.orig crates/bridge/src/paint.rs
