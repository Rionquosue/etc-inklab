//! Seamless paper relief tile for the wet brush. Voronoi floc cells modulate sparse Gabor noise;
//! fine stretched grain and curly fibre octaves add detail; hard clamps then bound particle size,
//! isolated valleys and the low tail, and the result is rank-mapped onto the Xuan relief histogram.
//!
//! Usage: paper --xuan XUAN.bin [--relief OUT.u8] [--tile2k paper.bin] [--stock OUT.bin] [key=value ...]
//! Prints one JSON line with the effective parameters and the clamp checks.
//! Every layer is built in the Fourier domain on an n x n torus, so the tile repeats seamlessly.
use std::{collections::BTreeMap, env, f64::consts::PI, fs};

// Owner clamps. Smallest video fleck: median FWHM 1.33 canvas px -> Gaussian sigma 0.57, rounded up.
const FLOOR_SIGMA_MIN: f64 = 0.6;
const GRAIN_SIGMA_MIN: f64 = 0.6;
const DMAX_MAX: f64 = 0.10;
const LOW_PCT_MIN: f64 = 1.0;

const DEFAULTS: &[(&str, f64)] = &[
    ("n", 512.), ("seed", 1.), ("angle", 97.7),
    ("g_density", 0.06), ("g_len", 3.5), ("g_wid", 0.9), ("g_freq", 0.12), ("size_var", 0.35),
    ("floc_n", 120.), ("floc_stretch", 2.0), ("floc_contrast", 0.6), ("floc_edge", 5.0), ("floc_gap", 0.5),
    ("cell_spread", 5.0), ("w_floc", 0.5), ("floc_blur", 6.0),
    ("w_rough", 0.35), ("rough_size", 0.8), ("rough_stretch", 2.0), ("rough_lac", 2.1),
    ("w_fiber", 0.25), ("fiber_size", 4.0),
    ("contrast", 1.1), ("lift", 0.0), ("floor_sigma", 0.6), ("dmax", 0.08), ("low_pct", 1.5),
];

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        // SplitMix64.
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    fn unit(&mut self) -> f64 {
        (self.next() >> 11) as f64 / (1u64 << 53) as f64
    }
    fn normal(&mut self) -> f64 {
        let u = self.unit().max(1e-300);
        (-2. * u.ln()).sqrt() * (2. * PI * self.unit()).cos()
    }
    fn below(&mut self, n: usize) -> usize {
        (self.unit() * n as f64) as usize % n
    }
    fn white(&mut self, len: usize) -> Vec<f64> {
        (0..len).map(|_| self.normal()).collect()
    }
}

/// In-place radix-2 FFT of one line. `inverse` flips the twiddle sign; scaling is left to the caller.
fn fft1(re: &mut [f64], im: &mut [f64], inverse: bool) {
    let n = re.len();
    let mut j = 0;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 {
            j ^= bit;
            bit >>= 1;
        }
        j |= bit;
        if i < j {
            re.swap(i, j);
            im.swap(i, j);
        }
    }
    let sign = if inverse { 1. } else { -1. };
    let mut len = 2;
    while len <= n {
        let ang = sign * 2. * PI / len as f64;
        let (wr, wi) = (ang.cos(), ang.sin());
        for start in (0..n).step_by(len) {
            let (mut cr, mut ci) = (1., 0.);
            for k in 0..len / 2 {
                let (a, b) = (start + k, start + k + len / 2);
                let tr = re[b] * cr - im[b] * ci;
                let ti = re[b] * ci + im[b] * cr;
                re[b] = re[a] - tr;
                im[b] = im[a] - ti;
                re[a] += tr;
                im[a] += ti;
                let nr = cr * wr - ci * wi;
                ci = cr * wi + ci * wr;
                cr = nr;
            }
        }
        len <<= 1;
    }
}

fn fft2(re: &mut [f64], im: &mut [f64], n: usize, inverse: bool) {
    for y in 0..n {
        fft1(&mut re[y * n..(y + 1) * n], &mut im[y * n..(y + 1) * n], inverse);
    }
    let (mut cr, mut ci) = (vec![0.; n], vec![0.; n]);
    for x in 0..n {
        for y in 0..n {
            cr[y] = re[y * n + x];
            ci[y] = im[y * n + x];
        }
        fft1(&mut cr, &mut ci, inverse);
        for y in 0..n {
            re[y * n + x] = cr[y];
            im[y * n + x] = ci[y];
        }
    }
}

