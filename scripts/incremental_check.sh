#!/bin/bash
# Fresh build vs no-op update vs incremental-after-edit vs fresh-after-edit.
# usage: scripts/incremental_check.sh <corpus_dir> <file_to_edit_relative> <scratch_dir>
set -e
SRC=$1; TOUCH=$2; W=$3; U=${GRAPHIFY_DIR:-$(cd "$(dirname "$0")/../../graphify" && pwd)}  # graphify checkout
G="uv run --project $U graphify"
rm -rf $W; mkdir -p $W; cp -R $SRC $W/a; rm -rf $W/a/.git
(cd $W/a && $G update . >/dev/null 2>&1); cp $W/a/graphify-out/graph.json $W/1_fresh.json
(cd $W/a && $G update . >/dev/null 2>&1); cp $W/a/graphify-out/graph.json $W/2_noop.json
echo "// touched" >> $W/a/$TOUCH
(cd $W/a && $G update . >/dev/null 2>&1); cp $W/a/graphify-out/graph.json $W/3_touched.json
mkdir -p $W/b; cp -R $W/a $W/b/a; rm -rf $W/b/a/graphify-out
(cd $W/b/a && $G update . >/dev/null 2>&1); cp $W/b/a/graphify-out/graph.json $W/4_fresh_after_touch.json
echo " fresh vs noop:"; uv run --project $U python $(dirname "$0")/graphdiff.py $W/1_fresh.json $W/2_noop.json
echo " incremental-after-touch vs fresh-after-touch:"; uv run --project $U python $(dirname "$0")/graphdiff.py $W/3_touched.json $W/4_fresh_after_touch.json
