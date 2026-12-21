# Local InkLab tuning

## Current status — six-score certification blocked

The video audit rejected both movement scores for training. The four historical appearance and timing scores can still guide trials. Shape, tone and edge quality must each meet or exceed the incumbent on the same replay. The incumbent starts at the original 120 ms control. The timing score named diffusion is a distribution of first visible ink delays. It does not establish water transport or pigment movement. Video first.npy uses stronger colour thresholds than the rendered first-appearance buffer, so treat that historical timing number as approximate.

Run `python /path/to/brush-study/tuner/validate.py` with the lab Python from the prepared replay directory. It rebuilds the tracker observations from the video frames and checks time shifts using only pixels valid at both offsets. Results are saved in [repeatability.json](repeatability.json).

| Reference compared with itself | Boundary | Density | Relative contour | Interior centroid |
| --- | ---: | ---: | ---: | ---: |
| Same time | 100% | 100% | 100% | 100% |
| One frame earlier | 26.2% | 34.5% | 38.6% | 44.3% |
| One frame later | 10.1% | 15.8% | 30.8% | 50.2% |

A frame here is 33.3 ms on the tracker grid. This tests sensitivity to timing, not an upper bound on model performance. Only 52 boundary and 133 density changes survived the original thresholds out of 9,450 patch pairs. An absolute threshold can be crossed through darkening alone. The original density test also rewards uniform darkening without any spatial redistribution.

The experimental diagnostics compare contour area relative to each patch peak and the direction and magnitude of the opacity-weighted centroid shift inside a common inked region. They reject a uniform multiplicative opacity change on fixed support. Median nonzero reference centroid displacement was only 0.0054 tracking pixels. The observed change is too small to distinguish from compression or tip occlusion without independent calibration. No movement score enters the network, elite selection, checkpoint ranking or success check. The guard explicitly blocks READY.json.

To validate physical transport, use a registered recording with a clean, unobstructed hold after lift, synchronized contact times and separately observable pigment and wetting fronts. Test known motion, pure darkening, timing uncertainty and static camera noise before restoring either output. The current clip alone does not identify the water field.

## Original scoring design (archived)

All six unrounded scores must reach 0.90 in the same full replay, then do so again on a fresh run. The four existing metrics in scripts/score.py are silhouette intersection over union, tone histogram overlap, signed-distance edge profile agreement and onset-delay CDF agreement. The composite average never triggers success. The two additional scores use time-resolved video observations.

The tracker uses 540 × 726 frames at 30 Hz, registered to the 2000 × 2000 replay using target.json. The start frame comes from start.npy. Every 100 ms, measure patches of 6 × 6 tracker pixels. Use pairs 100 ms apart after the nearest pen pass, excluding new contact, the reference artwork and likely obstructions. Require at least 18 usable pixels in each patch. Only pairs near sampled pen times are retained. A 3 × 3 average on the simulation grid approximates a tracker pixel.

Estimate visible ink opacity from luminance relative to the paper and the dark ink calibration. Pixels lacking green evidence count as clear only if paper-like. On the replay side use the developing optical depth before the final bake.

1. **Front motion** compares the signed change in occupied area above 0.22 opacity. Ignore changes below 0.06 of the patch.
2. **Pigment motion** compares the signed change in mean optical density, computed as −log(max(0.08, 1 − opacity)). Ignore changes below 0.06 density units. Adjacent fading and darkening patches register as losses and gains. This measures visible redistribution. It cannot identify individual particles, distinguish binding from evaporation, or directly measure liquid velocity.

For either change vector compare the same places and times using

    agreement = 1 − sum(abs(reference − replay)) / sum(abs(reference) + abs(replay))

Exact moving matches score one. Reversed motion or a frozen simulation against a moving target scores zero. Jointly static patches add no credit. Missing reference motion fails the check. Registration error, compression, pen occlusion and inaccurate inferred pressure can prevent a pass. Repeating the same clip checks reproducibility only. The settings have no demonstrated generalization to other papers or gestures.

## Training and recovery

The surrogate uses 29 normalized controls, 435 quadratic terms including pair interactions, and up to 48 radial basis units centred on measured trials. Four ridge readouts have an unpenalized bias. The model refits after every result. Local predictions include a residual correction that fades with distance from the measured incumbent.

Trial 1033 had five controls at their limits. Only two of 512 retained trials cleared its shape and tone floors. The old selection rule could accept lower edge quality while improving the weakest metric. The current guard checks all three appearance scores and requires a lower measured loss. The search tests single-control steps, correlated changes and crossover with specialists in each appearance score. Alternating priorities favour recovering edges, improving all three together and reducing the worst deficit. Pending proposals are included in duplicate checks. Broader exploration and reseeding leave the acceptance checks intact.

On five successive blocks of 48 held-out rows from the 1,102-trial snapshot, mean absolute edge prediction error changed from 1.48 to 1.08 percentage points. These are retained trials from one clip. They measure prediction accuracy within that search, not generalization to another painting. No external service or language model runs in the loop.

Run `bash brush-study/tuner/start.sh /absolute/path/to/new/run` from InkLab with the sibling ETC checkout and lab virtual environment. The parent needs room for the xpost link to the video. Use a fresh directory after changing video, scoring or solver code. One worker owns each run. It retains up to 512 observations, a small network.npz, best settings and the current render. State files are replaced atomically. A PAUSE file stops the loop after its current trial. Remove PAUSE to resume. The installed VM service is inklab-tune.service. Use `systemctl --user stop inklab-tune.service` or `systemctl --user start inklab-tune.service`. Disable with `systemctl --user disable --now inklab-tune.service`.

