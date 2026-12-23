//! Calligraphy bench: gestural strokes through the shared wet strand brush on a seeded sheet, fed
//! the way ETC's `rasterpaint/bristle.rs` feeds it (same settings mapping, radius, flow, streamline).
//!
//! Usage: calligraphy OUT.ppm GLYPH [key=value ...]
//! Glyphs: flicks, knife, kokoro, ko, eternal. Keys: size, water, ink, count, length, stiffness,
//! seed, scale, factor (speed), streamline, taper, dry, hold, flare, dryb, reserve,
//! splatter, film, coating, gradient, pinning, turn, strands, json=PATH (the strokes for etc-penreplay).
use etc_ink::{Paper, Sample, Settings, Sheet, paper, response};
use std::{fmt::Write as _, fs, time::Instant};

/// x, y (1000-unit box), pressure, speed (units/ms) arriving there.
type Key = [f64; 4];
type Glyph = &'static [&'static [Key]];
const DT: f64 = 5.;

// Four speeds of the same lift: high pressure to nothing while the hand keeps moving.
const FLICKS: Glyph = &[
    &[[120., 150., 0.10, 0.5], [170., 150., 0.70, 0.7], [520., 150., 0.72, 1.2], [600., 148., 0.45, 1.3], [660., 145., 0., 1.4]],
    &[[120., 400., 0.10, 0.5], [170., 400., 0.70, 0.8], [520., 400., 0.72, 2.6], [630., 394., 0.40, 3.2], [730., 385., 0., 3.4]],
    &[[120., 650., 0.10, 0.5], [170., 650., 0.70, 0.9], [500., 650., 0.74, 4.6], [650., 640., 0.38, 6.0], [810., 625., 0., 6.4]],
    &[[120., 880., 0.10, 0.5], [170., 880., 0.85, 0.9], [420., 880., 0.90, 6.0], [560., 870., 0.45, 8.5], [760., 850., 0., 9.0]],
];
// After the first reference: slab dots, a long dry sweep, a hooked frame.
const KNIFE: Glyph = &[
    &[[455., 70., 0.15, 0.6], [500., 95., 0.62, 0.7], [575., 165., 0.80, 0.9], [560., 205., 0.45, 1.6], [500., 245., 0., 2.8]],
    &[[245., 330., 0.15, 0.6], [270., 400., 0.62, 0.8], [320., 500., 0.80, 0.9], [330., 520., 0., 0.8]],
    &[[600., 290., 0.20, 0.6], [585., 340., 0.80, 1.0], [530., 520., 0.80, 1.9], [420., 700., 0.72, 3.2], [270., 840., 0.52, 4.4], [100., 935., 0., 5.4]],
    &[[430., 320., 0.12, 0.6], [520., 285., 0.45, 1.2], [700., 265., 0.52, 1.6], [830., 270., 0.80, 0.8], [840., 420., 0.72, 1.5], [810., 640., 0.72, 1.8], [770., 790., 0.80, 1.6], [690., 780., 0.50, 3.0], [600., 725., 0., 4.6]],
    &[[400., 540., 0.12, 0.8], [470., 585., 0.55, 1.0], [560., 655., 0.82, 0.8], [570., 662., 0., 0.8]],
];
const KOKORO: Glyph = &[
    &[[250., 420., 0.15, 0.6], [215., 500., 0.75, 0.8], [180., 600., 0.60, 2.4], [130., 740., 0., 5.4]],
    &[[330., 400., 0.20, 0.6], [360., 560., 0.62, 1.4], [450., 760., 0.72, 1.7], [620., 850., 0.80, 1.8], [790., 800., 0.70, 2.2], [820., 690., 0.45, 3.6], [740., 600., 0., 5.0]],
    &[[470., 330., 0.15, 0.6], [520., 420., 0.75, 0.8], [545., 520., 0.55, 1.8], [500., 600., 0., 3.6]],
    &[[640., 260., 0.12, 0.6], [740., 330., 0.70, 0.9], [810., 460., 0.70, 1.0], [815., 480., 0., 0.8]],
];
const KO: Glyph = &[
    &[[260., 200., 0.20, 0.7], [380., 195., 0.62, 1.8], [620., 165., 0.70, 2.0], [650., 200., 0.72, 1.0], [560., 320., 0.50, 2.8], [470., 400., 0., 3.6]],
    &[[480., 390., 0.20, 0.7], [540., 480., 0.62, 1.4], [550., 680., 0.72, 1.6], [500., 830., 0.70, 1.8], [430., 810., 0.35, 3.0], [360., 750., 0., 4.2]],
    &[[130., 560., 0.20, 0.8], [240., 545., 0.70, 1.8], [560., 500., 0.62, 3.4], [760., 500., 0.62, 3.0], [900., 520., 0., 4.6]],
];
const ETERNAL: Glyph = &[
    &[[470., 80., 0.10, 0.4], [510., 130., 0.65, 0.6], [545., 185., 0., 0.7]],
    &[[300., 290., 0.15, 0.6], [360., 278., 0.55, 1.2], [520., 262., 0.60, 1.4], [548., 290., 0.60, 0.9], [535., 600., 0.62, 1.6], [522., 890., 0.60, 1.5], [470., 870., 0.32, 3.0], [400., 810., 0., 4.6]],
    &[[190., 460., 0.15, 0.6], [260., 445., 0.55, 1.2], [400., 432., 0.60, 1.3], [370., 500., 0.55, 2.6], [250., 660., 0.40, 4.0], [120., 780., 0., 5.0]],
    &[[800., 310., 0.20, 0.6], [730., 385., 0.55, 1.8], [580., 480., 0., 3.8]],
    &[[565., 450., 0.15, 0.6], [670., 590., 0.55, 1.6], [810., 760., 0.85, 1.4], [890., 810., 0.50, 3.0], [990., 835., 0., 4.6]],
];

