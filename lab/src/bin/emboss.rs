//! Emboss post-pass for a finished replay image: recovers ink opacity from the composite and the paper
//! colour, then relights it with the paper relief (inklab::emboss), the same result as the replay's own emboss.
//! Usage: emboss IN.ppm RGB PAPER.bin OUT.ppm [paper=0.015] [ink=0.015]
use inklab::emboss::{lit, opacity, slope};
use std::fs;

const N: usize = 2000;

fn main() -> std::io::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    assert!(
        args.len() >= 4,
        "usage: emboss IN.ppm RGB PAPER.bin OUT.ppm [paper=S] [ink=S]"
    );
    let (mut paper_k, mut ink_k) = (0.015f32, 0.015f32);
    for kv in &args[4..] {
        let (k, v) = kv.split_once('=').expect("key=value");
        let v: f32 = v.parse().unwrap();
        match k {
            "paper" => paper_k = v,
            "ink" => ink_k = v,
            _ => panic!("unknown key {k}"),
        }
    }
    let ppm = fs::read(&args[0])?;
    let head = format!("P6\n{N} {N}\n255\n");
    assert!(ppm.starts_with(head.as_bytes()) && ppm.len() == head.len() + 3 * N * N);
    let rgb = fs::read(&args[1])?;
    assert_eq!(rgb.len(), 3 * N * N);
    let raw = fs::read(&args[2])?;
    assert_eq!(raw.len(), 4 * N * N);
    let grain: Vec<f32> = raw
        .chunks_exact(4)
        .map(|v| f32::from_le_bytes(v.try_into().unwrap()))
        .collect();
    let s = slope(&grain, N);
    let mut out = head.clone().into_bytes();
    out.reserve(3 * N * N);
    for i in 0..N * N {
        let c = &ppm[head.len() + 3 * i..head.len() + 3 * i + 3];
        let bg = &rgb[3 * i..3 * i + 3];
        out.extend(lit(bg, opacity(c, bg), paper_k * s[i], ink_k * s[i]));
    }
    fs::write(&args[3], out)
}

// GLOSSARY
// N       : replay canvas size (px)
// paper_k : paper emboss strength; ink_k : ink emboss strength (brightness change at one RMS slope)
// s       : per-pixel slope term of paper.bin (inklab::emboss::slope)
