# Wet strand brush

Enable with `ETC_INK_STRANDS=1` when launching ETC or InkLab. This selects the same Rust model in both and includes the four outer contacts. Leaving it unset preserves older runs. The older `ETC_SPLIT_TUFTS=1` alone still selects the four-tuft control.

## Physics and approximations

[Bico et al., Elastocapillary coalescence in wet hair](https://blog.espci.fr/jbico/files/2018/04/bico04.pdf) describes how the surface energy of a liquid competes with bending energy to bind neighboring hairs. [Kim and Mahadevan, Capillary rise between elastic sheets](https://fluids.snu.ac.kr/Publication/capillary.pdf) studies how elastic deformation changes the gap through which liquid rises. Both motivate coupling liquid state and spacing. The following dimensionless approximation and fitted constants are specific to this renderer.

Each of 64 representative strands has ten finite volumes. The root receives replenishment. Each strand carries separate water mass, pigment mass and longitudinal flux. Capacity varies with splay and distance from the shaft. The same nominal bundle volume is divided over more strands. Local draws remove pigment at 97.7% of advected concentration, leaving some pigment in the hair.

Neighbor bridges relax toward clamp(2.1 sqrt(minimum tip saturation) − gap², 0, 1). Gap increases with splay. Bridges build over 28 ms and break over 12 ms. The imbalance of left and right bridge strengths displaces a tip by up to 0.38 pitches, preserving order. The first three compartments share liquid across a bridge according to saturation difference and carry donor pigment with it. The assignment of paper contact uses the nearest projected hair. This is a transverse array with local coupling, without 3D rod collisions. Four outer contacts use the corresponding edge strands. Dwell follows 1 − exp(−radius / (14 ms × speed)). Contact area, dwell, pressure and depletion control the amount left on paper.

The wet surface film develops more rapidly when the deposited water is deep and the visible fraction is low. This optical term changes temporal appearance without creating pigment. Time between strokes is measured from the last brush sample so advancing the paper for preview alone cannot steal the refill interval.

## Reproduce

Run in an isolated copy of a prepared replay folder with aligned probes, motion.npz and the same paper and path. Set LAB to the InkLab repository and BIN to its release executable.

```sh
INKLAB_COMPACT=1 ETC_SPLIT_TUFTS=1 ETC_INK_STRANDS=0 "$BIN" middle "$LAB/brush-study/tuner/split-tufts.txt"
cp readings.bin control.bin
INKLAB_COMPACT=1 ETC_INK_STRANDS=1 INKLAB_TRACE_STRANDS=1 "$BIN" middle "$LAB/brush-study/tuner/split-tufts.txt"
"$LAB/.venv/bin/python" "$LAB/brush-study/tuner/loading.py" control.bin readings.bin
```

Optional strand_profile.csv logs one row per strand per input sample. The 906 samples yielded 57,984 records. Lowest tip fill was 13.85%. Between 22 and 51 neighbor bridges exceeded half strength. These are internal model observations. Brush contents cannot be measured directly from the source video.

## Evaluation on one six-stroke trace

The 117,159 unique visible film probes use the reference opacity threshold 0.22 at ages 50–650 ms from the nearest path sample. The registration and occlusion filters come from motion.py. Estimated opacity depends on the assumed paper and ink colors. Crossings make stroke age ambiguous. The probe metric measures appearance, not physical ink mass.

| Metric | Four tufts | Strands |
|---|---:|---:|
| Mean absolute opacity error | 0.23590 | 0.21327 |
| Mean opacity 50–250 ms, reference 0.7275 | 0.4893 | 0.6453 |
| Mean opacity 250–450 ms, reference 0.7107 | 0.6213 | 0.6942 |
| Mean opacity 450–650 ms, reference 0.6720 | 0.6749 | 0.7047 |
| Tone | 76.81% | 79.51% |
| Shape IoU | 81.56% | 81.39% |
| Sharpness | 79.87% | 79.95% |
| Grain | 83.47% | 83.56% |
| First appearance delay similarity | 93.44% | 90.25% |
| Pigment motion agreement | 6.63% | 12.58% |
| Front motion agreement | 13.15% | 6.63% |
| Pool error against trial 2862 | 0.01703 | 0.02119 |

Motion agreement compares signed changes in fixed patches. The first appearance score compares delay distributions. They measure different effects. The early tonal improvement does not resolve the late over-darkening or boundary timing. Do not mix these trials with the earlier tuning archive.

## Wet-front timing revision

The strand brush tracks local wetting progress separately from deposited pigment. Contact pressure primes the cell. Each 15 ms step advances wetting relative to the paper's existing wetting time and relief. The surface film becomes visible rapidly after initial wetting. Its contribution falls with the fourth power of the fraction of pigment still hidden, leaving only the slower development of absorbed ink. A dry cell loses its wetting history. Rewetting preserves the pigment already visible. These constants are empirical fits to the same six strokes used for evaluation.

The change controls the **visible** boundary. It does not change capillary mass flux, brush load or the settled image. In a separate test, lowering pinning from 1 to 0.975 reduced settled sharpness to 51.17%, so pinning remains unchanged. Exact pigment motion cannot be inferred from changes in filmed opacity alone.

To reproduce the comparison, run the isolated strand replay above with identical inputs before and after this revision. Compare the two readings.bin files with loading.py. Use motion.scores on each replay folder and detail.evaluate on each final render. All scores below are from the one registered recording and include the same exclusion mask. They are calibration results, not evidence of generalization to different paper or brush settings.

| Measurement | Previous strands | Revised | Video mean |
|---|---:|---:|---:|
| Mean opacity at 50–250 ms | 64.53% | 65.93% | 72.75% |
| Mean opacity at 250–450 ms | 69.42% | 67.53% | 71.07% |
| Mean opacity at 450–650 ms | 70.47% | 67.96% | 67.20% |
| Mean absolute opacity error across 117,159 probes | 21.33% | 21.17% | — |
| Signed front motion agreement | 6.63% | 27.20% | — |
| Signed pigment motion agreement | 12.58% | 21.54% | — |
| First visible ink delay similarity | 90.25% | 90.72% | — |
| Settled sharpness | 79.95% | 79.95% | — |

The 250–450 ms window is lighter than before. Its mean absolute error increased from 20.59% to 20.65%. The early and late windows both improved. The final render is byte-identical. The solver still overpredicts visible movement in some locations. Of the 45 reference patches with positive boundary change, 12 now also show positive change in simulation, up from 5. There are 40 other simulated advances outside those patches, up from 30. The agreement score weights magnitude and direction. The work does not solve all spatial mismatches.
