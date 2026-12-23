//! Endless paper check: renders the seeded sheet over a page and the old repeating tile beside it.
//!
//! Usage: sheet OUT_PREFIX [seed]. Writes PREFIX-new.pgm, PREFIX-old.pgm, PREFIX-far.pgm and PREFIX.cal, the calibration ETC keeps in
//! `doc/src/paper/xuan.cal` (make it again whenever the paper parameters change).
use etc_ink::field::{BLOCK, FAR, Field, threads};
use etc_ink::paper::{PaperParams, display, generate};
use std::{fs, time::Instant};

fn save(path: &str, w: usize, h: usize, px: impl Iterator<Item = u8>) {
    let mut out = format!("P5\n{w} {h}\n255\n").into_bytes();
    out.extend(px);
    fs::write(path, out).expect("write");
}

fn stats(name: &str, v: impl Iterator<Item = u8>) {
    let v: Vec<f64> = v.map(f64::from).collect();
    let m = v.iter().sum::<f64>() / v.len() as f64;
    let s = (v.iter().map(|x| (x - m).powi(2)).sum::<f64>() / v.len() as f64).sqrt();
    println!("{name}: mean {m:.2} deviation {s:.2}");
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let seed = args.get(1).map_or(1, |s| s.parse().expect("seed"));
    let asset = concat!(env!("CARGO_MANIFEST_DIR"), "/../../ExTemporeCreare/engine/crates/doc/src/paper/xuan.bin");
    let mut target: Vec<f64> = fs::read(asset).expect("xuan.bin").chunks(2).map(|c| f64::from(c[1]) / 255.).collect();
    target.sort_by(f64::total_cmp);
    let p = PaperParams::default();
    let t = Instant::now();
    let field = Field::new(&p, &target);
    println!("calibrated in {} ms", t.elapsed().as_millis());
    // ETC loads this instead of calibrating.
    fs::write(format!("{}.cal", args[0]), field.calibration().iter().flat_map(|v| v.to_le_bytes()).collect::<Vec<u8>>()).expect("write");
    let field = Field::saved(&p, &field.calibration());
    let t = Instant::now();
    let one = field.block(seed, 5, 5);
    println!("one block in {} ms ({} px)", t.elapsed().as_millis(), one.display.len());
    let (cols, rows) = (3i64, 2i64);
    let t = Instant::now();
    let blocks = threads((0..cols * rows).map(|i| (i % cols - 1, i / cols - 1)), |(x, y)| field.block(seed, x, y));
    println!("{} blocks in {} ms", blocks.len(), t.elapsed().as_millis());
    let (w, h) = (cols as usize * BLOCK, rows as usize * BLOCK);
    let at = |x: usize, y: usize| (&blocks[y / BLOCK * cols as usize + x / BLOCK], y % BLOCK * BLOCK + x % BLOCK);
    save(&format!("{}-new.pgm", args[0]), w, h, (0..w * h).map(|i| { let (b, i) = at(i % w, i / w); b.display[i] }));
    save(&format!("{}-relief.pgm", args[0]), w, h, (0..w * h).map(|i| { let (b, i) = at(i % w, i / w); b.relief[i] }));
    let old = generate(&PaperParams { n: 512., ..p }, seed, &target);
    let grey = display(&old.surface, old.n);
    save(&format!("{}-old.pgm", args[0]), w, h, (0..w * h).map(|i| grey[i / w % 512 * 512 + i % w % 512]));
    stats("old display", grey.iter().copied());
    stats("new display", blocks.iter().flat_map(|b| b.display.iter().copied()));
    stats("old relief", old.relief.iter().copied());
    stats("new relief", blocks.iter().flat_map(|b| b.relief.iter().copied()));
    // Steps across block edges against steps inside.
    let step = |x: usize| (0..h).map(|y| { let ((a, i), (b, j)) = (at(x - 1, y), at(x, y)); f64::from(a.relief[i]).mul_add(1., -f64::from(b.relief[j])).abs() }).sum::<f64>() / h as f64;
    println!("relief step: seams {:.2} {:.2}, inside {:.2?}", step(BLOCK), step(2 * BLOCK), [100, 300, 384, 500, 900, 1100, 1300, 1700].map(step));
    let t = Instant::now();
    let far = field.far(seed, 0, 0, 8.);
    println!("far block in {} ms", t.elapsed().as_millis());
    stats("far display", far.iter().copied());
    save(&format!("{}-far.pgm", args[0]), FAR, FAR, far.into_iter());
}

// GLOSSARY
// save: writes a grey image. stats: mean and deviation. main: page of blocks, the old tile, seam and far checks.
