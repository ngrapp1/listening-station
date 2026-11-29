//! App core: ties the registry, the parameter store and the engine together,
//! executes commands from every control surface (Tauri, panel, HTTP), and
//! publishes events to the face and to panel clients.

use crate::engine::{Engine, MediaState, SourceRequest, SynthSpec, Transport};
use crate::registry::Registry;
use crate::store::{ParamStore, Values};
use crate::testsignals;
use serde::Serialize;
use base64::Engine as _;
use serde_json::{json, Value};
use std::collections::VecDeque;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tokio::sync::{broadcast, watch};

pub const FACES: &[&str] = &["debug", "cover", "cover3d"];
const DEFAULT_FACE: &str = "debug";
const STORE_FLUSH: Duration = Duration::from_millis(500);
const ACK_HISTORY: usize = 256;

#[derive(Debug, Clone, Serialize)]
pub struct FrameMsg {
    pub seq: u64,
    pub clock_s: f64,
    pub level: crate::engine::level::LevelReading,
    pub position_s: f64,
    pub playing: bool,
    /// Recent stereo samples for the scope, interleaved L, R.
    pub scope: Vec<f32>,
}

#[derive(Debug, Clone, Serialize)]
#[serde(tag = "type", rename_all = "lowercase")]
pub enum OutEvent {
    Frame(FrameMsg),
    Media { media: MediaState },
    Params { seq: u64, values: Values },
    State { state: Box<Value> },
    /// Ask the face for its rendered frame (reference frames when the screen
    /// cannot be captured, e.g. the TV is off). It replies with `frame_png`.
    Capture { name: String },
    /// The Surface Dial, as gestures (dial.rs `Gesture`): `turn` and `press_turn` (degrees, clockwise positive), `click`,
    /// `double`, `long`; and `volume` when a turn changed the Windows volume (`value`, 0..1). `captured`: the settings
    /// sheet holds the Dial.
    Dial { event: &'static str, degrees: f64, value: f64, captured: bool },
    /// The room's smart lamps (see lights.rs): every lamp's state, sent whenever any of them changes.
    Lights { lamps: Value },
}

#[derive(Debug, Clone, Default, Serialize)]
pub struct FaceStats {
    pub fps: f64,
    pub frame_ms_p50: f64,
    pub frame_ms_p999: f64,
    pub dropped: u64,
    pub frames: u64,
    pub renderer: String,
    pub output: String,
    pub width: u32,
    pub height: u32,
    /// GPU time of the per-frame passes (timestamp queries), when available.
    pub gpu_ms_p50: Option<f64>,
    pub gpu_ms_max: Option<f64>,
    /// Face-specific measurements (platter clock and revolutions, ...).
    pub face: Option<Value>,
}

#[derive(Debug, Clone, Default, Serialize)]
pub struct ApplyLatency {
    pub seq: u64,
    /// Server set → face reports the first frame rendered with it.
    pub ms: f64,
    /// Display frames between the face receiving the change and drawing it.
    pub frames: u64,
}

pub type ScreenshotFn = Box<dyn Fn(&Path, &str) -> Result<(), String> + Send + Sync>;
pub type OverlayFn = Box<dyn Fn(&Value) -> Result<(), String> + Send + Sync>;
pub type SinkFn = Box<dyn Fn(&OutEvent) + Send + Sync>;

pub struct AppCore {
    pub reg: Arc<Registry>,
    pub store: Mutex<ParamStore>,
    pub engine: Engine,
    pub dir: PathBuf,
    pub bus: broadcast::Sender<OutEvent>,
    pub lan: watch::Sender<bool>,
    sink: Mutex<Option<SinkFn>>,
    screenshot: Mutex<Option<ScreenshotFn>>,
    overlay: Mutex<Option<OverlayFn>>,
    /// Reopens the reader's page with an extra query (`reader_query`, e.g. measure&frames=states.jsonl).
    reader_nav: Mutex<Option<OverlayFn>>,
    /// A reader holds the Surface Dial (its settings are open): a click goes to it, not to play and pause.
    dial_captured: std::sync::atomic::AtomicBool,
    /// The face has its song's cover and is fading in (`face_ready`); Station shows its window then (owner, 28 Nov: the
    /// window used to appear on a browser error page, then a test cover, then a grey record).
    pub face_ready: std::sync::atomic::AtomicBool,
    /// In-place updates (lib.rs): `check` returns the newer version or null; `install` downloads, verifies, installs and restarts.
    pub updater: Mutex<Option<Box<dyn Fn(bool) -> Result<Value, String> + Send + Sync>>>,
    /// An update being installed: per mille downloaded (1000 = installing), or -1 for none; the settings show it.
    pub update_pm: std::sync::atomic::AtomicI64,
    param_seq: AtomicU64,
    pending: Mutex<VecDeque<(u64, Instant)>>,
    latency: Mutex<Option<ApplyLatency>>,
    stats: Mutex<FaceStats>,
    last_ab_ms: Mutex<Option<f64>>,
    pub lan_url: Mutex<Option<String>>,
    pub started: Instant,
    last_frame: Mutex<Option<FrameMsg>>,
}

fn now_name() -> String {
    let t = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
    format!("{t}")
}

fn list_files(dir: &Path, ext: &str) -> Vec<String> {
    let mut v: Vec<String> = std::fs::read_dir(dir)
        .map(|rd| {
            rd.flatten()
                .map(|e| e.path())
                .filter(|p| p.extension().and_then(|x| x.to_str()) == Some(ext))
                .filter_map(|p| p.file_stem().and_then(|s| s.to_str()).map(String::from))
                .collect()
        })
        .unwrap_or_default();
    v.sort();
    v
}

fn safe_file_name(s: &str) -> Option<String> {
    crate::store::sanitize_name(s).map(|n| n.replace(' ', "_"))
}

impl AppCore {
    pub fn new(dir: &Path, initial: Option<SourceRequest>) -> Arc<AppCore> {
        let reg = Arc::new(Registry::load().expect("registry/params.toml is invalid"));
        let store = ParamStore::open(reg.clone(), dir, DEFAULT_FACE);
        let captures = dir.join("captures");
        if let Err(e) = testsignals::ensure_test_captures(&captures) {
            log::warn!("could not write test captures: {e}");
        }
        let engine = Engine::start(
            initial.unwrap_or(SourceRequest::Live),
            store.f64("engine.level_window_ms"),
            store.f64("engine.metadata_poll_ms"),
            store.bool("engine.volume_compensation"),
        );
        engine.set_scope_lowpass(store.f64("engine.scope_lowpass_hz"));
        engine.keep_evening(dir, store.f64("engine.evening_gap_h"));
        let lan_on = store.bool("system.lan_panel");
        let (bus, _) = broadcast::channel(1024);
        let (lan, _) = watch::channel(lan_on);
        let core = Arc::new(AppCore {
            reg,
            store: Mutex::new(store),
            engine,
            dir: dir.to_path_buf(),
            bus,
            lan,
            sink: Mutex::new(None),
            screenshot: Mutex::new(None),
            overlay: Mutex::new(None),
            reader_nav: Mutex::new(None),
            dial_captured: std::sync::atomic::AtomicBool::new(false),
            face_ready: std::sync::atomic::AtomicBool::new(false),
            updater: Mutex::new(None),
            update_pm: std::sync::atomic::AtomicI64::new(-1),
            param_seq: AtomicU64::new(0),
            pending: Mutex::new(VecDeque::new()),
            latency: Mutex::new(None),
            stats: Mutex::new(FaceStats::default()),
            last_ab_ms: Mutex::new(None),
            lan_url: Mutex::new(None),
            started: Instant::now(),
            last_frame: Mutex::new(None),
        });
        core.spawn_loops();
        core
    }

