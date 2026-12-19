# ExTemporeCreare | Matching the 青梅 brush

**Build the stroke shape and tonal variation into the dab first. Use wet flow for local edge variation.** In two sampled light strokes, the body was already present when the stylus cleared it. Neither showed sustained widening over the next second. A uniform 10 px diffusion halo would miss those edges.

This review revises the interpretation in `learnink_distill.md`. It uses the [original post](https://x.com/Edward913413/status/2133646159545606166), the [1080 × 1452 video](https://video.twimg.com/amplify_video/2133570032169000960/vid/avc1/1080x1452/4MtrveBSsS3w06za.mp4?tag=29) retrieved through [FixupX](https://fixupx.com/Edward913413/status/2133646159545606166), and the ExTemporeCreare **inkflow** branch. The equations below separate existing code from proposed changes. No engine replay or parameter optimization was run.

## What the footage resolves

The opening shows the finished composition at an angle. By 1 s the upright writing sequence is underway. The left sweep broadens at its end, with a narrow return line above it. Around 4.1–4.7 s the right-hand character switches between translucent strokes, fine connectors and darker overlaps. Around 5.0–5.4 s a hairline opens into the heavy lower sweep and tapers away. Later text placement and brush menus are separate editing operations. The recording does not provide pressure or tilt telemetry.

The video stream contains 365 frames in 12.208 s, averaging 29.86 fps. The first intervals are about 41.7 ms, followed by roughly 33.3 ms. Use presentation timestamps for replay alignment. The reported 120 Hz stream rate does not represent 120 distinct images per second.

### Local width test

Source pixels, upper-left origin, half-open rectangles. Times are approximate centres of 50 ms sampling bins. Each width is the mean **count of pixels above the darkness threshold per scanline**, including the effect of paper holes. It is an apparent ink width along the indicated axis, not a perpendicular fluid-front displacement.

| Sample | x, y ranges | Scan | Time (s) | Width at 10% | Width at 20% |
|---|---|---|---|---:|---:|
| Dark left sweep | 190–230, 665–790 | Vertical | 1.475 → 2.775 | 68.53 → 69.22 | 66.85 → 66.88 |
| Pale right stroke | 718–779, 741–764 | Horizontal | 4.375 → 5.575 | 31.39 → 31.35 | 30.26 → 30.13 |
| Pale inner downstroke | 660–720, 758–791 | Horizontal | 4.275 → 5.575 | 37.03 → 37.00 | 35.79 → 35.36 |

For each rectangle take encoded RGB luma $Y=0.2126R+0.7152G+0.0722B$. Estimate local paper $Y_p$ as the 95th percentile of the median scanline profile, then use $D=1-Y/Y_p$. These are display measurements. Compression, exposure, small camera motion and threshold choice limit precision. Fractional pixel values arise from averaging. The samples were not motion-registered. Recheck intervening frames for stylus occlusion and crossing strokes.

**Why the earlier fringe estimate differs.** The lab measured mean darkness outside a green mask. Pale ink can fail that mask while remaining visible. A threshold on colour and a threshold on luma locate different contours. For the pale right stroke at 4.375 s, aligning 23 rows at the first pixel with $D>0.20$ gives median darkness of 0.001 one pixel before, 0.387 at the crossing and 0.392 one pixel after. This particular edge is sharp. Threshold alignment itself sharpens averages, so it cannot measure the camera blur independently.

The first five lab samples fit $D(x)\approx0.3505\exp(-x/4.09)$ if spaced one canvas pixel apart. That predicts 0.030 at +10 px versus the approximate 0.07 reported. Keep this as a comparison for the original aggregate metric. There is no evidence for applying that kernel to every dab.

## What the engine already does

Read [rasterpaint.rs](https://github.com/Rionquosue/ExTemporeCreare/blob/inkflow/engine/crates/engine/src/cmd/rasterpaint.rs), [inkflow.rs](https://github.com/Rionquosue/ExTemporeCreare/blob/inkflow/engine/crates/engine/src/cmd/rasterpaint/inkflow.rs) and [the model guide](https://github.com/Rionquosue/ExTemporeCreare/blob/inkflow/docs/inkmodel.md). The active raster path uses a [Wang–Rokne pressure network](https://www.scitepress.org/PublishedPapers/2007/20719/20719.pdf). The Curtis surface equations in the guide and the lab’s Lukyanov crawl are separate models. Their settings cannot be copied directly into this solver.

All percentage controls below are divided by 100. Let $L$ denote inkLoad, $C$ inkDensity, $b$ the simulation cell side in splotch pixels and $r$ the dab’s remaining ink fraction.

1. **Coverage.** In `paint_dab`, target coverage $T$ includes grain and bristle modulation. For effective flow $v$ and stroke buffer $m$, the added coverage is $f=v\max(T-m,0)$. Only this increment reaches `deposit`. Repeated dabs approach their target without adding a full dose at every sample.
2. **Deposit.** $\Delta W=4Lfr/b^2$ and $\Delta M=C\Delta W$. A connected source of $N$ cells has approximately $\max(0,W-N)$ available to export. For uniform full coverage, $r=1$, load 25% just fills capacity. Partial coverage raises the threshold. Setting inkLoad to zero selects the dry paint path.
3. **Flow.** For edge fibre density $\rho$ and mean paper memory $\bar m$, $K=0.8\,spread\,\rho^2(1+3\bar m)$. Front suction magnitude is $0.25+1.5\,absorbency$. Before limiting, $q=K[p_i-p_j]_+$. The solver conserves pressure flow using a common scale $g$ and a local supply fraction $u$. Delivered water is $[guq-g(0.002+0.03\,drying)]_+$. This loss acts per traversed edge. The clock schedules 120 solver steps per second.
4. **Pigment.** A receiving cell fixes fraction $a=\operatorname{clamp}(0.4\,fixing\,\rho_{cell}[1+granulation(2G-1)],0,1)$ for grain $G$. The remaining fraction $1-a$ stays suspended. Evaporated carrier leaves its pigment at the donor. Thus even without Fickian mixing the pressure solver can produce a fading fringe.
5. **Display.** `balance` redistributes visible density between the origin and spread region. Set **darkEdge = 0%** for the strongest available correction. This cannot guarantee removal of every rim. The wet path calls `transmittance` directly. The separate wetEdges mask belongs to the other rendering path.

## Equations to test first

### 1. Hold tone fixed while changing water

For a single glaze on paper, the existing transmittance gives $D\approx(1-Y_{ink}/Y_p)\,O\min(M,1)$ under the lab’s normalized colour convention. $O$ is opacity and $M$ is balanced visible carbon. With the lab’s relative ink luma 0.238, the 0.57 target needs effective coverage $0.57/0.762=0.748$. A 0.36 wash needs 0.472. These are output targets, not direct density percentages.

For an isolated fully covered cell before export, at full opacity, $M=4LC$. A first-pass paired sweep is therefore

| inkLoad | inkDensity for 0.57 dark | inkDensity for 0.36 wash | Nominal spare water per full cell |
|---:|---:|---:|---:|
| 25% | 74.8% | 47.2% | 0 |
| 30% | 62.3% | 39.4% | 0.20 |
| 40% | 46.8% | 29.5% | 0.60 |

Start at 25% as the stationary control and 30% as the first wet trial. Real edge cells receive less water. Flow, depletion, overlapping glazes and balance change the resulting tone. Measure the rendered core after settling.

For independent controls, change only the carbon deposit to $\Delta M=4L_{ref}Cfr/b^2$ with a fixed reference load. This preserves pigment for the same coverage history as load changes. Preserve the current incremental coverage rule to avoid darkening with input sample rate.

### 2. Use fixation to control attenuation

On an ideal uniform path with no extra mixing or water loss, the mobile pigment fraction after $n$ hops is $(1-a)^n$. To target an attenuation length $\ell$ in document units for cell pitch $h$, use

$$
a=1-e^{-h/\ell},\qquad fixing=\operatorname{clamp}(a/0.4,0,1).
$$

For the lab’s 4.09 px fit, **only if one hop is one canvas pixel**, this yields 54.2% fixing. The default 40% gives $a=0.16$ and a 5.74-hop decay length. Compare these two values on the same water field. A hop describes transport through a cell, not an elapsed frame. Deposited carbon, path branching and final shading break the simple exponential. Use the actual pitch $b/\text{pxPerPoint}$ converted to the same units as $\ell$.

### 3. Give the stroke a changing width without a growing halo

For a reference replay, estimate centreline-normal width $w(s)$ along stroke arc length $s$ from the first unobstructed image. Feed radius $R(s)=w(s)/2$ to the existing dab geometry after converting from capture to splotch pixels. Use $w_{10}-w_{20}$ as a separate edge softness diagnostic. Preserve the narrow return lines and broad ends. Do not widen every stroke by 15% unless replay alignment reproduces the lab’s tracking bias.

For persistent white gaps, use the existing document-space paper grain and bristle coverage before deposition. If dark interiors still look too smooth, test a bounded display-only perturbation $t'=t+\gamma t(1-t)(2G-1)$ with $0\le\gamma\le1$ and centred grain. This preserves bare paper and full coverage, and leaves water and carbon budgets unchanged.

## Decision for the next replay

Hold tip geometry, timestamps, colour, opacity and paper seed fixed. Compare the paired load sweep above at darkEdge 0%, then vary fixing. Score dark and pale regions separately at first clearance and one second later. Keep the lab’s mask score alongside the width measurements. If a reproducible outward shift remains after excluding new pen passes and camera motion, isolate that region before adding a second transport law. The footage sampled here supports immediate deposition with local variation more strongly than continuous broad diffusion.
