#!/bin/bash
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd)
L=$(dirname "$R")
P=${PYTHON:-"$L/.venv/bin/python"}
variants=$(realpath "$2")
D=$(realpath "$1")
cd "$D"
if [[ ! -e xpost ]]; then ln -s "$L/video" xpost; fi
[[ $(realpath xpost) = "$(realpath "$L/video")" ]]
cargo test --offline --manifest-path "$R/../../ExTemporeCreare/engine/crates/ink-sim/Cargo.toml" --release -p etc-ink --target-dir "$D/build"
cargo build --manifest-path "$L/lab/Cargo.toml" --offline --release --target-dir "$D/build"
cp "$D/build/release/inklab" sim
run(){
 local name=$1; shift
 [[ "$name" =~ ^[a-z0-9_]+$ ]]
 mkdir "$name"
 (cd "$name"; ln -s ../{bristle.bin,rgb,path.txt,paper.bin} .; if [[ -f ../grain.bin ]]; then ln -s ../grain.bin .; fi; if [[ -f ../etc-display ]]; then ln -s ../etc-display .; fi; cp "$L"/match/{exclude.png,target.json,target_rgb.png,target_lum.png,target_mask.png} .
 "$P" -c 'import json,sys; a=json.load(open(sys.argv[1]));json.dump({"strokes":[[[x,y,p*105.679,t] for x,y,p,t,*_ in s] for s in a]},open("strokes2k.json","w"))' "$R/guided_etc.json"
 echo "$*" >settings; ../sim middle settings >run.log 2>&1
 "$P" "$L/scripts/score.py" "$PWD" middle >score.json
 "$P" -c 'from PIL import Image;Image.open("lab_middle.ppm").save("render.png")'
 )
}
pids=()
while read -r n params;do
 run "$n" $params &
 pids+=("$!")
 if (( ${#pids[@]} >= 3 )); then wait "${pids[0]}"; pids=("${pids[@]:1}"); fi
done < "$variants"
for pid in "${pids[@]}"; do wait "$pid"; done
"$P" - "$variants" <<'PYTHON'
import json,sys
for line in open(sys.argv[1]):
    name = line.split()[0]
    result = json.load(open(name + '/score.json'))
    print(name, ' '.join(f'{k}={result[k]:.2%}' for k in ('score','iou','tone','edge','diffusion')))
PYTHON
