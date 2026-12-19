# Learnink | Wet ink on fibrous paper

**Start with c1 for the whole stroke and use d3 as the fringe reference.** The largest measured improvement came from a run that changed width, edge darkening and density together. The strongest edge score came at a cost in shape and tone. Before increasing pigment diffusion, measure how much of the soft edge the camera produces.

This distills the scratch-lab results in `learnink.md`. Measurements and parameter names below come from those notes. The video, scorer, model guide and implementation were unavailable for independent replay. Numbered references identify published work. The discrete coupling, diagnostics and proposed tests below are engineering recommendations.

## 1. What the replay needs to match

| Feature | Reported target at 2000 × 2000 | Most useful control |
|---|---|---|
| Dark stroke | Immediate, nearly flat 0.57 darkness, fine grain, no dark rim | Width, density, weak outward flow |
| Wash | Ragged edge grows a few pixels over roughly 1 s, leaving small white holes | Water load, fibre connectivity, evaporation |
| Outside the green mask | Darkness 0.35, 0.27, 0.22, 0.17, 0.13, …, 0.07 over roughly 10 px | Capture blur, mobile pigment, fixation |
| Speckle | 1.5% of ink pixels exceed the local contrast threshold | Conservation, smooth height, connected wetting |

The green threshold locates a **colour contour**. Water can extend beyond visible pigment, and the camera can spread visible colour beyond both. Track the pool boundary, wet-paper front and rendered contour separately.

## 2. Keep separate water and pigment budgets

On a square grid with spacing $h$, store surface water depth $H$, pore capacity per area $E$, paper water depth $W=Es$, mobile pigment per area $M_H,M_W$ and deposited pigment per area $B$. Saturation $s$ is dimensionless. Use document lengths and seconds. Multiply area densities by $h^2$ when summing totals.

| Stage | Update |
|---|---|
| Dab | Add water and pigment separately. In `fix_carbon` mode, normalize dab weights so their integrated pigment mass stays fixed as water load changes. |
| Surface | Advance face velocities, reduce divergence and move surface water and suspended pigment. |
| Infiltration | Transfer at most $\min(H,E-W)$ into the sheet. Debit the pool for every gain below it. Transfer the chosen mobile pigment fraction with that water. |
| Crawl | Redistribute paper water along connected links. Use accepted water transfers for pigment carry. |
| Mixing and fixation | Exchange pigment across wet links, including the pool–paper interface. Transfer settled pigment into $B$. |
| Drying | Remove available water at the evaporation rate. Deposit residual mobile pigment when its carrier dries. |

**One limiter for every donor.** For a stored quantity $X_i$ and proposed nonnegative outgoing amounts $a_{ij}$ in one substep, compute

$$
r_i=\min\left(1,\frac{X_i}{\sum_j a_{ij}}\right),\qquad
T_{ij}=r_i a_{ij}.
$$

Use $r_i=1$ for zero outflow. For bounded pore storage, also scale all incoming transfers to $j$ by $\min(1,(E_j-W_j)/\sum_i T_{ij})$ when the denominator is positive. This conservative version uses free space at the start of the substep. Subtract and add the **same final amount** at each end. Limit combined pigment outflows separately. Clipping negative balances after crediting neighbours creates mass.

A closed replay should satisfy both identities to numerical tolerance, including any partially wetted cells.

$$
h^2\sum_i(H_i+W_i)=V_{initial}+V_{dabs}-V_{evap},
$$

$$
h^2\sum_i(M_{H,i}+M_{W,i}+B_i)=m_{initial}+m_{dabs}.
$$

## 3. Surface flow | two sign checks

Curtis et al. [1, §§4.3–4.6] separate surface flow, deposition and capillary wetting. Their capillary stage expands the wet mask with water. A visible pigment fringe needs a transport path into that region.

