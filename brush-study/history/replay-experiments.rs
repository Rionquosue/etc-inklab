//! Lab only: the video's recovered strokes replayed through Brush dabs → pool → paper, at the
//! target's size. Writes the render (PPM) and when each pixel first showed ink (u16 ms, raw).
#[cfg(test)]
mod t {
    use crate::{inkflow::*, inkmaps, surface2::{Knobs, Pool}};
    use kurbo::Affine;
    use serde_json::Value;

    fn f(c: &Value, k: &str, d: f64) -> f64 { c.get(k).and_then(|v| v.as_f64()).unwrap_or(d) }

    fn smooth(a: &[f32], w: usize, h: usize, passes: usize) -> Vec<f32> {
        let mut a = a.to_vec();
        for _ in 0..passes {
            let mut b = a.clone();
            for y in 0..h { for x in 0..w {
                let (mut s, mut n) = (0.0, 0.0);
                for (dx, dy) in [(0i64,0i64),(1,0),(-1,0),(0,1),(0,-1)] { let (X, Y) = (x as i64 + dx, y as i64 + dy); if X >= 0 && Y >= 0 && (X as usize) < w && (Y as usize) < h { s += a[Y as usize*w + X as usize]; n += 1.0; } }
                b[y*w+x] = s / n;
            } }
            a = b;
        }
        let (lo, hi) = a.iter().fold((f32::MAX, f32::MIN), |(l, h), &v| (l.min(v), h.max(v)));
        a.iter().map(|v| (v - lo) / (hi - lo).max(1e-6)).collect()
    }
    fn fibres(w: usize, h: usize, len: f32, cover: f32, bg: f32) -> Vec<f32> {
        let mut c = vec![0f32; w*h];
        let mut seed: u64 = 0x9e3779b97f4a7c15;
        let mut rnd = || { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; (seed >> 11) as f32 / (1u64 << 53) as f32 };
        let n = (cover * (w*h) as f32 / len) as usize;
        for _ in 0..n {
            let (x0, y0) = (rnd() * w as f32, rnd() * h as f32);
            let a = rnd() * std::f32::consts::PI; let l = len * (0.5 + rnd());
            for t in 0..(l * 2.0).ceil() as usize {
                let (x, y) = (x0 + a.cos() * t as f32 * 0.5 - 0.5, y0 + a.sin() * t as f32 * 0.5 - 0.5);
                let (ix, iy) = (x.floor(), y.floor()); let (fx, fy) = (x - ix, y - iy);
                for (dx, dy, wg) in [(0, 0, (1.0 - fx) * (1.0 - fy)), (1, 0, fx * (1.0 - fy)), (0, 1, (1.0 - fx) * fy), (1, 1, fx * fy)] {
                    let (px, py) = (ix as i64 + dx, iy as i64 + dy);
                    if px >= 0 && py >= 0 && (px as usize) < w && (py as usize) < h { c[py as usize*w + px as usize] += 0.5 * wg; }
                }
            }
        }
        // light smoothing, then bare paper `bg` up to 1
        let mut b = c.clone();
        for y in 0..h { for x in 0..w { let (mut s, mut n) = (0.0, 0.0); for (dx, dy) in [(0i64,0i64),(1,0),(-1,0),(0,1),(0,-1)] { let (X, Y) = (x as i64 + dx, y as i64 + dy); if X >= 0 && Y >= 0 && (X as usize) < w && (Y as usize) < h { s += c[Y as usize*w + X as usize]; n += 1.0; } } b[y*w+x] = s / n; } }
        b.iter().map(|v| bg + (1.0 - bg) * (v * 2.0).min(1.0)).collect()
    }

