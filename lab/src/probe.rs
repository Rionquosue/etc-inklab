#[cfg(test)]
mod t {
    use crate::inkflow::*;
    use kurbo::Affine;
    fn save(sim: &InkSim, w: u32, h: u32, path: &str) {
        let mut out = format!("P5 {w} {h} 255\n").into_bytes();
        for y in 0..h { for x in 0..w {
            let v = sim.transmittance(x, y, 1.0).map(|t| t[0]).unwrap_or(1.0);
            out.push((v * 255.0).round() as u8);
        }}
        std::fs::write(path, out).unwrap();
    }
    fn p() -> InkParams { InkParams { load: 0.6, density: 1.0, absorbency: 0.5, spread: 0.5, feathering: 0.5, fixing: 0.5, granulation: 0.3, drying: 0.2, dark_edge: 0.0, color: [0.0;3] } }
    #[test]
    fn render() {
        let dir = std::env::var("OUT").unwrap();
        for (name, q) in [("default", p()), ("keepedge", InkParams { dark_edge: 1.0, ..p() }), ("wet", InkParams { load: 0.9, drying: 0.05, ..p() }), ("dry", InkParams { load: 0.3, ..p() })] {
            let (w, h) = (400u32, 240u32);
            let mut sim = InkSim::new(q, w, h, Affine::IDENTITY, 1.0, Vec::new());
            let t0 = std::time::Instant::now();
            let mut steps = 0;
            // a disc, then a tapering stroke with a dry tail, laid dab by dab while time passes
            sim.reach(20, 20, 380, 220);
            let mut cov = vec![0f32; (w * h) as usize];
            for y in 40..120u32 { for x in 40..120u32 { if (x as f64 - 80.0).hypot(y as f64 - 80.0) <= 30.0 { sim.deposit(x, y, 1.0, 1.0); } } }
            for k in 0..240 {
                let t = k as f64 / 240.0;
                let (cx, cy) = (150.0 + 210.0 * t, 60.0 + 120.0 * t * t);
                let r = 18.0 * (1.0 - 0.8 * t);
                let ink = (1.0 - t).powf(0.7) as f32;
                for y in (cy - r) as u32..=(cy + r) as u32 { for x in (cx - r) as u32..=(cx + r) as u32 {
                    let d = (x as f64 - cx).hypot(y as f64 - cy);
                    // bristle streaks across the stroke
                    let streak = ((y as f64 - cy) * 0.9).sin() * 0.5 + 0.5;
                    if d <= r && (t < 0.5 || streak > t) { let c = &mut cov[(y * w + x) as usize]; let f = (1.0 - *c).min(0.15); *c += f; sim.deposit(x, y, f, ink); }
                }}
                sim.advance(8.0); steps += 1;
            }
            let mut n = 0; while !sim.is_dry() && n < 3000 { sim.advance(1000.0 / 120.0 + 0.01); n += 1; if n % 500 == 0 { eprintln!("{n} {:?} {:?}", sim.dbg(), t0.elapsed()); } }
            sim.settle(0);
            eprintln!("{name}: {:?}", t0.elapsed());
            save(&sim, w, h, &format!("{dir}/lab_{name}.pgm"));
            let _ = steps;
        }
    }
}
