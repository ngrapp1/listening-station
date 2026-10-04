//! Capture files (PLAN.md §3b "Capture and replay").
//!
//! A capture holds the raw stereo PCM the engine received plus the metadata
//! timeline and artwork, not the derived analysis frames. Replaying it runs the
//! current DSP again, so captures stay valid as analysis is added in later
//! phases (Lathe, Plate, Instrument), and tuning sees exactly what a live
//! signal would produce.
//!
//! Layout (little-endian):
//!   8 bytes  magic "LSCAP\0\0\x01"
//!   4 bytes  header length N
//!   N bytes  JSON `CaptureHeader`
//!   rest     interleaved stereo f32 PCM

use super::{MediaState, SignalFormat};
use serde::{Deserialize, Serialize};
use std::fs;
use std::io::Write;
use std::path::Path;

pub const MAGIC: &[u8; 8] = b"LSCAP\0\0\x01";

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct MediaEntry {
    pub at_frame: u64,
    pub media: MediaState,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct CaptureHeader {
    pub version: u32,
    pub name: String,
    pub created_unix: u64,
    pub sample_rate: u32,
    pub frames: u64,
    pub format: SignalFormat,
    pub media: Vec<MediaEntry>,
}

#[derive(Debug, Clone)]
pub struct Capture {
    pub header: CaptureHeader,
    pub pcm: Vec<f32>,
}

impl Capture {
    pub fn write(&self, path: &Path) -> Result<(), String> {
        if let Some(p) = path.parent() {
            fs::create_dir_all(p).map_err(|e| e.to_string())?;
        }
        let hdr = serde_json::to_vec(&self.header).map_err(|e| e.to_string())?;
        let mut out = Vec::with_capacity(12 + hdr.len() + self.pcm.len() * 4);
        out.extend_from_slice(MAGIC);
        out.extend_from_slice(&(hdr.len() as u32).to_le_bytes());
        out.extend_from_slice(&hdr);
        for s in &self.pcm {
            out.extend_from_slice(&s.to_le_bytes());
        }
        let tmp = path.with_extension("tmp");
        let mut f = fs::File::create(&tmp).map_err(|e| e.to_string())?;
        f.write_all(&out).map_err(|e| e.to_string())?;
        drop(f);
        fs::rename(&tmp, path).map_err(|e| e.to_string())
    }

    pub fn read(path: &Path) -> Result<Capture, String> {
        let b = fs::read(path).map_err(|e| format!("{}: {e}", path.display()))?;
        if b.len() < 12 || &b[..8] != MAGIC {
            return Err(format!("{}: not a capture file", path.display()));
        }
        let n = u32::from_le_bytes(b[8..12].try_into().unwrap()) as usize;
        let hdr_end = 12 + n;
        if b.len() < hdr_end {
            return Err("truncated capture header".into());
        }
        let header: CaptureHeader = serde_json::from_slice(&b[12..hdr_end]).map_err(|e| e.to_string())?;
        let pcm: Vec<f32> = b[hdr_end..].chunks_exact(4).map(|c| f32::from_le_bytes(c.try_into().unwrap())).collect();
        if pcm.len() < 2 {
            return Err("capture has no audio".into());
        }
        Ok(Capture { header, pcm })
    }

    /// Media state in effect at `frame`, with position advanced to that frame.
    pub fn media_at(&self, frame: u64) -> Option<MediaState> {
        let e = self.header.media.iter().rev().find(|e| e.at_frame <= frame).or(self.header.media.first())?;
        let mut m = e.media.clone();
        if m.playing {
            m.position_s += frame.saturating_sub(e.at_frame) as f64 / self.header.sample_rate as f64;
        }
        Some(m)
    }
}

pub struct Recorder {
    header: CaptureHeader,
    pcm: Vec<f32>,
    target_frames: u64,
}

impl Recorder {
    pub fn new(name: String, format: SignalFormat, rate: u32, seconds: f64) -> Recorder {
        let target_frames = (seconds * rate as f64).round() as u64;
        let created_unix = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
        Recorder {
            header: CaptureHeader { version: 1, name, created_unix, sample_rate: rate, frames: 0, format, media: vec![] },
            pcm: Vec::with_capacity(target_frames as usize * 2),
            target_frames,
        }
    }

    pub fn media(&mut self, m: MediaState) {
        let at = (self.pcm.len() / 2) as u64;
        self.header.media.push(MediaEntry { at_frame: at, media: m });
    }

    /// Returns true when the capture is complete.
    pub fn push(&mut self, interleaved: &[f32]) -> bool {
        let room = (self.target_frames as usize * 2).saturating_sub(self.pcm.len());
        let take = room.min(interleaved.len());
        self.pcm.extend_from_slice(&interleaved[..take]);
        self.pcm.len() >= self.target_frames as usize * 2
    }

    pub fn progress(&self) -> (f64, f64) {
        let r = self.header.sample_rate as f64;
        ((self.pcm.len() / 2) as f64 / r, self.target_frames as f64 / r)
    }

    pub fn finish(mut self) -> Capture {
        self.header.frames = (self.pcm.len() / 2) as u64;
        Capture { header: self.header, pcm: self.pcm }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn roundtrip_and_media_timeline() {
        let fmt = SignalFormat { device: "test".into(), sample_rate: 48_000, device_bits: Some(24), mix_channels: 2, locked: false };
        let mut r = Recorder::new("t".into(), fmt, 48_000, 1.0);
        r.media(MediaState { title: "A".into(), playing: true, position_s: 10.0, ..Default::default() });
        assert!(!r.push(&vec![0.25; 48_000]));
        r.media(MediaState { title: "B".into(), playing: false, position_s: 0.0, ..Default::default() });
        assert!(r.push(&vec![-0.5; 96_000]));
        let cap = r.finish();
        assert_eq!(cap.header.frames, 48_000);
        let p = std::env::temp_dir().join(format!("ls-cap-{}.lscap", std::process::id()));
        cap.write(&p).unwrap();
        let back = Capture::read(&p).unwrap();
        assert_eq!(back.header, cap.header);
        assert_eq!(back.pcm, cap.pcm);
        let a = back.media_at(12_000).unwrap();
        assert_eq!(a.title, "A");
        assert!((a.position_s - 10.25).abs() < 1e-9); // 12 000 frames at 48 kHz
        assert_eq!(back.media_at(30_000).unwrap().title, "B");
        let _ = fs::remove_file(p);
    }
}