    pub fn set_sink(&self, f: SinkFn) {
        *self.sink.lock().unwrap() = Some(f);
    }

    pub fn set_reader_nav(&self, f: OverlayFn) {
        *self.reader_nav.lock().unwrap() = Some(f);
    }

    pub fn set_overlay(&self, f: OverlayFn) {
        *self.overlay.lock().unwrap() = Some(f);
    }

    pub fn set_screenshot(&self, f: ScreenshotFn) {
        *self.screenshot.lock().unwrap() = Some(f);
    }

    pub fn publish(&self, ev: OutEvent) {
        if let Some(s) = self.sink.lock().unwrap().as_ref() {
            s(&ev);
        }
        let _ = self.bus.send(ev);
    }

    fn spawn_loops(self: &Arc<Self>) {
        // Analysis frames at the configured rate, plus media/state changes.
        let c = self.clone();
        std::thread::Builder::new()
            .name("ls-frames".into())
            .spawn(move || {
                let mut seq = 0u64;
                let mut last_media = u64::MAX;
                let mut last_status = 0u64;
                let mut next = Instant::now();
                loop {
                    let hz = c.store.lock().unwrap().f64("engine.frame_rate_hz").max(1.0);
                    next += Duration::from_secs_f64(1.0 / hz);
                    let now = Instant::now();
                    if next > now {
                        std::thread::sleep(next - now);
                    } else if now - next > Duration::from_millis(250) {
                        next = now;
                    }
                    let (scope_ms, scope_points) = {
                        let st = c.store.lock().unwrap();
                        (st.f64("engine.scope_ms"), st.f64("engine.scope_points") as usize)
                    };
                    let snap = c.engine.snapshot(scope_ms, scope_points);
                    seq += 1;
                    let fm = FrameMsg { seq, clock_s: snap.clock_s, level: snap.level, position_s: snap.position_s, playing: snap.playing, scope: snap.scope };
                    *c.last_frame.lock().unwrap() = Some(fm.clone());
                    c.publish(OutEvent::Frame(fm));
                    if snap.media_seq != last_media {
                        last_media = snap.media_seq;
                        c.publish(OutEvent::Media { media: c.engine.media().0 });
                    }
                    if snap.status_seq != last_status {
                        last_status = snap.status_seq;
                        c.publish_state();
                    }
                }
            })
            .expect("spawn frame loop");

        // Persist working values.
        let c = self.clone();
        std::thread::Builder::new()
            .name("ls-store".into())
            .spawn(move || loop {
                std::thread::sleep(STORE_FLUSH);
                if let Err(e) = c.store.lock().unwrap().flush() {
                    log::warn!("state flush failed: {e}");
                }
            })
            .expect("spawn store loop");
    }

