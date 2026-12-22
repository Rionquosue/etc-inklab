//! Emboss: the paper relief lit from the upper left, applied to the final ink-over-paper composite.
//! Used by the replay (`inklab middle`) and by the `emboss` post-pass binary.

/// Ink colour of the replay composite (sRGB 8-bit).
pub const INK: [f32; 3] = [41., 71., 3.];

/// Per-pixel Lambert slope term of an `n`x`n` relief, light from the upper left, divided by its RMS,
/// so a strength is the brightness change at one RMS slope.
pub fn slope(grain: &[f32], n: usize) -> Vec<f32> {
    let at = |x: usize, y: usize| grain[y.min(n - 1) * n + x.min(n - 1)];
    let mut s: Vec<f32> = (0..n * n)
        .map(|i| {
            let (x, y) = (i % n, i / n);
            let dx = at(x + 1, y) - at(x.saturating_sub(1), y);
            let dy = at(x, y + 1) - at(x, y.saturating_sub(1));
            (dx + dy) * std::f32::consts::FRAC_1_SQRT_2
        })
        .collect();
    let rms = (s.iter().map(|v| f64::from(v * v)).sum::<f64>() / s.len() as f64).sqrt() as f32;
    s.iter_mut().for_each(|v| *v /= rms.max(1e-12));
    s
}

/// Ink of opacity `a` over paper `rgb`, paper lit by `paper` and ink by `ink` (strength x slope term).
pub fn lit(rgb: &[u8], a: f32, paper: f32, ink: f32) -> [u8; 3] {
    std::array::from_fn(|i| {
        let v = INK[i] * a * (1. + ink) + f32::from(rgb[i]) * (1. - a) * (1. + paper);
        v.round().clamp(0., 255.) as u8
    })
}

/// Opacity of a composited pixel `c` over paper `rgb` (least squares over the three channels),
/// rounded to 1/255 like the display composite.
pub fn opacity(c: &[u8], rgb: &[u8]) -> f32 {
    let (mut num, mut den) = (0f32, 0f32);
    for i in 0..3 {
        let span = f32::from(rgb[i]) - INK[i];
        num += (f32::from(rgb[i]) - f32::from(c[i])) * span;
        den += span * span;
    }
    ((num / den.max(1e-6)).clamp(0., 1.) * 255.).round() / 255.
}

// GLOSSARY
// slope   : Lambert term (dx + dy)/sqrt2 of the relief, light at the upper left, unit RMS
// lit     : composite with emboss; paper/ink are strength x slope at that pixel
// opacity : inverse of the composite, recovers ink alpha from output and paper colour
// INK     : replay ink colour, shared with main.rs composite/blend