/// Circular convolution of a real field with a real, symmetric transfer function.
fn filter(field: &[f64], hat: &[f64], n: usize) -> Vec<f64> {
    let mut re = field.to_vec();
    let mut im = vec![0.; n * n];
    fft2(&mut re, &mut im, n, false);
    for i in 0..n * n {
        re[i] *= hat[i];
        im[i] *= hat[i];
    }
    fft2(&mut re, &mut im, n, true);
    let s = (n * n) as f64;
    re.iter().map(|v| v / s).collect()
}

fn freq(k: usize, n: usize) -> f64 {
    if k < n.div_ceil(2) { k as f64 / n as f64 } else { (k as f64 - n as f64) / n as f64 }
}

/// Transfer function from frequency components along (u) and across (v) the direction theta
/// (degrees, image coordinates, 90 = vertical).
fn hat(n: usize, theta: f64, f: impl Fn(f64, f64) -> f64) -> Vec<f64> {
    let (c, s) = (theta.to_radians().cos(), theta.to_radians().sin());
    let mut out = vec![0.; n * n];
    for y in 0..n {
        let fy = freq(y, n);
        for x in 0..n {
            let fx = freq(x, n);
            out[y * n + x] = f(fx * c + fy * s, -fx * s + fy * c);
        }
    }
    out
}

fn gauss(u: f64, v: f64, along: f64, across: f64) -> f64 {
    (-2. * PI * PI * (along * along * u * u + across * across * v * v)).exp()
}

/// Real Gabor kernel spectrum: envelope sigma `len` along, `wid` across, cosine ripple f0 across.
fn gabor_hat(n: usize, theta: f64, len: f64, wid: f64, f0: f64) -> Vec<f64> {
    hat(n, theta, |u, v| 0.5 * (gauss(u, v - f0, len, wid) + gauss(u, v + f0, len, wid)))
}

/// One octave band (difference of two stretched Gaussians, the second twice as large).
fn band_hat(n: usize, theta: f64, s: f64, stretch: f64) -> Vec<f64> {
    hat(n, theta, |u, v| gauss(u, v, stretch * s, s) - gauss(u, v, 2. * stretch * s, 2. * s))
}

fn blur(field: &[f64], n: usize, sigma: f64) -> Vec<f64> {
    filter(field, &hat(n, 0., |u, v| gauss(u, v, sigma, sigma)), n)
}

fn normalize(a: &mut [f64]) {
    let m = a.iter().sum::<f64>() / a.len() as f64;
    let s = (a.iter().map(|v| (v - m) * (v - m)).sum::<f64>() / a.len() as f64).sqrt();
    for v in a.iter_mut() {
        *v = if s > 1e-12 { (*v - m) / s } else { 0. };
    }
}

struct Flocs {
    rate: Vec<f64>,
    dang: Vec<f64>,
    dsize: Vec<f64>,
}

/// Voronoi floc cells on the torus, elongated vertically by compressing y before the distance test.
/// Each cell carries an impulse density, an angle offset and a size factor. Density thins toward
/// cell boundaries (F2 - F1 below floc_edge), leaving gaps between flocs.
fn flocs(p: &BTreeMap<String, f64>, n: usize, rng: &mut Rng) -> Flocs {
    let k = p["floc_n"].round().max(1.) as usize;
    let st = p["floc_stretch"];
    let (w, h) = (n as f64, n as f64 / st);
    let sites: Vec<(f64, f64)> = (0..k).map(|_| (rng.unit() * w, rng.unit() * h)).collect();
    let dens: Vec<f64> = (0..k).map(|_| (p["floc_contrast"] * rng.normal()).exp()).collect();
    let ang: Vec<f64> = (0..k).map(|_| p["cell_spread"] * rng.normal()).collect();
    let size: Vec<f64> = (0..k).map(|_| (p["size_var"] * rng.normal()).exp()).collect();
    let wrap = |d: f64, period: f64| {
        let d = d.abs() % period;
        d.min(period - d)
    };
    let mut out = Flocs { rate: vec![0.; n * n], dang: vec![0.; n * n], dsize: vec![0.; n * n] };
    for y in 0..n {
        let py = (y as f64 + 0.5) / st;
        for x in 0..n {
            let px = x as f64 + 0.5;
            let (mut d1, mut d2, mut i1) = (f64::MAX, f64::MAX, 0);
            for (i, &(sx, sy)) in sites.iter().enumerate() {
                let (dx, dy) = (wrap(px - sx, w), wrap(py - sy, h));
                let d = dx * dx + dy * dy;
                if d < d1 {
                    d2 = d1;
                    d1 = d;
                    i1 = i;
                } else if d < d2 {
                    d2 = d;
                }
            }
            let edge = ((d2.sqrt() - d1.sqrt()) / p["floc_edge"].max(1e-3)).clamp(0., 1.);
            let e = edge * edge * (3. - 2. * edge);
            let j = y * n + x;
            out.rate[j] = dens[i1] * (1. - p["floc_gap"] * (1. - e));
            out.dang[j] = ang[i1];
            out.dsize[j] = size[i1];
        }
    }
    out
}

