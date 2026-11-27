//! Shared signals (PLAN.md §1a item 4; docs/milestone-instrument.md step 3): the analysis the Instrument's page did for
//! itself, moved into the engine so every reader gets the same numbers. A line-for-line port of the round-10 board's
//! `docs/dots-2/signal.js` (live branch: `liveUpdate` plus the round-2 additions) and `docs/dots-6/info.js` (`trackInfo`),
//! with one change: it steps in whole hops of 1/120 s counted in samples, never by wall clock or block size, so a replayed
//! capture gives exactly the frames the live audio gave.

use serde::Serialize;

pub const NB: usize = 64;
const FMIN: f64 = 40.0;
const FMAX: f64 = 16000.0;
/// FFT length at 48 kHz (the page's 4096). Scaled with the sample rate to the next power of two, so the bins stay
/// about 11.7 Hz wide: at 192 kHz a 4096-point FFT puts the ten lowest bands in the same one or two bins.
const FN48: usize = 4096;
const RING: usize = 1 << 16; // mono history (only the last FFT length of samples is read)
const LR: usize = 1024; // stereo samples for correlation and loudness
pub const HOPS_PER_S: f64 = 120.0;
const KK_MAJ: [f64; 12] = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88];
const KK_MIN: [f64; 12] = [6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17];
const NOTE: [&str; 12] = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

/// What the player says about the track, as the analyser sees it at a hop.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct MediaIn {
    pub available: bool,
    pub playing: bool,
    pub app: String,
    pub title: String,
    pub artist: String,
    pub album: String,
    pub duration_s: f64,
    pub position_s: f64,
    /// The rest of what the player publishes (MediaState): passed through to the frame.
    pub album_artist: String,
    pub subtitle: String,
    pub genres: Vec<String>,
    pub kind: String,
    pub station: String,
    pub title_from: String,
}

/// One analysis frame. Field names follow the page's `sig` object, so a reader can take it as it is.
#[derive(Debug, Clone, Serialize, PartialEq)]
pub struct SignalFrame {
    /// Hop index since the analyser started (one hop = 1/120 s of audio).
    pub n: u64,
    pub rate: u32,
    /// Song clock in seconds, anchored to the player's position (the page's `t0 + (wr - wr0) / rate`).
    pub time: f64,
    pub duration: f64,
    pub playing: bool,
    /// Sound is arriving (peak above -66 dBFS within the last 1.5 s).
    pub active: bool,
    pub peak_db: f64,
    pub name: String,
    pub title: String,
    pub artist: String,
    pub album: String,
    pub app: String,
    /// Everything else the player publishes: album artist, subtitle, genres, what it is (music, video), a radio station's
    /// name when the track came from the player's window, and where the title came from ("session" or "window").
    pub album_artist: String,
    pub subtitle: String,
    pub genres: Vec<String>,
    pub kind: String,
    pub station: String,
    pub title_from: String,
    /// 64 log bands 40 Hz to 16 kHz, 0..1, and the same smoothed over 0.6 s.
    pub bands: Vec<f32>,
    pub slow: Vec<f32>,
    pub level: f32,
    pub slow_level: f32,
    /// Pitch-class strengths from the slow bands, 0..1 (C first).
    pub chroma: Vec<f32>,
    /// Pitch class with the most chroma since the analyser started (the page's `sig.key`).
    pub key_pc: u8,
    pub flux: f32,
    pub corr: f32,
    /// Per track (the page's `trackInfo`): key and chord as words, tempo, loudness and stereo correlation smoothed 0.3 s.
    pub key: String,
    pub chord: String,
    pub bpm: f64,
    pub db: f64,
    pub corr_s: f64,
}

struct Track {
    k: String,
    acc: [f64; 12],
    cs: [f64; 12],
    h: Vec<f32>,
    ht: f64,
    bt: f64,
    bpm: f64,
    lt: f64,
    db: Option<f64>,
    corr: Option<f64>,
}

