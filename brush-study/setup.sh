#!/bin/bash
# Prepare a new output folder, leaving all repository sources untouched.
set -euo pipefail
R=$(cd "$(dirname "$0")" && pwd)
L=$(dirname "$R")
mkdir -p "$1"
cd "$1"
cp "$R"/{tip.rs,guided_etc.json} "$L/lab/src/inkmaps.rs" .
rustc -O -Awarnings tip.rs -o export-tip
./export-tip
P=${PYTHON:-"$L/.venv/bin/python"}
"$P" "$R/paper.py"
"$P" "$R/inputs.py"
"$P" -c 'from PIL import Image;open("rgb","wb").write(Image.open("rice-paper.png").convert("RGB").tobytes())'
