# Split tuft replay study

## Prior work

[Steve Strassmann, Hairy Brushes, SIGGRAPH 1986](https://www.cs.drexel.edu/~deb39/Classes/Papers/p225-strassmann.pdf) separates two effects of pressure. Existing hairs separate laterally and additional hairs cross their contact thresholds. Perturbing paper height or tip height makes near-threshold marks intermittent. Section 4.5 discusses mapping paper texture at the point of transfer.

[William V. Baxter and Ming C. Lin, A Versatile Interactive 3D Brush Model](https://citeseerx.ist.psu.edu/document?doi=206ace87b6faa0b71648423cdf7f08fe7999dc14&repid=rep1&type=pdf) combines a brush surface and individual hairs. A few simulated spines drive many bristles. The surface alone misses fine stippling and splay. The full model includes bending and friction. This study borrows the representation, omitting its mechanical solver.

## Implementation

Set `ETC_SPLIT_TUFTS=1` in the process environment for InkLab or ETC. The shared Rust setting is `Settings::split_tufts`. Default off to preserve the tuning archive. Use a separate replay directory so scores from different models stay distinct. In a prepared replay folder, run `ETC_SPLIT_TUFTS=1 INKLAB_COMPACT=1 /path/to/inklab middle /path/to/split-tufts.txt`. For the paired control omit the first variable.

The original fan scales one dense stamp. The experiment keeps the belly and four asymmetric groups of outer hairs. In normalized shaft coordinates a group's transverse position is side × aspect × (0.89 + reach × relaxed opening). Paper relief plus 0.18 times pressure determines which tips engage. The shaft rotates the offsets. Each tip draws water and pigment from the corresponding outer reservoir and passes through the existing wet-film transport. The belly loses weak mask tails below 0.045 and transfers a fraction clamp(7 × (relief + 0.07 × pressure − 0.10), 0.15, 1) of newly covered area. Counting coverage before transfer prevents a sequence of dabs filling every trough. These coefficients are experimental choices. No independent droplet flight or air splatter is modeled.

## One aligned 2000 px replay

| Run | Shape IoU | Tone | Local sharpness | Grain | Median transition px | Pool error vs 2862 |
|---|---:|---:|---:|---:|---:|---:|
| 3121 |81.83%|76.40%|77.73%|83.30%|1.915|0.01823|
| Split tips only, first iteration | — | — |77.00%|83.31%|1.925| — |
| Same width and trim, split disabled |81.72%|76.53%|78.92%|83.25%|1.893|0.01731|
| Fifth iteration |81.56%|76.81%|79.87%|83.47%|1.877|0.01703|

The fifth run increases 3121 width by 1.2% and sets tip trim to 0.30. Pool error measures deviation from a simulation target. Sharpness compares edge widths with the video. The reference median is 1.567 px. Neither metric measures bristle realism directly.

Diagnostic only, after replay resampling to 1452 and back, count 8-connected green ink components of 2–30 pixels within 24 pixels of large ink regions. At 30% darkness the source has 6, 3121 has 19 and the fifth replay has 32. At 40% these become 23, 22 and 32. Small enclosed gaps at 40% increase from 159 to 232 against 253 in the reference, but at 30% there are 174 against 93. The reference is compressed and has different tonal variation. Counts depend on threshold and do not identify individual hairs. More dots alone would be misleading. Next test longer coherent tracks with fewer isolated contacts. Keep the shape and sharpness gates intact.
