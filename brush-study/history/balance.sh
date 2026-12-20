set -eu
for n in load motion both; do
 m=$PWD/small_balanced_$n
 BRUSH_MODE=$n PAPER_HEIGHT=$PWD/height500.raw MATCH_DIR=$m CFG=$m/config.json ./anglelab/target/release/build/inklab/4aaa39a8ca51f35e/out/inklab-4aaa39a8ca51f35e video_replay --nocapture >"$m.log" 2>&1 &
done
wait
