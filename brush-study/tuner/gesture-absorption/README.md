# InkLab handoff — gesture, scattering and paper absorption

**Partial result.** The shared Rust brush includes volumetric bundles, trailing frays and speed-sensitive scattering. The latest paper experiment is [a separate patch](absorption.patch). It cleans up the black ink sample and improves sharpness, but makes the green replay too dark and loses grain. Keep the current shared core as the baseline. No new training winner was declared. Workers were left stopped. No ETC UI build or test was performed.

## What the white gaps mean

![Same fast 永 before and after the experimental paper change](paper1.png)

Left is the current shared model. Right is the experiment. Both used the same synthetic five-stroke 永, pressure trace, 64 hairs, Xuan replay assets and speed factor 1.65. This is an original diagnostic gesture, not a trace of a calligrapher. The black render uses final pigment mass at the sampling time, not the delayed preview opacity.

The [gap check](holes.py) fixes the stroke interior to pixels where the baseline opacity smoothed with a 6 px Gaussian exceeds 0.58. Of 74,360 interior pixels, 702 had less than 25% opacity. **None were pigment-free.** Median pigment mass there was 0.5523. Only four had less than 0.115 mass, approximately the amount needed for 25% opacity at unit optical tooth. The pale spots mostly came from paper shading. These counts exclude much of the edge and are not a measure of intentional flying-white channels.

| Fast 永 interior | Shared | Experimental |
|---|---:|---:|
| Pale pixels | 702 | 5 |
| Mean opacity | 0.7837 | 0.8146 |
| Standard deviation of opacity minus 1.5 px Gaussian | 0.0731 | 0.0423 |

The two raw pigment mass arrays were byte-identical. The sample uses default settings with strands enabled and zero pinning. All the change here came from the optical correction. This does **not** demonstrate more physical diffusion.

## Reference replay

![Reference, shared brush, experimental paper](absorb-replay.png)

Left to right are the Procreate reference, shared brush and experimental paper. The replay uses the existing middle trace and [fixed 49-value preset](best.txt), including pinning 1, coating 0.25, diffusion 0.85, wetting 340 ms, wick 13.11 and 64 hairs. Do not compare the kanji's absolute density directly with this different preset. The fixed settings came from the earlier tuning run, not a new optimization.

| Metric | Shared flickrate | Broad wick trial | Experimental absorb |
|---|---:|---:|---:|
| Shape IoU | 76.98% | 77.02% | 78.13% |
| Tone | 80.87% | 81.48% | 73.96% |
| Edge | 77.18% | 78.64% | 74.67% |
| Diffusion timing | 90.62% | 91.72% | 90.36% |
| Sharpness | 77.14% | 60.57% | 81.05% |
| Grain | 85.30% | 85.14% | 78.21% |
| Edge width, px | 1.890 | 2.550 | 1.855 |
| Pool error, lower better | 0.04697 | 0.04373 | 0.05104 |
| Probe opacity MAE, lower better | 0.21854 | 0.21634 | 0.21462 |

The [interior diagnostic](gaps.py) uses the target mask and each image's own smoothed interior. The populations differ, so these are descriptive statistics. Mean opacity was 0.8084 in the source, 0.8343 shared and 0.8526 experimental. Fine variation was 0.0420, 0.0603 and 0.0470. The experiment reduced fine noise while moving average darkness further away. Late probe opacity rose from 0.6744 to 0.6985 against 0.6720 in the source.

### Movement after contact

The existing motion.npz contains 312,949 paired observations 100 ms apart in 9,450 patches. The [crossing check](spread.py) counts opacity threshold crossings at fixed sampled positions. At 22% opacity the source had 453 gains and 116 losses, shared 727 and 0, experimental 717 and 1. At 65% the respective counts were 924/753, 1635/21 and 1782/24. The source both darkens and lightens. InkLab mostly darkens. Registration, video compression and optical development all affect this diagnostic. It does not isolate the physical diffusion coefficient. The unvalidated front/pigment agreement values were 0.2352/0.2331 shared and 0.2365/0.2415 experimental. Keep these out of the training objective. A high diffusion timing score alone cannot establish realistic transport.

## Implementation notes

The shared code lives in ExTemporeCreare/engine/crates/ink-sim/src/lib.rs and filaments.rs. InkLab's lab crate consumes it. Local repository heads at handoff were ETC 0a0215b and InkLab 4beb0a1. Both worktrees include uncommitted changes, so the hashes alone do not reproduce this state.