- **Viscosity.** With $B_u=(\sum_{4}u_j-4u_i)/h^2$ on the face grid, use $+\mu B_u$ in the velocity derivative. The printed pseudocode uses a minus sign despite the positive Laplacian in the governing equation. At a positive isolated peak, $B_u<0$, so viscosity must reduce it. Apply the same stencil around each component’s own face.
- **Divergence.** Write $d=u_R-u_L+v_T-v_B$ in grid units. If the update adds $\delta$ to right/top and subtracts it from left/bottom, then locally $d'=d+4\delta$. Choose $\delta=-\xi d$. With neighbours held fixed, $\xi=1/4$ cancels this cell’s divergence. Shared faces couple cells, so check the global residual after each sweep. The local result alone gives no convergence guarantee.

Smooth the height map before taking its gradient. The lab used 0.1 times the slope contribution. Keep fine optical grain separate from hydraulic height so individual pixels cannot become deep traps. Curtis’s outward pressure bias $\eta$ controls edge darkening independently of the paper drying rate.

## 4. Paper crawl | nonlinear diffusion with a finite front

Lukyanov et al. [2, Eqs. 9–11] model **low saturation** in fibrous sheets. For uniform capacity and no losses,

$$
\partial_t s=\nabla\cdot\left[\frac{D_0}{(s-s_0)^{3/2}}\nabla s\right],
\quad s|_{front}=s_f>s_0,
\quad v_n=-\frac{D_0\,\partial_n s}{s_f(s_f-s_0)^{3/2}}.
$$

Here $s_0$ is the residual saturation parameter, $s_f$ the advancing-front saturation and $v_n$ the outward front speed. Treating a pool as $s=1$ extrapolates this law beyond the paper’s low-saturation regime. A finite pool can sustain saturation only while it can pay the water cost.

**Grid approximation.** Integrate the diffusivity once to get the Kirchhoff potential $\Phi(s)=-2D_0/\sqrt{s-s_0}$. Its derivative recovers the diffusivity. For constant $E$, a proposed water depth from $i$ to $j$ is

$$
a_{ij}=\frac{E\,\Delta t}{h^2}\,w_{ij}\sqrt{g_i g_j}
\left[\Phi(\hat s_i)-\Phi(\hat s_j)\right]_+,
\qquad \hat s=\max(s,s_f).
$$

Use dimensionless fibre conductance $g$ and $[x]_+=\max(x,0)$. $D_0$ appears once. The geometric mean and roughly 7:1 fibre contrast are lab choices. Use $w=2/3$ on axial links and $1/6$ on diagonals. These weights already account for the diagonal geometry. The corresponding centre coefficient is $-10/3$ [3].

- Evaluate the floor only inside the flux formula. Raising stored $s$ to $s_f$ for free breaks conservation.
- Allow a dry cell to receive from an active neighbour or a direct dab. Accumulate real water there until $W\ge Es_f$ before allowing it to advance the front. Retire drying cells below $s_0$ from the network and retain their remaining water in the budget. This approximates the moving boundary.
- Splat fibres bilinearly, blur once and map intensity $v$ to $b+(1-b)\min(1,2v)$ for background $b$. Avoid hard per-pixel thresholds on raw noise.

**Time step.** The potential still diverges at $s_0$. For the explicit interior update above, a sufficient frozen-network monotonicity bound follows from the sum of neighbour weights,

$$
\Delta t\le\frac{3h^2(s_f-s_0)^{3/2}}{10g_{max}D_0}.
$$

This assumes uniform $E$, bounded conductance and no other simultaneous terms. Halving $h$ quarters the allowed step. A limiter protects mass but can distort speed. Verify crawl again with half the time step.

**Evaporation.** For an exposed wet area losing depth at rate $e$, remove $\min(W,e\Delta t)$ from exposed paper, counting the surface only once where pooled. Alava et al. [4, Eq. 91] give a useful comparison for a reservoir-fed front without gravity,

$$
H_{front}^2=\frac{2\bar\alpha}{\epsilon}(1-e^{-\epsilon t/2}).
$$

Early distance grows as $\sqrt{t}$ and late distance saturates. Their $\epsilon$ is a rate in this rise model. It cannot be substituted directly for a finite dab’s depth loss. The lab’s 0.0005–0.001 per step preserved load sensitivity. At 0.002 the distances converged. Convert those values using the original step duration before changing the clock.

