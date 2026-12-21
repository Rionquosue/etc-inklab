# Why a dark wet stroke can keep a sharp edge

The reference shows an uneven wash with narrow dark regions inside a relatively crisp silhouette. Two explanations can look similar in one frame. Pigment may accumulate locally as liquid moves, or the brush may have deposited more pigment there initially. The recording has no water-depth channel. Compare changes after contact to help separate the explanations.

## Findings and implementation

[Computer-Generated Watercolor, Curtis et al.](https://grail.cs.washington.edu/wp-content/uploads/2015/08/curtis-1997-cgw.pdf) separates surface flow, pigment exchange and capillary water. A pigment particle suspended in the film need not enter every pore with the water. The old replay carried the local concentration on every outgoing water flux and mixed neighbouring concentrations separately. Both paths could flatten the wash.

[Pattern formation by droplet evaporation and imbibition in watercolor paintings](https://arxiv.org/abs/1909.09098) reports that the distribution of water on the sheet affects the dried pattern. Humidity, pigment concentration and the condition of the surface matter. A global blur cannot reproduce the transition from a saturated pool to a pinned boundary. A dark rim in a drying droplet is also different from a dark pool under a moving brush.

[MoXi, Chu and Tai](https://doi.org/10.1145/1073204.1073221) models ink percolation in a heterogeneous medium. The shared solver retains its directional fibre response and sparse tiles. It uses a simpler local flux rule for tuning.

## Model under test

The following equations are implementation choices, not measurements of Procreate. Each 15 ms step starts with water W, suspended pigment C and fixed pigment B. Each face uses the existing fibre conductance K and directional motion A. For neighbour j the capillary transfer is

    S = K max(0, W − max(Wj, storage × fibre uptake))
    water transferred = S + A
    pigment transferred = (entrainment × S + A) C / W + mixing × existing exchange

Both sides receive opposite increments. Reducing entrainment leaves colour where water seeps into pores. Reducing mixing slows the loss of internal concentration differences. The existing bound on outgoing flux remains in force. Holding water in pores is an approximation with one water field. There is no additional free water source.

Deep pools retain more local pigment by increasing the rate at which suspended mass binds to paper. The transfer is

    bound increment = C [1 − exp(−k (1 + pooling × min(W, 2)²))]

Here k includes the time step, grain, uptake and fixation. The increment leaves C and enters B. No density is added to the image just because a pixel is wet. This hypothesis can fail if a visibly dark pool needs mobile pigment for longer. The tuner can turn it off.

The last six parameters in a 16-value replay row are entrainment, storage, pooling, mixing, pressure exponent and width multiplier. The last two are global brush calibration controls for the inferred trajectory. They cannot move the centreline. Historical rows leave all six neutral. The control is the 120 ms replay. Settings are candidates until verified and reviewed.
