# Ink + shaft angle

Balanced is the best scoring of the original three wet-cell blending tests. It scored 73.64% (settled 73.18%, fully wet 72.77%). The older m2 replay scored 87.66% using a different trajectory and per-stroke densities. Compare like inputs. These scores are averages of shape overlap, tone histogram overlap, edge profile and onset timing. They measure a fit to this clip only.

The baseline folder contains the original render and timing-instrumented source. The history folder preserves the earlier analysis, experiment scripts and runnable archives. Historical scripts depend on the original scratch layout. See balanced-ink-prototype.zip for a self-contained replay and ETC-ink-study.zip for research and ETC input data. The experiment is independent of the Android engine.

## Current best wet-cell replay — Bark, 81.39%

Bark ranks first in the 21 settings in results/scores.json, using the same six guided paths, shaft steering, seed, layer rules and unmodified scripts/score.py. Balanced remains the original checkpoint. Compared with Balanced, shape IoU changed from 79.83% to 77.72%, tone from 55.28% to 74.63%, edge from 75.26% to 79.27%, and onset-curve similarity from 84.20% to 93.96%. High-contrast specks are 0.48% versus the video's 1.49%. The brightness-based tail IoU is only 18.38%. This is a fit to one recording. The increase in capillary flow softens narrow lines and costs more work (284,669 peak active cells versus 253,588). No tablet benchmark has been run.

The concentration gradient starts with more pigment toward the tip and a dilute base supply. The reserve stays full. The grain model uses paper-aligned fibre bands and light pores. Optical development follows a first-order response to the local pigment mass. The recorded 87 ms median is a visible-threshold delay relative to inferred paths, not measured input latency or a delay before transport starts. The saved PNG uses final pigment mass. Do not delay live pointer input to match the video.

From brush-study with the lab Python environment, g++, Rust, NumPy, SciPy and Pillow available, reproduce the selected result in a fresh directory:

```bash
out=$(mktemp -d)
bash setup.sh "$out"
bash sweep.sh "$out" results/best.txt
cmp "$out/bark/render.png" results/best.png
```

For the whole sweep, use a different fresh output directory, run setup.sh once, then run sweep.sh with each of variants.txt, refine.txt, edge.txt, paper-tests.txt and finalists.txt. Run ../.venv/bin/python report.py "$out" "$out/report" to compare. The comparison uses Lato. The columns after each run name are pigment gradient, grain gain, optical development time constant (ms), water conductance multiplier, pore contrast, concentration scale, optional fibre weighting and optional dry-front conductance multiplier. The final two default to 0 and 1. The partial settings are retained to reproduce the original controls. Use the standalone tuned.cpp for these tests. The file cells.cpp remains the original Balanced implementation.