- The brush packs a central bundle and six surrounding bundles, or fewer for counts below seven. Arbitrary strand counts 1–512 remain supported. Each hair has ten elastic nodes and ten hydraulic compartments. Basal mixing at compartment 8 redistributes water and pigment by capacity within a bundle. The full reserve feeds compartment 9. Meniscus exchange between neighboring tips stops at bundle boundaries. The bundle spine bends with filtered velocity, bearing and saturation. This is an approximate volume model with fixed material ordering, not full hair collision or independent barrel roll.
- During release the belly lifts, the ends recover and their contact segments align with the sweep. At five cross sections from x=670 to 710 in the original curved diagnostic, ink runs increased from 1–2 to 5–7 at grayscale below 150. [Before and after](sweep-trails.png). This predates the fast-flick update.
- The [永 harness](kanji.rs) holds the shaft angle at 0.65 radians. Playback factors 0.65 and 1.65 change timing while keeping paths and pressure samples fixed. The fast response blends current and filtered speed 65/35, ramps over 1.6–4 px/ms, and scales by the squared pressure drop projected over 40 ms, clamped to one. Distance-based skipping varies by strand. Selected outer hairs project a small drop when lift crosses a threshold. The ordinary deposit path debits the originating tip. This is an empirical short-flight approximation. Speed alone produced unwanted scatter and lower shape accuracy.
- All 22 isolated core tests passed for the installed brush before the paper experiment, including speed-sensitive shedding, sweep separation and mass accounting. The paper variants were compiled and replayed separately. The full unit suite was not run against the experimental patch.
- The broad wick trial increased flow along high-absorbency pathways and let up to 58% of seep-carried pigment bypass pinning. It softened the contour heavily. The retained experimental patch instead allows seep-carried pigment through a pinned pore when the pixel opposite the donor already contains pigment. It leaves the advected component pinned. An optical term restores up to 64% of the valley shading deficit as pigment mass times absorbency rises. No pigment is added by the optical term. The patch adds one float per cell and an extra neighbor lookup on qualifying faces. Performance has not been benchmarked.

![Slow tuned, fast previous, fast tuned](kanji-comparison.png)

[Enlarged fast stroke endings before and after](kanji-tails.png)

## Reproduction and next steps

The prepared local study is at ~/Documents/Codex/2026-12-20/lo/work/tuft-study/fray. Its isolated core currently includes the experimental patch. The shared repository does not. The patch passed git apply --check against the shared checkout. Preserve both worktrees. Use an isolated copy for experiments. The video assets and prepared paper files are local dependencies and are not bundled here.

From that study directory, with workers stopped, these commands reproduce the experimental sample and replay. The replay script updates scratch outputs under run. Use a fresh name for each experiment.

```bash
nice -n 12 taskset -c 4 bash kan repeat 1.65
nice -n 12 taskset -c 4 bash test repeat
cd run
P="$HOME/Documents/etc-inklab/.venv/bin/python"
export OPENBLAS_NUM_THREADS=1
"$P" holes.py mass0 repeat
"$P" gaps.py target_rgb.png flickrate.ppm repeat.ppm
"$P" spread.py flickrate repeat
```

The local scripts kan and test select the isolated core. The saved baseline is scatter-lib.rs and the brush is shared with the experimental run. To recreate the baseline in another isolated copy, use scatter-lib.rs as core/src/lib.rs with the same filaments.rs and example. The sample reads paper.bin and grain.bin from run. Raw outputs are 640-square grayscale bytes and float32 pigment mass. The original replay outputs are flickrate, wick and absorb. Do not mix their scores into a single worker checkpoint.

**Next experiment:** isolate the two changes on the pinned green replay. Run optical-only and bracketed-seep-only variants. Restrict optical fill to the deepest valleys and check mean opacity, internal gaps, edge width, tone, grain and pooling together. Check whether the wet film can lighten after pigment departs before increasing global diffusion. Preserve genuine unpainted streaks, the slow/fast distinction and late-stage pooling. Do not restart tuning on mixed model generations.

## Background

[Earlier filament derivations](../filaments.md), [transport notes](../transport.md), [scoring notes](../scoring.md). The bundle approach was informed by [Japanese virtual calligraphy research](https://www.jstage.jst.go.jp/article/wiieej/19.04/0/19.04_37/_article/-char/ja), [Chu and Tai](https://cse.hkust.edu.hk/VCB/CGA%20Brush%202004.pdf) and [Bico et al.](https://blog.espci.fr/jbico/files/2018/04/bico04.pdf). Visual references include [Chinese flying white](https://www.metmuseum.org/art/collection/search/40510) and [Jiun Onkō](https://www.metmuseum.org/art/collection/search/679649). The numerical tuning constants are empirical.