    // ------------------------------------------------------------- state

    pub fn bootstrap(&self) -> Value {
        let st = self.store.lock().unwrap();
        json!({
            "registry": &*self.reg,
            "values": st.values(),
            "face": st.face,
            "faces": FACES,
            "media": self.engine.media().0,
            "lights": crate::lights::state(),
            "state": self.state_value_locked(&st),
        })
    }

    pub fn state_value(&self) -> Value {
        let st = self.store.lock().unwrap();
        self.state_value_locked(&st)
    }

    fn state_value_locked(&self, st: &ParamStore) -> Value {
        let scopes: serde_json::Map<String, Value> = st
            .scopes
            .iter()
            .map(|(k, s)| (k.clone(), json!({ "presets": st.preset_names(k), "state": s })))
            .collect();
        let (media, changed_ago) = self.engine.media();
        json!({
            "update_pm": self.update_pm.load(Ordering::Relaxed),
            "face": st.face,
            "faces": FACES,
            "scopes": scopes,
            "engine": self.engine.status(),
            "media": { "title": media.title, "artist": media.artist, "album": media.album, "app": media.app,
                        "playing": media.playing, "available": media.available, "changed_ago_s": changed_ago,
                        "album_artist": media.album_artist, "subtitle": media.subtitle, "genres": media.genres, "track_number": media.track_number,
                        "kind": media.kind, "station": media.station, "title_from": media.title_from },
            "level": self.last_frame.lock().unwrap().as_ref().map(|f| f.level),
            "captures": list_files(&self.dir.join("captures"), "lscap"),
            "frames": list_files(&self.dir.join("frames"), "png"),
            "lan": { "enabled": st.bool("system.lan_panel"), "url": self.lan_url.lock().unwrap().clone() },
            "latency": self.latency.lock().unwrap().clone(),
            "ab_ms": *self.last_ab_ms.lock().unwrap(),
            "face_stats": self.stats.lock().unwrap().clone(),
            "data_dir": self.dir.display().to_string(),
            "uptime_s": self.started.elapsed().as_secs_f64(),
        })
    }

