//! Deterministic test signals: synthetic captures written on first run (so
//! replay works before any music has been recorded) and WAV files for the
//! Phase 0 level check on the owner's machine.
//!
//! These are engineering signals, not the three musical reference captures
//! the plan asks for (dense master, acoustic, near-silent passage); those must
//! be recorded from real playback with the panel's Capture button.

use crate::engine::capture::{Capture, CaptureHeader, MediaEntry};
use crate::engine::{Artwork, MediaState, SignalFormat};
use base64::Engine as _;
use std::f64::consts::PI;
use std::path::Path;

pub const RATE: u32 = 44_100;
const SECONDS: f64 = 10.0;

pub fn db(x: f64) -> f64 {
    10f64.powf(x / 20.0)
}

pub fn sine(rate: u32, freq: f64, dbfs: f64, seconds: f64) -> Vec<f32> {
    let a = db(dbfs);
    let n = (rate as f64 * seconds) as usize;
    (0..n).flat_map(|i| {
        let s = (a * (2.0 * PI * freq * i as f64 / rate as f64).sin()) as f32;
        [s, s]
    })
    .collect()
}

struct XorShift(u64);
impl XorShift {
    fn next(&mut self) -> f64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        (self.0 >> 11) as f64 / (1u64 << 53) as f64 * 2.0 - 1.0
    }
}

/// Stereo pink noise (Paul Kellet's refined filter) with partially correlated
/// channels. The envelope is in AES17 dBFS (RMS + 3.01 dB), applied per sample
/// after normalising the raw noise to unit RMS.
fn pink(rate: u32, seconds: f64, seed: u64, env_dbfs: impl Fn(f64) -> f64) -> Vec<f32> {
    let n = (rate as f64 * seconds) as usize;
    let mut rng = XorShift(seed | 1);
    let mut st = [[0.0f64; 7]; 2];
    let mut raw = Vec::with_capacity(n * 2);
    for _ in 0..n {
        let common = rng.next();
        for b in st.iter_mut() {
            let w = 0.6 * common + 0.4 * rng.next();
            b[0] = 0.99886 * b[0] + w * 0.0555179;
            b[1] = 0.99332 * b[1] + w * 0.0750759;
            b[2] = 0.96900 * b[2] + w * 0.1538520;
            b[3] = 0.86650 * b[3] + w * 0.3104856;
            b[4] = 0.55000 * b[4] + w * 0.5329522;
            b[5] = -0.7616 * b[5] - w * 0.0168980;
            let p = b[0] + b[1] + b[2] + b[3] + b[4] + b[5] + b[6] + w * 0.5362;
            b[6] = w * 0.115926;
            raw.push(p);
        }
    }
    let rms = (raw.iter().map(|x| x * x).sum::<f64>() / raw.len() as f64).sqrt().max(1e-12);
    raw.chunks_exact(2)
        .enumerate()
        .flat_map(|(i, f)| {
            let g = db(env_dbfs(i as f64 / rate as f64)) / std::f64::consts::SQRT_2 / rms;
            [(f[0] * g) as f32, (f[1] * g) as f32]
        })
        .collect()
}

/// A small gradient PNG so the artwork path is exercised without real music.
pub fn artwork_png(c0: [u8; 3], c1: [u8; 3], size: u32) -> Vec<u8> {
    let mut data = Vec::with_capacity((size * size * 3) as usize);
    for y in 0..size {
        for x in 0..size {
            let t = (x + y) as f64 / (2 * size - 2) as f64;
            let ring = (((x as f64 - size as f64 / 2.0).hypot(y as f64 - size as f64 / 2.0) / 9.0).sin() * 0.04) + 1.0;
            for k in 0..3 {
                let v = (c0[k] as f64 * (1.0 - t) + c1[k] as f64 * t) * ring;
                data.push(v.clamp(0.0, 255.0) as u8);
            }
        }
    }
    let mut out = Vec::new();
    {
        let mut enc = png::Encoder::new(&mut out, size, size);
        enc.set_color(png::ColorType::Rgb);
        enc.set_depth(png::BitDepth::Eight);
        let mut w = enc.write_header().expect("png header");
        w.write_image_data(&data).expect("png data");
    }
    out
}