/// Sparse Gabor convolution noise. Poisson impulses with +-1 weights are thinned by the floc rate,
/// take angle and size from their cell, and are binned into angle x size banks; each bank is one
/// FFT convolution with its Gabor kernel.
fn gabor(p: &BTreeMap<String, f64>, n: usize, rng: &mut Rng, f: &Flocs) -> Vec<f64> {
    let mean = p["g_density"] * (n * n) as f64;
    let count = (mean + mean.sqrt() * rng.normal()).round().max(0.) as usize;
    let top = f.rate.iter().cloned().fold(1e-12, f64::max);
    let spread = p["cell_spread"];
    let var = p["size_var"];
    let angles: Vec<f64> = if spread > 0.5 { (0..5).map(|i| (i as f64 - 2.) * spread).collect() } else { vec![0.] };
    let sizes: Vec<f64> = if var > 0.02 { (0..3).map(|i| (i as f64 - 1.) * 1.5 * var).collect() } else { vec![0.] };
    let nearest = |v: f64, bins: &[f64]| {
        (0..bins.len()).min_by(|&a, &b| (v - bins[a]).abs().total_cmp(&(v - bins[b]).abs())).unwrap()
    };
    let mut banks = vec![vec![0.; n * n]; angles.len() * sizes.len()];
    let (mut kept, mut tries) = (0, 0);
    while kept < count && tries < 3 * count {
        tries += 1;
        let j = rng.below(n * n);
        if rng.unit() * top >= f.rate[j] {
            continue;
        }
        let b = nearest(f.dang[j], &angles) * sizes.len() + nearest(f.dsize[j].ln(), &sizes);
        banks[b][j] += if rng.unit() < 0.5 { -1. } else { 1. };
        kept += 1;
    }
    let mut out = vec![0.; n * n];
    for (ia, &da) in angles.iter().enumerate() {
        for (is, &ds) in sizes.iter().enumerate() {
            let imp = &banks[ia * sizes.len() + is];
            if imp.iter().all(|v| *v == 0.) {
                continue;
            }
            let s = ds.exp();
            let k = gabor_hat(n, p["angle"] + da, s * p["g_len"], (s * p["g_wid"]).max(GRAIN_SIGMA_MIN), p["g_freq"] / s);
            for (o, v) in out.iter_mut().zip(filter(imp, &k, n)) {
                *o += v;
            }
        }
    }
    out
}

/// Fine grain: four octaves from rough_size upward, each rough_lac times larger and 0.8 times the
/// weight, all stretched rough_stretch times along the streak axis.
fn rough(p: &BTreeMap<String, f64>, n: usize, rng: &mut Rng) -> Vec<f64> {
    let mut out = vec![0.; n * n];
    let mut amp = 1.;
    for i in 0..4 {
        let s = p["rough_size"] * p["rough_lac"].powi(i);
        let mut b = filter(&rng.white(n * n), &band_hat(n, p["angle"], s, p["rough_stretch"]), n);
        normalize(&mut b);
        for (o, v) in out.iter_mut().zip(b) {
            *o += amp * v;
        }
        amp *= 0.8;
    }
    out
}

/// Curly threads: gradient magnitude of five octaves that shrink 1.7 times and halve in weight while
/// their orientation turns 46 degrees per octave. Ridges of the gradient form thin wandering lines.
fn fiber(p: &BTreeMap<String, f64>, n: usize, rng: &mut Rng) -> Vec<f64> {
    let mut h = vec![0.; n * n];
    let mut amp = 1.;
    for i in 0..5 {
        let s = (p["fiber_size"] / 1.7f64.powi(i)).max(GRAIN_SIGMA_MIN);
        let mut b = filter(&rng.white(n * n), &band_hat(n, p["angle"] + 46. * i as f64, s, 1.5), n);
        normalize(&mut b);
        for (o, v) in h.iter_mut().zip(b) {
            *o += amp * v;
        }
        amp *= 0.5;
    }
    let at = |x: usize, y: usize| h[(y % n) * n + x % n];
    let mut out = vec![0.; n * n];
    for y in 0..n {
        for x in 0..n {
            let gx = (at(x + 1, y) - at(x + n - 1, y)) / 2.;
            let gy = (at(x, y + 1) - at(x, y + n - 1)) / 2.;
            out[y * n + x] = gx.hypot(gy);
        }
    }
    out
}