## 5. What makes the fringe visible

Carry alone produced a faint plateau. Pool-only mixing flattened the interior. The missing connection is **exchange between pool and paper, followed by lateral pigment movement in wet paper**. Experiments with dyes show that colourant can lag its solvent [5]. The following is an effective rendering model for carbon. Its coefficients need calibration.

For a wet compartment of depth $q$, use $c=M/q$. On a wet paper link with accepted signed water transfer $T_{ij}$, positive toward $j$, propose signed pigment transfer

$$
P_{ij}=\beta T_{ij}c_{upwind}
+\frac{\Delta t}{h^2}w_{ij}D_c\min(q_i,q_j)(c_i-c_j).
$$

$\beta$ is `carry`, $D_c$ an effective dispersion coefficient. The smaller depth closes the mixing path at dry boundaries. Use the donor concentration before the water transfer. Never divide by a dry depth. For vertical mixing, a separate exchange $k_x\Delta t\min(H,W)(c_H-c_W)$ gives a controllable interface rate $k_x$. Limit transfers before committing. For first-order fixation, move $M(1-e^{-k\Delta t})$ from mobile to deposited mass.

**A useful fit from the notes.** In a steady, uniformly wet strip with negligible carry, $D_c c''-kc=0$ gives $c(x)=c(0)e^{-x/\ell}$ with $\ell=\sqrt{D_c/k}$. If the first five reported samples are consecutive pixels and darkness is proportional to concentration, $4/\ln(0.35/0.13)\approx4.0$ px. Using the approximate 10 px endpoint gives $10/\ln(0.35/0.07)\approx6.2$ px. A single exponential misses part of the tail. Treat these as diagnostic lengths. The final image alone cannot identify $D_c$ and $k$ separately.

A complementary transient test uses a fixed concentration boundary on an initially clear, wet half-line without fixation. Fickian spreading gives $c/c_0=\operatorname{erfc}(x/(2\sqrt{D_ct}))$. Fixed fractional contours should move as $\sqrt{t}$. Compare that prediction with the wash after the pen passes. The e2 replay scored below d1, so the evidence still leaves the best carry–diffusion balance open.

## 6. Replay evidence and calibration

The columns are rounded independently in the source. Scores are reproduced as logged.

| Run | Change | Mean | IoU | Tone | Edge | Delay |
|---|---|---:|---:|---:|---:|---:|
| b0 | Defaults | .784 | .68 | .63 | .86 | .97 |
| c1 | Width ×1.15, η .02, density .5 | **.844** | .83 | .80 | .79 | .96 |
| c2 | c1 with size ×1.25, ρ .01 | .812 | .85 | .71 | .73 | .95 |
| c3 | c1 with α .01 | .686 | .84 | .34 | .63 | .93 |
| d1 | c1 with evap .0005, carry .5, density .45 | .843 | .78 | .76 | .87 | .96 |
| d3 | d1 with D₀ .03, evap .001 | .839 | .79 | .73 | **.89** | .95 |
| e2 | d1 with pool and paper pigment diffusion | .830 | .82 | .75 | .83 | .92 |

The .001 gap between c1 and d1 is too small to establish a robust winner from one capture. The c3 absorption change caused the clearest failure, with tone falling from .80 to .34. The original width comparison also changed two other controls. Isolate width before attributing the full IoU gain to it.

**Reproduce the scorer.** Exclude the beige panel, label and finger from both images using `match/exclude.png`. Match the 1080 × 1452 capture with box downsampling and bilinear upsampling at the reported 1.377× scale. Preserve the tracker’s separate coordinate transform $x_{canvas}=2(1.377)x_{frame}+o_x$ and time $t_{ms}=(frame-6)1000/30$. Infer stroke coverage from median relative luminance as $(1-L_{rel})/(1-0.238)$.

Average these four components equally.

