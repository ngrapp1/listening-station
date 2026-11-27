//! PCM sources: the live loopback (Windows, in `win.rs`), replayed captures,
//! and synthetic test signals. Non-live sources are paced against the wall
//! clock so they behave like real-time audio.

use super::capture::Capture;
use super::{MediaState, SignalFormat, SynthSpec};
use std::time::{Duration, Instant};

pub trait PcmSource: Send {
    fn format(&self) -> SignalFormat;
    fn label(&self) -> String;
    /// Append interleaved stereo f32 frames. Blocks for at most a few tens of ms.
    fn read(&mut self, out: &mut Vec<f32>) -> Result<(), String>;
    /// Metadata carried by the source itself (replay, synthetic).
    fn media(&self) -> Option<MediaState> {
        None
    }
    /// Endpoint master volume and mute, for live sources.
    fn endpoint_volume(&self) -> Option<EndpointVolume> {
        None
    }
}

#[derive(Debug, Clone, Copy, PartialEq)]
pub struct EndpointVolume {
    /// Windows' 0..1 slider position (audio-tapered, not linear gain).
    pub scalar: f32,
    /// The same setting as attenuation in dB.
    pub db: f32,
    pub mute: bool,
    /// The device applies volume in hardware, so loopback is not scaled by it.
    pub hardware: bool,
}

impl EndpointVolume {
    /// Gain that undoes the endpoint volume in loopback, if it applies there.
    /// Mute is not applied to loopback (measured), so it is ignored.
    pub fn compensation_db(&self) -> Option<f32> {
        (!self.hardware && self.scalar > 0.0 && self.db < 0.0).then_some(-self.db)
    }
}

/// Delivers fixed-size chunks at real-time rate.
struct Pacer {
    start: Instant,
    frames: u64,
    rate: u32,
}

impl Pacer {
    fn new(rate: u32) -> Self {
        Pacer { start: Instant::now(), frames: 0, rate }
    }
    /// Sleep until `chunk` more frames are due; returns how many to produce.
    fn next(&mut self, chunk: u64) -> u64 {
        let due = self.start + Duration::from_secs_f64((self.frames + chunk) as f64 / self.rate as f64);
        let now = Instant::now();
        if due > now {
            std::thread::sleep(due - now);
        }
        // If we fell far behind (debugger, system sleep), resynchronise instead of bursting.
        let behind = Instant::now().duration_since(self.start).as_secs_f64() * self.rate as f64 - self.frames as f64;
        if behind > (self.rate / 2) as f64 {
            self.start = Instant::now();
            self.frames = 0;
        }
        self.frames += chunk;
        chunk
    }
}

const CHUNK_MS: u64 = 10;

pub struct SynthSource {
    spec: SynthSpec,
    pacer: Pacer,
    n: u64,
}

impl SynthSource {
    pub fn new(spec: SynthSpec) -> Self {
        let pacer = Pacer::new(spec.rate);
        SynthSource { spec, pacer, n: 0 }
    }
}

impl PcmSource for SynthSource {
    fn format(&self) -> SignalFormat {
        SignalFormat { device: "synthetic".into(), sample_rate: self.spec.rate, device_bits: None, mix_channels: 2, locked: self.spec.rate == 44_100 }
    }
    fn label(&self) -> String {
        format!("{} Hz sine at {} dBFS", self.spec.freq_hz, self.spec.dbfs)
    }
    fn read(&mut self, out: &mut Vec<f32>) -> Result<(), String> {
        let chunk = self.spec.rate as u64 * CHUNK_MS / 1000;
        let n = self.pacer.next(chunk);
        let amp = 10f64.powf(self.spec.dbfs / 20.0);
        let w = 2.0 * std::f64::consts::PI * self.spec.freq_hz / self.spec.rate as f64;
        for _ in 0..n {
            let s = (amp * (w * self.n as f64).sin()) as f32;
            out.push(s);
            out.push(s);
            self.n += 1;
        }
        Ok(())
    }
    fn media(&self) -> Option<MediaState> {
        Some(MediaState {
            available: true,
            app: "synthetic".into(),
            title: format!("Test tone {} Hz", self.spec.freq_hz),
            artist: format!("{} dBFS", self.spec.dbfs),
            album: "Listening Station test signals".into(),
            duration_s: 0.0,
            position_s: self.n as f64 / self.spec.rate as f64,
            playing: true,
            artwork: None,
            ..Default::default()
        })
    }
}

pub struct ReplaySource {
    cap: Capture,
    name: String,
    pos: u64,
    pacer: Pacer,
}

impl ReplaySource {
    pub fn new(cap: Capture, name: String) -> Self {
        let pacer = Pacer::new(cap.header.sample_rate);
        ReplaySource { cap, name, pos: 0, pacer }
    }
}

impl PcmSource for ReplaySource {
    fn format(&self) -> SignalFormat {
        self.cap.header.format.clone()
    }
    fn label(&self) -> String {
        format!("{} ({:.0} s loop)", self.name, self.cap.header.frames as f64 / self.cap.header.sample_rate as f64)
    }
    fn read(&mut self, out: &mut Vec<f32>) -> Result<(), String> {
        let chunk = self.cap.header.sample_rate as u64 * CHUNK_MS / 1000;
        let n = self.pacer.next(chunk);
        let total = (self.cap.pcm.len() / 2) as u64;
        for _ in 0..n {
            let i = (self.pos % total) as usize * 2;
            out.push(self.cap.pcm[i]);
            out.push(self.cap.pcm[i + 1]);
            self.pos += 1;
        }
        Ok(())
    }
    fn media(&self) -> Option<MediaState> {
        let total = (self.cap.pcm.len() / 2) as u64;
        self.cap.media_at(self.pos % total)
    }
}