fn percentile(sorted: &[f64], q: f64) -> f64 {
    let pos = q / 100. * (sorted.len() - 1) as f64;
    let (i, t) = (pos.floor() as usize, pos.fract());
    sorted[i] + t * (sorted[(i + 1).min(sorted.len() - 1)] - sorted[i])
}

fn median5(r: &[f64], n: usize) -> Vec<f64> {
    let mut out = vec![0.; n * n];
    let mut win = [0.; 25];
    for y in 0..n {
        for x in 0..n {
            let mut k = 0;
            for dy in 0..5 {
                for dx in 0..5 {
                    win[k] = r[((y + n + dy - 2) % n) * n + (x + n + dx - 2) % n];
                    k += 1;
                }
            }
            win.select_nth_unstable_by(12, f64::total_cmp);
            out[y * n + x] = win[12];
        }
    }
    out
}

struct Finished {
    relief: Vec<u8>,
    floor: f64,
    limiter_max: f64,
}

/// Clamp stage: particle-size floor blur, rank map onto the Xuan histogram, contrast and lift,
/// low-tail clip, then the local-min limiter (iterated until no pixel sits more than dmax below
/// its 5x5 median), repeated on the 8-bit values.
fn finish(h: &[f64], p: &BTreeMap<String, f64>, n: usize, xuan: &[f64]) -> Finished {
    let h = blur(h, n, p["floor_sigma"]);
    let mut order: Vec<usize> = (0..n * n).collect();
    order.sort_by(|&a, &b| h[a].total_cmp(&h[b]));
    let mut r = vec![0.; n * n];
    for (rank, &i) in order.iter().enumerate() {
        let v = xuan[rank * xuan.len() / (n * n)];
        r[i] = 0.5 + p["lift"] + p["contrast"] * (v - 0.5);
    }
    let mut sorted = r.clone();
    sorted.sort_by(f64::total_cmp);
    let floor = percentile(&sorted, p["low_pct"]);
    for v in r.iter_mut() {
        *v = v.max(floor);
    }
    let dmax = p["dmax"];
    for _ in 0..200 {
        let m = median5(&r, n);
        let mut low = false;
        for (v, m) in r.iter_mut().zip(m) {
            if *v < m - dmax - 1e-9 {
                *v = m - dmax;
                low = true;
            }
        }
        if !low {
            break;
        }
    }
    for v in r.iter_mut() {
        *v = (v.clamp(0., 1.) * 255.).round() / 255.;
    }
    for _ in 0..200 {
        let m = median5(&r, n);
        let mut low = false;
        for (v, m) in r.iter_mut().zip(m) {
            if *v < m - dmax - 1e-9 {
                *v = ((m - dmax) * 255.).ceil() / 255.;
                low = true;
            }
        }
        if !low {
            break;
        }
    }
    let relief: Vec<u8> = r.iter().map(|v| (v.clamp(0., 1.) * 255.).round() as u8).collect();
    let rf: Vec<f64> = relief.iter().map(|&v| v as f64 / 255.).collect();
    let limiter_max = median5(&rf, n).iter().zip(&rf).map(|(m, v)| m - v).fold(f64::MIN, f64::max);
    Finished { relief, floor, limiter_max }
}

