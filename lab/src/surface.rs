//! Lab only: Curtis et al. 1997 shallow-water surface layer (§4.3–4.5), draining into InkSim.
use crate::inkflow::InkSim;

pub struct Surface {
    pub w: usize, pub h: usize,
    pub m: Vec<u8>, pub p: Vec<f32>, pub g: Vec<f32>, pub d: Vec<f32>, pub ht: Vec<f32>,
    u: Vec<f32>, v: Vec<f32>, // u: (w+1)*h, v: w*(h+1)
    pub mu: f32, pub kappa: f32, pub eta: f32, pub rho: f32, pub omega: f32, pub gamma: f32, pub alpha: f32, pub slope: f32, pub carry: f32,
    /// capillary layer (Curtis §4.6): saturation, capacity from the raw paper texture, rates
    pub s: Vec<f32>, pub cap: Vec<f32>, pub cap_alpha: f32, pub eps: f32, pub delta: f32, pub sigma: f32, pub cap_evap: f32,
    /// carbon carried in the capillary water, and the share of the pool's carbon it takes up
    pub q: Vec<f32>, pub cap_carry: f32, pub cap_dep: f32,
    /// cells the pool has ever covered
    pub ever: Vec<u8>,
    /// Lukyanov et al. 2020 paper layer: water depth in the paper, whether a cell is in the wet
    /// network, cell size in document points, D0, s0, s_f, void depth E, evaporation per unit time
    pub lw: Vec<f32>, pub lnet: Vec<u8>, pub dx: f32, pub d0: f32, pub s0: f32, pub sf: f32, pub void_e: f32, pub evap: f32,
}

impl Surface {
    pub fn new(w: usize, h: usize, ht: Vec<f32>, texture: &[f32]) -> Surface {
        let cap: Vec<f32> = texture.to_vec();
        Surface { w, h, m: vec![0; w*h], p: vec![0.0; w*h], g: vec![0.0; w*h], d: vec![0.0; w*h], ht,
            u: vec![0.0; (w+1)*h], v: vec![0.0; w*(h+1)],
            mu: 0.1, kappa: 0.01, eta: 0.02, rho: 0.05, omega: 5.5, gamma: 0.3, alpha: 0.01, slope: 1.0, carry: 1.0,
            s: vec![0.0; w*h], cap, cap_alpha: 0.0, eps: 0.5, delta: 0.05, sigma: 0.55, cap_evap: 0.002, q: vec![0.0; w*h], cap_carry: 0.0, cap_dep: 0.03, ever: vec![0; w*h],
            lw: vec![0.0; w*h], lnet: vec![0; w*h], dx: 1.0, d0: 0.01, s0: 0.05, sf: 0.1, void_e: 0.5, evap: 0.002 }
    }
    fn ui(&self, i: usize, j: usize) -> usize { j*(self.w+1) + i } // edge left of cell i
    fn vi(&self, i: usize, j: usize) -> usize { j*self.w + i }     // edge above cell j
    pub fn add(&mut self, x: usize, y: usize, water: f32, carbon: f32) {
        let k = y*self.w + x; self.p[k] += water; self.g[k] += carbon; self.m[k] = 1; self.ever[k] = 1;
    }
    fn wet(&self, i: i64, j: i64) -> bool { i >= 0 && j >= 0 && (i as usize) < self.w && (j as usize) < self.h && self.m[j as usize*self.w + i as usize] == 1 }
    fn enforce(&mut self) {
        let (w, h) = (self.w, self.h);
        for j in 0..h { for i in 0..=w { let k = self.ui(i,j); if !(self.wet(i as i64 - 1, j as i64) && self.wet(i as i64, j as i64)) { self.u[k] = 0.0; } } }
        for j in 0..=h { for i in 0..w { let k = self.vi(i,j); if !(self.wet(i as i64, j as i64 - 1) && self.wet(i as i64, j as i64)) { self.v[k] = 0.0; } } }
    }
    fn uat(&self, i: i64, j: i64) -> f32 { if i < 0 || j < 0 || i as usize > self.w || j as usize >= self.h { 0.0 } else { self.u[self.ui(i as usize, j as usize)] } }
    fn vat(&self, i: i64, j: i64) -> f32 { if i < 0 || j < 0 || i as usize >= self.w || j as usize > self.h { 0.0 } else { self.v[self.vi(i as usize, j as usize)] } }
    fn pat(&self, i: i64, j: i64) -> f32 { if i < 0 || j < 0 || i as usize >= self.w || j as usize >= self.h { 0.0 } else { self.p[j as usize*self.w + i as usize] } }

