#!/bin/bash
set -euo pipefail
T=$(cd "$(dirname "$0")" && pwd)
L=$(cd "$T/../.." && pwd)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
P="$L/.venv/bin/python"
mkdir -p "$1"
cd "$1"
if [[ ! -f motion.npz ]]; then
    bash "$L/brush-study/setup.sh" "$PWD" etc-gold
    cp "$L"/match/{exclude.png,target.json,target_rgb.png,target_lum.png,target_mask.png} .
    "$P" -c 'import json; a=json.load(open("guided_etc.json"));json.dump({"strokes":[[[x,y,p*105.679,t] for x,y,p,t,*_ in s] for s in a]},open("strokes2k.json","w"))'
    "$P" "$T/motion.py"
fi
if [[ ! -e ../xpost ]];then ln -s "$L/video" ../xpost;fi
[[ $(realpath ../xpost) == "$(realpath "$L/video")" ]]
cargo build --offline --release --locked --manifest-path "$L/lab/Cargo.toml" --target-dir "$PWD/build"
exec "$P" "$T/train.py"