1. **Shape** — $|A\cap B|/|A\cup B|$ for 8-bit green masks satisfying $G-R>12$, $G-B>28$, $G<225$.
2. **Tone** — $\sum_b\min(p_b,q_b)$ for normalized 32-bin ink luminance histograms.
3. **Edge** — $1-\sum_d|R_d-V_d|/\sum_d|V_d|$ for replay and video mean darkness at signed distances −8 through +11 px from each image’s own edge.
4. **Delay** — $1-\operatorname{mean}_t|F_R(t)-F_V(t)|$ for cumulative first-ink delay relative to the nearest pen time over 0–1000 ms.

Track speckle separately as the share of ink pixels where $|L-\operatorname{median}_{5\times5}(L)|>0.12$. Compare at matched resolution. A zero-frame median at 30 fps leaves subframe timing unresolved. Report the fraction delayed beyond one frame and the wash-only 90th percentile alongside the existing score.

## 7. Next experiments, in order

1. **Estimate capture blur.** Use a stationary, sharp, slightly tilted display edge in the same recording, outside the scored art. Average intensity against perpendicular distance and differentiate the result to estimate the line-spread function [6]. Pass a synthetic step through the existing resize pipeline first. Fit only the remaining blur and hold it fixed across runs. If no suitable edge exists, compare the same stroke immediately and one second later. Static blur alone cannot explain continued growth in registered frames.
2. **Separate width, water and pigment.** Sweep width alone around ×1.15. Then hold pigment per dab fixed and vary water at ¼×, 1× and 4×. The lab recorded 0.3 and 8.3 px at the extremes. Doubling brush size at equal load gave 2.8 versus 3.4 px, about 21% apart. Repeat at two resolutions and compare document distances before claiming invariance.
3. **Test carry against mixing.** From d1, hold the water replay fixed. Compare carry only, cross-layer exchange only, and exchange plus lateral paper mixing at equal pigment mass. Measure darkness at +2, +5 and +10 px over time. This isolates which process changes the tail.
4. **Recover fine grain.** Compare blank paper and flat dark interiors across registered frames. Persistent texture attached to the canvas is a candidate for paper grain [7]. Estimate its amplitude and spatial scale after capture filtering. Try a zero-mean, band-limited modulation of rendered coverage only. Recheck mean tone, white holes and the 1.5% speckle baseline.
5. **Reduce solver cost.** The lab logged about 265 ms per step for 50 Jacobi sweeps across a roughly 1000 × 1100 box. Profile active tiles or separate wet regions with neighbour halos [8]. Stop relaxation on a divergence tolerance and wake regions on new forcing. Compare residuals, mass errors and replay scores against the original 50 sweeps. No speedup has been measured.

## Sources

1. Curtis et al. (1997), [Computer-Generated Watercolor](https://grail.cs.washington.edu/wp-content/uploads/2015/08/curtis-1997-cgw.pdf). Staggered velocities, pressure relaxation, pigment transfer and capillary wetting.
2. Lukyanov et al., [Capillary transport in paper porous materials at low saturation levels](https://arxiv.org/pdf/2006.12419). Fibrous-paper transport law and moving boundary, Eqs. 9–11.
3. University of Cantabria, [Partial Differential Equations](https://personales.unican.es/gila/intro_EDPs.pdf). Nine-point Laplacian, Fig. 3.
4. Alava, Dubé and Rost (2004), [Imbibition in disordered media](https://arxiv.org/pdf/cond-mat/0402201). Evaporation-limited rise, Eqs. 90–92.
5. [Chromatographic Effects in Inkjet Printing](https://doi.org/10.1021/acs.langmuir.1c01624) (2021). Dye retention and solvent separation in thin porous media.
6. Burns (2000), [Slanted-Edge MTF for Digital Camera and Scanner Analysis](https://www.imaging.org/common/uploaded%20files/pdfs/Papers/2000/PICS-0-81/1621.pdf). Edge-based measurement of capture response.
7. Lee (2001), [Diffusion rendering of black ink paintings using new paper and ink models](https://doi.org/10.1016/S0097-8493%2800%2900132-1). Fibre meshes and paper-dependent ink appearance.
8. [Real-time watercolor painting on a distributed paper model](https://documentserver.uhasselt.be/handle/1942/4632) (2004). Partitioned three-layer paper simulation.
