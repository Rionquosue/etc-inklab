//! Lab only. The pool on the paper (Curtis et al. 1997 §4.3–4.5) and the water in the paper
//! (Lukyanov et al. 2020 eq. 9–10), computed only over the box of cells that are wet.
use crate::inkflow::InkSim;

#[derive(Clone, Copy, Debug)]
pub struct Knobs {
    pub mu: f32, pub kappa: f32, pub xi: f32, pub eta: f32, pub k_blur: usize,
    pub rho: f32, pub omega: f32, pub gamma: f32, pub slope: f32,
    pub alpha: f32,                 // pool water the Wang & Rokne paper takes per step
    pub d0: f32, pub s0: f32, pub sf: f32, pub void_e: f32, pub evap: f32, pub carry: f32, pub dx: f32,
    pub dg: f32, pub dq: f32,       // carbon diffusivity in the pool water and in the paper's water (dx² per step)
}

pub struct Pool {
    pub w: usize, pub h: usize, pub k: Knobs,
    pub m: Vec<u8>, pub p: Vec<f32>, pub g: Vec<f32>, pub d: Vec<f32>, pub ht: Vec<f32>, pub cap: Vec<f32>,
    pub lw: Vec<f32>, pub lnet: Vec<u8>, pub q: Vec<f32>, pub ever: Vec<u8>,
    u: Vec<f32>, v: Vec<f32>,
    s1: Vec<f32>, s2: Vec<f32>, s3: Vec<f32>, s4: Vec<f32>,
    pub bx: [usize; 4], // x0, y0, x1, y1 (exclusive)
    pub active: bool,
}

const MARGIN: usize = 14;

