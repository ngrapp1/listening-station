pub mod core;
pub mod engine;
pub mod refframe;
pub mod registry;
pub mod server;
pub mod store;
pub mod testsignals;

use crate::core::{AppCore, OutEvent};
use engine::{SourceRequest, SynthSpec};
use serde_json::Value;
use std::path::PathBuf;
use std::sync::Arc;
use tauri::{Emitter, Manager, WebviewWindow};
use tauri_plugin_autostart::ManagerExt as _;

/// `LS_SOURCE=live|synthetic|replay:<path>` overrides the startup source
/// (development and automated checks).
pub fn source_from_env() -> Option<SourceRequest> {
    let v = std::env::var("LS_SOURCE").ok()?;
    Some(match v.as_str() {
        "live" => SourceRequest::Live,
        "synthetic" => SourceRequest::Synthetic(SynthSpec::default()),
        s if s.starts_with("replay:") => SourceRequest::Replay(PathBuf::from(&s[7..])),
        _ => return None,
    })
}

pub fn port_from_env() -> u16 {
    std::env::var("LS_PORT").ok().and_then(|p| p.parse().ok()).unwrap_or(server::DEFAULT_PORT)
}

#[tauri::command]
fn command(core: tauri::State<'_, Arc<AppCore>>, cmd: Value) -> Result<Value, String> {
    core.command(&cmd)
}

/// Borderless full screen on the chosen monitor (`system.monitor`, or the
/// largest one: the TV).
fn place_window(win: &WebviewWindow, monitor: i64, hide_cursor: bool) {
    let mons = win.available_monitors().unwrap_or_default();
    let pick = if monitor >= 0 { mons.get(monitor as usize) } else { None }
        .or_else(|| mons.iter().max_by_key(|m| m.size().width as u64 * m.size().height as u64));
    if let Some(m) = pick {
        let p = m.position();
        log::info!("placing window on {:?} {}x{} at {},{}", m.name(), m.size().width, m.size().height, p.x, p.y);
        let _ = win.set_fullscreen(false);
        // Cover the monitor even where a fullscreen request is ignored (some
        // window managers), then ask for real borderless fullscreen.
        let _ = win.set_position(*p);
        let _ = win.set_size(*m.size());
        let _ = win.set_fullscreen_on_monitor(tauri::PhysicalPosition::new(p.x as f64, p.y as f64));
    }
    let _ = win.set_cursor_visible(!hide_cursor);
}

fn sync_autostart(app: &tauri::AppHandle, want: bool) {
    // Only release builds register themselves; a dev build must never end up
    // in the Run key.
    if cfg!(debug_assertions) {
        return;
    }
    let al = app.autolaunch();
    let is = al.is_enabled().unwrap_or(false);
    let r = match (want, is) {
        (true, false) => al.enable(),
        (false, true) => al.disable(),
        _ => Ok(()),
    };
    if let Err(e) = r {
        log::warn!("autostart: {e}");
    }
}

/// Release builds have no console, and a start at login can fail before any
/// window appears, so they log to `app.log` in the data folder (the previous
/// run's log is kept as `app.prev.log`). Panics are logged too.
fn init_logging() {
    let mut b = env_logger::Builder::from_env(env_logger::Env::default().default_filter_or("info"));
    b.format_timestamp_millis();
    // Same folder as the app data dir: APPDATA + the identifier in tauri.conf.json.
    let dir = std::env::var_os("LS_DATA_DIR")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("APPDATA").map(|a| PathBuf::from(a).join("com.listeningstation.app")));
    if let (false, Some(dir)) = (cfg!(debug_assertions), dir) {
        let _ = std::fs::create_dir_all(&dir);
        let _ = std::fs::rename(dir.join("app.log"), dir.join("app.prev.log"));
        if let Ok(f) = std::fs::File::create(dir.join("app.log")) {
            b.target(env_logger::Target::Pipe(Box::new(f)));
        }
    }
    b.init();
    log::info!("start: pid {}, cwd {:?}", std::process::id(), std::env::current_dir().ok());
    let default_hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        log::error!("panic: {info}");
        default_hook(info);
    }));
}

/// Starts the bundled Godot turntable (new turntable, SPEC.md). It finds Station on port 47800 and
/// quits by itself 10 s after Station is gone (`owned=1`).
static TURNTABLE_MODE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

