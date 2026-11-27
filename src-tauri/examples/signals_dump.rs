//! Parity check input/output for scripts/signals-parity.mjs: reads interleaved stereo f32 (little endian) from a file,
//! runs the engine's analyser in one-hop blocks with the given player state, and prints one JSON frame per line.
//! cargo run --example signals_dump -- <in.f32> <rate> <title> <artist> <duration_s> <start_position_s>
use listening_station_lib::engine::signals::{Analyzer, MediaIn};
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let raw = std::fs::read(&a[1]).expect("input");
    let x: Vec<f32> = raw.chunks_exact(4).map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]])).collect();
    let rate: u32 = a[2].parse().unwrap();
    let (dur, pos0): (f64, f64) = (a[5].parse().unwrap(), a[6].parse().unwrap());
    let mut an = Analyzer::new(rate);
    let hop = (rate as f64 / 120.0).round() as usize;
    for (i, c) in x.chunks(hop * 2).enumerate() {
        let m = MediaIn { available: true, playing: true, title: a[3].clone(), artist: a[4].clone(), duration_s: dur, position_s: pos0 + (i * hop) as f64 / rate as f64, ..Default::default() };
        for f in an.push(c, &m) { println!("{}", serde_json::to_string(&f).unwrap()); }
    }
}