    #[test]
    fn video_replay() {
        let dir = std::env::var("MATCH_DIR").expect("MATCH_DIR");
        let cfg: Value = serde_json::from_str(&std::fs::read_to_string(std::env::var("CFG").expect("CFG")).unwrap()).unwrap();
        let name = cfg["name"].as_str().unwrap().to_string();
        let data: Value = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/strokes2k.json")).unwrap()).unwrap();
        let dens: Value = serde_json::from_str(&std::fs::read_to_string(format!("{dir}/{}", cfg.get("density_file").and_then(|v| v.as_str()).unwrap_or("stroke_density.json"))).unwrap()).unwrap();
        let n = data["size"].as_u64().unwrap() as usize;
        let (w, h) = (n, n);
        let t0 = std::time::Instant::now();
        // paper: height from the grain (smoothed), conductance from fibres
        let grain = inkmaps::paper_grain();
        let gs = f(&cfg, "grain_scale", 1.0);
        let raw: Vec<f32> = (0..w*h).map(|k| inkmaps::sample_grain(grain, (k % w) as f64 * gs, (k / w) as f64 * gs) as f32).collect();
        let raw = match std::env::var("PAPER_HEIGHT") {
            Ok(path) => {
                let bytes = std::fs::read(path).unwrap();
                assert_eq!(bytes.len(), 2*w*h);
                bytes.chunks_exact(2).map(|b| u16::from_le_bytes([b[0],b[1]]) as f32 / 65535.0).collect::<Vec<f32>>()
            },
            Err(_) => raw,
        };
        let ht = smooth(&raw, w, h, f(&cfg, "height_blur", 6.0) as usize);
        let cap = fibres(w, h, f(&cfg, "fibre_len", 12.0) as f32, f(&cfg, "fibre_cover", 0.35) as f32, f(&cfg, "fibre_bg", 0.15) as f32);
        let k = Knobs { mu: 0.1, kappa: 0.01, xi: 0.1, eta: f(&cfg, "eta", 0.05) as f32, k_blur: f(&cfg, "k_blur", 10.0) as usize,
            rho: f(&cfg, "rho", 0.003) as f32, omega: f(&cfg, "omega", 5.5) as f32, gamma: f(&cfg, "gamma", 0.3) as f32, slope: f(&cfg, "slope", 0.1) as f32,
            alpha: f(&cfg, "alpha", 0.003) as f32, d0: f(&cfg, "d0", 0.01) as f32, s0: f(&cfg, "s0", 0.05) as f32, sf: f(&cfg, "sf", 0.1) as f32,
            void_e: f(&cfg, "void_e", 0.5) as f32, evap: f(&cfg, "evap", 0.002) as f32, carry: f(&cfg, "carry", 0.3) as f32, dx: 1.0,
            dg: f(&cfg, "dg", 0.0) as f32, dq: f(&cfg, "dq", 0.0) as f32 };
        let mut pool = Pool::new(w, h, ht.clone(), cap, k);
        let ip = InkParams { load: f(&cfg, "load", 0.6), density: 1.0, absorbency: f(&cfg, "absorbency", 0.5), spread: f(&cfg, "spread", 0.3),
            feathering: f(&cfg, "feathering", 0.5), fixing: f(&cfg, "fixing", 0.5), granulation: f(&cfg, "granulation", 0.15),
            drying: f(&cfg, "drying", 0.3), dark_edge: 0.0, color: [0.0; 3] };
        let mut sim = InkSim::new(ip, w as u32, h as u32, Affine::IDENTITY, 1.0, Vec::new());
        // dabs along every stroke, in time order
        let size_scale = f(&cfg, "size_scale", 1.0);
        let flow = f(&cfg, "flow", 0.35) as f32;
        let water = (f(&cfg, "load", 0.6) * 4.0) as f32;
        let dscale = f(&cfg, "density_scale", 1.0) as f32 * if f(&cfg, "fix_carbon", 0.0) > 0.5 { (0.6 / f(&cfg, "load", 0.6)) as f32 } else { 1.0 };
        let tip = inkmaps::bristle_tip();
        let tip_on = f(&cfg, "tip", 1.0) > 0.5;
        let mut dabs: Vec<(f64, f64, f64, f64, f64, f32, usize)> = Vec::new(); // t, x, y, r, angle, density, stroke
        for (si, s) in data["strokes"].as_array().unwrap().iter().enumerate() {
            let pts: Vec<[f64; 4]> = s.as_array().unwrap().iter().map(|p| { let a = p.as_array().unwrap(); [a[0].as_f64().unwrap(), a[1].as_f64().unwrap(), a[2].as_f64().unwrap(), a[3].as_f64().unwrap()] }).collect();
            let dsty = dens[si].as_f64().unwrap_or(0.5) as f32 * dscale;
            for i in 0..pts.len().saturating_sub(1) {
                let (a, b) = (pts[i], pts[i+1]);
                let seg = (b[0] - a[0]).hypot(b[1] - a[1]);
                let ang = if let (Some(tx),Some(ty))=(s[i][4].as_f64(),s[i][5].as_f64()) {ty.atan2(tx)} else {(b[1] - a[1]).atan2(b[0] - a[0])};
                let r = ((a[2] + b[2]) / 4.0 * size_scale).max(0.5);
                let nstep = ((seg / (0.1 * r).max(0.7)).ceil() as usize).max(1);
                for q in 0..nstep {
                    let u = q as f64 / nstep as f64;
                    let rr = ((a[2] + (b[2] - a[2]) * u) / 2.0 * size_scale).max(0.0);
                    if rr < 0.5 { continue; }
                    dabs.push((a[3] + (b[3] - a[3]) * u, a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, rr, ang, dsty, si));
                }
            }
        }
        dabs.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
        let mut sbox = vec![[usize::MAX, usize::MAX, 0usize, 0usize]; data["strokes"].as_array().unwrap().len()];
        for d in &dabs { let b = &mut sbox[d.6]; let r = d.3 + 2.0;
            b[0] = b[0].min((d.1 - r).max(0.0) as usize); b[1] = b[1].min((d.2 - r).max(0.0) as usize);
            b[2] = b[2].max(((d.1 + r) as usize + 1).min(w)); b[3] = b[3].max(((d.2 + r) as usize + 1).min(h)); }
        // the ink's colour and when a pixel counts as ink (the target's green test)
        let paper: Vec<f64> = cfg["paper_rgb"].as_array().unwrap().iter().map(|v| v.as_f64().unwrap()).collect();
        let ink: Vec<f64> = cfg["ink_rgb"].as_array().unwrap().iter().map(|v| v.as_f64().unwrap()).collect();
        let opacity = f(&cfg, "opacity", 1.0);
        let shade = |t: f64| -> [f64; 3] { let t = (t * opacity).min(1.0); [0, 1, 2].map(|c| paper[c] * (1.0 - t * (1.0 - ink[c] / paper[c]))) };
        let green = |c: [f64; 3]| c[1] - c[0] > 12.0 && c[1] - c[2] > 28.0 && c[1] < 225.0;
        let tau = (0..=1000).map(|i| i as f64 / 1000.0).find(|&t| green(shade(t))).unwrap_or(1.0);
        // the brush coverage that meters each dab's water: per stroke (each stroke brings its own water
        // over earlier ink), or "canvas" (one buffer for the whole drawing, sweeps up to m3)
        let canvas_cov = cfg.get("cov").and_then(|v| v.as_str()) == Some("canvas");
        let mut cov = vec![0f32; if canvas_cov { w*h } else { 0 }];
        // glaze: 0 add (carbon stacks), 1 mix (new water re-dissolves laid carbon), 2 max (a stroke tops up to its own target)
        let glaze = match cfg.get("glaze").and_then(|v| v.as_str()).unwrap_or("add") { "mix" => 1, "max" => 2, _ => 0 };
        let lift = f(&cfg, "lift", 0.5) as f32;
        // per-stroke state over the stroke's box, kept from its first dab to its last: strokes overlap in
        // time, so their dabs interleave; resetting on every switch would cap each pixel at what it had
        // when the stroke was last left, and the re-snapshot would count the stroke's own carbon as earlier
        struct St { b: [usize; 4], scov: Vec<f32>, laid0: Vec<f32>, base: Vec<f32> }
        // carbon every dab has laid at each pixel: what any stroke laid there since this one began counts
        // against its top-up, so strokes that overlap in time don't stack (the tracker splits strokes)
        let mut laid = vec![0f32; w*h];
        let nstk = data["strokes"].as_array().unwrap().len();
        let mut last_dab = vec![0usize; nstk]; for (i, d) in dabs.iter().enumerate() { last_dab[d.6] = i; }
        let mut sst: Vec<Option<St>> = (0..nstk).map(|_| None).collect();
        let mut first = vec![u16::MAX; w*h];
        let step_ms = 1.0 / STEPS_PER_MS;
        let (mut tm, mut di, mut steps) = (0.0f64, 0usize, 0usize);
        let end = dabs.last().map(|d| d.0).unwrap_or(0.0) + f(&cfg, "dry_ms", 3000.0);
        // One dip for the whole drawing. Core feeds eight local bristle bundles.
        let brush_mode = std::env::var("BRUSH_MODE").unwrap_or_default();
        let finite = brush_mode == "load" || brush_mode == "both";
        let inertia = brush_mode == "motion" || brush_mode == "both";
        let reserve = f(&cfg, "reservoir_area", 0.22)*((w*h) as f64)*water as f64;
        let charge = f(&cfg, "tip_fraction", 0.095);
        let total = [reserve,reserve * f(&cfg, "dip_concentration",0.40)];
        let capacity = total.map(|q| q*charge/8.);
        let mut core=total.map(|q| q*(1.-charge));
        let mut tips=[capacity;8];
        let mut spent=[0.;2];
        let mut last:Option<(f64,f64,f64,usize)>=None;
        let mut velocity=[0.;2]; let mut slosh=[0.;2];let mut last_pressure=0.;
        let mut log=String::from("ms,path,water_left,pigment_left,slosh_x,slosh_y,water_out,pigment_out,tip_water,tip_pigment\n");
        let mut hot: Option<[usize; 4]> = None; // region to scan for first ink
        while tm < end {
            while di < dabs.len() && dabs[di].0 <= tm {
                let (_, cx, cy, r, ang, dsty, sid) = dabs[di]; di += 1;
                let now=dabs[di-1].0;
                let (prev_t,px,py,prev_id)=last.unwrap_or((now,cx,cy,sid));
                let dt=(now-prev_t).max(0.);
                let pressure=(2.*r/(size_scale*data["width_max"].as_f64().unwrap())).clamp(0.,1.);
                if prev_id!=sid { velocity=[0.;2]; slosh=[0.;2]; last_pressure=0.; }
                let mut squeeze=0.;
                if dt>0. && prev_id==sid {
                    let u=1.-(-dt/18.).exp();
                    for (j,delta) in [cx-px,cy-py].iter().enumerate() {
                        let v=(delta*2000./w as f64/dt).clamp(-9.,9.);
                        let dv=(v-velocity[j])*u;
                        velocity[j]+=dv;
                        slosh[j]=(slosh[j]*(-dt/45.).exp()-0.16*dv).clamp(-0.65,0.65);
                    }
                    squeeze=((pressure-last_pressure)*12./dt).clamp(-0.25,0.35);
                }
                last=Some((now,cx,cy,sid)); last_pressure=pressure;
                let before_dab=spent;
                if finite {
                    for j in 0..2 {
                        let tau=if j==0 {95.} else {155.};
                        let fraction=1.-(-dt/tau).exp();
                        let fullness=(core[j]/(total[j]*(1.-charge))).max(0.).sqrt();
                        let demand:f64=tips.iter().map(|t|(capacity[j]*fullness-t[j]).max(0.)*fraction).sum();
                        let scale=(core[j]/demand.max(1e-18)).min(1.);
                        for t in &mut tips {
                            let q=(capacity[j]*fullness-t[j]).max(0.)*fraction*scale;
                            t[j]+=q; core[j]=(core[j]-q).max(0.);
                        }
                    }
                }
                if sst[sid].is_none() {
                    let b = sbox[sid]; let n = (b[2] - b[0]) * (b[3] - b[1]);
                    let mut base = vec![0f32; n];
                    if glaze == 2 { // what earlier strokes left over this stroke's area, before it starts
                        for y in b[1]..b[3] { for x in b[0]..b[2] { base[(y - b[1])*(b[2] - b[0]) + x - b[0]] = sim.carbon_at(x as u32, y as u32) + pool.carbon(y*w + x); } }
                    }
                    let laid0 = (0..n).map(|i| laid[(b[1] + i / (b[2] - b[0]))*w + b[0] + i % (b[2] - b[0])]).collect();
                    sst[sid] = Some(St { b, scov: vec![0.0; n], laid0, base });
                }
                let st = sst[sid].as_mut().unwrap(); let sb_ = st.b; let sw_ = sb_[2] - sb_[0];
                let (x0, y0) = (((cx - r).floor().max(0.0)) as usize, ((cy - r).floor().max(0.0)) as usize);
                let (x1, y1) = (((cx + r).ceil() as usize).min(w - 1), ((cy + r).ceil() as usize).min(h - 1));
                sim.reach(x0.saturating_sub(40) as u32, y0.saturating_sub(40) as u32, (x1 + 40).min(w - 1) as u32, (y1 + 40).min(h - 1) as u32);
                let (ca, sa) = (ang.cos(), ang.sin());
                for y in y0..=y1 { for x in x0..=x1 {
                    let (dx, dy) = ((x as f64 + 0.5 - cx) / r, (y as f64 + 0.5 - cy) / r);
                    let a = if tip_on { let (u, v) = (dx*ca + dy*sa, -dx*sa + dy*ca); inkmaps::sample_tip(tip, u, v) as f32 } else { let d = dx.hypot(dy); if d >= 1.0 { 0.0 } else { (1.0 - d * d) as f32 } } * flow;
                    if a <= 0.0 { continue; }
                    if x < sb_[0] || x >= sb_[2] || y < sb_[1] || y >= sb_[3] { continue; } // the stroke's box holds all its dabs
                    let k = y*w + x;
                    let ks = (y - sb_[1])*sw_ + x - sb_[0];
                    let (scov, laid0, base) = (&mut st.scov, &st.laid0, &st.base);
                    let sb = scov[ks]; scov[ks] += a * (1.0 - scov[ks]);
                    let wv = if canvas_cov { let m = &mut cov[k]; let before = *m; *m += a * (1.0 - *m); water * (*m - before) } else { water * (scov[ks] - sb) };
                    let bundle=(((dy*ca-dx*sa+1.)*4.).floor() as usize).min(7);
                    let bias=if inertia {(1.+squeeze+slosh[0]*dx+slosh[1]*dy).clamp(0.25,1.75)} else {1.};
                    let water_ratio=if finite {(tips[bundle][0]/capacity[0]).sqrt()} else {1.};
                    let pigment_ratio=if finite {(tips[bundle][1]/capacity[1]).sqrt()} else {1.};
                    let mut amount=wv as f64*bias*water_ratio;
                    if finite {amount=amount.min(tips[bundle][0]);}
                    let wv=amount as f32;
                    let mut c=wv*dsty*(pigment_ratio/water_ratio.max(0.5)) as f32;
                    if finite {c=c.min(tips[bundle][1] as f32);}
                    match glaze {
                        1 => { // re-dissolve laid carbon into this dab's water: the paper's and the pool's settled carbon
                            let fr = lift * (scov[ks] - sb);
                            let up = sim.lift_px(x as u32, y as u32, fr) + pool.d[k] * fr; pool.d[k] *= 1.0 - fr;
                            c += up;
                        }
                        2 => { // top up to this stroke's own carbon, never past it
                            let target = water * dsty * scov[ks];
                            c = c.min((target - base[ks] - (laid[k] - laid0[ks])).max(0.0)); // base: what earlier strokes left here
                        }
                        _ => {}
                    }
                    if finite {
                        assert_ne!(glaze,1,"lift accounting requires a separate recycled mass channel");
                        for (j,q) in [wv as f64,c as f64].into_iter().enumerate() {
                            tips[bundle][j]=(tips[bundle][j]-q).max(0.);spent[j]+=q;
                        }
                    } else {spent[0]+=wv as f64;spent[1]+=c as f64;}
                    laid[k] += c;
                    pool.add(x, y, wv, c);
                } }
                let left=[0,1].map(|j|core[j]+tips.iter().map(|t|t[j]).sum::<f64>());
                if finite {for j in 0..2 {assert!((total[j]-spent[j]-left[j]).abs()<1e-6*total[j]);}}
                log.push_str(&format!("{now},{sid},{},{},{},{},{},{},{},{}\n",left[0]/total[0],left[1]/total[1],slosh[0],slosh[1],spent[0]-before_dab[0],spent[1]-before_dab[1],(left[0]-core[0])/(capacity[0]*8.),(left[1]-core[1])/(capacity[1]*8.)));
                if last_dab[sid] == di - 1 { sst[sid] = None; }
                hot = Some(match hot { None => [x0, y0, x1 + 1, y1 + 1], Some(b) => [b[0].min(x0), b[1].min(y0), b[2].max(x1 + 1), b[3].max(y1 + 1)] });
            }
            pool.step(&mut sim);
            sim.advance(step_ms);
            steps += 1;
            if steps % 4 == 0 {
                let b = if pool.active { let p = pool.bx; match hot { Some(h) => [p[0].min(h[0]), p[1].min(h[1]), p[2].max(h[2]), p[3].max(h[3])], None => p } } else { hot.unwrap_or([0, 0, 0, 0]) };
                let tms = tm.min(65000.0) as u16;
                for y in b[1]..b[3] { for x in b[0]..b[2] {
                    let k = y*w + x; if first[k] != u16::MAX { continue; }
                    let t = f64::from(sim.carbon_at(x as u32, y as u32) + pool.carbon(k));
                    if t * opacity >= tau { first[k] = tms; }
                } }
                hot = None;
            }
            tm += step_ms;
        }
        let mut extra = 0; while (pool.active || !sim.is_dry()) && extra < 4000 { pool.step(&mut sim); sim.advance(step_ms); extra += 1; }
        std::fs::write(format!("{dir}/brush.csv"),log).unwrap();
        pool.finish(); sim.settle(6000);
        // render
        let gg = f(&cfg, "grain_gamma", 0.0); let ggs = f(&cfg, "grain_render_scale", 1.0);
        let gmean = grain.iter().map(|&v| f64::from(v)).sum::<f64>() / grain.len() as f64; // centre the grain: zero-mean modulation
        let mut out = format!("P6 {w} {h} 255\n").into_bytes();
        for k in 0..w*h {
            let (x, y) = ((k % w) as u32, (k / w) as u32);
            let t0 = f64::from(sim.carbon_at(x, y) + pool.carbon(k));
            // display-only grain: t' = t + γ·t(1−t)(2G−1); bare paper and full cover unchanged, budgets untouched
            let t = if gg > 0.0 { let tc = (t0 * opacity).min(1.0); let gr = inkmaps::sample_grain(grain, x as f64 * ggs, y as f64 * ggs); (tc + gg * tc * (1.0 - tc) * 2.0 * (gr - gmean)).clamp(0.0, 1.0) / opacity } else { t0 };
            let c = shade(t);
            if first[k] == u16::MAX && t0 * opacity >= tau { first[k] = (end as u16).saturating_add(1); }
            out.extend(c.map(|v| v.round().clamp(0.0, 255.0) as u8));
        }
        std::fs::write(format!("{dir}/lab_{name}.ppm"), out).unwrap();
        let fb: Vec<u8> = first.iter().flat_map(|v| v.to_le_bytes()).collect();
        std::fs::write(format!("{dir}/lab_{name}.first"), fb).unwrap();
        eprintln!("{name}: {} dabs, {steps} steps + {extra} drying, tau {tau:.3}, {:?}", dabs.len(), t0.elapsed());
    }
}