Read status.json for progress. READY.json and a desktop notification signal two passing renders. The script exits at that point. Keep the candidate for human review before changing application defaults. A pass is not guaranteed.

## Parallel training and watchdog

The VM service uses seven independent replay slots on CPUs 0–6, reserving CPU 7 for other work. Each slot uses a single-threaded numerical library. Two slots at a time may run the memory-intensive scorer. One coordinator updates the model, best result and checkpoint as replays complete. Direct script runs default to one slot unless INKLAB_WORKERS is set (maximum seven).

The local inklab-watch.timer runs on ten-minute clock boundaries. Its first check records watch.json. If best loss improves by less than 0.001 over 50 trials it mixes leaders from individual scores with more global search. At 100 such trials it also refreshes the hidden features and fits the retained measurements again. The next check returns to ordinary search when improvement resumes. Neither recovery changes the measurements or pass thresholds.

The watchdog restarts a failed service or an active service with no checkpoint update for ten minutes, with a twenty-minute cooldown. It respects a manual stop, PAUSE and READY.json. To disable monitoring use `systemctl --user disable --now inklab-watch.timer`. To stop training as well use `systemctl --user stop inklab-tune.service`.

## Shape search

Trial 1410 missed 26,709 target pixels and added 29,910 pixels outside the target. Grouping mismatches by nearest pen sample showed 10,115 extra and 4,474 missed pixels below 12% pressure. This is a spatial association. The nearest sample may belong to another stroke at an intersection. The normal shape score remains intersection over union on the original mask and exclusions.

A 20-column replay adds tip trim, belly gain, light transfer reduction and signed shaft flex after the earlier 16 controls. Their neutral values preserve the earlier rendering. The initial contact trials reuse the previous best water and pigment settings to test individual changes and combinations. The surrogate then learns from measured results, including the earlier trials with zero contact adjustments. Some proposals vary only geometry. A shape-focused proposal can become the incumbent only if measured tone and edge scores also hold. The application defaults stay neutral during tuning.

## Bristle trials and inheritance

The 27-value format appends lateral fan, opening time (ms), lift recovery (ms), acceleration response, bend recovery (ms), inter-segment refill rate and contact depth. The original responses are 0, 24, 48, 0.115, 42, 0.029 and 3.8. The root reserve stays full. The initial brush sweep tests two settings per control while holding the others fixed.

A trial can contribute useful controls even when its full rendering fails the guard. Keep the twelve strongest measured trials per appearance metric within the bounded archive. Every third proposal can transplant a group or an individual control from a specialist to the current best, including half and quarter blends. Skip exact repeats and pending proposals. Record the source, base, zero-based columns and fraction in the trial's inheritance field. Measure each combination separately before deciding whether it can replace the published result.

## Local sharpness and interior coverage

The original 20-bin profile averages darkness relative to each image's colour mask. It can prefer a wide halo to a narrow boundary. Keep that number for historical comparisons. For each new trial also measure the distance from 10% to 90% of local contrast on normals through the contour. Interpolate the crossings at quarter-pixel sampling intervals, with separate local ink and paper levels. Compare the 25th, 50th and 75th percentiles with the same measurements from the registered video. The unit is one pixel on the 2000-pixel comparison canvas. Narrow strokes without an interior plateau are underrepresented.

Inside the ink, exclude seven boundary pixels. Measure the absolute difference from a local Gaussian mean (sigma two pixels) at the 50th, 75th and 95th percentiles. This tests typical grain variation and rarer flecks separately from broad pools. It is an optical texture measurement. Video compression affects the result and it cannot measure liquid volume. Each distribution uses the average of the smaller-to-larger ratio for corresponding percentiles. A uniform wash and excessive contrast are both penalized.

The 29-value format appends pigment filtration and optical coating. Zero preserves the previous replay. Filtration slows mobile pigment crossing into sparse regions without changing the water flux. Coating reduces local relief contrast as pigment accumulates. The liquid and pigment mass ledger is unchanged.

The main checkpoint must preserve measured sharpness and texture alongside the previous constraints. A separate challenger file records an experimental branch for visual review. Its surrogate learns the direct measures only on trials with observed detail. Its cost penalizes the largest shortfall from 90%, mean squared shortfall, and any shape and tone deficits relative to the incumbent. It cannot replace the main checkpoint without passing the original guard. No optical diagnostic certifies physical movement.

## Constrained blend of 2862 and 3121

The blend checkpoint starts from trial 2862 with filtration and coating from 3121. These are the only settings other than concentration gradient and strength that differed between the parents. Paper gain, pores, fibre weighting, pool adsorption, filtration and coating stay fixed. The prior search is archived separately. The first fourteen probes vary the two concentration settings. Subsequent proposals use a dedicated surrogate, including feedback from unsuccessful combinations.

The output guard uses the full measured precision of 3121 as the starting floor. Neither median transition width nor error against the pool reference may increase. Shape, tone, local sharpness and grain match may not decrease. The historical profile remains available for inspection. The wash error is the mean absolute difference in relative darkness against trial 2862 inside a fixed eroded ink mask after low-pass filtering at two pixels on a 500-pixel grid. This tracks the visible distribution of broad dark pools. It does not estimate water volume. Trial 2862's measured histogram overlap is the tone target.

A blend run requires pool-reference.ppm in its working directory and a state.json containing the blend seed, parent trial IDs, start count, reference tone and original floor. Ordinary runs without a blend checkpoint retain their original behavior.