    fn update_velocities(&mut self) {
        let (w, h) = (self.w as i64, self.h as i64);
        // (u, v) <- (u, v) - grad h
        for j in 0..h { for i in 1..w { let k = self.ui(i as usize, j as usize); let a = self.ht[(j*w+i-1) as usize]; let b = self.ht[(j*w+i) as usize]; self.u[k] -= self.slope * (b - a); } }
        for j in 1..h { for i in 0..w { let k = self.vi(i as usize, j as usize); let a = self.ht[((j-1)*w+i) as usize]; let b = self.ht[(j*w+i) as usize]; self.v[k] -= self.slope * (b - a); } }
        self.enforce();
        let mx = self.u.iter().chain(self.v.iter()).fold(0f32, |a, b| a.max(b.abs()));
        let dt = 1.0 / mx.ceil().max(1.0);
        let mut t = 0.0;
        while t < 1.0 - 1e-6 {
            let mut u2 = self.u.clone(); let mut v2 = self.v.clone();
            // u edge (i-.5) between cells i-1 and i, i.e. Curtis's u_{i'+.5} with i' = i-1
            for j in 0..h { for i in 1..w {
                let (a, b) = (i - 1, i); // cells
                let uc = |c: i64| (self.uat(c, j) + self.uat(c + 1, j)) / 2.0; // u at centre of cell c
                let uvn = ((self.uat(i, j-1) + self.uat(i, j)) / 2.0) * ((self.vat(a, j) + self.vat(b, j)) / 2.0);       // at (edge, j-.5)
                let uvs = ((self.uat(i, j) + self.uat(i, j+1)) / 2.0) * ((self.vat(a, j+1) + self.vat(b, j+1)) / 2.0);   // at (edge, j+.5)
                let aa = uc(a).powi(2) - uc(b).powi(2) + uvn - uvs;
                let u0 = self.uat(i, j);
                let bb = self.uat(i+1, j) + self.uat(i-1, j) + self.uat(i, j+1) + self.uat(i, j-1) - 4.0*u0;
                u2[self.ui(i as usize, j as usize)] = u0 + dt * (aa + self.mu*bb + self.pat(a, j) - self.pat(b, j) - self.kappa*u0);
            } }
            for j in 1..h { for i in 0..w {
                let (a, b) = (j - 1, j);
                let vc = |c: i64| (self.vat(i, c) + self.vat(i, c + 1)) / 2.0;
                let uvw = ((self.vat(i-1, j) + self.vat(i, j)) / 2.0) * ((self.uat(i, a) + self.uat(i, b)) / 2.0);
                let uve = ((self.vat(i, j) + self.vat(i+1, j)) / 2.0) * ((self.uat(i+1, a) + self.uat(i+1, b)) / 2.0);
                let aa = vc(a).powi(2) - vc(b).powi(2) + uvw - uve;
                let v0 = self.vat(i, j);
                let bb = self.vat(i+1, j) + self.vat(i-1, j) + self.vat(i, j+1) + self.vat(i, j-1) - 4.0*v0;
                v2[self.vi(i as usize, j as usize)] = v0 + dt * (aa + self.mu*bb + self.pat(i, a) - self.pat(i, b) - self.kappa*v0);
            } }
            self.u = u2; self.v = v2; self.enforce();
            t += dt;
        }
    }
    fn relax(&mut self) {
        let (w, h) = (self.w, self.h);
        for _ in 0..50 {
            let (mut u2, mut v2) = (self.u.clone(), self.v.clone());
            let mut max = 0f32;
            for j in 0..h { for i in 0..w {
                if self.m[j*w+i] == 0 { continue; }
                let div = self.u[self.ui(i+1,j)] - self.u[self.ui(i,j)] + self.v[self.vi(i,j+1)] - self.v[self.vi(i,j)];
                let delta = -0.1 * div;
                self.p[j*w+i] += delta;
                u2[self.ui(i+1,j)] += delta; u2[self.ui(i,j)] -= delta;
                v2[self.vi(i,j+1)] += delta; v2[self.vi(i,j)] -= delta;
                max = max.max(delta.abs());
            } }
            self.u = u2; self.v = v2; self.enforce();
            if max <= 0.01 { break; }
        }
    }
    fn flow_outward(&mut self) {
        let (w, h) = (self.w, self.h);
        // K = 10 Gaussian blur of M (separable)
        let ker: Vec<f32> = (-5..=5).map(|x: i32| (-(x*x) as f32 / (2.0 * 2.5f32.powi(2))).exp()).collect();
        let s: f32 = ker.iter().sum();
        let mut tmp = vec![0f32; w*h]; let mut mb = vec![0f32; w*h];
        for j in 0..h { for i in 0..w { let mut a = 0.0; for (k, c) in ker.iter().enumerate() { let x = i as i64 + k as i64 - 5; if x >= 0 && (x as usize) < w { a += c * self.m[j*w + x as usize] as f32; } } tmp[j*w+i] = a / s; } }
        for j in 0..h { for i in 0..w { let mut a = 0.0; for (k, c) in ker.iter().enumerate() { let y = j as i64 + k as i64 - 5; if y >= 0 && (y as usize) < h { a += c * tmp[y as usize*w + i]; } } mb[j*w+i] = a / s; } }
        for k in 0..w*h { if self.m[k] == 1 { self.p[k] = (self.p[k] - self.eta * (1.0 - mb[k])).max(0.0); } }
    }
    fn move_pigment(&mut self) {
        let (w, h) = (self.w, self.h);
        let mx = self.u.iter().chain(self.v.iter()).fold(0f32, |a, b| a.max(b.abs()));
        let dt = 1.0 / mx.ceil().max(1.0);
        let mut t = 0.0;
        while t < 1.0 - 1e-6 {
            let mut g2 = self.g.clone();
            for j in 0..h { for i in 0..w {
                let k = j*w+i; let g = self.g[k]; if g == 0.0 { continue; }
                let r = (self.u[self.ui(i+1,j)]).max(0.0) * g * dt;
                let l = (-self.u[self.ui(i,j)]).max(0.0) * g * dt;
                let dn = (self.v[self.vi(i,j+1)]).max(0.0) * g * dt;
                let up = (-self.v[self.vi(i,j)]).max(0.0) * g * dt;
                if i+1 < w { g2[k+1] += r; } if i > 0 { g2[k-1] += l; } if j+1 < h { g2[k+w] += dn; } if j > 0 { g2[k-w] += up; }
                g2[k] -= r + l + dn + up;
            } }
            self.g = g2; t += dt;
        }
    }
    fn transfer(&mut self) {
        for k in 0..self.w*self.h {
            if self.m[k] == 0 { continue; }
            let hh = self.ht[k];
            let mut down = self.g[k] * (1.0 - hh*self.gamma) * self.rho;
            let mut up = self.d[k] * (1.0 + (hh - 1.0)*self.gamma) * self.rho / self.omega;
            if self.d[k] + down > 1.0 { down = (1.0 - self.d[k]).max(0.0); }
            if self.g[k] + up > 1.0 { up = (1.0 - self.g[k]).max(0.0); }
            self.d[k] += down - up; self.g[k] += up - down;
        }
    }
    fn absorb(&mut self, sim: &mut InkSim) {
        for k in 0..self.w*self.h {
            if self.m[k] == 0 { continue; }
            let p = self.p[k];
            if p > 1e-4 {
                let take = self.alpha.min(p);
                let c = self.g[k] / p * take * self.carry;
                sim.deposit_raw((k % self.w) as u32, (k / self.w) as u32, take, c);
                self.p[k] -= take; self.g[k] -= c;
            }
            if self.p[k] <= 1e-4 && self.s[k] <= self.sigma { self.d[k] += self.g[k].max(0.0); self.g[k] = 0.0; self.p[k] = 0.0; self.m[k] = 0; if self.lnet[k] == 0 { self.lw[k] = self.void_e; self.lnet[k] = 1; } }
        }
        self.enforce();
    }
    /// Curtis §4.6 SimulateCapillaryFlow: the pool's water soaks into the capillary layer, which
    /// passes it to neighbours up to their capacity; paper saturated past σ joins the wet area,
    /// so the pool's edge crawls outward along the texture.
    fn capillary(&mut self) {
        if self.cap_alpha <= 0.0 { return; }
        let (w, h) = (self.w, self.h);
        for k in 0..w*h {
            let (i, j) = (k % w, k / w);
            let edge = [(1i64,0i64),(-1,0),(0,1),(0,-1)].iter().any(|(di, dj)| { let (x, y) = (i as i64 + di, j as i64 + dj); x < 0 || y < 0 || x as usize >= w || y as usize >= h || self.ever[y as usize*w + x as usize] == 0 });
            if self.m[k] == 1 && self.p[k] > 0.0 {
                // a share of the cell's pool water: the capillary water is in proportion to the volume
                let a = (self.cap_alpha * self.p[k]).min(self.cap[k] - self.s[k]).max(0.0);
                let c = if edge { self.g[k] * (a / self.p[k]) * self.cap_carry } else { 0.0 };
                self.s[k] += a; self.p[k] -= a; self.q[k] += c; self.g[k] -= c;
            }
        }
        let iters: usize = std::env::var("CAPIT").ok().and_then(|v| v.parse().ok()).unwrap_or(1);
        for _ in 0..iters {
        let mut s2 = self.s.clone(); let mut q2 = self.q.clone();
        for j in 0..h { for i in 0..w {
            let k = j*w+i; let si = self.s[k];
            if si <= self.eps { continue; }
            for (di, dj) in [(1i64,0i64),(-1,0),(0,1),(0,-1)] {
                let (x, y) = (i as i64 + di, j as i64 + dj);
                if x < 0 || y < 0 || x as usize >= w || y as usize >= h { continue; }
                let n = y as usize*w + x as usize; let sn = self.s[n];
                if si > sn && sn >= self.delta {
                    let ds = ((si - sn).min(self.cap[n] - sn) / 4.0).max(0.0);
                    let dq = self.q[k] * ds / si;
                    s2[k] -= ds; s2[n] += ds; q2[k] -= dq; q2[n] += dq;
                }
            }
        } }
        self.s = s2; self.q = q2;
        for k in 0..w*h { if self.m[k] == 0 && self.q[k] > 0.0 { let dep = self.q[k] * self.cap_dep; self.d[k] += dep; self.q[k] -= dep; } }
        }
        for k in 0..w*h {
            if self.s[k] > self.sigma { self.m[k] = 1; }
            if self.s[k] > 0.0 {
                let e = self.cap_evap.min(self.s[k]);
                let dep = self.q[k] * e / self.s[k];
                self.d[k] += dep; self.q[k] -= dep; self.s[k] -= e;
            }
        }
    }
    /// Kirchhoff potential of Lukyanov eq. 9: D(s) = D0 (s - s0)^(-3/2), Φ(s) = ∫D ds = -2 D0 (s - s0)^(-1/2).
    fn phi(&self, s: f32) -> f32 { -2.0 * self.d0 / (s.max(self.sf) - self.s0).sqrt() }
    /// Lukyanov et al. 2020 eq. 9–10 on the paper under and around the pool, for one unit of time:
    /// ∂s/∂t = ∇·(D0 ∇s / (s - s0)^(3/2)), s = paper water / void depth E, solved as the flux of the
    /// Kirchhoff potential between cells dx apart. Paper under the pool is saturated (s = 1) and
    /// draws on the pool; a dry cell beside the wet network takes in water at the front's
    /// saturation s_f (eq. 10) and joins once it holds that much. The edge conductance is the
    /// paper's fibre texture. Wet paper evaporates at `evap` (Alava et al. 2004 eq. 91 pins the
    /// front). Capillary water carries the rim's carbon (share `cap_carry`) and leaves it as it dries.
    fn paper_flow(&mut self) {
        let (w, h) = (self.w, self.h);
        let e = self.void_e;
        let dmax = self.d0 / (self.sf - self.s0).powf(1.5);
        let dt = (0.2 * self.dx * self.dx / dmax).min(1.0);
        let n = (1.0 / dt).ceil() as usize; let dt = 1.0 / n as f32;
        let pool = |m: &Vec<u8>, k: usize| m[k] == 1;
        for _ in 0..n {
            let mut dw = vec![0f32; w*h]; let mut dq = vec![0f32; w*h];
            let mut dp = vec![0f32; w*h]; let mut dg = vec![0f32; w*h];
            // fluxes first, then each cell gives at most the water it holds
            let mut edges: Vec<(usize, usize, f32)> = Vec::new();
            let mut out = vec![0f32; w*h];
            for j in 0..h { for i in 0..w {
                let k = j*w + i;
                // isotropic 9-point stencil: axis neighbours weigh 2/3, diagonal ones 1/6
                for (di, dj, wt) in [(1i64, 0i64, 2.0f32 / 3.0), (0, 1, 2.0 / 3.0), (1, 1, 1.0 / 6.0), (-1, 1, 1.0 / 6.0)] {
                    let (x, y) = (i as i64 + di, j as i64 + dj); if x < 0 || x as usize >= w || y as usize >= h { continue; }
                    let l = y as usize*w + x as usize;
                    let wet = |c: usize| pool(&self.m, c) || self.lnet[c] == 1;
                    if !wet(k) && !wet(l) { continue; }
                    if pool(&self.m, k) && pool(&self.m, l) { continue; } // the pool's own flow is the surface layer's
                    let sat = |c: usize| if pool(&self.m, c) { 1.0 } else if self.lnet[c] == 1 { self.lw[c] / e } else { self.sf };
                    let f = wt * e * (self.cap[k] * self.cap[l]).sqrt() * (self.phi(sat(k)) - self.phi(sat(l))) / (self.dx * self.dx) * dt;
                    if f == 0.0 { continue; }
                    let (src, dst, f) = if f > 0.0 { (k, l, f) } else { (l, k, -f) };
                    if !wet(src) { continue; }
                    out[src] += f; edges.push((src, dst, f));
                }
            } }
            let scale: Vec<f32> = (0..w*h).map(|k| if out[k] <= 0.0 { 1.0 } else {
                let have = if pool(&self.m, k) { self.p[k] } else { self.lw[k] };
                (have / out[k]).min(1.0) }).collect();
            for (src, dst, f) in edges {
                let f = f * scale[src];
                // carbon at the upstream concentration (the pool gives only its share `cap_carry`)
                let c = if pool(&self.m, src) { self.g[src] / self.p[src].max(1e-9) * f * self.cap_carry } else { self.q[src] / self.lw[src].max(1e-9) * f };
                if pool(&self.m, src) { dp[src] -= f; dg[src] -= c; } else { dw[src] -= f; dq[src] -= c; }
                if pool(&self.m, dst) { dp[dst] += f; dg[dst] += c; } else { dw[dst] += f; dq[dst] += c; }
            }
            for k in 0..w*h {
                if dp[k] != 0.0 { self.p[k] = (self.p[k] + dp[k]).max(0.0); self.g[k] = (self.g[k] + dg[k]).max(0.0); }
                if dw[k] != 0.0 || dq[k] != 0.0 { self.lw[k] = (self.lw[k] + dw[k]).max(0.0); self.q[k] = (self.q[k] + dq[k]).max(0.0); }
                if self.m[k] == 0 {
                    if self.lnet[k] == 0 && self.lw[k] >= self.sf * e { self.lnet[k] = 1; }
                    if self.lw[k] > 0.0 {
                        let ev = (self.evap * dt).min(self.lw[k]);
                        let dep = self.q[k] * ev / self.lw[k];
                        self.d[k] += dep; self.q[k] -= dep; self.lw[k] -= ev;
                    }
                    if self.lnet[k] == 1 && self.lw[k] < self.s0 * e { self.d[k] += self.q[k]; self.q[k] = 0.0; self.lw[k] = 0.0; self.lnet[k] = 0; }
                }
            }
        }
    }
    pub fn paper_wet(&self) -> bool { self.lw.iter().any(|&v| v > 0.0) }
    pub fn paper_only(&mut self) { self.paper_flow(); }
    pub fn step(&mut self, sim: &mut InkSim) {
        if !self.any_wet() { return; }
        self.update_velocities(); self.relax(); self.flow_outward();
        self.move_pigment(); self.transfer(); self.absorb(sim); self.paper_flow();
    }
    pub fn cap_stats(&self) -> (usize, f32, f32, f32) {
        let out = (0..self.w*self.h).filter(|&k| self.m[k] == 0 && self.s[k] > 0.01).count();
        let smax = self.s.iter().cloned().fold(0.0, f32::max);
        let qs: f32 = self.q.iter().sum();
        let pe: f32 = (0..self.w*self.h).filter(|&k| self.m[k] == 1).map(|k| self.p[k]).fold(0.0, f32::max);
        (out, smax, qs, pe)
    }
    pub fn capillary_only(&mut self) { self.capillary(); }
    pub fn finish(&mut self) { for k in 0..self.w*self.h { self.d[k] += self.q[k]; self.q[k] = 0.0; self.s[k] = 0.0; self.lw[k] = 0.0; } }
    pub fn any_wet(&self) -> bool { self.m.iter().any(|&m| m == 1) }
    pub fn water(&self) -> f32 { self.p.iter().sum() }
}