impl Pool {
    pub fn new(w: usize, h: usize, ht: Vec<f32>, cap: Vec<f32>, k: Knobs) -> Pool {
        let n = w * h;
        Pool { w, h, k, m: vec![0; n], p: vec![0.0; n], g: vec![0.0; n], d: vec![0.0; n], ht, cap,
            lw: vec![0.0; n], lnet: vec![0; n], q: vec![0.0; n], ever: vec![0; n],
            u: vec![0.0; (w + 1) * h], v: vec![0.0; w * (h + 1)],
            s1: vec![0.0; n], s2: vec![0.0; n], s3: vec![0.0; n], s4: vec![0.0; n],
            bx: [0, 0, 0, 0], active: false }
    }
    #[inline] fn ui(&self, i: usize, j: usize) -> usize { j * (self.w + 1) + i }
    #[inline] fn vi(&self, i: usize, j: usize) -> usize { j * self.w + i }
    fn grow(&mut self, x0: usize, y0: usize, x1: usize, y1: usize) {
        let (x0, y0) = (x0.saturating_sub(MARGIN), y0.saturating_sub(MARGIN));
        let (x1, y1) = ((x1 + MARGIN).min(self.w), (y1 + MARGIN).min(self.h));
        if !self.active { self.bx = [x0, y0, x1, y1]; self.active = true; }
        else { self.bx = [self.bx[0].min(x0), self.bx[1].min(y0), self.bx[2].max(x1), self.bx[3].max(y1)]; }
    }
    pub fn add(&mut self, x: usize, y: usize, water: f32, carbon: f32) {
        let k = y * self.w + x;
        self.p[k] += water; self.g[k] += carbon; self.m[k] = 1; self.ever[k] = 1;
        if !self.active || x < self.bx[0] + 2 || y < self.bx[1] + 2 || x + 2 >= self.bx[2] || y + 2 >= self.bx[3] { self.grow(x, y, x + 1, y + 1); }
    }
    /// Shrink the box to the cells still wet.
    fn refit(&mut self) {
        let [x0, y0, x1, y1] = self.bx;
        let (mut a, mut b, mut c, mut e) = (usize::MAX, usize::MAX, 0, 0);
        for j in y0..y1 { for i in x0..x1 {
            let k = j * self.w + i;
            if self.m[k] == 1 || self.lw[k] > 0.0 || self.q[k] > 0.0 { a = a.min(i); b = b.min(j); c = c.max(i + 1); e = e.max(j + 1); }
        } }
        if a == usize::MAX { self.active = false; self.bx = [0, 0, 0, 0]; return; }
        self.active = false; self.grow(a, b, c, e);
    }
    #[inline] fn wet(&self, i: i64, j: i64) -> bool { i >= 0 && j >= 0 && (i as usize) < self.w && (j as usize) < self.h && self.m[j as usize * self.w + i as usize] == 1 }
    fn enforce(&mut self) {
        let [x0, y0, x1, y1] = self.bx;
        for j in y0..y1 { for i in x0..=x1.min(self.w) { let k = self.ui(i, j); if !(self.wet(i as i64 - 1, j as i64) && self.wet(i as i64, j as i64)) { self.u[k] = 0.0; } } }
        for j in y0..=y1.min(self.h) { for i in x0..x1 { let k = self.vi(i, j); if !(self.wet(i as i64, j as i64 - 1) && self.wet(i as i64, j as i64)) { self.v[k] = 0.0; } } }
    }
    fn maxvel(&self) -> f32 {
        let [x0, y0, x1, y1] = self.bx; let mut mx = 0f32;
        for j in y0..y1 { for i in x0..x1 { mx = mx.max(self.u[self.ui(i, j)].abs()).max(self.v[self.vi(i, j)].abs()); } }
        mx
    }
    fn update_velocities(&mut self) {
        let [x0, y0, x1, y1] = self.bx; let w = self.w;
        let sl = self.k.slope;
        for j in y0..y1 { for i in x0.max(1)..x1 { let k = self.ui(i, j); self.u[k] -= sl * (self.ht[j*w+i] - self.ht[j*w+i-1]); } }
        for j in y0.max(1)..y1 { for i in x0..x1 { let k = self.vi(i, j); self.v[k] -= sl * (self.ht[j*w+i] - self.ht[(j-1)*w+i]); } }
        self.enforce();
        let dt = 1.0 / self.maxvel().ceil().max(1.0);
        let (mu, ka) = (self.k.mu, self.k.kappa);
        let mut t = 0.0;
        while t < 1.0 - 1e-6 {
            let uat = |s: &Pool, i: i64, j: i64| if i < 0 || j < 0 || i as usize > s.w || j as usize >= s.h { 0.0 } else { s.u[s.ui(i as usize, j as usize)] };
            let vat = |s: &Pool, i: i64, j: i64| if i < 0 || j < 0 || i as usize >= s.w || j as usize > s.h { 0.0 } else { s.v[s.vi(i as usize, j as usize)] };
            let pat = |s: &Pool, i: i64, j: i64| if i < 0 || j < 0 || i as usize >= s.w || j as usize >= s.h { 0.0 } else { s.p[j as usize * s.w + i as usize] };
            // new u into s1 (indexed by u index), new v into s2 (by v index): both fit in w*h-sized? no: use local vecs
            let mut nu: Vec<(usize, f32)> = Vec::new(); let mut nv: Vec<(usize, f32)> = Vec::new();
            for j in y0 as i64..y1 as i64 { for i in (x0.max(1)) as i64..x1 as i64 {
                if !(self.wet(i - 1, j) && self.wet(i, j)) { continue; }
                let (a, b) = (i - 1, i);
                let uc = |c: i64| (uat(self, c, j) + uat(self, c + 1, j)) / 2.0;
                let uvn = ((uat(self, i, j-1) + uat(self, i, j)) / 2.0) * ((vat(self, a, j) + vat(self, b, j)) / 2.0);
                let uvs = ((uat(self, i, j) + uat(self, i, j+1)) / 2.0) * ((vat(self, a, j+1) + vat(self, b, j+1)) / 2.0);
                let aa = uc(a).powi(2) - uc(b).powi(2) + uvn - uvs;
                let u0 = uat(self, i, j);
                let bb = uat(self, i+1, j) + uat(self, i-1, j) + uat(self, i, j+1) + uat(self, i, j-1) - 4.0 * u0;
                nu.push((self.ui(i as usize, j as usize), u0 + dt * (aa + mu * bb + pat(self, a, j) - pat(self, b, j) - ka * u0)));
            } }
            for j in (y0.max(1)) as i64..y1 as i64 { for i in x0 as i64..x1 as i64 {
                if !(self.wet(i, j - 1) && self.wet(i, j)) { continue; }
                let (a, b) = (j - 1, j);
                let vc = |c: i64| (vat(self, i, c) + vat(self, i, c + 1)) / 2.0;
                let uvw = ((vat(self, i-1, j) + vat(self, i, j)) / 2.0) * ((uat(self, i, a) + uat(self, i, b)) / 2.0);
                let uve = ((vat(self, i, j) + vat(self, i+1, j)) / 2.0) * ((uat(self, i+1, a) + uat(self, i+1, b)) / 2.0);
                let aa = vc(a).powi(2) - vc(b).powi(2) + uvw - uve;
                let v0 = vat(self, i, j);
                let bb = vat(self, i+1, j) + vat(self, i-1, j) + vat(self, i, j+1) + vat(self, i, j-1) - 4.0 * v0;
                nv.push((self.vi(i as usize, j as usize), v0 + dt * (aa + mu * bb + pat(self, i, a) - pat(self, i, b) - ka * v0)));
            } }
            for (k, x) in nu { self.u[k] = x; } for (k, x) in nv { self.v[k] = x; }
            self.enforce();
            t += dt;
        }
    }
    fn relax(&mut self) {
        let [x0, y0, x1, y1] = self.bx; let w = self.w; let xi = self.k.xi;
        for _ in 0..50 {
            let mut max = 0f32;
            for j in y0..y1 { for i in x0..x1 {
                let k = j*w + i; if self.m[k] == 0 { self.s1[k] = 0.0; continue; }
                let div = self.u[self.ui(i+1, j)] - self.u[self.ui(i, j)] + self.v[self.vi(i, j+1)] - self.v[self.vi(i, j)];
                let dl = -xi * div; self.s1[k] = dl; max = max.max(dl.abs());
            } }
            for j in y0..y1 { for i in x0..x1 {
                let k = j*w + i; let dl = self.s1[k]; if dl == 0.0 { continue; }
                self.p[k] += dl;
                let (a, b, c, e) = (self.ui(i+1, j), self.ui(i, j), self.vi(i, j+1), self.vi(i, j));
                self.u[a] += dl; self.u[b] -= dl; self.v[c] += dl; self.v[e] -= dl;
            } }
            self.enforce();
            if max <= 0.01 { break; }
        }
        for j in y0..y1 { for i in x0..x1 { let k = j*w+i; if self.p[k] < 0.0 { self.p[k] = 0.0; } } }
    }
    fn flow_outward(&mut self) {
        let [x0, y0, x1, y1] = self.bx; let w = self.w;
        let r = (self.k.k_blur / 2) as i64; let sig = (self.k.k_blur as f32 / 4.0).max(0.5);
        let ker: Vec<f32> = (-r..=r).map(|x| (-(x * x) as f32 / (2.0 * sig * sig)).exp()).collect();
        let s: f32 = ker.iter().sum();
        for j in y0..y1 { for i in x0..x1 { let mut a = 0.0; for (t, c) in ker.iter().enumerate() { let x = i as i64 + t as i64 - r; if x >= 0 && (x as usize) < w { a += c * self.m[j*w + x as usize] as f32; } } self.s2[j*w+i] = a / s; } }
        for j in y0..y1 { for i in x0..x1 { let mut a = 0.0; for (t, c) in ker.iter().enumerate() { let y = j as i64 + t as i64 - r; if y >= y0 as i64 && (y as usize) < y1 { a += c * self.s2[y as usize*w + i]; } } self.s3[j*w+i] = a / s; } }
        for j in y0..y1 { for i in x0..x1 { let k = j*w+i; if self.m[k] == 1 { self.p[k] = (self.p[k] - self.k.eta * (1.0 - self.s3[k])).max(0.0); } } }
    }
    fn move_pigment(&mut self) {
        let [x0, y0, x1, y1] = self.bx; let w = self.w;
        let dt = 1.0 / self.maxvel().ceil().max(1.0);
        let mut t = 0.0;
        while t < 1.0 - 1e-6 {
            for j in y0..y1 { for i in x0..x1 { let k = j*w+i; self.s4[k] = self.g[k]; } }
            for j in y0..y1 { for i in x0..x1 {
                let k = j*w+i; let g = self.g[k]; if g == 0.0 { continue; }
                let r = self.u[self.ui(i+1, j)].max(0.0) * g * dt; let l = (-self.u[self.ui(i, j)]).max(0.0) * g * dt;
                let dn = self.v[self.vi(i, j+1)].max(0.0) * g * dt; let up = (-self.v[self.vi(i, j)]).max(0.0) * g * dt;
                let out = r + l + dn + up; let sc = if out > g { g / out } else { 1.0 };
                if i + 1 < w { self.s4[k+1] += r * sc; } if i > 0 { self.s4[k-1] += l * sc; } if j + 1 < self.h { self.s4[k+w] += dn * sc; } if j > 0 { self.s4[k-w] += up * sc; }
                self.s4[k] -= out * sc;
            } }
            for j in y0..y1 { for i in x0..x1 { let k = j*w+i; self.g[k] = self.s4[k].max(0.0); } }
            t += dt;
        }
    }
    fn transfer(&mut self) {
        let [x0, y0, x1, y1] = self.bx; let w = self.w; let k_ = self.k;
        for j in y0..y1 { for i in x0..x1 {
            let k = j*w+i; if self.m[k] == 0 { continue; }
            let hh = self.ht[k];
            let mut down = self.g[k] * (1.0 - hh * k_.gamma) * k_.rho;
            let mut up = self.d[k] * (1.0 + (hh - 1.0) * k_.gamma) * k_.rho / k_.omega;
            if self.d[k] + down > 1.0 { down = (1.0 - self.d[k]).max(0.0); }
            if self.g[k] + up > 1.0 { up = (1.0 - self.g[k]).max(0.0); }
            self.d[k] += down - up; self.g[k] += up - down;
        } }
    }
    fn absorb(&mut self, sim: &mut InkSim) {
        let [x0, y0, x1, y1] = self.bx; let w = self.w;
        for j in y0..y1 { for i in x0..x1 {
            let k = j*w+i; if self.m[k] == 0 { continue; }
            let p = self.p[k];
            if p > 1e-4 && self.k.alpha > 0.0 {
                let take = self.k.alpha.min(p); let c = self.g[k] / p * take;
                sim.deposit_raw(i as u32, j as u32, take, c);
                self.p[k] -= take; self.g[k] -= c;
            }
            if self.p[k] <= 1e-4 {
                self.d[k] += self.g[k].max(0.0); self.g[k] = 0.0; self.p[k] = 0.0; self.m[k] = 0;
                if self.lnet[k] == 0 { self.lw[k] = self.k.void_e; self.lnet[k] = 1; }
            }
        } }
        self.enforce();
    }
    fn phi(&self, s: f32) -> f32 { -2.0 * self.k.d0 / (s.max(self.k.sf) - self.k.s0).sqrt() }
    fn paper_flow(&mut self) {
        let [x0, y0, x1, y1] = self.bx; let (w, h) = (self.w, self.h); let k_ = self.k; let e = k_.void_e;
        let dmax = k_.d0 / (k_.sf - k_.s0).powf(1.5);
        let n = ((dmax / (0.2 * k_.dx * k_.dx)).ceil() as usize).max(1); let dt = 1.0 / n as f32;
        let mut edges: Vec<(usize, usize, f32)> = Vec::new();
        for _ in 0..n {
            edges.clear();
            for j in y0..y1 { for i in x0..x1 { self.s1[j*w+i] = 0.0; } }
            for j in y0..y1 { for i in x0..x1 {
                let k = j*w + i;
                for (di, dj, wt) in [(1i64, 0i64, 2.0f32 / 3.0), (0, 1, 2.0 / 3.0), (1, 1, 1.0 / 6.0), (-1, 1, 1.0 / 6.0)] {
                    let (x, y) = (i as i64 + di, j as i64 + dj); if x < 0 || x as usize >= w || y as usize >= h { continue; }
                    let l = y as usize * w + x as usize;
                    let (pk, pl) = (self.m[k] == 1, self.m[l] == 1);
                    let (wk, wl) = (pk || self.lnet[k] == 1, pl || self.lnet[l] == 1);
                    if !wk && !wl || pk && pl { continue; }
                    let sat = |c: usize, pc: bool| if pc { 1.0 } else if self.lnet[c] == 1 { self.lw[c] / e } else { k_.sf };
                    let f = wt * e * (self.cap[k] * self.cap[l]).sqrt() * (self.phi(sat(k, pk)) - self.phi(sat(l, pl))) / (k_.dx * k_.dx) * dt;
                    let (src, dst, f, ws) = if f > 0.0 { (k, l, f, wk) } else { (l, k, -f, wl) };
                    if f == 0.0 || !ws { continue; }
                    self.s1[src] += f; edges.push((src, dst, f));
                }
            } }
            // apply with per-source limits (scale from totals before any change)
            for j in y0..y1 { for i in x0..x1 { let k = j*w+i; let o = self.s1[k]; self.s2[k] = if o <= 0.0 { 1.0 } else { ((if self.m[k] == 1 { self.p[k] } else { self.lw[k] }) / o).min(1.0) }; } }
            for &(src, dst, f) in &edges {
                let f = f * self.s2[src];
                let c = if self.m[src] == 1 { self.g[src] / self.p[src].max(1e-9) * f * k_.carry } else { self.q[src] / self.lw[src].max(1e-9) * f };
                if self.m[src] == 1 { self.p[src] -= f; self.g[src] -= c; } else { self.lw[src] -= f; self.q[src] -= c; }
                if self.m[dst] == 1 { self.p[dst] += f; self.g[dst] += c; } else { self.lw[dst] += f; self.q[dst] += c; }
            }
            for j in y0..y1 { for i in x0..x1 {
                let k = j*w+i;
                if self.m[k] == 1 { self.p[k] = self.p[k].max(0.0); self.g[k] = self.g[k].max(0.0); continue; }
                self.lw[k] = self.lw[k].max(0.0); self.q[k] = self.q[k].max(0.0);
                if self.lnet[k] == 0 && self.lw[k] >= k_.sf * e { self.lnet[k] = 1; }
                if self.lw[k] > 0.0 {
                    let ev = (k_.evap * dt).min(self.lw[k]); let dep = self.q[k] * ev / self.lw[k];
                    self.d[k] += dep; self.q[k] -= dep; self.lw[k] -= ev;
                }
                if self.lnet[k] == 1 && self.lw[k] < k_.s0 * e { self.d[k] += self.q[k]; self.q[k] = 0.0; self.lw[k] = 0.0; self.lnet[k] = 0; }
                else if self.lnet[k] == 0 && self.lw[k] <= 1e-6 && self.q[k] > 0.0 { self.d[k] += self.q[k]; self.q[k] = 0.0; self.lw[k] = 0.0; }
            } }
        }
    }
    /// Fick's law for the carbon in each water layer: flux = D·(c_k − c_l)/dx² through the shallower
    /// water column, c = carbon / water. Explicit, sub-stepped for stability, limited per source.
    fn diffuse_carbon(&mut self) {
        let [x0, y0, x1, y1] = self.bx; let w = self.w; let h = self.h; let dx2 = self.k.dx * self.k.dx;
        for layer in 0..3 {
            let dcoef = if layer == 0 { self.k.dg } else { self.k.dq };
            if dcoef <= 0.0 { continue; }
            let n = (dcoef / dx2 / 0.2).ceil().max(1.0) as usize; let r = dcoef / dx2 / n as f32;
            for _ in 0..n {
                for j in y0..y1 { for i in x0..x1 { let k = j*w+i; self.s4[k] = 0.0; } }
                for j in y0..y1 { for i in x0..x1 {
                    let k = j*w+i;
                    let pool_k = self.m[k] == 1 && self.p[k] > 0.0; let pap_k = self.m[k] != 1 && self.lnet[k] != 0 && self.lw[k] > 0.0;
                    let (wk, ck) = match layer { 0 => { if !pool_k { continue; } (self.p[k], self.g[k]) }, 1 => { if !pap_k { continue; } (self.lw[k], self.q[k]) },
                        _ => { if pool_k { (self.p[k], self.g[k]) } else if pap_k { (self.lw[k], self.q[k]) } else { continue; } } };
                    for (di, dj) in [(1usize, 0usize), (0, 1)] {
                        let (ii, jj) = (i + di, j + dj); if ii >= w || jj >= h { continue; }
                        let l = jj*w + ii;
                        let pool_l = self.m[l] == 1 && self.p[l] > 0.0; let pap_l = self.m[l] != 1 && self.lnet[l] != 0 && self.lw[l] > 0.0;
                        let (wl, cl) = match layer { 0 => { if !pool_l { continue; } (self.p[l], self.g[l]) }, 1 => { if !pap_l { continue; } (self.lw[l], self.q[l]) },
                            _ => { if !((pool_k && pap_l) || (pap_k && pool_l)) { continue; } if pool_l { (self.p[l], self.g[l]) } else { (self.lw[l], self.q[l]) } } };
                        let f = r * (ck / wk - cl / wl) * wk.min(wl);
                        self.s4[k] -= f; self.s4[l] += f;
                    }
                } }
                for j in y0..y1 { for i in x0..x1 { let k = j*w+i; let dlt = self.s4[k]; if dlt == 0.0 { continue; }
                    if layer == 0 || (layer == 2 && self.m[k] == 1) { self.g[k] = (self.g[k] + dlt).max(0.0); } else { self.q[k] = (self.q[k] + dlt).max(0.0); } } }
            }
        }
    }
    pub fn step(&mut self, sim: &mut InkSim) {
        if !self.active { return; }
        let any_pool = { let [x0, y0, x1, y1] = self.bx; (y0..y1).any(|j| (x0..x1).any(|i| self.m[j*self.w+i] == 1)) };
        if any_pool { self.update_velocities(); self.relax(); self.flow_outward(); self.move_pigment(); self.diffuse_carbon(); self.transfer(); self.absorb(sim); }
        self.paper_flow();
        if !any_pool { self.diffuse_carbon(); }
        self.refit();
    }
    /// Ink carbon on and in the paper at a cell (pool's suspended, settled, capillary).
    #[inline] pub fn carbon(&self, k: usize) -> f32 { self.g[k] + self.d[k] + self.q[k] }
    pub fn finish(&mut self) { for k in 0..self.w*self.h { self.d[k] += self.g[k] + self.q[k]; self.g[k] = 0.0; self.q[k] = 0.0; self.lw[k] = 0.0; self.p[k] = 0.0; self.m[k] = 0; } self.active = false; }
}
