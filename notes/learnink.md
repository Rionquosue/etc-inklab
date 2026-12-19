# learnink

Lessons from building and testing the wet ink model in the scratch lab. Covers only what is not already written as formulas or guides in `docs/inkmodel.md`.

## Errors in the published sources

1. **Curtis 1997, UpdateVelocities:** the pseudocode prints `A − μB`. With that sign the viscosity term roughens the water instead of smoothing it. Use `A + μB`. `docs/inkmodel.md` S3 still has the printed sign.
2. **Curtis 1997, RelaxDivergence:** δ must be `−ξ·div`. Without the minus sign the relaxation amplifies divergence. `docs/inkmodel.md` S3 lacks the sign.
3. **Curtis's capillary layer:** it moves water only, never pigment. A crawl that should darken the paper needs its own carbon transport (see Lukyanov and Fick below).

## What makes the "bacteria" look

Every high-contrast random speck seen so far had one of these causes:
1. **Unlimited fluxes:** a cell gave more water or carbon than it held, then got clamped to 0, which created carbon from nothing. Fix: sum each source's total outflow first, then scale all its outflows by `min(1, have / total)`.
2. **Paper height too sharp:** the raw grain differs a lot from one pixel to the next, so its slope dominated the shallow-water flow and water collected in single-pixel hollows. Fix: smooth the height before use and scale its slope term to 0.1.
3. **Absorption into isolated cells:** a dry cell that wets alone, with no wet neighbour, becomes a dot. Only cells next to wet paper may take water (the front at `sf`).
4. **Per-pixel thresholds on noisy fields:** on/off masks such as the wet mask or the paper network, decided per pixel from noisy input, make speckle at their boundary.

Guard used in the scorer: count ink pixels where `|L − median5×5(L)| > 0.12`. The video measures 1.5%; a replay above that has added specks.

## Streaks and grid artefacts

1. A 4-neighbour flux makes bars aligned with the grid axes. Use the isotropic 9-point stencil: axis weight 2/3, diagonal weight 1/6.
2. A fibre map drawn by hard pixel stamping lines up with the grid. Splat each fibre bilinearly (anti-aliased), blur once, then map with `bg + (1 − bg)·min(1, 2v)`.

## Lukyanov in practice

1. Write the flux through the Kirchhoff potential `Φ(s) = −2·D0·(s − s0)^(−1/2)`. The flux between cells is then `D·(Φk − Φl)/dx²`, which stays stable near `s0`, where the raw diffusivity blows up.
2. Clamp s to at least `sf` inside the network. Cells below `s0` leave the network.
3. Pool cells act as `s = 1` sources, so the paper under the pool is saturated.
4. Conductance between two cells is the geometric mean of their fibre conductances, `sqrt(cap_k · cap_l)`. Fibres conduct about 7× better than the paper between them.
5. The crawl must not depend on pixels or brush size. Give dx, D0, the pore depth E and evaporation in document units, and the crawl distance then follows the water depth. Measured: at the same load, doubling the brush gave the same crawl (2.8 vs 3.4 px). On the same brush, ¼ the water crawled 0.3 px and 4× crawled 8.3 px.
6. Evaporation per wet area stops the front, as in Alava eq. 91. Slow evaporation (0.0005–0.001 per step) lets the water amount decide the crawl distance. Fast evaporation (0.002) pins every stroke at about the same distance.

## Carbon transport: what the video needs

1. **Carbon carried with the crawling water** (`carry`) gives a flat, faint plateau beyond the pool edge, because the front carries the pool's concentration unchanged.
2. **The video's fringe decays smoothly:** outside the green edge, darkness goes 0.35, 0.27, 0.22, 0.17, 0.13, …, 0.07 over about 10 px at 2000² canvas scale. Diffusion of carbon from pool to paper water gives that shape, so most transport should be diffusion, with little carry.
3. **Diffusing carbon only inside the pool** evens out the interior but adds nothing outside it. It lowered the score.
4. **Load and density are tied:** carbon added scales with water, so raising the load at a fixed density darkens everything (d2: tone 0.39). Keep carbon per dab fixed and change only the water (`fix_carbon`).

