#!/bin/bash
# Prepare a new output folder, leaving all repository sources untouched.
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd)
L=$(dirname "$R")
mkdir -p "$1"
cd "$1"
cp "$R"/{tip.rs,guided_etc.json} "$L/../ExTemporeCreare/engine/crates/engine/src/cmd/rasterpaint/inkmaps.rs" .
rustc -O -Awarnings tip.rs -o export-tip
./export-tip
P=${PYTHON:-"$L/.venv/bin/python"}
case "${2:-original}" in
  etc-gold) "$P" "$R/inputs.py" "$L/../ExTemporeCreare/engine/crates"; exit 0 ;;
  original) "$P" "$R/paper.py"
    PYTHONPATH="$R/papers" "$P" -c 'from PIL import Image; import numpy as np; from grain import grain_map; grain_map(np.asarray(Image.open("rice-height.png")), "soft").tofile("grain.bin")' ;;
  soft|xuan|gold|yunlong|cotton|fine|felt) "$P" "$R/papers/generate.py" "$2" . ;;
  *) echo "Choose etc-gold, original, soft, xuan, gold, yunlong, cotton, fine or felt" >&2; exit 2 ;;
esac
"$P" "$R/inputs.py"
"$P" -c 'from PIL import Image;open("rgb","wb").write(Image.open("rice-paper.png").convert("RGB").tobytes())'
