//! Headless replay of the guided pen trace. No document or graphics dependencies.
use etc_ink::{Paper, Sample, Settings, Sheet, response};
use inklab::emboss::{lit, slope};
use std::{fs, io::Write};
const N: usize = 2000;
struct Recording {
    grain: Vec<f32>,
    bed: Vec<u8>,
    rgb: Vec<u8>,
    first: Vec<u16>,
    display: bool,
    pending: Vec<usize>,
}
impl Paper for Recording {
    fn relief(&self, x: usize, y: usize) -> f32 {
        self.grain[y * N + x]
    }
    fn factors(&self, x: usize, y: usize) -> [f32; 3] {
        if self.bed.is_empty() {
            return [1.; 3];
        }
        let k = 4 * (y * N + x);
        let word = |i: usize| u16::from_le_bytes([self.bed[i], self.bed[i + 1]]);
        response([word(k), word(k + 2)], [[1., 0.], [0., 1.]])
    }
    fn observe(&mut self, x: usize, y: usize, time: f64, depth: f32) {
        let i = y * N + x;
        if self.first[i] != 65535 {
            return;
        }
        if self.display {
            // 65534 is queued until the next presentation of this short trace.
            if depth > 0. {
                self.first[i] = 65534;
                self.pending.push(i);
            }
            return;
        }
        let [r, g, b] = blend(&self.rgb[i * 3..], depth).map(i32::from);
        if g - r > 12 && g - b > 28 && g < 225 {
            self.first[i] = time.round() as u16;
        }
    }
}
impl Recording {
    // Match ETC's premultiplied preview, then its straight-alpha PNG bake.
    fn present(&mut self, sheet: &Sheet, time: f64, bake: bool) {
        if !self.display {
            return;
        }
        if bake {
            if let Some([x0, y0, x1, y1]) = sheet.bounds {
                for y in y0..y1 {
                    for x in x0..x1 {
                        let i = y * N + x;
                        if self.first[i] == 65535 {
                            self.pending.push(i);
                        }
                    }
                }
            }
        }
        for i in self.pending.drain(..) {
            let depth = sheet.pixel(i % N, i / N, bake).1;
            let [r, g, b] = composite(&self.rgb[3 * i..], depth, !bake).map(i32::from);
            self.first[i] = if g - r > 12 && g - b > 28 && g < 225 {
                time.round() as u16
            } else {
                65535
            };
        }
    }
}
fn composite(rgb: &[u8], depth: f32, preview: bool) -> [u8; 3] {
    let alpha = ((1. - (-f64::from(depth)).exp()) * 255.).round() as u32;
    std::array::from_fn(|i| {
        let ink = [41, 71, 3][i] * alpha;
        let bg = u32::from(rgb[i]) * (255 - alpha);
        if preview {
            ((ink + 127) / 255 + (bg + 127) / 255) as u8
        } else {
            ((ink + bg + 127) / 255) as u8
        }
    })
}
fn blend(rgb: &[u8], depth: f32) -> [u8; 3] {
    let t = (-depth).exp();
    std::array::from_fn(|i| {
        (rgb[i] as f32 * t + [41., 71., 3.][i] * (1. - t)).round_ties_even() as u8
    })
}
fn strength(name: &str, default: f32) -> f32 {
    std::env::var(name).map_or(default, |v| v.parse().unwrap())
}
fn floats(name: &str, n: usize) -> Vec<f32> {
    let data = fs::read(name).unwrap();
    assert_eq!(data.len(), 4 * n);
    data.chunks_exact(4)
        .map(|v| f32::from_le_bytes(v.try_into().unwrap()))
        .collect()
}
fn numbers(line: &str) -> Vec<f64> {
    line.split_whitespace()
        .map(|v| {
            let n = v.parse::<f64>().unwrap();
            assert!(n.is_finite());
            n
        })
        .collect()
}
// Appended to the 29 legacy values in brush-study/tuner/bristles.json order.
fn strand_parameters(v: &[f64]) -> etc_ink::BristleSettings {
    assert_eq!(v.len(), 20);
    assert_eq!(v[0].fract(), 0.);
    assert!((1.0..=512.0).contains(&v[0]), "invalid count");
    assert!((0.5..=4.0).contains(&v[1]), "invalid attraction");
    assert!((0.0..=1.2).contains(&v[2]), "invalid spread_gap");
    assert!((3.0..=120.0).contains(&v[3]), "invalid join_ms");
    assert!((2.0..=75.0).contains(&v[4]), "invalid break_ms");
    assert!((2.0..=100.0).contains(&v[5]), "invalid exchange_ms");
    assert!((0.0..=0.49).contains(&v[6]), "invalid pull");
    assert!((0.25..=0.85).contains(&v[7]), "invalid contact_radius");
    assert!((0.3..=5.0).contains(&v[8]), "invalid gap_loss");
    assert!((0.4..=2.0).contains(&v[9]), "invalid capacity");
    assert!((0.7..=1.0).contains(&v[10]), "invalid pigment_release");
    assert!((0.0..=0.14).contains(&v[11]), "invalid load_variation");
    assert!((3.0..=55.0).contains(&v[12]), "invalid dwell_ms");
    assert!((0.4..=1.0).contains(&v[13]), "invalid base_transfer");
    assert!((0.0..=0.6).contains(&v[14]), "invalid pressure_transfer");
    assert!((0.0..=0.5).contains(&v[15]), "invalid dwell_transfer");
    assert!((0.5..=1.8).contains(&v[16]), "invalid outer_reach");
    assert!((0.0..=0.22).contains(&v[17]), "invalid outer_threshold");
    assert!((0.4..=1.8).contains(&v[18]), "invalid outer_width");
    assert!((0.2..=1.0).contains(&v[19]), "invalid outer_flow");
    etc_ink::BristleSettings {
        count: v[0] as usize,
        attraction: v[1],
        spread_gap: v[2],
        join_ms: v[3],
        break_ms: v[4],
        exchange_ms: v[5],
        pull: v[6],
        contact_radius: v[7],
        gap_loss: v[8],
        capacity: v[9],
        pigment_release: v[10],
        load_variation: v[11],
        dwell_ms: v[12],
        base_transfer: v[13],
        pressure_transfer: v[14],
        dwell_transfer: v[15],
        outer_reach: v[16],
        outer_threshold: v[17],
        outer_width: v[18],
        outer_flow: v[19],
        ..Default::default()
    }
}
fn main() -> std::io::Result<()> {
    let mut args = std::env::args().skip(1);
    assert_eq!(args.next().as_deref(), Some("middle"));
    let mut s = Settings::default();
    if let Some(path) = args.next() {
        let v = numbers(&fs::read_to_string(path)?);
        assert!(matches!(v.len(), 6 | 8 | 9 | 10 | 16 | 20 | 27 | 29 | 49));
        if v.len() == 49 {
            s.bristles = strand_parameters(&v[29..]);
            s.strands = true;
        }
        [
            s.gradient,
            s.gain,
            s.wetting,
            s.diffusion,
            s.pores,
            s.strength,
        ] = v[..6].try_into().unwrap();
        s.fibre = 0.;
        s.wick = 1.;
        s.momentum = 0.;
        if v.len() >= 8 {
            s.fibre = v[6];
            s.wick = v[7];
        }
        if v.len() >= 9 {
            if v.len() >= 10 {
                s.decay_ms = v[9];
                assert!(s.decay_ms > 0.);
            }
            if v.len() >= 29 {
                [s.pinning, s.coating] = v[27..29].try_into().unwrap();
                assert!((0.0..=1.).contains(&s.pinning) && (0.0..=1.).contains(&s.coating));
            }
            if v.len() >= 27 {
                [
                    s.fan,
                    s.open_ms,
                    s.lift_ms,
                    s.lag_gain,
                    s.rebound_ms,
                    s.refill_rate,
                    s.contact_depth,
                ] = v[20..27].try_into().unwrap();
                assert!(
                    (-0.5..=0.6).contains(&s.fan)
                        && s.open_ms >= 1.
                        && s.lift_ms >= 1.
                        && s.rebound_ms >= 1.
                        && (0.0..=0.4).contains(&s.lag_gain)
                        && (0.0..=0.1).contains(&s.refill_rate)
                        && (0.0..=9.).contains(&s.contact_depth)
                );
            }
            if v.len() >= 20 {
                [s.tip_trim, s.belly_gain, s.light_release, s.flex] = v[16..20].try_into().unwrap();
            }
            if v.len() >= 16 {
                [
                    s.entrainment,
                    s.storage,
                    s.pooling,
                    s.mixing,
                    s.pressure_curve,
                    s.width,
                ] = v[10..16].try_into().unwrap();
                assert!(
                    (0.0..=1.).contains(&s.entrainment)
                        && (0.0..=1.).contains(&s.mixing)
                        && s.storage >= 0.
                        && s.pooling >= 0.
                        && s.pressure_curve > 0.
                        && s.width > 0.
                );
            }
            s.momentum = v[8]
        }
        assert!(
            (0.0..=0.8).contains(&s.gradient)
                && s.wetting >= 0.
                && s.strength > 0.
                && s.wick >= 0.
                && [s.diffusion, s.pores, s.fibre, s.momentum]
                    .iter()
                    .all(|n| (0.0..=1.).contains(n))
        );
    }
    let mut paper = Recording {
        display: std::path::Path::new("etc-display").exists(),
        pending: Vec::new(),
        grain: floats("paper.bin", N * N),
        bed: if std::path::Path::new("grain.bin").exists() {
            fs::read("grain.bin")?
        } else {
            vec![]
        },
        rgb: fs::read("rgb")?,
        first: vec![65535; N * N],
    };
    assert!(paper.bed.is_empty() || paper.bed.len() == 4 * N * N);
    assert_eq!(paper.rgb.len(), 3 * N * N);
    let tip = floats("bristle.bin", 96 * 96);
    s.strands |= std::env::var("ETC_INK_STRANDS").as_deref() == Ok("1");
    s.split_tufts = std::env::var("ETC_SPLIT_TUFTS").as_deref() == Ok("1");
    let mut strand_log = if s.strands && std::env::var("INKLAB_TRACE_STRANDS").as_deref() == Ok("1")
    {
        let mut f = std::io::BufWriter::new(fs::File::create("strand_profile.csv")?);
        writeln!(
            f,
            "time_ms,path,strand,center_pitch,bridge_right,tip_fill,tip_concentration,water,pigment"
        )?;
        Some(f)
    } else {
        None
    };
    let mut sheet = Sheet::new(N, N, s);
    let mut prev = None;
    let mut log = std::io::BufWriter::new(fs::File::create("middle_profile.csv")?);
    writeln!(
        log,
        "time,path,spread,tip,neck,belly,root,water_out,pigment_out,base_feed"
    )?;
    // Optional sorted (time ms, x, y) triplets on the registered video grid.
    let probes = if std::path::Path::new("probes.bin").exists() {
        fs::read("probes.bin")?
    } else {
        Vec::new()
    };
    let mut pending = probes.chunks_exact(6).peekable();
    let mut readings = Vec::with_capacity(probes.len() / 6);
    let mut sample = |sheet: &Sheet, time: f64| {
        while let Some(row) = pending.peek() {
            let read = |j: usize| u16::from_le_bytes([row[j], row[j + 1]]) as usize;
            if read(0) as f64 > time {
                break;
            }
            let (x, y) = (read(2), read(4));
            let mut opacity = 0.;
            for yy in y - 1..=y + 1 {
                for xx in x - 1..=x + 1 {
                    opacity += 1. - (-sheet.pixel(xx, yy, false).1).exp();
                }
            }
            readings.push((opacity * 255. / 9.).round() as u8);
            pending.next();
        }
    };
    let mut count = 0;
    let mut last = 0.;
    for line in fs::read_to_string("path.txt")?.lines() {
        let [id, x, y, pressure, time, tx, ty]: [f64; 7] = numbers(line).try_into().unwrap();
        if prev.is_some() && prev != Some(id) {
            if count % 2 != 0 {
                paper.present(&sheet, last, false);
            }
            paper.present(&sheet, last, true);
            count = 0;
        }
        sheet.push(
            Sample {
                x,
                y,
                pressure,
                time,
                angle: ty.atan2(tx),
                radius: 60.765425 * pressure,
                flow: 1.,
                aspect: 1.,
            },
            prev != Some(id),
            &mut paper,
            &tip,
        );
        if let Some(f) = strand_log.as_mut() {
            for (i, row) in sheet.strand_profile().enumerate() {
                write!(f, "{time},{id},{i}")?;
                for value in row {
                    write!(f, ",{value:.6}")?;
                }
                writeln!(f)?;
            }
        }
        sample(&sheet, time);
        prev = Some(id);
        count += 1;
        last = time;
        if count % 2 == 0 {
            paper.present(&sheet, time, false);
        }
        write!(log, "{time},{id}")?;
        for v in sheet.profile() {
            write!(log, ",{v}")?
        }
        writeln!(log)?;
    }
    if let Some(f) = strand_log.as_mut() {
        f.flush()?;
    }
    assert!(prev.is_some());
    if !probes.is_empty() {
        assert_eq!(readings.len() * 6, probes.len());
        fs::write("readings.bin", readings)?;
    }
    if count % 2 != 0 {
        paper.present(&sheet, last, false);
    }
    sheet.advance(2400., &mut paper);
    paper.present(&sheet, last, true);
    for (a, b) in sheet.deposited.into_iter().zip(sheet.totals()) {
        eprintln!("deposited {a}, accounted {b}");
        assert!((a - b).abs() < 1e-5 * a.max(1.));
    }
    let mut ppm = format!("P6\n{N} {N}\n255\n").into_bytes();
    let compact = std::env::var_os("INKLAB_COMPACT").is_some();
    ppm.reserve(3 * N * N);
    let mut first = Vec::with_capacity(2 * N * N);
    let mut mass = vec![];
    let mut contact = vec![];
    let mut reach = vec![];
    // INKLAB_EMBOSS: paper emboss strength; INKLAB_EMBOSS_INK: the ink's (kept very subtle). 0 and 0 = flat.
    let (emboss_paper, emboss_ink) = (
        strength("INKLAB_EMBOSS", 0.015),
        strength("INKLAB_EMBOSS_INK", 0.015),
    );
    let slope = if emboss_paper != 0. || emboss_ink != 0. {
        slope(&paper.grain, N)
    } else {
        vec![]
    };
    for i in 0..N * N {
        let (m, d, a, b) = sheet.pixel(i % N, i / N, true);
        if !compact {
            mass.extend(m.to_le_bytes());
            contact.push(a as u8);
            reach.push(b as u8);
        }
        first.extend(paper.first[i].to_le_bytes());
        let rgb = &paper.rgb[i * 3..];
        ppm.extend(if !slope.is_empty() {
            let a = 1. - (-d).exp();
            let a = if paper.display {
                (a * 255.).round() / 255.
            } else {
                a
            };
            lit(rgb, a, emboss_paper * slope[i], emboss_ink * slope[i])
        } else if paper.display {
            composite(rgb, d, false)
        } else {
            blend(rgb, d)
        });
    }
    for (path, data) in [
        ("lab_middle.ppm", ppm),
        ("lab_middle.first", first),
        ("middle.f32", mass),
        ("middle.contact", contact),
        ("middle.reach", reach),
    ] {
        if !data.is_empty() {
            fs::write(path, data)?
        }
    }
    Ok(())
}
// Recording keeps the paper and first visible ink times in document coordinates.