## What the video shows (Procreate, iPad, phone capture)

1. Dark strokes appear at once, with a fine low-contrast grain and **no dark rim**. The interior is flat at about 0.57 darkness up to the edge, then falls off softly.
2. Light wash strokes feather outward a few px over about 1 s, with ragged soft edges, and keep small white paper holes.
3. Most ink appears within one frame of the pen passing, so the median delay is 0 ms. The diffusion-over-time part of the score therefore mainly measures the slow tail.
4. **Not drawing:** the beige reference panel, the "QING MEI" / 青梅果茶 label and the finger. They sit next to strokes, so they are excluded from both images when scoring (`match/exclude.png`).
5. The capture is 1080 × 1452 and was upscaled 1.377× to the canvas. A replay compared at full detail looks sharper than the video can be, so the scorer puts the replay through the same box-down / bilinear-up resampling.

## Scoring setup (`scripts/score.py`)

The combined score is the mean of four parts:
1. **IoU** of the green ink masks (`g − r > 12`, `g − b > 28`, `g < 225`).
2. **Tone:** intersection of the ink luminance histograms, 32 bins.
3. **Edge profile:** mean darkness by signed distance to each image's own edge, from −8 to +11 px, scored as `1 − Σ|Δ| / Σ|video|`.
4. **Diffusion:** cumulative curves of delay (first ink − nearest pen time) over 0–1000 ms, scored as `1 − mean |ΔCDF|`. Video time is `(frame − 6)·1000/30`, mapped from frame px to canvas by `×2·1.377 + ox`.

Per-stroke ink density is the median video luminance along the stroke, converted to coverage `(1 − rel) / (1 − ink_rel)`, with `ink_rel = 0.238`.

## Parameter findings at 2000²

| Run | Change | Score | IoU | Tone | Edge | Diff |
|---|---|---|---|---|---|---|
| b0 | defaults | 0.784 | 0.68 | 0.63 | 0.86 | 0.97 |
| c1 | size ×1.15, η 0.02, density 0.5 | **0.844** | 0.83 | 0.80 | 0.79 | 0.96 |
| c2 | c1 + size ×1.25, ρ 0.01 | 0.812 | 0.85 | 0.71 | 0.73 | 0.95 |
| c3 | c1 + α 0.01 (fast absorption) | 0.686 | 0.84 | 0.34 | 0.63 | 0.93 |
| d1 | c1 + evap 0.0005, carry 0.5, density 0.45 | 0.843 | 0.78 | 0.76 | 0.87 | 0.96 |
| d3 | d1 + D0 0.03, evap 0.001 | 0.839 | 0.79 | 0.73 | 0.89 | 0.95 |
| e2 | d1 + pool and paper carbon diffusion | 0.830 | 0.82 | 0.75 | 0.83 | 0.92 |

1. **Stroke width:** the tracked pen width is about 15% narrow. Size ×1.15 raised IoU from 0.68 to 0.83.
2. **Dark rim:** a lower edge evaporation η (0.02) removes the dark rim. The video has none.
3. **Fast absorption** (α 0.01) settles carbon before the water levels, giving dark, blotchy strokes.
4. **The edge part** improves with a faster, longer crawl (D0 ↑, evaporation ↓), but at the cost of IoU and tone.

## Performance

1. About 265 ms per step at 2000² for the whole drawing, because the bounding box around all wet cells is about 1000 × 1100 and relax runs 50 Jacobi iterations in it.
2. Options, not yet done:
   - a separate box per wet region;
   - fewer relax iterations;
   - running relax only while velocities are non-zero.
3. Three replays run in parallel on 4 CPUs in about 6 min, using the built test binary directly, not cargo.

## Open questions

1. The model has no paper grain at a scale fine enough to give the video's low-contrast grain in dark strokes. The W&R granulation and the bristle tip don't reproduce it.
2. Whether the soft video fringe is wholly ink, or partly camera blur beyond what the resampling covers, is not settled.