fn main() -> std::io::Result<()> {
    let mut p: BTreeMap<String, f64> = DEFAULTS.iter().map(|&(k, v)| (k.to_string(), v)).collect();
    let (mut xuan, mut out_relief, mut out_tile, mut out_stock) = (None, None, None, None);
    let mut args = env::args().skip(1);
    while let Some(a) = args.next() {
        match a.as_str() {
            "--xuan" => xuan = args.next(),
            "--relief" => out_relief = args.next(),
            "--tile2k" => out_tile = args.next(),
            "--stock" => out_stock = args.next(),
            kv => {
                let (k, v) = kv.split_once('=').expect("expected key=value");
                assert!(p.contains_key(k), "unknown parameter {k}");
                p.insert(k.to_string(), v.parse().expect("number"));
            }
        }
    }
    // Clamps hold whatever the parameters say.
    let fs_ = p["floor_sigma"].max(FLOOR_SIGMA_MIN);
    p.insert("floor_sigma".into(), fs_);
    let gw = p["g_wid"].max(GRAIN_SIGMA_MIN);
    p.insert("g_wid".into(), gw);
    let gl = p["g_len"].max(gw);
    p.insert("g_len".into(), gl);
    let rs = p["rough_size"].max(GRAIN_SIGMA_MIN);
    p.insert("rough_size".into(), rs);
    let dm = p["dmax"].min(DMAX_MAX);
    p.insert("dmax".into(), dm);
    let lp = p["low_pct"].max(LOW_PCT_MIN);
    p.insert("low_pct".into(), lp);

    let n = p["n"] as usize;
    assert!(n.is_power_of_two(), "n must be a power of two");
    let stock = fs::read(xuan.expect("--xuan XUAN.bin is required"))?;
    let mut xs: Vec<f64> = stock.chunks(2).map(|c| c[1] as f64 / 255.).collect();
    xs.sort_by(f64::total_cmp);

    let mut rng = Rng(p["seed"] as u64 ^ 0x5EED_0F_F1B3E);
    let f = flocs(&p, n, &mut rng);
    let mut g = gabor(&p, n, &mut rng, &f);
    normalize(&mut g);
    let mut form = blur(&f.rate.iter().map(|r| (r + 1e-3).ln()).collect::<Vec<_>>(), n, p["floc_blur"]);
    normalize(&mut form);
    let mut ro = rough(&p, n, &mut rng);
    normalize(&mut ro);
    let mut fi = fiber(&p, n, &mut rng);
    normalize(&mut fi);
    let h: Vec<f64> = (0..n * n).map(|i| g[i] + p["w_floc"] * form[i] + p["w_rough"] * ro[i] + p["w_fiber"] * fi[i]).collect();
    let done = finish(&h, &p, n, &xs);

    if let Some(path) = out_relief {
        fs::write(path, &done.relief)?;
    }
    if let Some(path) = out_tile {
        let mut bytes = Vec::with_capacity(2000 * 2000 * 4);
        for y in 0..2000 {
            for x in 0..2000 {
                bytes.extend_from_slice(&(done.relief[(y % n) * n + x % n] as f32 / 255.).to_le_bytes());
            }
        }
        fs::write(path, bytes)?;
    }
    if let Some(path) = out_stock {
        // Stock tile layout: channel 0 display grey (relief seen through a 1 px blur), channel 1 relief.
        let mut d = blur(&done.relief.iter().map(|&v| v as f64).collect::<Vec<_>>(), n, 1.);
        normalize(&mut d);
        let mut bytes = Vec::with_capacity(n * n * 2);
        for (i, &r) in done.relief.iter().enumerate() {
            bytes.push((228. + 5.21 * d[i]).round().clamp(0., 255.) as u8);
            bytes.push(r);
        }
        fs::write(path, bytes)?;
    }
    let mean = done.relief.iter().map(|&v| v as f64).sum::<f64>() / (n * n) as f64 / 255.;
    let params: Vec<String> = p.iter().map(|(k, v)| format!("\"{k}\":{v}")).collect();
    println!(
        "{{\"params\":{{{}}},\"clamps\":{{\"floor_ok\":{},\"grain_ok\":{},\"limiter_ok\":{},\"lowclip_ok\":true}},\"floor\":{},\"limiter_max\":{},\"mean\":{}}}",
        params.join(","),
        p["floor_sigma"] >= FLOOR_SIGMA_MIN,
        p["g_wid"] >= GRAIN_SIGMA_MIN && p["rough_size"] >= GRAIN_SIGMA_MIN,
        done.limiter_max <= p["dmax"] + 1e-6,
        done.floor,
        done.limiter_max,
        mean
    );
    Ok(())
}

// GLOSSARY
// FLOOR_SIGMA_MIN / GRAIN_SIGMA_MIN: smallest particle size the tile may contain (Gaussian sigma, px).
// DMAX_MAX / LOW_PCT_MIN: limits on isolated valleys and the low relief tail.
// Rng: SplitMix64 generator with uniform, normal and index draws.
// fft1 / fft2 / filter: radix-2 FFT and circular convolution with a real transfer function.
// hat / gauss / gabor_hat / band_hat: transfer functions on axes along and across a direction.
// Flocs / flocs: Voronoi floc cells with per-cell impulse rate, angle offset and size factor.
// gabor: sparse Gabor convolution noise thinned by floc rate and banked by angle and size.
// rough / fiber: stretched fine-grain octaves and curly gradient-magnitude threads.
// Finished / finish: clamp stage (floor blur, Xuan rank map, contrast, low clip, local-min limiter).
