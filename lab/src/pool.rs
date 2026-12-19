#[cfg(test)]
mod t {
    use crate::{inkflow::*, inkmaps, surface::Surface};
    use kurbo::Affine;
    const W: u32 = 400; const H: u32 = 240;
    fn params() -> InkParams { InkParams { load: std::env::var("LOAD").ok().and_then(|v| v.parse().ok()).unwrap_or(0.6), density: 0.3, absorbency: 0.5, spread: 0.5, feathering: 0.5, fixing: 0.5, granulation: 0.3, drying: 0.2, dark_edge: 0.0, color: [0.0;3] } }
    /// The Brush's dabs: bristle tip turned along the stroke, coverage built as rasterpaint does
    /// (m += v·(1−m)), handing each pixel's new coverage f and ink left to `lay`.
    fn stroke(mut lay: impl FnMut(u32, u32, f32, f32), mut tick: impl FnMut()) {
        let tip = inkmaps::bristle_tip();
        let mut cov = vec![0f32; (W*H) as usize];
        // a hooked stroke: left to right, curving down, tapering, ink running out
        let path = |t: f64| (50.0 + 300.0*t, 70.0 + 110.0*t*t);
        let n = 200;
        for k in 0..n {
            let t = k as f64 / n as f64;
            let (cx, cy) = path(t);
            let (nx, ny) = path(t + 1e-3);
            let ang = (ny - cy).atan2(nx - cx);
            let r = 26.0 * std::env::var("RSCALE").ok().and_then(|v| v.parse::<f64>().ok()).unwrap_or(1.0) * (1.0 - 0.75*t) * (t*12.0).min(1.0).max(0.3);
            let ink = (1.0 - 0.8*t) as f32;
            let (ca, sa) = (ang.cos(), ang.sin());
            for y in (cy - r) as u32..=(cy + r) as u32 { for x in (cx - r) as u32..=(cx + r) as u32 {
                let (dx, dy) = ((x as f64 - cx) / r, (y as f64 - cy) / r);
                let (u, v) = (dx*ca + dy*sa, -dx*sa + dy*ca);
                let a = inkmaps::sample_tip(tip, u, v) as f32 * 0.35;
                if a <= 0.0 { continue; }
                let m = &mut cov[(y*W + x) as usize];
                let before = *m; *m += a * (1.0 - *m);
                lay(x, y, *m - before, ink);
            } }
            tick();
        }
    }
    fn save(path: &str, f: impl Fn(u32, u32) -> f64) {
        let mut out = format!("P5 {W} {H} 255\n").into_bytes();
        for y in 0..H { for x in 0..W { out.push((f(x, y).clamp(0.0, 1.0) * 255.0).round() as u8); } }
        std::fs::write(path, out).unwrap();
    }
    /// Box blur `r` passes of radius 1, then rescale to 0..1.
    fn smooth(h: &[f32], r: f32) -> Vec<f32> {
        let (w, hh) = (W as usize, H as usize);
        let mut a = h.to_vec();
        for _ in 0..r as usize {
            let mut b = a.clone();
            for y in 0..hh { for x in 0..w {
                let mut s = 0.0; let mut n = 0.0;
                for (dx, dy) in [(0i64,0i64),(1,0),(-1,0),(0,1),(0,-1)] { let (X, Y) = (x as i64 + dx, y as i64 + dy); if X >= 0 && Y >= 0 && (X as usize) < w && (Y as usize) < hh { s += a[Y as usize*w + X as usize]; n += 1.0; } }
                b[y*w+x] = s / n;
            } }
            a = b;
        }
        let (lo, hi) = a.iter().fold((f32::MAX, f32::MIN), |(l, h), &v| (l.min(v), h.max(v)));
        a.iter().map(|v| (v - lo) / (hi - lo).max(1e-6)).collect()
    }
    /// A paper of random straight fibres, `len` long on average, covering about `cover` of the
    /// sheet: capacity 1 on a fibre, 0.12 between them.
    fn fibres(len: f32, cover: f32) -> Vec<f32> {
        // fibres much finer than a cell: each cell's conductance is the fibre length crossing it
        // (anti-aliased splats), lightly smoothed, from `bg` (bare paper) up to 1
        let (w, h) = (W as usize, H as usize);
        let bg: f32 = std::env::var("BG").ok().and_then(|v| v.parse().ok()).unwrap_or(0.12);
        let mut c = vec![0f32; w*h];
        let mut seed: u64 = 0x9e3779b97f4a7c15;
        let mut rnd = || { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; (seed >> 11) as f32 / (1u64 << 53) as f32 };
        let n = (cover * (w*h) as f32 / len) as usize;
        for _ in 0..n {
            let (x0, y0) = (rnd() * w as f32, rnd() * h as f32);
            let a = rnd() * std::f32::consts::PI;
            let l = len * (0.5 + rnd());
            let steps = (l * 2.0).ceil() as usize;
            for t in 0..steps {
                let (x, y) = (x0 + a.cos() * t as f32 * 0.5 - 0.5, y0 + a.sin() * t as f32 * 0.5 - 0.5);
                let (ix, iy) = (x.floor(), y.floor()); let (fx, fy) = (x - ix, y - iy);
                for (dx, dy, wgt) in [(0, 0, (1.0 - fx) * (1.0 - fy)), (1, 0, fx * (1.0 - fy)), (0, 1, (1.0 - fx) * fy), (1, 1, fx * fy)] {
                    let (px, py) = (ix as i64 + dx, iy as i64 + dy);
                    if px >= 0 && py >= 0 && (px as usize) < w && (py as usize) < h { c[py as usize*w + px as usize] += 0.5 * wgt; }
                }
            }
        }
        let mut a2 = c;
        for _ in 0..1 { let mut b2 = a2.clone(); for y in 0..h { for x in 0..w { let mut s = 0.0; let mut n = 0.0; for (dx, dy) in [(0i64,0i64),(1,0),(-1,0),(0,1),(0,-1)] { let (X, Y) = (x as i64 + dx, y as i64 + dy); if X >= 0 && Y >= 0 && (X as usize) < w && (Y as usize) < h { s += a2[Y as usize*w + X as usize]; n += 1.0; } } b2[y*w+x] = s / n; } } a2 = b2; }
        a2.iter().map(|v| bg + (1.0 - bg) * (v * 2.0).min(1.0)).collect()
    }
    #[test]
    fn pool_then_paper() {
        let dir = std::env::var("OUT").unwrap();
        let grain = inkmaps::paper_grain();
        // existing model alone: dabs straight into the paper's reservoir
        {
            let mut sim = InkSim::new(params(), W, H, Affine::IDENTITY, 1.0, Vec::new());
            sim.reach(0, 0, W - 1, H - 1);
            let simp: *mut InkSim = &mut sim;
            stroke(|x, y, f, ink| unsafe { (*simp).deposit(x, y, f, ink) }, || unsafe { (*simp).advance(8.0); });
            let mut n = 0; while !sim.is_dry() && n < 4000 { sim.advance(8.4); n += 1; }
            sim.settle(0);
            save(&format!("{dir}/pool_a_paper_only.pgm"), |x, y| sim.transmittance(x, y, 1.0).map(|t| t[0]).unwrap_or(1.0));
        }
        // combined: dabs into the surface pool; the pool drains into the paper
        let raw: Vec<f32> = (0..W*H).map(|k| inkmaps::sample_grain(grain, (k % W) as f64, (k / W) as f64) as f32).collect();
        let cfgs: Vec<(&str, f32, f32, f32, f32, f32, f32, f32, f32, f32, f32, f32, f32, f32, f32, f32)> = std::env::var("CFGS").unwrap().split(';').map(|c| {
            let v: Vec<&str> = c.split(',').collect();
            (Box::leak(v[0].to_string().into_boxed_str()) as &str, v[1].parse().unwrap(), v[2].parse().unwrap(), v[3].parse().unwrap(), v[4].parse().unwrap(), v[5].parse().unwrap(), v[6].parse().unwrap(), v[7].parse().unwrap(), v[8].parse().unwrap(), v[9].parse().unwrap(), v[10].parse().unwrap(), v[11].parse().unwrap(), v[12].parse().unwrap(), v[13].parse().unwrap(), v[14].parse().unwrap(), v[15].parse().unwrap())
        }).collect();
        for (name, blur, alpha, eta, gamma, slope, rho, carry, cap_alpha, sigma, eps, delta, cap_carry, cap_dep, fib_blur, fib_lo) in cfgs {
            let p = params();
            let wat = (p.load * 4.0) as f32; let dens = p.density as f32;
            let ht = smooth(&raw, blur);
            let fib = if fib_blur < 0.0 { fibres(-fib_blur, fib_lo) } else { smooth(&raw, fib_blur).iter().map(|t| ((t - fib_lo) / 0.3).clamp(0.05, 1.0)).collect() };
            let mut s = Surface::new(W as usize, H as usize, ht, &fib);
            s.alpha = alpha; s.eta = eta; s.gamma = gamma; s.slope = slope; s.rho = rho; s.carry = carry; s.cap_alpha = cap_alpha; s.sigma = sigma; s.eps = eps; s.delta = delta; s.cap_carry = cap_carry; s.cap_dep = cap_dep;
            let env = |k: &str, d: f32| std::env::var(k).ok().and_then(|v| v.parse().ok()).unwrap_or(d);
            s.d0 = env("D0", s.d0); s.s0 = env("S0", s.s0); s.sf = env("SF", s.sf); s.void_e = env("VOIDE", s.void_e); s.evap = env("EVAP", s.evap);
            let mut sim = InkSim::new(p, W, H, Affine::IDENTITY, 1.0, Vec::new());
            sim.reach(0, 0, W - 1, H - 1);
            let sp: *mut Surface = &mut s; let simp: *mut InkSim = &mut sim;
            let t0 = std::time::Instant::now();
            let mut frame = 0; let mut laid = 0f32; let lp: *mut f32 = &mut laid;
            let shot = |s: &Surface, sim: &InkSim, tag: &str| {
                save(&format!("{dir}/{name}_{tag}.pgm"), |x, y| {
                    let k = (y*W + x) as usize;
                    let paper = sim.transmittance(x, y, 1.0).map(|t| t[0]).unwrap_or(1.0);
                    paper * (1.0 - f64::from(s.d[k] + s.g[k]).min(1.0))
                });
            };
            stroke(|x, y, f, ink| unsafe { let w = wat * f * ink; *lp += w; (*sp).add(x as usize, y as usize, w, w * dens) },
                   || unsafe { (*sp).step(&mut *simp); (*simp).advance(8.0); frame += 1; if frame % 50 == 0 { eprintln!("  f{frame} out,smax,q,pmax {:?}", (*sp).cap_stats()); } if frame == 100 { shot(&*sp, &*simp, "b_mid"); } });
            let stroke_t = t0.elapsed();
            shot(&s, &sim, "c_end");
            let pm = s.p.iter().cloned().fold(1e-6f32, f32::max);
            save(&format!("{dir}/{name}_e_water.pgm"), |x, y| 1.0 - f64::from(s.p[(y*W + x) as usize] / pm));
            let mut n = 0;
            while (s.any_wet() || !sim.is_dry()) && n < 6000 { s.step(&mut sim); sim.advance(8.4); n += 1; }
            let mut m = 0; while s.paper_wet() && m < 20000 { s.paper_only(); m += 1; }
            eprintln!("  paper dried {m} steps after the pool");
            s.finish();
            sim.settle(0);
            eprintln!("{name}: stroke {:.1} ms/step, max water {pm:.2}, {n} steps after, total {:?}", stroke_t.as_secs_f64() * 1000.0 / 200.0, t0.elapsed());
            shot(&s, &sim, "d_dry");
            let dm = (0..(W*H) as usize).filter(|&k| s.ever[k] == 0).map(|k| s.d[k]).fold(1e-6f32, f32::max);
            // crawl: area the fringe stained, over the stroke's edge length, against the water laid
            let stained = (0..(W*H) as usize).filter(|&k| s.ever[k] == 0 && s.d[k] > 0.02).count() as f32;
            let edge = (0..(W*H) as usize).filter(|&k| s.ever[k] == 1 && { let (i, j) = (k % W as usize, k / W as usize); i == 0 || j == 0 || s.ever[k-1] == 0 || s.ever[k+1] == 0 || s.ever[k - W as usize] == 0 || s.ever[k + W as usize] == 0 }).count() as f32;
            let width = (0..(W*H) as usize).filter(|&k| s.ever[k] == 1).count() as f32 / (edge / 2.0);
            eprintln!("  stroke mean width {width:.1} px, water laid {laid:.0}, fringe mean crawl {:.2} px = {:.3} of the width", stained / edge, stained / edge / width);
            save(&format!("{dir}/{name}_g_capdep.pgm"), |x, y| { let k = (y*W + x) as usize; if s.ever[k] == 1 { 0.85 } else { 1.0 - f64::from(s.d[k] / dm) } });
            save(&format!("{dir}/{name}_h_paper.pgm"), |x, y| sim.transmittance(x, y, 1.0).map(|t| t[0]).unwrap_or(1.0));
            save(&format!("{dir}/{name}_f_surface.pgm"), |x, y| { let k = (y*W + x) as usize; 1.0 - f64::from(s.d[k] + s.g[k]).min(1.0) });
        }
    }
}
