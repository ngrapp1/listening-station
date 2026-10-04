//! Per-channel level meter for the debug face.
//!
//! RMS is reported in dBFS using the AES17 convention (a full-scale sine reads
//! 0 dBFS), so a sine reads the same value as RMS and as sample peak. RMS is a
//! rectangular sliding window kept as a running sum of squares in f64, with an
//! exact recompute every time the ring wraps so rounding drift cannot build up.
//! Peak is the largest absolute sample since the previous reading.

pub const FLOOR_DB: f32 = -150.0;
/// 20·log10(√2): offset from RMS to AES17 sine-referenced dBFS.
const AES17_OFFSET_DB: f64 = 3.010_299_956_639_812;

#[derive(Debug, Clone, Copy, Default, serde::Serialize, serde::Deserialize, PartialEq)]
pub struct LevelReading {
    pub rms_dbfs: [f32; 2],
    pub peak_dbfs: [f32; 2],
}

pub struct LevelMeter {
    rate: u32,
    ring: Vec<[f32; 2]>,
    head: usize,
    filled: usize,
    window: usize,
    sum_sq: [f64; 2],
    peak: [f32; 2],
}

pub fn to_db(lin: f64) -> f32 {
    if lin <= 0.0 {
        FLOOR_DB
    } else {
        (20.0 * lin.log10()).max(FLOOR_DB as f64) as f32
    }
}

impl LevelMeter {
    /// `max_window_ms` bounds the ring allocation.
    pub fn new(rate: u32, window_ms: f64, max_window_ms: f64) -> Self {
        let cap = ((rate as f64 * max_window_ms / 1000.0).ceil() as usize).max(1);
        let mut m = LevelMeter { rate, ring: vec![[0.0; 2]; cap], head: 0, filled: 0, window: 1, sum_sq: [0.0; 2], peak: [0.0; 2] };
        m.set_window_ms(window_ms);
        m
    }

    pub fn rate(&self) -> u32 {
        self.rate
    }

    pub fn set_window_ms(&mut self, ms: f64) {
        let w = ((self.rate as f64 * ms / 1000.0).round() as usize).clamp(1, self.ring.len());
        if w != self.window {
            self.window = w;
            self.recompute();
        }
    }

    fn idx_back(&self, back: usize) -> usize {
        // index of the sample `back` positions before head (back >= 1)
        (self.head + self.ring.len() - back) % self.ring.len()
    }

    fn recompute(&mut self) {
        let n = self.filled.min(self.window);
        let mut s = [0.0f64; 2];
        for b in 1..=n {
            let x = self.ring[self.idx_back(b)];
            s[0] += x[0] as f64 * x[0] as f64;
            s[1] += x[1] as f64 * x[1] as f64;
        }
        self.sum_sq = s;
    }

    /// Push interleaved stereo frames.
    pub fn push(&mut self, interleaved: &[f32]) {
        for f in interleaved.chunks_exact(2) {
            let x = [f[0], f[1]];
            if self.filled >= self.window {
                let old = self.ring[self.idx_back(self.window)];
                self.sum_sq[0] -= old[0] as f64 * old[0] as f64;
                self.sum_sq[1] -= old[1] as f64 * old[1] as f64;
            }
            self.ring[self.head] = x;
            self.sum_sq[0] += x[0] as f64 * x[0] as f64;
            self.sum_sq[1] += x[1] as f64 * x[1] as f64;
            self.peak[0] = self.peak[0].max(x[0].abs());
            self.peak[1] = self.peak[1].max(x[1].abs());
            self.head += 1;
            if self.head == self.ring.len() {
                self.head = 0;
                self.recompute();
            }
            self.filled = (self.filled + 1).min(self.ring.len());
        }
    }

    /// Current reading; resets the peak accumulator.
    pub fn read(&mut self) -> LevelReading {
        let n = self.filled.min(self.window).max(1) as f64;
        let rms = |c: usize| {
            let ms = (self.sum_sq[c] / n).max(0.0);
            if ms <= 0.0 {
                FLOOR_DB
            } else {
                (10.0 * ms.log10() + AES17_OFFSET_DB).max(FLOOR_DB as f64) as f32
            }
        };
        let r = LevelReading { rms_dbfs: [rms(0), rms(1)], peak_dbfs: [to_db(self.peak[0] as f64), to_db(self.peak[1] as f64)] };
        self.peak = [0.0; 2];
        r
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    pub fn sine(rate: u32, freq: f64, dbfs: f64, seconds: f64, phase: f64) -> Vec<f32> {
        let amp = 10f64.powf(dbfs / 20.0);
        let n = (rate as f64 * seconds) as usize;
        let mut v = Vec::with_capacity(n * 2);
        for i in 0..n {
            let s = (amp * (2.0 * std::f64::consts::PI * freq * i as f64 / rate as f64 + phase).sin()) as f32;
            v.push(s);
            v.push(s);
        }
        v
    }

    /// PLAN.md Phase 0 check, DSP half: a 1 kHz sine at −18 dBFS reads −18 dBFS ±0.1.
    #[test]
    fn sine_minus_18_reads_minus_18() {
        for &rate in &[44_100u32, 48_000, 96_000] {
            let mut m = LevelMeter::new(rate, 300.0, 3000.0);
            // 5 s, pushed in uneven blocks like a capture client would deliver.
            let s = sine(rate, 1000.0, -18.0, 5.0, 0.3);
            for block in s.chunks(2 * 441 + 6) {
                m.push(block);
            }
            let r = m.read();
            for c in 0..2 {
                assert!((r.rms_dbfs[c] + 18.0).abs() < 0.1, "rate {rate} rms {}", r.rms_dbfs[c]);
                assert!((r.peak_dbfs[c] + 18.0).abs() < 0.1, "rate {rate} peak {}", r.peak_dbfs[c]);
            }
            eprintln!("rate {rate}: rms {:.4} dBFS, peak {:.4} dBFS", r.rms_dbfs[0], r.peak_dbfs[0]);
        }
    }

    #[test]
    fn silence_and_window_change() {
        let mut m = LevelMeter::new(48_000, 300.0, 3000.0);
        m.push(&sine(48_000, 1000.0, -6.0, 1.0, 0.0));
        m.push(&vec![0.0; 48_000 * 2]);
        assert_eq!(m.read().rms_dbfs[0], FLOOR_DB);
        m.push(&sine(48_000, 997.0, -30.0, 2.0, 0.0));
        m.set_window_ms(1000.0);
        assert!((m.read().rms_dbfs[1] + 30.0).abs() < 0.05);
    }
}