fn launch_turntable(root: &std::path::Path) -> Option<std::process::Child> {
    let r = root.to_string_lossy().replace('\\', "/");
    let r = r.trim_start_matches("//?/").to_string();
    let res = std::process::Command::new(root.join("godot").join("Godot.exe"))
        .arg("--path")
        .arg(root.join("bakeoff").join("godot"))
        .arg("--windowed")
        .args(["--resolution", "1920x1080", "--"])
        .args(["scene=nt", "cam=hero", "owned=1"])
        .arg(format!("root={r}/"))
        .spawn();
    match res {
        Ok(c) => {
            log::info!("turntable started: pid {} from {}", c.id(), r);
            Some(c)
        }
        Err(e) => {
            log::error!("turntable failed to start from {r}: {e}");
            None
        }
    }
}

pub fn run() {
    init_logging();
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            if TURNTABLE_MODE.load(std::sync::atomic::Ordering::Relaxed) {
                return; // the beta's Station window stays hidden (it holds the older faces)
            }
            if let Some(w) = app.get_webview_window("main") {
                let _ = w.show();
            }
        }))
        .plugin(tauri_plugin_autostart::init(tauri_plugin_autostart::MacosLauncher::LaunchAgent, None))
        .setup(|app| {
            let dir = std::env::var("LS_DATA_DIR").map(PathBuf::from).or_else(|_| app.path().app_data_dir())?;
            std::fs::create_dir_all(&dir)?;
            log::info!("data folder: {}", dir.display());
            let core = AppCore::new(&dir, source_from_env());
            let win = app.get_webview_window("main").expect("main window");
            let (monitor, hide_cursor, autostart) = {
                let st = core.store.lock().unwrap();
                (st.get("system.monitor").and_then(|v| v.as_i64()).unwrap_or(-1), st.bool("system.hide_cursor"), st.bool("system.autostart"))
            };
            // Beta: the new turntable ships beside Station (bundle resource "turntable/"). When it is
            // there, Station stays windowed and starts it windowed (the owner presses F for full screen).
            let turntable = app.path().resource_dir().ok().map(|r| r.join("turntable")).filter(|r| r.join("godot").join("Godot.exe").exists());
            if std::env::var("LS_WINDOWED").is_err() && turntable.is_none() {
                place_window(&win, monitor, hide_cursor);
            }
            // The beta shows only the new turntable: Station's own window (the older built-in faces) stays
            // hidden, and closing the turntable closes Station too.
            if let Some(mut child) = turntable.as_deref().and_then(launch_turntable) {
                let _ = win.hide();
                // Hidden, the old face still drew at ~48 fps on the same GPU (and its stats overwrote the
                // turntable's): give the window a blank page so it draws nothing.
                if let Ok(blank) = "about:blank".parse() {
                    let _ = win.navigate(blank);
                }
                TURNTABLE_MODE.store(true, std::sync::atomic::Ordering::Relaxed);
                let h = app.handle().clone();
                std::thread::spawn(move || {
                    let _ = child.wait();
                    log::info!("turntable closed: exiting");
                    h.exit(0);
                });
            }
            sync_autostart(app.handle(), autostart);

            // Engine/core events → the face, plus system settings that live in the shell.
            let handle = app.handle().clone();
            let core_w = Arc::downgrade(&core);
            core.set_sink(Box::new(move |ev| {
                let _ = handle.emit("ls", ev);
                if let OutEvent::Params { values, .. } = ev {
                    if values.contains_key("system.monitor") || values.contains_key("system.hide_cursor") || values.contains_key("system.autostart") {
                        let Some(core) = core_w.upgrade() else { return };
                        let (m, h, a) = {
                            let st = core.store.lock().unwrap();
                            (st.get("system.monitor").and_then(|v| v.as_i64()).unwrap_or(-1), st.bool("system.hide_cursor"), st.bool("system.autostart"))
                        };
                        let h2 = handle.clone();
                        let _ = handle.run_on_main_thread(move || {
                            if let Some(w) = h2.get_webview_window("main") {
                                place_window(&w, m, h);
                            }
                            sync_autostart(&h2, a);
                        });
                    }
                }
            }));

            let w2 = win.clone();
            core.set_screenshot(Box::new(move |path, meta| {
                let pos = w2.inner_position().map_err(|e| e.to_string())?;
                let size = w2.inner_size().map_err(|e| e.to_string())?;
                refframe::capture_rect(path, Some((pos.x, pos.y, size.width, size.height)), meta)
            }));

            app.manage(core.clone());
            tauri::async_runtime::spawn(server::serve(core, port_from_env()));
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![command])
        .build(tauri::generate_context!())
        .expect("error while building Listening Station")
        .run(|_, ev| {
            if let tauri::RunEvent::Exit = ev {
                log::info!("exit");
            }
        });
}