    pub fn publish_state(&self) {
        let v = self.state_value();
        self.publish(OutEvent::State { state: Box::new(v) });
    }

    fn publish_params(&self, values: Values) {
        if values.is_empty() {
            return;
        }
        let seq = self.param_seq.fetch_add(1, Ordering::SeqCst) + 1;
        {
            let mut p = self.pending.lock().unwrap();
            p.push_back((seq, Instant::now()));
            while p.len() > ACK_HISTORY {
                p.pop_front();
            }
        }
        // Engine-side params take effect here.
        if let Some(v) = values.get("engine.level_window_ms").and_then(|v| v.as_f64()) {
            self.engine.set_window_ms(v);
        }
        if let Some(v) = values.get("engine.volume_compensation").and_then(|v| v.as_bool()) {
            self.engine.set_volume_compensation(v);
        }
        if let Some(v) = values.get("engine.scope_lowpass_hz").and_then(|v| v.as_f64()) {
            self.engine.set_scope_lowpass(v);
        }
        if let Some(v) = values.get("system.lan_panel").and_then(|v| v.as_bool()) {
            let _ = self.lan.send(v);
        }
        self.publish(OutEvent::Params { seq, values });
    }

    // ---------------------------------------------------------- commands

    /// Execute one command. Shapes: {"cmd": "...", ...}.
    /// Listen to the Surface Dial (works with Station unfocused) and act on its gestures (docs/dial-plan.md). With the
    /// settings sheet closed: turn sets the Windows volume in 1 dB steps (`system.dial_volume_db_per_turn`, a tick
    /// each and a firm tick at either end of the device's range), click plays or pauses (`system.dial_click_plays`), double click goes to the next track.
    /// Every gesture also goes to the face, which opens the sheet on a long press and runs the sheet while it holds the
    /// Dial (`dial_capture`); there clicks are not held back for a double click.
    #[cfg(windows)]
    pub fn start_dial(self: &Arc<Self>, hwnd: Option<isize>) {
        use crate::dial::{haptic, Gesture, Gestures, FIRM, TICK};
        let t0 = std::time::Instant::now();
        let st = Arc::new(Mutex::new((Gestures::default(), 0.0f64)));   // gestures, turn not yet spent on volume (degrees)
        // the volume is set on its own thread (COM); turns arriving while it works are added up
        let (vtx, vrx) = std::sync::mpsc::channel::<f32>();
        { let core = self.clone();
          std::thread::spawn(move || {
            unsafe { let _ = windows::Win32::System::Com::CoInitializeEx(None, windows::Win32::System::Com::COINIT_MULTITHREADED); }
            while let Ok(mut d) = vrx.recv() { while let Ok(x) = vrx.try_recv() { d += x; }
                if let Some((a, b, lo, hi)) = crate::engine::nudge_volume_db(d) {
                    if core.store.lock().unwrap().bool("system.dial_haptics") { haptic(if a != b && (b <= lo || b >= hi) { FIRM } else if a != b { TICK } else if d != 0.0 { FIRM } else { 0 }); }
                    let _ = core.bus.send(OutEvent::Dial { event: "volume", degrees: 0.0, value: ((b - lo) / (hi - lo).max(1.0)) as f64, captured: false });
                } } }); }
        let act = { let core = self.clone(); let st = st.clone(); move |gs: Vec<Gesture>| {
            if gs.is_empty() { return; }
            let captured = core.dial_captured.load(Ordering::Relaxed);
            let (plays, per_turn, buzz) = { let s = core.store.lock().unwrap(); (s.bool("system.dial_click_plays"), s.f64("system.dial_volume_db_per_turn").max(1.0), s.bool("system.dial_haptics")) };
            for g in gs {
                let (event, deg) = match g { Gesture::Turn(d) => ("turn", d), Gesture::PressTurn(d) => ("press_turn", d), Gesture::Click => ("click", 0.0), Gesture::Double => ("double", 0.0), Gesture::Long => ("long", 0.0) };
                let _ = core.bus.send(OutEvent::Dial { event, degrees: deg, value: 0.0, captured });
                if buzz && g == Gesture::Long { haptic(TICK); }
                if captured { continue; }
                match g {
                    Gesture::Turn(d) => { let step = 360.0 / per_turn; let mut s = st.lock().unwrap(); s.1 += d;
                        let n = (s.1 / step).trunc(); if n != 0.0 { s.1 -= n * step; let _ = vtx.send(n as f32); } }
                    Gesture::Click if plays => { let _ = core.engine.transport(Transport::Toggle); }
                    Gesture::Double => { let _ = core.engine.transport(Transport::Next); if buzz { haptic(TICK); } }
                    _ => {}
                }
            }
        } };
        let act = Arc::new(act);
        { let act = act.clone(); let st = st.clone();
          std::thread::spawn(move || loop { std::thread::sleep(std::time::Duration::from_millis(10));
            let gs = st.lock().unwrap().0.poll(t0.elapsed().as_secs_f64()); act(gs); }); }
        // Station's window owns the Dial (degrees); raw input only if Windows refuses that (counts, and only in front)
        let feed = { let core = self.clone(); move |e, owned: bool| {
            let deg = if owned { 1.0 } else { 360.0 / core.store.lock().unwrap().f64("system.dial_counts_per_turn").max(1.0) };
            let instant = core.dial_captured.load(Ordering::Relaxed);
            let (ds, ls) = { let s = core.store.lock().unwrap(); (s.f64("system.dial_double_s"), s.f64("system.dial_long_s")) };
            let mut g = st.lock().unwrap();
            if ds > 0.0 { g.0.double_s = ds; } if ls > 0.0 { g.0.long_s = ls; }
            let gs = g.0.feed(e, deg, t0.elapsed().as_secs_f64(), instant); drop(g);
            act(gs);
        } };
        let feed = Arc::new(feed);
        let f = feed.clone();
        match hwnd.map(|h| crate::dial::own_window(h, move |e| f(e, true))) {
            Some(Ok(())) => log::info!("dial: owned by Station's window (Windows' wheel menu and tools hidden while Station is in front)"),
            r => {
                if let Some(Err(e)) = r { log::warn!("dial: could not own it for the window ({e}); raw input instead"); }
                if let Err(e) = crate::dial::listen(move |e| feed(e, false)) { log::warn!("Surface Dial not available: {e}"); }
            }
        }
    }