fn capture(name: &str, title: &str, artist: &str, pcm: Vec<f32>, art: Option<Vec<u8>>) -> Capture {
    let artwork = art.map(|b| Artwork { mime: "image/png".into(), b64: base64::engine::general_purpose::STANDARD.encode(&b), hash: b.len() as u64 });
    let media = MediaState {
        available: true,
        app: "test-signals".into(),
        title: title.into(),
        artist: artist.into(),
        album: "Listening Station test signals".into(),
        duration_s: SECONDS,
        position_s: 0.0,
        playing: true,
        artwork,
        ..Default::default()
    };
    Capture {
        header: CaptureHeader {
            version: 1,
            name: name.into(),
            created_unix: 0,
            sample_rate: RATE,
            frames: (pcm.len() / 2) as u64,
            format: SignalFormat { device: "test signal".into(), sample_rate: RATE, device_bits: Some(24), mix_channels: 2, locked: true },
            media: vec![MediaEntry { at_frame: 0, media }],
        },
        pcm,
    }
}

pub fn test_captures() -> Vec<Capture> {
    vec![
        capture(
            "test-tone-1k-minus18",
            "1 kHz sine",
            "−18 dBFS, both channels",
            sine(RATE, 1000.0, -18.0, SECONDS),
            Some(artwork_png([40, 46, 60], [150, 160, 180], 512)),
        ),
        capture(
            "test-pink-dynamic",
            "Pink noise, slow swells",
            "−32 to −12 dBFS",
            pink(RATE, SECONDS, 0x5eed, |t| -22.0 + 10.0 * (2.0 * PI * t / SECONDS).sin()),
            Some(artwork_png([180, 70, 40], [240, 200, 120], 512)),
        ),
        capture(
            "test-near-silence",
            "Near silence",
            "pink noise at −60 dBFS",
            pink(RATE, SECONDS, 0xbeef, |_| -60.0),
            None,
        ),
    ]
}

pub fn ensure_test_captures(dir: &Path) -> Result<(), String> {
    for c in test_captures() {
        let p = dir.join(format!("{}.lscap", c.header.name));
        if !p.exists() {
            c.write(&p)?;
        }
    }
    Ok(())
}

/// 16-bit PCM stereo WAV (the most widely playable format).
pub fn wav16(pcm: &[f32], rate: u32) -> Vec<u8> {
    let data_len = (pcm.len() * 2) as u32;
    let mut b = Vec::with_capacity(44 + data_len as usize);
    b.extend_from_slice(b"RIFF");
    b.extend_from_slice(&(36 + data_len).to_le_bytes());
    b.extend_from_slice(b"WAVEfmt ");
    b.extend_from_slice(&16u32.to_le_bytes());
    b.extend_from_slice(&1u16.to_le_bytes()); // PCM
    b.extend_from_slice(&2u16.to_le_bytes());
    b.extend_from_slice(&rate.to_le_bytes());
    b.extend_from_slice(&(rate * 4).to_le_bytes());
    b.extend_from_slice(&4u16.to_le_bytes());
    b.extend_from_slice(&16u16.to_le_bytes());
    b.extend_from_slice(b"data");
    b.extend_from_slice(&data_len.to_le_bytes());
    for s in pcm {
        let v = (s * 32767.0).round().clamp(-32768.0, 32767.0) as i16;
        b.extend_from_slice(&v.to_le_bytes());
    }
    b
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::level::LevelMeter;

    #[test]
    fn test_capture_levels() {
        let caps = test_captures();
        let mut m = LevelMeter::new(RATE, 300.0, 3000.0);
        m.push(&caps[0].pcm);
        let r = m.read();
        assert!((r.rms_dbfs[0] + 18.0).abs() < 0.1);
        let mut m = LevelMeter::new(RATE, 3000.0, 3000.0);
        m.push(&caps[2].pcm);
        let r = m.read();
        assert!((r.rms_dbfs[0] + 60.0).abs() < 0.5, "near-silence reads {}", r.rms_dbfs[0]);
    }

    #[test]
    fn wav_quantisation_keeps_level() {
        let w = wav16(&sine(RATE, 1000.0, -18.0, 2.0), RATE);
        let pcm: Vec<f32> = w[44..].chunks_exact(2).map(|c| i16::from_le_bytes([c[0], c[1]]) as f32 / 32767.0).collect();
        let mut m = LevelMeter::new(RATE, 300.0, 3000.0);
        m.push(&pcm);
        assert!((m.read().rms_dbfs[0] + 18.0).abs() < 0.01);
    }
}
