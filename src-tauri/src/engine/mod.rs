//! The engine (PLAN.md §2): audio capture, metadata, DSP, capture/replay.
//!
//! One audio thread owns the active PCM source (live loopback, a replayed
//! capture, or a synthetic test signal), feeds the level meter and the
//! recorder, and advances the audio clock. A media thread (Windows) polls the
//! system media session for metadata and executes transport commands. Faces
//! never talk to either thread directly: the app core samples `snapshot()` at
//! the analysis frame rate and broadcasts frames.

pub mod capture;
pub mod level;
pub mod evening;
pub mod signals;
pub mod sources;
#[cfg(windows)]
mod win;
#[cfg(windows)]
pub use win::nudge_volume_db;

use capture::{Capture, Recorder};
use level::{LevelMeter, LevelReading};
use serde::{Deserialize, Serialize};
use sources::PcmSource;
use std::path::PathBuf;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::mpsc::{self, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

/// Longest RMS window the meter ring is sized for (matches the registry max).
const MAX_WINDOW_MS: f64 = 3000.0;
/// Recent stereo frames kept for the scope (enough for 40 ms at 96 kHz).
const SCOPE_KEEP: usize = 4096;
/// How long to wait before retrying a live device that failed to open.
const LIVE_RETRY: Duration = Duration::from_millis(1500);

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct Artwork {
    pub mime: String,
    pub b64: String,
    pub hash: u64,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct MediaState {
    pub available: bool,
    pub app: String,
    pub title: String,
    pub artist: String,
    pub album: String,
    pub duration_s: f64,
    /// Position at the moment the state was read.
    pub position_s: f64,
    pub playing: bool,
    pub artwork: Option<Artwork>,
    /// Everything else the player publishes (owner, 27 Nov: "whatever information is available, wire it in").
    #[serde(default)]
    pub album_artist: String,
    #[serde(default)]
    pub subtitle: String,
    #[serde(default)]
    pub genres: Vec<String>,
    #[serde(default)]
    pub track_number: u32,
    /// What the player says it is playing: "music", "video", "image" or "unknown".
    #[serde(default)]
    pub kind: String,
    /// A radio station or stream name, when the playing track's title came from elsewhere (see `title_from`).
    #[serde(default)]
    pub station: String,
    /// Where title and artist came from: "session" (Windows media controls) or "window" (the player's window title,
    /// for players such as UMP playing radio, which give the media controls only the station's name).
    #[serde(default)]
    pub title_from: String,
}

impl MediaState {
    pub fn same_track(&self, o: &MediaState) -> bool {
        self.app == o.app && self.title == o.title && self.artist == o.artist && self.album == o.album
    }
}

/// What the signal path looks like right now (PLAN.md §2 "Signal path").
#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct SignalFormat {
    pub device: String,
    /// Shared-mode mix rate of the render device; what loopback delivers.
    pub sample_rate: u32,
    /// Bit depth of the endpoint's shared-mode device format, when known.
    pub device_bits: Option<u16>,
    /// Channels in the device mix (captured audio is downmixed to stereo).
    pub mix_channels: u16,
    /// Device runs at 44.1 kHz, so a 44.1 kHz source is not being resampled.
    /// The source rate itself is inferred, never read.
    pub locked: bool,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct RecordingStatus {
    pub elapsed_s: f64,
    pub total_s: f64,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize, PartialEq)]
pub struct EngineStatus {
    /// "live", "replay" or "synthetic"
    pub source_kind: String,
    pub source_label: String,
    pub format: SignalFormat,
    pub error: Option<String>,
    pub recording: Option<RecordingStatus>,
    pub last_capture: Option<String>,
    /// Endpoint master volume (0..1) and mute; loopback level may depend on it.
    pub endpoint_volume: Option<f32>,
    pub endpoint_volume_db: Option<f32>,
    pub endpoint_mute: Option<bool>,
    /// Gain applied to undo the endpoint volume in loopback (PLAN.md §6).
    pub volume_compensation_db: Option<f32>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct Snapshot {
    pub clock_s: f64,
    pub level: LevelReading,
    pub position_s: f64,
    pub playing: bool,
    pub media_seq: u64,
    pub status_seq: u64,
    /// Recent stereo samples for the scope, interleaved L, R, oldest first.
    pub scope: Vec<f32>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Transport {
    Play,
    Pause,
    Toggle,
    Next,
    Previous,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct SynthSpec {
    pub freq_hz: f64,
    pub dbfs: f64,
    pub rate: u32,
}

impl Default for SynthSpec {
    fn default() -> Self {
        SynthSpec { freq_hz: 1000.0, dbfs: -18.0, rate: 44_100 }
    }
}

#[derive(Debug, Clone)]
pub enum SourceRequest {
    Live,
    Replay(PathBuf),
    Synthetic(SynthSpec),
}

enum Cmd {
    Source(SourceRequest),
    Record { seconds: f64, path: PathBuf, name: String },
    Window(f64),
    VolumeCompensation(bool),
    ScopeLowpass(f64),
}

pub(crate) struct MediaSlot {
    pub state: MediaState,
    /// When `state.position_s` was read, for extrapolation while playing.
    pub stamp: Instant,
    pub seq: u64,
    pub changed_at: Instant,
}

impl MediaSlot {
    fn new() -> Self {
        MediaSlot { state: MediaState::default(), stamp: Instant::now(), seq: 0, changed_at: Instant::now() }
    }
    pub fn update(&mut self, st: MediaState) {
        let changed = {
            let (mut a, mut b) = (self.state.clone(), st.clone());
            a.position_s = 0.0;
            b.position_s = 0.0;
            a != b
        };
        self.state = st;
        self.stamp = Instant::now();
        if changed {
            self.seq += 1;
            self.changed_at = Instant::now();
        }
    }
    fn position(&self) -> f64 {
        let p = self.state.position_s + if self.state.playing { self.stamp.elapsed().as_secs_f64() } else { 0.0 };
        if self.state.duration_s > 0.0 {
            p.min(self.state.duration_s)
        } else {
            p
        }
    }
}

pub(crate) struct Shared {
    pub meter: Mutex<LevelMeter>,
    pub status: Mutex<EngineStatus>,
    pub status_seq: AtomicU64,
    pub live_media: Mutex<MediaSlot>,
    pub replay_media: Mutex<MediaSlot>,
    pub clock_frames: AtomicU64,
    pub clock_rate: AtomicU64,
    pub scope: Mutex<std::collections::VecDeque<[f32; 2]>>,
    /// The stereo blocks the meters receive, for clients that want the samples themselves (server `/pcm`).
    pub pcm: tokio::sync::broadcast::Sender<Arc<Vec<f32>>>,
    /// Shared signals, one frame per 1/120 s of audio (server `/signals`; signals.rs).
    pub signals: tokio::sync::broadcast::Sender<Arc<signals::SignalFrame>>,
    /// The evening (evening.rs), fed from live audio only.
    pub evening: Mutex<Option<evening::Evening>>,
}

impl Shared {
    pub fn set_status(&self, f: impl FnOnce(&mut EngineStatus)) {
        let mut s = self.status.lock().unwrap();
        let before = s.clone();
        f(&mut s);
        if *s != before {
            self.status_seq.fetch_add(1, Ordering::SeqCst);
        }
    }

    fn effective_media(&self) -> std::sync::MutexGuard<'_, MediaSlot> {
        if self.status.lock().unwrap().source_kind == "live" {
            self.live_media.lock().unwrap()
        } else {
            self.replay_media.lock().unwrap()
        }
    }
}

pub struct Engine {
    shared: Arc<Shared>,
    cmd: Sender<Cmd>,
    transport: Sender<Transport>,
}

impl Engine {
    pub fn start(initial: SourceRequest, window_ms: f64, metadata_poll_ms: f64, volume_compensation: bool) -> Engine {
        let shared = Arc::new(Shared {
            meter: Mutex::new(LevelMeter::new(44_100, window_ms, MAX_WINDOW_MS)),
            status: Mutex::new(EngineStatus::default()),
            status_seq: AtomicU64::new(1),
            live_media: Mutex::new(MediaSlot::new()),
            replay_media: Mutex::new(MediaSlot::new()),
            clock_frames: AtomicU64::new(0),
            clock_rate: AtomicU64::new(44_100),
            scope: Mutex::new(std::collections::VecDeque::with_capacity(SCOPE_KEEP)),
            pcm: tokio::sync::broadcast::channel(256).0,
            signals: tokio::sync::broadcast::channel(512).0,
            evening: Mutex::new(None),
        });
        let (cmd_tx, cmd_rx) = mpsc::channel();
        let sh = shared.clone();
        std::thread::Builder::new()
            .name("ls-audio".into())
            .spawn(move || audio_thread(sh, cmd_rx, initial, window_ms, volume_compensation))
            .expect("spawn audio thread");
        let transport = spawn_media(shared.clone(), metadata_poll_ms);
        Engine { shared, cmd: cmd_tx, transport }
    }

    /// Interleaved stereo f32 blocks as the audio thread receives them.
    pub fn pcm(&self) -> tokio::sync::broadcast::Receiver<Arc<Vec<f32>>> {
        self.shared.pcm.subscribe()
    }

    /// Keep the evening in `<dir>/evening.json` (a gap of `gap_h` hours without sound starts a new one).
    pub fn keep_evening(&self, dir: &std::path::Path, gap_h: f64) {
        *self.shared.evening.lock().unwrap() = Some(evening::Evening::open(dir, gap_h));
    }

    /// The evening so far, as stored.
    pub fn evening(&self) -> Option<evening::EveningFile> {
        self.shared.evening.lock().unwrap().as_ref().map(|e| e.file.clone())
    }

    /// Shared signal frames as the analyser produces them.
    pub fn signals(&self) -> tokio::sync::broadcast::Receiver<Arc<signals::SignalFrame>> {
        self.shared.signals.subscribe()
    }

    /// Sample rate of the audio the engine is receiving.
    pub fn rate(&self) -> u32 {
        self.shared.clock_rate.load(Ordering::Relaxed) as u32
    }

    /// `scope_ms` of the most recent audio, decimated to `scope_points` pairs.
    pub fn snapshot(&self, scope_ms: f64, scope_points: usize) -> Snapshot {
        let level = self.shared.meter.lock().unwrap().read();
        let rate = self.shared.clock_rate.load(Ordering::Relaxed).max(1) as f64;
        let scope = {
            let ring = self.shared.scope.lock().unwrap();
            let n = ((scope_ms / 1000.0 * rate) as usize).clamp(1, ring.len().max(1)).min(ring.len());
            let step = (n as f64 / scope_points.max(1) as f64).max(1.0);
            let start = ring.len() - n;
            let mut out = Vec::with_capacity(2 * scope_points);
            let mut i = 0.0;
            while (i as usize) < n {
                let [l, r] = ring[start + i as usize];
                out.push(l);
                out.push(r);
                i += step;
            }
            out
        };
        let media = self.shared.effective_media();
        Snapshot {
            clock_s: self.shared.clock_frames.load(Ordering::Relaxed) as f64 / rate,
            level,
            position_s: media.position(),
            playing: media.state.playing,
            media_seq: media.seq + if self.status().source_kind == "live" { 0 } else { 1 << 32 },
            status_seq: self.shared.status_seq.load(Ordering::SeqCst),
            scope,
        }
    }

    pub fn media(&self) -> (MediaState, f64) {
        let m = self.shared.effective_media();
        let mut st = m.state.clone();
        st.position_s = m.position();
        (st, m.changed_at.elapsed().as_secs_f64())
    }

    pub fn status(&self) -> EngineStatus {
        self.shared.status.lock().unwrap().clone()
    }

    pub fn set_source(&self, r: SourceRequest) {
        let _ = self.cmd.send(Cmd::Source(r));
    }

    pub fn record(&self, seconds: f64, path: PathBuf, name: String) {
        let _ = self.cmd.send(Cmd::Record { seconds, path, name });
    }

    pub fn set_window_ms(&self, ms: f64) {
        let _ = self.cmd.send(Cmd::Window(ms));
    }

    pub fn set_volume_compensation(&self, on: bool) {
        let _ = self.cmd.send(Cmd::VolumeCompensation(on));
    }

    pub fn set_scope_lowpass(&self, hz: f64) {
        let _ = self.cmd.send(Cmd::ScopeLowpass(hz));
    }

    pub fn transport(&self, t: Transport) -> Result<(), String> {
        if self.status().source_kind != "live" {
            return Err("transport only applies to the live source".into());
        }
        self.transport.send(t).map_err(|_| "no media session control on this platform".to_string())
    }
}

fn open_source(req: &SourceRequest) -> Result<Box<dyn PcmSource>, String> {
    match req {
        SourceRequest::Live => open_live(),
        SourceRequest::Replay(p) => {
            let cap = Capture::read(p)?;
            Ok(Box::new(sources::ReplaySource::new(cap, p.file_stem().and_then(|s| s.to_str()).unwrap_or("capture").to_string())))
        }
        SourceRequest::Synthetic(s) => Ok(Box::new(sources::SynthSource::new(s.clone()))),
    }
}

#[cfg(windows)]
fn open_live() -> Result<Box<dyn PcmSource>, String> {
    win::LoopbackSource::open().map(|s| Box::new(s) as Box<dyn PcmSource>)
}

#[cfg(not(windows))]
fn open_live() -> Result<Box<dyn PcmSource>, String> {
    Err("live loopback capture is only available on Windows".into())
}

#[cfg(windows)]
fn spawn_media(shared: Arc<Shared>, poll_ms: f64) -> Sender<Transport> {
    win::spawn_media(shared, poll_ms)
}

#[cfg(not(windows))]
fn spawn_media(_shared: Arc<Shared>, _poll_ms: f64) -> Sender<Transport> {
    // No media session API: the receiver is dropped, so sends fail with a clear error.
    mpsc::channel().0
}

fn kind_of(r: &SourceRequest) -> &'static str {
    match r {
        SourceRequest::Live => "live",
        SourceRequest::Replay(_) => "replay",
        SourceRequest::Synthetic(_) => "synthetic",
    }
}

fn audio_thread(sh: Arc<Shared>, rx: Receiver<Cmd>, initial: SourceRequest, mut window_ms: f64, mut volume_compensation: bool) {
    let mut req = initial;
    let mut source: Option<Box<dyn PcmSource>> = None;
    let mut next_try = Instant::now();
    let mut recorder: Option<(Recorder, PathBuf)> = None;
    let mut buf: Vec<f32> = Vec::with_capacity(48_000);
    let mut silence_stamp = Instant::now();
    let mut last_media_seq = u64::MAX;
    // Scope signal: two one-pole low-passes per channel (12 dB/octave), so
    // the stereo trace draws smooth loops instead of jitter.
    let mut scope_lp_hz = 250.0;
    let mut scope_lp = [[0f32; 2]; 2];
    let mut analyzer: Option<signals::Analyzer> = None;
    // While recording: the frames a fresh analyser gives on exactly the recorded blocks, saved beside the capture as
    // <name>.signals.jsonl, so a replay can be checked against live (scripts/signals-replay-check.mjs).
    let mut shadow: Option<(signals::Analyzer, Vec<String>)> = None;

    loop {
        while let Ok(c) = rx.try_recv() {
            match c {
                Cmd::Source(r) => {
                    req = r;
                    source = None;
                    analyzer = None; // a new stream starts a new analysis
                    next_try = Instant::now();
                }
                Cmd::Record { seconds, path, name } => {
                    let fmt = sh.status.lock().unwrap().format.clone();
                    let rate = sh.meter.lock().unwrap().rate();
                    recorder = Some((Recorder::new(name, fmt, rate, seconds), path));
                    shadow = Some((signals::Analyzer::new(rate), Vec::new()));
                    last_media_seq = u64::MAX;
                    sh.set_status(|s| s.recording = Some(RecordingStatus { elapsed_s: 0.0, total_s: seconds }));
                }
                Cmd::Window(ms) => {
                    window_ms = ms;
                    sh.meter.lock().unwrap().set_window_ms(ms);
                }
                Cmd::VolumeCompensation(on) => volume_compensation = on,
                Cmd::ScopeLowpass(hz) => scope_lp_hz = hz,
            }
        }

        if source.is_none() && Instant::now() >= next_try {
            match open_source(&req) {
                Ok(s) => {
                    let fmt = s.format();
                    {
                        let mut m = sh.meter.lock().unwrap();
                        if m.rate() != fmt.sample_rate {
                            *m = LevelMeter::new(fmt.sample_rate, window_ms, MAX_WINDOW_MS);
                        }
                    }
                    sh.clock_rate.store(fmt.sample_rate as u64, Ordering::Relaxed);
                    let label = s.label();
                    sh.set_status(|st| {
                        st.source_kind = kind_of(&req).into();
                        st.source_label = label;
                        st.format = fmt;
                        st.error = None;
                    });
                    log::info!("audio source opened: {:?}", kind_of(&req));
                    source = Some(s);
                }
                Err(e) => {
                    log::warn!("audio source failed: {e}");
                    sh.set_status(|st| {
                        st.source_kind = kind_of(&req).into();
                        st.source_label = "unavailable".into();
                        st.error = Some(e);
                    });
                    next_try = Instant::now() + LIVE_RETRY;
                }
            }
            silence_stamp = Instant::now();
        }

        buf.clear();
        match source.as_mut() {
            Some(s) => {
                // The player's state for this block is read before the block, so it describes the block's start (as the
                // live poller's does), and a replay that loops mid-block does not look like a seek.
                let block_media = s.media();
                if let Err(e) = s.read(&mut buf) {
                    log::warn!("audio source error: {e}");
                    sh.set_status(|st| st.error = Some(e));
                    source = None;
                    next_try = Instant::now() + LIVE_RETRY;
                }
                if let Some(m) = block_media {
                    sh.replay_media.lock().unwrap().update(m);
                }
                if let Some(ev) = source.as_ref().and_then(|s| s.endpoint_volume()) {
                    // Undo the endpoint volume before anything reads the samples, so
                    // meters, captures and later DSP all see the source level.
                    // ponytail: volume is re-read once a second, so a slider move
                    // mis-scales up to 1 s of audio; subscribe to
                    // IAudioEndpointVolumeCallback if that ever shows.
                    let comp = ev.compensation_db().filter(|_| volume_compensation);
                    if let Some(db) = comp {
                        let g = 10f32.powf(db / 20.0);
                        buf.iter_mut().for_each(|x| *x *= g);
                    }
                    sh.set_status(|st| {
                        st.endpoint_volume = Some(ev.scalar);
                        st.endpoint_volume_db = Some(ev.db);
                        st.endpoint_mute = Some(ev.mute);
                        st.volume_compensation_db = comp;
                    });
                }
                silence_stamp = Instant::now();
            }
            None => {
                // No source: keep the clock and meters moving with silence.
                std::thread::sleep(Duration::from_millis(10));
                let rate = sh.clock_rate.load(Ordering::Relaxed) as f64;
                let n = (silence_stamp.elapsed().as_secs_f64() * rate) as usize;
                silence_stamp = Instant::now();
                buf.resize(n * 2, 0.0);
            }
        }

        if buf.is_empty() {
            continue;
        }
        sh.meter.lock().unwrap().push(&buf);
        let mut media_in = None;
        if source.is_some() {
            // Shared signals: always computed (a 4096-point FFT 120 times a second), so every reader gets the same frames.
            let rate = sh.clock_rate.load(Ordering::Relaxed).max(1) as u32;
            if analyzer.as_ref().is_none_or(|a| a.rate() != rate) {
                analyzer = Some(signals::Analyzer::new(rate));
            }
            let m = {
                let media = sh.effective_media();
                signals::MediaIn {
                    available: media.state.available,
                    playing: media.state.playing,
                    app: media.state.app.clone(),
                    title: media.state.title.clone(),
                    artist: media.state.artist.clone(),
                    album: media.state.album.clone(),
                    duration_s: media.state.duration_s,
                    // live: the poller's last reading carried forward by wall clock; a replay: exactly the capture's
                    // timeline at this block, so the same capture always gives the same clock
                    position_s: if matches!(req, SourceRequest::Live) { media.position() } else { media.state.position_s },
                    album_artist: media.state.album_artist.clone(),
                    subtitle: media.state.subtitle.clone(),
                    genres: media.state.genres.clone(),
                    kind: media.state.kind.clone(),
                    station: media.state.station.clone(),
                    title_from: media.state.title_from.clone(),
                }
            };
            let live = matches!(req, SourceRequest::Live);
            for f in analyzer.as_mut().unwrap().push(&buf, &m) {
                if live {
                    if let Some(ev) = sh.evening.lock().unwrap().as_mut() {
                        ev.update(&f, 1.0 / signals::HOPS_PER_S);
                    }
                }
                let _ = sh.signals.send(Arc::new(f));
            }
            media_in = Some(m);
        }
        if sh.pcm.receiver_count() > 0 {
            let _ = sh.pcm.send(Arc::new(buf.clone()));
        }
        {
            let rate = sh.clock_rate.load(Ordering::Relaxed).max(1) as f64;
            let a = (1.0 - (-2.0 * std::f64::consts::PI * scope_lp_hz / rate).exp()) as f32;
            let mut ring = sh.scope.lock().unwrap();
            for f in buf.chunks_exact(2) {
                let mut out = [0f32; 2];
                for c in 0..2 {
                    scope_lp[0][c] += a * (f[c] - scope_lp[0][c]);
                    scope_lp[1][c] += a * (scope_lp[0][c] - scope_lp[1][c]);
                    out[c] = scope_lp[1][c];
                }
                if ring.len() == SCOPE_KEEP {
                    ring.pop_front();
                }
                ring.push_back(out);
            }
        }
        sh.clock_frames.fetch_add((buf.len() / 2) as u64, Ordering::Relaxed);

        if let Some((rec, _)) = recorder.as_mut() {
            let media = sh.effective_media();
            if media.seq != last_media_seq {
                last_media_seq = media.seq;
                let mut st = media.state.clone();
                // the very position the analyser used for this block, so a replay starts its clock where live did
                st.position_s = media_in.as_ref().map_or_else(|| media.position(), |m| m.position_s);
                drop(media);
                rec.media(st);
            } else {
                drop(media);
            }
            if let (Some((a, out)), Some(m)) = (shadow.as_mut(), media_in.as_ref()) {
                out.extend(a.push(&buf, m).iter().filter_map(|f| serde_json::to_string(f).ok()));
            }
            let done = rec.push(&buf);
            let (el, tot) = rec.progress();
            if done {
                let (rec, path) = recorder.take().unwrap();
                let res = rec.finish().write(&path);
                if let Some((_, lines)) = shadow.take() {
                    let _ = std::fs::write(path.with_extension("signals.jsonl"), lines.join("
"));
                }
                sh.set_status(|st| {
                    st.recording = None;
                    match &res {
                        Ok(()) => st.last_capture = Some(path.display().to_string()),
                        Err(e) => st.error = Some(format!("capture write failed: {e}")),
                    }
                });
            } else {
                // Keep status churn low: update at 10 Hz resolution.
                let el = (el * 10.0).floor() / 10.0;
                sh.set_status(|st| st.recording = Some(RecordingStatus { elapsed_s: el, total_s: tot }));
            }
        }
    }
}