    pub fn command(&self, c: &Value) -> Result<Value, String> {
        let cmd = c.get("cmd").and_then(|v| v.as_str()).ok_or("missing cmd")?;
        let s = |k: &str| c.get(k).and_then(|v| v.as_str()).map(str::to_string);
        let need = |k: &str| s(k).ok_or(format!("{cmd}: missing {k}"));
        let face_scope = || self.store.lock().unwrap().face.clone();
        let scope = || s("scope").unwrap_or_else(face_scope);
        match cmd {
            "lights" => crate::lights::command(c),
            "set" => {
                let id = need("id")?;
                let v = c.get("value").ok_or("set: missing value")?;
                let (nv, changed) = {
                    let mut st = self.store.lock().unwrap();
                    let mut changed = st.set_with_tiers(&id, v).ok_or(format!("set: bad id or value for {id}"))?;
                    let nv = st.values().get(&id).cloned().unwrap_or_default();
                    // Always published, changed or not (the face acknowledges each set).
                    changed.entry(id.clone()).or_insert_with(|| nv.clone());
                    (nv, changed)
                };
                self.publish_params(changed);
                self.publish_state();
                Ok(nv)
            }
            "set_many" => {
                let vals: Values = serde_json::from_value(c.get("values").cloned().unwrap_or_default()).map_err(|e| e.to_string())?;
                let ch = self.store.lock().unwrap().apply(&vals);
                let n = ch.len();
                self.publish_params(ch);
                self.publish_state();
                Ok(json!({ "changed": n }))
            }
            "preset_save" => {
                let n = self.store.lock().unwrap().save_preset(&scope(), &need("name")?)?;
                self.publish_state();
                Ok(json!(n))
            }
            "preset_load" => {
                let t = Instant::now();
                let ch = self.store.lock().unwrap().load_preset(&scope(), &need("name")?)?;
                self.publish_params(ch);
                self.publish_state();
                Ok(json!({ "ms": t.elapsed().as_secs_f64() * 1e3 }))
            }
            "preset_delete" => {
                self.store.lock().unwrap().delete_preset(&scope(), &need("name")?)?;
                self.publish_state();
                Ok(Value::Null)
            }
            "preset_default" => {
                self.store.lock().unwrap().set_default(&scope(), &need("name")?)?;
                self.publish_state();
                Ok(Value::Null)
            }
            "preset_reload" => {
                self.store.lock().unwrap().reload_presets();
                self.publish_state();
                Ok(Value::Null)
            }
            "ab_assign" => {
                let slot = c.get("slot").and_then(|v| v.as_u64()).ok_or("ab_assign: missing slot")? as usize;
                self.store.lock().unwrap().ab_assign(&scope(), slot, &need("name")?)?;
                self.publish_state();
                Ok(Value::Null)
            }
            "ab_toggle" => {
                let t = Instant::now();
                let ch = self.store.lock().unwrap().ab_toggle(&scope())?;
                self.publish_params(ch);
                let ms = t.elapsed().as_secs_f64() * 1e3;
                *self.last_ab_ms.lock().unwrap() = Some(ms);
                self.publish_state();
                Ok(json!({ "ms": ms }))
            }
            "face" => {
                let name = need("name")?;
                let mut st = self.store.lock().unwrap();
                let next = if name == "next" {
                    let i = FACES.iter().position(|f| *f == st.face).map_or(0, |i| (i + 1) % FACES.len());
                    FACES[i].to_string()
                } else if FACES.contains(&name.as_str()) {
                    name
                } else {
                    return Err(format!("unknown face {name}; available: {}", FACES.join(", ")));
                };
                st.set_face(&next);
                drop(st);
                self.publish_state();
                Ok(json!(next))
            }
            "play" | "pause" | "toggle" | "next" | "previous" => {
                let t: Transport = serde_json::from_value(json!(cmd)).unwrap();
                self.engine.transport(t)?;
                Ok(Value::Null)
            }
            "label_size" => {
                // The Cover face (Phase 1) owns this parameter.
                let v = c.get("value").cloned().ok_or("label_size: missing value")?;
                self.command(&json!({ "cmd": "set", "id": "cover.label_size", "value": v }))
                    .map_err(|_| "label_size needs the Cover face (Phase 1)".to_string())
            }
            "dim" | "wake" => Err(format!("{cmd}: idle dimming arrives in Phase 4")),
            "source" => {
                let kind = need("kind")?;
                let req = match kind.as_str() {
                    "live" => SourceRequest::Live,
                    "replay" => {
                        let name = safe_file_name(&need("name")?).ok_or("bad capture name")?;
                        let p = self.dir.join("captures").join(format!("{name}.lscap"));
                        if !p.exists() {
                            return Err(format!("no capture {name}"));
                        }
                        SourceRequest::Replay(p)
                    }
                    "synthetic" => {
                        let d = SynthSpec::default();
                        SourceRequest::Synthetic(SynthSpec {
                            freq_hz: c.get("freq_hz").and_then(|v| v.as_f64()).unwrap_or(d.freq_hz),
                            dbfs: c.get("dbfs").and_then(|v| v.as_f64()).unwrap_or(d.dbfs),
                            rate: c.get("rate").and_then(|v| v.as_u64()).map(|r| r as u32).unwrap_or(d.rate),
                        })
                    }
                    k => return Err(format!("unknown source kind {k}")),
                };
                self.engine.set_source(req);
                Ok(Value::Null)
            }
            "capture" => {
                if self.engine.status().recording.is_some() {
                    return Err("already recording".into());
                }
                let secs = c.get("seconds").and_then(|v| v.as_f64()).unwrap_or_else(|| self.store.lock().unwrap().f64("engine.capture_seconds"));
                let name = s("name").and_then(|n| safe_file_name(&n)).unwrap_or_else(|| format!("capture-{}", now_name()));
                let path = self.dir.join("captures").join(format!("{name}.lscap"));
                self.engine.record(secs, path, name.clone());
                Ok(json!(name))
            }
            "screenshot" => {
                let name = format!("frame-{}", now_name());
                let path = self.dir.join("frames").join(format!("{name}.png"));
                // The screen as shown; or, on request or when the screen cannot be
                // read (display off), the face's own rendered frame, written shortly.
                let screen = if c.get("source").and_then(|v| v.as_str()) == Some("face") {
                    Err("face capture requested".to_string())
                } else {
                    let meta = self.reference_meta();
                    let g = self.screenshot.lock().unwrap();
                    let f = g.as_ref().ok_or("screenshots need the app window")?;
                    f(&path, &meta)
                };
                if let Err(e) = screen {
                    self.publish(OutEvent::Capture { name: name.clone() });
                    return Ok(json!({ "name": name, "path": path.display().to_string(), "via": "face", "screen": e }));
                }
                self.publish_state();
                Ok(json!({ "name": name, "path": path.display().to_string(), "via": "screen" }))
            }
            "frame_png" => {
                let name = safe_file_name(&need("name")?).ok_or("bad frame name")?;
                let b64 = need("png")?;
                let bytes = base64::engine::general_purpose::STANDARD.decode(b64.as_bytes()).map_err(|e| e.to_string())?;
                let (rgba, w, h) = crate::refframe::decode_rgba8(&bytes)?;
                let path = self.dir.join("frames").join(format!("{name}.png"));
                crate::refframe::write_png_with_meta(&path, &rgba, w, h, &self.reference_meta())?;
                self.publish_state();
                Ok(json!({ "path": path.display().to_string() }))
            }
            "restore_frame" => {
                let name = safe_file_name(&need("name")?).ok_or("bad frame name")?;
                let path = self.dir.join("frames").join(format!("{name}.png"));
                let meta = crate::refframe::read_meta(&path)?;
                let v: Value = serde_json::from_str(&meta).map_err(|e| e.to_string())?;
                let vals: Values = serde_json::from_value(v.get("values").cloned().unwrap_or_default()).map_err(|e| e.to_string())?;
                let ch = self.store.lock().unwrap().apply(&vals);
                if let Some(f) = v.get("face").and_then(|f| f.as_str()) {
                    self.store.lock().unwrap().set_face(f);
                }
                let n = ch.len();
                self.publish_params(ch);
                self.publish_state();
                Ok(json!({ "changed": n }))
            }
            "ack" => {
                let seq = c.get("seq").and_then(|v| v.as_u64()).ok_or("ack: missing seq")?;
                let frames = c.get("frames").and_then(|v| v.as_u64()).unwrap_or(0);
                let t = self.pending.lock().unwrap().iter().find(|(s, _)| *s == seq).map(|(_, t)| *t);
                if let Some(t) = t {
                    let ms = t.elapsed().as_secs_f64() * 1e3;
                    log::debug!("param seq {seq} applied in {ms:.2} ms ({frames} frames)");
                    *self.latency.lock().unwrap() = Some(ApplyLatency { seq, ms, frames });
                }
                Ok(Value::Null)
            }
            "stats" => {
                let st: FaceStats = FaceStats {
                    fps: c.get("fps").and_then(|v| v.as_f64()).unwrap_or(0.0),
                    frame_ms_p50: c.get("p50").and_then(|v| v.as_f64()).unwrap_or(0.0),
                    frame_ms_p999: c.get("p999").and_then(|v| v.as_f64()).unwrap_or(0.0),
                    dropped: c.get("dropped").and_then(|v| v.as_u64()).unwrap_or(0),
                    frames: c.get("frames").and_then(|v| v.as_u64()).unwrap_or(0),
                    renderer: s("renderer").unwrap_or_default(),
                    output: s("output").unwrap_or_default(),
                    width: c.get("width").and_then(|v| v.as_u64()).unwrap_or(0) as u32,
                    height: c.get("height").and_then(|v| v.as_u64()).unwrap_or(0) as u32,
                    gpu_ms_p50: c.get("gpu_p50").and_then(|v| v.as_f64()),
                    gpu_ms_max: c.get("gpu_max").and_then(|v| v.as_f64()),
                    face: c.get("face").cloned(),
                };
                *self.stats.lock().unwrap() = st;
                self.publish_state();
                Ok(Value::Null)
            }
            "level" => {
                // For scripts: the most recent analysis frame (reading the meter
                // here would steal the peak from the face).
                let f = self.last_frame.lock().unwrap().clone();
                Ok(json!({ "frame": f, "status": self.engine.status() }))
            }
            // The settings sheet over the player's window (the shell owns the window).
            "overlay" => {
                let g = self.overlay.lock().unwrap();
                g.as_ref().ok_or("overlay: not available")?(c)?;
                Ok(Value::Null)
            }
            "log" => {
                // a reader reports something worth keeping in Station's log (e.g. the room camera's state)
                log::info!("reader: {}", c.get("msg").and_then(|v| v.as_str()).unwrap_or(""));
                Ok(Value::Null)
            }
            "spotify_crossfade" => {
                // Spotify's own crossfade, from its prefs file (the setup wizard fills Station's setting from it): written
                // only once changed, as audio.crossfade_v2=true and audio.crossfade.time_v2=<ms>
                let p = std::env::var_os("APPDATA").map(|a| PathBuf::from(a).join("Spotify").join("prefs"));
                let txt = p.and_then(|p| std::fs::read_to_string(p).ok());
                let Some(t) = txt else { return Ok(json!({ "found": false })) };
                let get = |k: &str| t.lines().find_map(|l| l.strip_prefix(k).and_then(|v| v.strip_prefix('=')).map(|v| v.trim().to_string()));
                let on = get("audio.crossfade_v2").map(|v| v == "true").unwrap_or(false);
                let ms = get("audio.crossfade.time_v2").and_then(|v| v.parse::<f64>().ok()).unwrap_or(5000.0);
                Ok(json!({ "found": true, "seconds": if on { (ms / 1000.0).round() } else { 0.0 } }))
            }
            "update_check" => {
                let g = self.updater.lock().unwrap();
                g.as_ref().ok_or("updates are not available in this build")?(false)
            }
            // installing: answered at once, the download and install run on (the settings show the progress from the
            // state's update_pm); a second click while one runs does nothing (owner, 29 Nov: it looked stuck)
            "update_install" => {
                if self.update_pm.load(Ordering::Relaxed) >= 0 { return Ok(json!({ "installing": true })); }
                self.update_pm.store(0, Ordering::Relaxed);
                Ok(json!({ "installing": true }))
            }
            "face_ready" => {
                self.face_ready.store(true, Ordering::Relaxed);
                Ok(Value::Null)
            }
            "dial_tick" => {
                // a reader's own Dial feedback (the settings sheet steps): "tick" or "firm" (the end of a range)
                if self.store.lock().unwrap().bool("system.dial_haptics") {
                    crate::dial::haptic(if c.get("kind").and_then(|v| v.as_str()) == Some("firm") { crate::dial::FIRM } else { crate::dial::TICK });
                }
                Ok(Value::Null)
            }
            "dial_capture" => {
                let on = c.get("on").and_then(|v| v.as_bool()).unwrap_or(false);
                self.dial_captured.store(on, Ordering::Relaxed);
                Ok(json!(on))
            }
            "reader_query" => {
                let g = self.reader_nav.lock().unwrap();
                g.as_ref().ok_or("reader_query: no reader window")?(c)?;
                Ok(Value::Null)
            }
            "state" => Ok(self.state_value()),
            "bootstrap" => Ok(self.bootstrap()),
            other => Err(format!("unknown command {other}")),
        }
    }

    fn reference_meta(&self) -> String {
        let st = self.store.lock().unwrap();
        let (m, _) = self.engine.media();
        json!({
            "app": "listening-station",
            "face": st.face,
            "values": st.look_snapshot(),
            "presets": st.scopes,
            "media": { "title": m.title, "artist": m.artist, "album": m.album },
            "source": self.engine.status().source_label,
        })
        .to_string()
    }
}