fn catmull(p: Key, q: Key, r: Key, s: Key, u: f64) -> Key {
    std::array::from_fn(|k| {
        let (a, b, c, d) = (p[k], q[k], r[k], s[k]);
        0.5 * (2. * b + (c - a) * u + (2. * a - 5. * b + 4. * c - d) * u * u + (3. * b - a - 3. * c + d) * u.powi(3))
    })
}

/// One stroke as pen samples `[x, y, pressure, ms]`, every [`DT`] ms.
fn sampled(keys: &[Key], factor: f64) -> Vec<[f64; 4]> {
    let n = keys.len();
    let mut dense: Vec<Key> = (0..n - 1)
        .flat_map(|i| (0..200).map(move |h| catmull(keys[i.saturating_sub(1)], keys[i], keys[i + 1], keys[(i + 2).min(n - 1)], h as f64 / 200.)))
        .collect();
    dense.push(keys[n - 1]);
    let (mut t, mut carry, mut prev) = (0., 0., dense[0]);
    let mut pts = vec![[prev[0], prev[1], prev[2].clamp(0.02, 1.), 0.]];
    for k in &dense[1..] {
        carry += (k[0] - prev[0]).hypot(k[1] - prev[1]) / (k[3].max(0.1) * factor);
        prev = *k;
        while carry >= DT {
            carry -= DT;
            t += DT;
            pts.push([k[0], k[1], k[2].clamp(0.02, 1.), t]);
        }
    }
    pts
}