impl Track {
    fn new(k: String, lt: f64) -> Track {
        Track { k, acc: [0.0; 12], cs: [0.0; 12], h: Vec::new(), ht: f64::NAN, bt: 0.0, bpm: 0.0, lt, db: None, corr: None }
    }
}

pub struct Analyzer {
    rate: u32,
    hop: usize,
    fln: usize,
    /// The song's recent peak band level in dB: bands are measured against it (see hop_frame).
    ref_db: f64,
    pending: usize,
    ring: Vec<f32>,
    ring_l: Vec<f32>,
    ring_r: Vec<f32>,
    wr: u64,
    wr0: u64,
    t0: f64,
    last_sound: Option<u64>,
    track: Option<String>,
    off_hops: u32,
    n: u64,
    hann: Vec<f64>,
    re: Vec<f64>,
    im: Vec<f64>,
    bands: [f32; NB],
    slow: [f32; NB],
    slow_level: f32,
    level_prev: f32,
    c_acc: [f64; 12],
    flux: f32,
    corr: f32,
    time: f64,
    info: Option<Track>,
}

fn band_hz(i: usize) -> f64 {
    FMIN * (FMAX / FMIN).powf((i as f64 + 0.5) / NB as f64)
}

/// The page's radix-2 FFT, in place.
fn fft(re: &mut [f64], im: &mut [f64]) {
    let n = re.len();
    let mut j = 0usize;
    for i in 1..n {
        let mut bit = n >> 1;
        while j & bit != 0 {
            j ^= bit;
            bit >>= 1;
        }
        j ^= bit;
        if i < j {
            re.swap(i, j);
            im.swap(i, j);
        }
    }
    let mut len = 2;
    while len <= n {
        let ang = -2.0 * std::f64::consts::PI / len as f64;
        let (wc, wsn) = (ang.cos(), ang.sin());
        for i in (0..n).step_by(len) {
            let (mut cr, mut ci) = (1.0f64, 0.0f64);
            for k in 0..len / 2 {
                let (a, b) = (i + k, i + k + len / 2);
                let xr = re[b] * cr - im[b] * ci;
                let xi = re[b] * ci + im[b] * cr;
                re[b] = re[a] - xr;
                im[b] = im[a] - xi;
                re[a] += xr;
                im[a] += xi;
                let t = cr * wc - ci * wsn;
                ci = cr * wsn + ci * wc;
                cr = t;
            }
        }
        len <<= 1;
    }
}

fn pearson(a: &[f64; 12], b: &[f64; 12]) -> f64 {
    let ma = a.iter().sum::<f64>() / 12.0;
    let mb = b.iter().sum::<f64>() / 12.0;
    let (mut x, mut y, mut z) = (0.0, 0.0, 0.0);
    for i in 0..12 {
        x += (a[i] - ma) * (b[i] - mb);
        y += (a[i] - ma).powi(2);
        z += (b[i] - mb).powi(2);
    }
    if y * z > 0.0 { x / (y * z).sqrt() } else { 0.0 }
}

