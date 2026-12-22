# Wet filament contact

The strand path now uses ten 3D nodes per hair and nine swept tapered segments. It replaces the common stamp and four peripheral contacts in strand mode. The older controls and 49-value replay format still work. A nonempty legacy tip enables strand contact, but its texture no longer defines the footprint. The legacy stamp modes stay available separately.

## Mechanical model

[Bico et al., Elastocapillary coalescence in wet hair, Nature (2004), eq. 1](https://blog.espci.fr/jbico/files/2018/04/bico04.pdf) studied flexible parallel strips. For fixed length L, the two-strip energy per unit width is

    E(l) = 3 B d² / l³ − 2 γ (L − l)
    dE/dl = −9 B d² / l⁴ + 2 γ
    l* = (9 B d² / (2 γ))^(1/4)

Here l is unjoined length, B is bending rigidity, d is separation and γ is surface tension. When the required unjoined length exceeds the available span, the pair cannot sustain that contact. Our approximation uses normalized stiffness, projected gap and local saturation to estimate the effective attraction. These are calibrated units. The strip equation is a scaling model for hair pairs, not a full liquid meniscus solve. Wet bridges transport fluid and group adjacent hairs. Clumps narrow toward the tip on unloading. Limited reach variation gives different hairs distinct release times.

[Chu and Tai, IEEE Computer Graphics and Applications (2004), pp. 80–82](https://cse.hkust.edu.hk/VCB/CGA%20Brush%202004.pdf) model deformation, anisotropic paper friction and hierarchical tuft splitting. For one tangent axis, minimize

    k (x − x_free)² / 2 + μ R |x − x_old|.

The minimizing displacement is sign(d) max(|d| − μ R/k, 0) for d = x_free − x_old. Apply this separately along and across the hair, using higher transverse resistance. This is a local approximation to the paper's energy minimization. Damped prediction, segment length projection and curvature correction maintain a flexible centerline with an anchored root. Projected rest geometry varies with compression. Contact is evaluated against local paper relief. Color comes from the contacting hydraulic compartment. No circle or split texture is superimposed in strand mode.

## Calibration limits

The same 64-strand settings as trial 6823 were replayed with the same path and paper. The visible edge can still merge on a lateral sweep. The film model has no airborne droplets. Replaying measured parents is necessary before comparing future worker scores across solver versions. No worker or checkpoint was changed by the experiment except stopping the workers.

The footprint diagnostic uses flat paper, no lateral diffusion or momentum and a separate clean sheet for each observed step, carrying the prior brush, timestamp and path state. The brush moves two pixels per 5 ms. Pressure starts at 0.75, drops to 0.20 and stays there. The four panels show 0.75, 0.39, 0.20 and 0.20 pressure. They are incremental deposits under the same imposed path, not four frames of the final composite.