struct Stock {
    n: usize,
    relief: Vec<u8>,
    grey: Vec<u8>,
    slope: Vec<f32>,
    fibres: Vec<u8>,
}
impl Paper for Stock {
    fn relief(&self, x: usize, y: usize) -> f32 {
        f32::from(self.relief[y % self.n * self.n + x % self.n]) / 255.
    }
    fn factors(&self, x: usize, y: usize) -> [f32; 3] {
        let i = 4 * (y % 512 * 512 + x % 512);
        let word = |i: usize| u16::from_le_bytes([self.fibres[i], self.fibres[i + 1]]);
        response([word(i), word(i + 2)], [[1., 0.], [0., 1.]])
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let text = |k: &str| args.iter().find_map(|a| a.strip_prefix(k)?.strip_prefix('=').map(str::to_owned));
    let num = |k: &str, d: f64| text(k).map_or(d, |v| v.parse().expect("number"));
    let glyph = match args[1].as_str() {
        "flicks" => FLICKS,
        "knife" => KNIFE,
        "kokoro" => KOKORO,
        "ko" => KO,
        "eternal" => ETERNAL,
        other => panic!("unknown glyph {other}"),
    };
    let (scale, size, factor) = (num("scale", 1.2), num("size", 170.), num("factor", 1.));
    let side = (1000. * scale) as usize;
    let etc = concat!(env!("CARGO_MANIFEST_DIR"), "/../../ExTemporeCreare/engine/crates");
    let read = |p: &str| fs::read(format!("{etc}/{p}")).expect("ETC paper asset");
    let mut target: Vec<f64> = read("doc/src/paper/xuan.bin").chunks(2).map(|c| f64::from(c[1]) / 255.).collect();
    target.sort_by(f64::total_cmp);
    let t = paper::generate(&paper::PaperParams { n: 512., ..Default::default() }, num("seed", 1.) as u64, &target);
    let mut stock = Stock {
        n: t.n,
        grey: paper::display(&t.surface, t.n),
        slope: paper::slope(&t.surface, t.n),
        relief: t.relief,
        fibres: read("engine/src/cmd/rasterpaint/inkflow/maps/xuan.bin"),
    };

    // ETC's mapping (rasterpaint/bristle.rs) of the app's percent settings.
    let (load, density) = (num("water", 70.) / 100., num("ink", 80.) / 100.);
    let mut s = Settings { strands: num("strands", 1.) > 0., ..Default::default() };
    s.bristles.count = num("count", 64.) as usize;
    s.bristles.length = num("length", 100.) / 100.;
    s.bristles.stiffness = num("stiffness", 100.) / 100.;
    for (key, value) in [
        ("hold", &mut s.bristles.hold_ms),
        ("flare", &mut s.bristles.flare),
        ("dryb", &mut s.bristles.dry_brush),
        ("reserve", &mut s.bristles.reserve),
        ("splatter", &mut s.bristles.splatter),
        ("film", &mut s.bristles.film_ms),
    ] {
        *value = num(key, *value);
    }
    (s.coating, s.gradient, s.pinning) = (num("coating", 100.) / 100., num("gradient", 0.), num("pinning", 0.8));
    s.load = load / 0.6;
    s.strength *= density / 0.35;
    s.gain *= 0.85 + 0.30;
    s.wick *= 0.40 / 0.5;
    s.fixing = 0.40 / 0.5;
    s.drying = (0.1 + 0.30) / 0.4;
    s.edge = 0.30;
    let (round, pressure_opacity) = (0.7, 0.3);
    let (streamline, taper_in) = (num("streamline", 20.) / 100., num("taper", 60.));

    let tip = vec![1f32; 9216];
    let mut sheet = Sheet::new(side, side, s);
    sheet.hold_brush(size / 2., scale);
    let (mut clock, start) = (0., Instant::now());
    let mut json = String::new();
    for keys in glyph {
        let pts = sampled(keys, factor);
        let body: Vec<String> = pts.iter().map(|p| format!("[{:.1},{:.1},{:.3},{}]", p[0], p[1], p[2], p[3])).collect();
        let _ = write!(json, "{}{{\"points\":[{}]}}", if json.is_empty() { "" } else { "," }, body.join(","));
        let (mut smooth, mut dir, mut along): (Option<[f64; 2]>, f64, f64) = (None, 0., 0.);
        for (i, p) in pts.iter().enumerate() {
            let raw = [p[0] * scale, p[1] * scale];
            let at = smooth.map_or(raw, |a| std::array::from_fn(|k| a[k] + (raw[k] - a[k]) * (1. - streamline * 0.9)));
            if let Some(a) = smooth {
                let step = (at[0] - a[0]).hypot(at[1] - a[1]);
                along += step;
                if step > 0. {
                    dir = (at[1] - a[1]).atan2(at[0] - a[0]);
                }
            }
            smooth = Some(at);
            let ease = if taper_in > 0. {
                let u = (along / taper_in).clamp(0., 1.);
                (u * u * (3. - 2. * u)).max(0.05)
            } else {
                1.
            };
            let sample = Sample {
                x: at[0],
                y: at[1],
                pressure: p[2],
                time: clock + p[3],
                // Tips trail behind the hand.
                angle: dir + num("turn", 90.).to_radians(),
                radius: (size / 2. * p[2]).max(0.5) * ease,
                flow: 1. - pressure_opacity * (1. - p[2]),
                aspect: round,
            };
            sheet.push(sample, i == 0, &mut stock, &tip);
        }
        clock += pts.last().unwrap()[3] + 180.;
    }
    let painted = start.elapsed();
    sheet.advance(num("dry", 2000.), &mut stock);
    if let Some(path) = text("json") {
        fs::write(path, format!("{{\"scale\":1,\"offset\":[760,330],\"gapMs\":180,\"strokes\":[{json}]}}")).unwrap();
    }

    let mut out = format!("P6\n{side} {side}\n255\n").into_bytes();
    for y in 0..side {
        for x in 0..side {
            let i = y % stock.n * stock.n + x % stock.n;
            let paper_grey = (f32::from(stock.grey[i]) * (1. + 0.015 * stock.slope[i])).clamp(0., 255.);
            let keep = (-sheet.pixel(x, y, true).1.max(0.)).exp();
            let ink = 14. * (1. + 0.015 * stock.slope[i]);
            for tint in [1., 0.985, 0.95] {
                out.push((paper_grey * tint * keep + ink * (1. - keep)).round().clamp(0., 255.) as u8);
            }
        }
    }
    fs::write(&args[0], out).unwrap();
    println!("{} {:.0} ms painting for {clock:.0} ms of pen", args[1], painted.as_secs_f64() * 1e3);
}

// GLOSSARY
// Key, Glyph, DT       : key point (x, y, pressure, speed), its strokes, pen sample spacing in ms
// FLICKS               : the same heavy lift at four speeds
// KNIFE KOKORO KO ETERNAL : characters after the reference images
// catmull, sampled     : curve through the key points; pen samples along it
// Stock                : seeded sheet (relief, display grey, emboss slope) and ETC's Xuan fibre map
// main                 : ETC's brush mapping, the strokes, drying, composite, PPM out