impl Analyzer {
    pub fn new(rate: u32) -> Analyzer {
        let rate = rate.max(1);
        let fln = ((FN48 as f64 * rate as f64 / 48_000.0).ceil() as usize).next_power_of_two().max(FN48);
        Analyzer {
            rate,
            fln,
            ref_db: f64::NEG_INFINITY,
            hop: ((rate as f64 / HOPS_PER_S).round() as usize).max(1),
            pending: 0,
            ring: vec![0.0; RING],
            ring_l: vec![0.0; LR * 4],
            ring_r: vec![0.0; LR * 4],
            wr: 0,
            wr0: 0,
            t0: 0.0,
            last_sound: None,
            track: None,
            off_hops: 0,
            n: 0,
            hann: (0..fln).map(|i| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * i as f64 / fln as f64).cos()).collect(),
            re: vec![0.0; fln],
            im: vec![0.0; fln],
            bands: [0.0; NB],
            slow: [0.0; NB],
            slow_level: 0.0,
            level_prev: 0.0,
            c_acc: [0.0; 12],
            flux: 0.0,
            corr: 0.0,
            time: 0.0,
            info: None,
        }
    }

    pub fn rate(&self) -> u32 {
        self.rate
    }

    /// Feed interleaved stereo samples; returns one frame per completed hop. `media` is what the player reports for
    /// this block (its position at the block's start).
    pub fn push(&mut self, stereo: &[f32], media: &MediaIn) -> Vec<SignalFrame> {
        let mut out = Vec::new();
        let start_wr = self.wr;
        for f in stereo.chunks_exact(2) {
            let w = self.wr as usize;
            self.ring[w & (RING - 1)] = (f[0] + f[1]) * 0.5;
            self.ring_l[w & (LR * 4 - 1)] = f[0];
            self.ring_r[w & (LR * 4 - 1)] = f[1];
            if f[0].abs().max(f[1].abs()) > 0.0005 {
                self.last_sound = Some(self.wr);
            }
            self.wr += 1;
            self.pending += 1;
            if self.pending == self.hop {
                self.pending = 0;
                // the player's position extrapolated to this hop, as the page saw it on arrival
                let mut m = media.clone();
                if m.playing {
                    m.position_s += (self.wr - start_wr) as f64 / self.rate as f64;
                }
                out.push(self.hop_frame(&m));
            }
        }
        out
    }

    fn hop_frame(&mut self, m: &MediaIn) -> SignalFrame {
        let dt = self.hop as f64 / self.rate as f64;
        let rate = self.rate as f64;
        // ---- liveUpdate: clock and metadata ----
        let mut pk = 0f32;
        let mut l = vec![0f32; LR];
        let mut r = vec![0f32; LR];
        for i in 0..LR {
            let k = (self.wr as i64 - LR as i64 + i as i64).rem_euclid((LR * 4) as i64) as usize;
            l[i] = if self.wr as usize >= LR - i { self.ring_l[k] } else { 0.0 };
            r[i] = if self.wr as usize >= LR - i { self.ring_r[k] } else { 0.0 };
            pk = pk.max(l[i].abs()).max(r[i].abs());
        }
        let active = self.last_sound.is_some_and(|s| (self.wr - s) as f64 / rate < 1.5);
        let known = m.available;
        let playing = if known { m.playing || active } else { true };
        let timed = known && m.duration_s > 1.0;
        let nm = if known {
            format!("{}{}", if m.artist.is_empty() { String::new() } else { format!("{} - ", m.artist) }, if !m.title.is_empty() { m.title.clone() } else if !m.app.is_empty() { m.app.clone() } else { "Windows audio".into() })
        } else {
            "Windows audio".into()
        };
        if self.track.as_deref() != Some(nm.as_str()) {
            self.track = Some(nm.clone());
            self.ref_db = f64::NEG_INFINITY; // a new track sets its own level reference
            self.t0 = if timed { m.position_s } else { 0.0 };
            self.wr0 = self.wr;
        } else if timed && m.playing && (self.t0 + (self.wr - self.wr0) as f64 / rate - m.position_s).abs() > 1.5 {
            // a seek, but only once the player has stayed off for a whole second: radio players (UMP) report jumpy
            // positions, and following one reading sent the clock back and reset the disc mid-song (owner, 27 Nov)
            self.off_hops += 1;
            if self.off_hops as f64 >= HOPS_PER_S {
                self.t0 = m.position_s;
                self.wr0 = self.wr;
                self.off_hops = 0;
            }
        } else {
            self.off_hops = 0;
        }
        if !playing {
            self.t0 = self.time; // paused and silent: hold the clock
            self.wr0 = self.wr;
        }
        // without a length from the player, the clock runs on (it wrapped at 240 s and reset the disc every 4 minutes,
        // owner 27 Nov); the length grows in 4-minute steps ahead of it
        let duration = if timed { m.duration_s } else { ((self.t0 + (self.wr - self.wr0) as f64 / rate) / 240.0).floor() * 240.0 + 240.0 };
        let t = self.t0 + (self.wr - self.wr0) as f64 / rate;
        self.time = if timed { t.min(duration) } else { t };

        // ---- bands, level, slow ----
        let fln = self.fln;
        for i in 0..fln {
            let k = self.wr as i64 - fln as i64 + i as i64;
            self.re[i] = if k >= 0 { self.ring[(k as usize) & (RING - 1)] as f64 * self.hann[i] } else { 0.0 };
            self.im[i] = 0.0;
        }
        fft(&mut self.re, &mut self.im);
        let hz = rate / fln as f64;
        let mut lev = 0f32;
        // Bands against the song's own recent peak, not a fixed scale (owner, 27 Nov: the survey showed the level pinned at
        // 1.0 and the score stuck, from a 33 dB boost undoing a low Windows volume). The reference follows the loudest band:
        // up within about 0.3 s, down 1 dB a second; the 60 dB below it map to 0..1. (The page used a fixed -85..-20 dBFS,
        // so scripts/signals-parity.mjs no longer matches the bands by design.)
        let mut dbs = [0f64; NB];
        let mut top = -200f64;
        for i in 0..NB {
            let a = ((FMIN * (FMAX / FMIN).powf(i as f64 / NB as f64) / hz).floor() as usize).max(1);
            let b = ((FMIN * (FMAX / FMIN).powf((i + 1) as f64 / NB as f64) / hz).ceil() as usize).max(a + 1);
            let mut mx = 0f64;
            for k in a..b.min(fln / 2) {
                mx = mx.max(self.re[k] * self.re[k] + self.im[k] * self.im[k]);
            }
            dbs[i] = 10.0 * (mx / (fln as f64 * fln as f64 / 4.0) + 1e-12).log10();
            top = top.max(dbs[i]);
        }
        // snaps to the first peak of each track (reset with the track below), then up within 0.3 s and down over about 3 s
        if !self.ref_db.is_finite() { if top > -120.0 { self.ref_db = top; } } else if top > self.ref_db { self.ref_db += (top - self.ref_db) * (dt / 0.3).min(1.0); } else { self.ref_db = (self.ref_db + (top - self.ref_db) * (dt / 3.0).min(1.0)).max(-90.0); }
        let refd = if self.ref_db.is_finite() { self.ref_db } else { -20.0 };
        for i in 0..NB {
            let v = ((dbs[i] - (refd - 60.0)) / 60.0).clamp(0.0, 1.0) as f32;
            self.bands[i] += (v - self.bands[i]) * 0.5;
            lev += self.bands[i];
        }
        let level = (lev / NB as f32 * 1.6).min(1.0);
        let k = (1.0 - (-dt / 0.6).exp()) as f32;
        for i in 0..NB {
            self.slow[i] += (self.bands[i] - self.slow[i]) * k;
        }
        self.slow_level += (level - self.slow_level) * k;

        // ---- round-2 additions: chroma, key, flux, correlation ----
        let mut c = [0f32; 12];
        for i in 0..NB {
            let f = band_hz(i);
            if !(80.0..=4000.0).contains(&f) {
                continue;
            }
            let pc = ((12.0 * (f / 261.63).log2()).round() as i64).rem_euclid(12) as usize;
            c[pc] += self.slow[i] * self.slow[i];
        }
        let mx = c.iter().fold(1e-6f32, |a, &v| a.max(v));
        let mut chroma = [0f32; 12];
        let mut best = 0;
        for k in 0..12 {
            chroma[k] = c[k] / mx;
            self.c_acc[k] += chroma[k] as f64 * dt;
            if self.c_acc[k] > self.c_acc[best] {
                best = k;
            }
        }
        let kf = (1.0 - (-dt / 0.25).exp()) as f32;
        self.flux += (((level - self.level_prev) * 6.0).clamp(0.0, 1.0) - self.flux) * kf;
        self.level_prev = level;
        let (mut lr, mut ll, mut rr) = (0f32, 0f32, 0f32);
        for i in 0..LR {
            lr += l[i] * r[i];
            ll += l[i] * l[i];
            rr += r[i] * r[i];
        }
        let cr = if ll * rr > 1e-12 { lr / (ll * rr).sqrt() } else { 0.0 };
        self.corr += (cr - self.corr) * kf;

        // ---- trackInfo ----
        // A track is its name (deviation from the page, which also keyed on the rounded length: a browser stream reports a
        // length that grows every second, which reset the track's key and tempo each second). Playing it again from the
        // start still begins a new track through the clock jumping back (below).
        let tk = format!("Live · {nm}");
        let reset = match &self.info {
            None => true,
            Some(t) => t.k != tk || self.time < t.lt - 1.0,
        };
        if reset {
            self.info = Some(Track::new(tk, self.time));
        }
        let time = self.time;
        let bands = self.bands;
        let ti = self.info.as_mut().unwrap();
        ti.lt = time;
        let a03 = (dt / 0.3).min(1.0);
        for i in 0..12 {
            ti.acc[i] += chroma[i] as f64 * dt;
            ti.cs[i] += (chroma[i] as f64 - ti.cs[i]) * a03;
        }
        let (mut bestk, mut key) = (-2.0, String::new());
        for rt in 0..12 {
            let mut rot = [0f64; 12];
            for i in 0..12 {
                rot[i] = ti.acc[(i + rt) % 12];
            }
            let (a, b) = (pearson(&rot, &KK_MAJ), pearson(&rot, &KK_MIN));
            if a > bestk {
                bestk = a;
                key = format!("{} MAJOR", NOTE[rt]);
            }
            if b > bestk {
                bestk = b;
                key = format!("{} MINOR", NOTE[rt]);
            }
        }
        let mut cb = 0.0;
        let mut chord = "N.C.".to_string();
        let cmax = ti.cs.iter().cloned().fold(f64::MIN, f64::max);
        if cmax > 0.15 {
            let sum = ti.cs.iter().sum::<f64>();
            for rt in 0..12 {
                for (minor, iv) in [(false, [0, 4, 7]), (true, [0, 3, 7])] {
                    let v = iv.iter().map(|o| ti.cs[(rt + o) % 12]).sum::<f64>() - 0.5 * sum / 4.0;
                    if v > cb {
                        cb = v;
                        chord = format!("{} {}", NOTE[rt], if minor { "MINOR" } else { "MAJOR" });
                    }
                }
            }
        }
        let bass = bands[1..7].iter().sum::<f32>() / 6.0;
        // The bass history at 100 a second, over the last 8 to 16 s. It follows the clock from where this track was first
        // heard (was: indexed from 0:00 and capped at 20 minutes, so a radio stream heard 27 minutes in never grew, the
        // onsets were flat and the tempo stayed 0; measured 27 Nov on three UMP streams). A seek starts it again.
        if !(ti.ht.is_finite() && (time - ti.ht).abs() <= 1.0) {
            ti.h.clear();
            ti.ht = time;
        }
        while ti.ht < time {
            ti.h.push(bass);
            ti.ht += 0.01;
        }
        if ti.h.len() > 1600 {
            ti.h.drain(..ti.h.len() - 800);
        }
        ti.bt += dt;
        let hn = ti.h.len();
        if ti.bt > 2.0 && hn > 400 {
            ti.bt = 0.0;
            let n = hn.min(800);
            let mut d = vec![0f64; n];
            for i in 1..n {
                d[i] = (ti.h[hn - n + i] - ti.h[hn - n + i - 1]).max(0.0) as f64;
            }
            let (mut b, mut bl) = (0.0, 0usize);
            for lag in 30..=120usize {
                let mut c = 0.0;
                for i in lag..n {
                    c += d[i] * d[i - lag];
                }
                c /= (n - lag) as f64;
                if c > b {
                    b = c;
                    bl = lag;
                }
            }
            if bl > 0 {
                let mut bpm = 6000.0 / bl as f64;
                while bpm < 80.0 {
                    bpm *= 2.0;
                }
                while bpm > 180.0 {
                    bpm /= 2.0;
                }
                ti.bpm = bpm;
            }
        }
        let (mut sl, mut sr, mut slr) = (0f64, 0f64, 0f64);
        for i in 0..LR {
            sl += (l[i] * l[i]) as f64;
            sr += (r[i] * r[i]) as f64;
            slr += (l[i] * r[i]) as f64;
        }
        let db = 10.0 * ((sl + sr) / 2048.0 + 1e-12).log10();
        let corr = if sl * sr > 1e-12 { slr / (sl * sr).sqrt() } else { 0.0 };
        let pdb = ti.db.unwrap_or(db);
        ti.db = Some(pdb + (db - pdb) * a03);
        let pc = ti.corr.unwrap_or(corr);
        ti.corr = Some(pc + (corr - pc) * a03);

        self.n += 1;
        SignalFrame {
            n: self.n,
            rate: self.rate,
            time: self.time,
            duration,
            playing,
            active,
            peak_db: 20.0 * (pk as f64 + 1e-9).log10(),
            name: format!("Live · {nm}"),
            title: if !m.title.is_empty() { m.title.clone() } else if known { m.app.clone() } else { "Windows audio".into() },
            artist: m.artist.clone(),
            album: m.album.clone(),
            app: m.app.clone(),
            album_artist: m.album_artist.clone(),
            subtitle: m.subtitle.clone(),
            genres: m.genres.clone(),
            kind: m.kind.clone(),
            station: m.station.clone(),
            title_from: m.title_from.clone(),
            bands: self.bands.to_vec(),
            slow: self.slow.to_vec(),
            level,
            slow_level: self.slow_level,
            chroma: chroma.to_vec(),
            key_pc: best as u8,
            flux: self.flux,
            corr: self.corr,
            key,
            chord,
            bpm: ti.bpm,
            db: ti.db.unwrap_or(db),
            corr_s: ti.corr.unwrap_or(corr),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn tone(rate: u32, secs: f64, hz: &[f64], amp: f32) -> Vec<f32> {
        let n = (rate as f64 * secs) as usize;
        let mut v = Vec::with_capacity(n * 2);
        for i in 0..n {
            let t = i as f64 / rate as f64;
            let s = hz.iter().map(|f| (2.0 * std::f64::consts::PI * f * t).sin()).sum::<f64>() as f32 / hz.len() as f32 * amp;
            v.push(s);
            v.push(s);
        }
        v
    }
    fn media() -> MediaIn {
        MediaIn { available: true, playing: true, title: "T".into(), artist: "A".into(), duration_s: 200.0, ..Default::default() }
    }

    #[test]
    fn frames_do_not_depend_on_block_size() {
        let x = tone(48_000, 3.0, &[220.0, 277.18, 329.63], 0.4);
        let run = |chunk: usize| {
            let mut a = Analyzer::new(48_000);
            let mut out = Vec::new();
            for c in x.chunks(chunk * 2) {
                out.extend(a.push(c, &MediaIn { playing: false, ..media() }));
            }
            out
        };
        let (a, b, c) = (run(480), run(1031), run(7));
        assert_eq!(a.len(), 360);
        assert_eq!(a, b);
        assert_eq!(a, c);
    }

    #[test]
    fn a_tone_lands_in_its_band_and_pitch_class() {
        let mut a = Analyzer::new(44_100);
        let fr = a.push(&tone(44_100, 2.0, &[440.0], 0.5), &media());
        let f = fr.last().unwrap();
        let top = (0..NB).max_by(|&i, &j| f.bands[i].total_cmp(&f.bands[j])).unwrap();
        assert!((band_hz(top) / 440.0).log2().abs() < 0.15, "top band {} Hz (within one band: low bins straddle two bands, as on the page)", band_hz(top));
        let pc = (0..12).max_by(|&i, &j| f.chroma[i].total_cmp(&f.chroma[j])).unwrap();
        assert_eq!(NOTE[pc], "A");
        assert!(f.level > 0.0 && f.active && f.playing); // one tone lights few of the 64 bands, so the level is low (as on the page)
    }

    #[test]
    fn bands_at_192_khz_match_48_khz() {
        // the FFT grows with the rate, so 192 kHz reads the same bins as 48 kHz (before, the ten lowest bands collapsed)
        let run = |rate: u32| { let mut a = Analyzer::new(rate); a.push(&tone(rate, 1.0, &[55.0, 110.0, 440.0], 0.5), &media()).last().unwrap().bands.clone() };
        let (a, b) = (run(48_000), run(192_000));
        let d = a.iter().zip(&b).map(|(x, y)| (x - y).abs()).fold(0f32, f32::max);
        assert!(d < 0.03, "largest band difference {d}");
        assert!(b[0] < b[6] - 0.05, "the 40 Hz band is not the 70 Hz band");
    }

    #[test]
    fn bands_follow_the_song_not_the_volume() {
        // the same music 30 dB quieter reads the same once the reference has settled (owner, 27 Nov: a low Windows
        // volume, undone by a 33 dB boost, pinned everything at 1.0)
        let run = |amp: f32| { let mut a = Analyzer::new(48_000); a.push(&tone(48_000, 4.0, &[110.0, 220.0, 330.0], amp), &media()).last().unwrap().clone() };
        let (loud, quiet) = (run(0.9), run(0.9 * 10f32.powf(-1.5)));
        let d = loud.bands.iter().zip(&quiet.bands).map(|(x, y)| (x - y).abs()).fold(0f32, f32::max);
        assert!(d < 0.05, "largest band difference {d}");
        assert!(loud.level < 0.95, "not pinned at the top: {}", loud.level);
    }

    #[test]
    fn a_major_triad_reads_as_a_major() {
        let mut a = Analyzer::new(48_000);
        let fr = a.push(&tone(48_000, 6.0, &[220.0, 277.18, 329.63], 0.4), &media());
        let f = fr.last().unwrap();
        assert_eq!(f.chord, "A MAJOR");
        assert!(f.key.starts_with("A ") || f.key.starts_with("F# "), "key {}", f.key);
    }

    #[test]
    fn the_clock_follows_the_player_and_holds_when_paused() {
        let mut a = Analyzer::new(48_000);
        let m = MediaIn { position_s: 30.0, ..media() };
        let fr = a.push(&tone(48_000, 1.0, &[440.0], 0.3), &m);
        assert!((fr.last().unwrap().time - 31.0).abs() < 0.02);
        let paused = MediaIn { playing: false, position_s: 31.0, ..media() };
        let fr = a.push(&vec![0.0; 48_000 * 2 * 2], &paused);
        assert!(!fr.last().unwrap().playing, "silent and paused");
        assert!((fr.last().unwrap().time - fr[fr.len() * 7 / 8].time).abs() < 1e-9, "clock held");
    }

    #[test]
    fn tempo_reads_on_a_stream_joined_late() {
        // a 60 Hz kick every 0.5 s (120 BPM), heard first 1649 s into the stream (a UMP radio stream read tempo 0 before)
        let rate = 48_000u32;
        let x: Vec<f32> = (0..rate as usize * 12).flat_map(|i| { let t = i as f32 / rate as f32;
            let p = t % 0.5;
            let s = if p < 0.12 { (2.0 * std::f32::consts::PI * 60.0 * t).sin() * (-p * 30.0).exp() * 0.8 } else { 0.0 }; [s, s] }).collect();
        for start in [0.0, 1649.0] {
            let mut a = Analyzer::new(rate);
            let fr = a.push(&x, &MediaIn { position_s: start, duration_s: 1720.0, ..media() });
            let bpm = fr.last().unwrap().bpm;
            assert!((bpm - 120.0).abs() < 3.0, "start {start}: tempo {bpm}");
        }
    }
}
