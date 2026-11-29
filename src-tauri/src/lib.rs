pub mod core;
pub mod dial;
pub mod lights;
pub mod engine;
pub mod readers;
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

/// The settings sheet: Station's window, owned by the player's window (so it has no taskbar entry and
/// always sits above it), covering the right part of the player's client area `rect` = [x, y, w, h].
/// `{"cmd":"overlay","hwnd":..,"rect":[..]}` toggles it; `"show": false` closes it.
fn overlay(win: &WebviewWindow, c: &serde_json::Value, port: u16) {
    use std::sync::atomic::Ordering::Relaxed;
    if let Some(h) = c.get("hwnd").and_then(|v| v.as_i64()).filter(|h| *h != 0) {
        PLAYER_HWND.store(h as isize, Relaxed);
    }
    let player = PLAYER_HWND.load(Relaxed);
    let visible = win.is_visible().unwrap_or(false);
    let show = c.get("show").and_then(|v| v.as_bool()).unwrap_or(!visible);
    if !show {
        let _ = win.hide();
        focus_player(player);
        return;
    }
    let r: Vec<f64> = c.get("rect").and_then(|v| v.as_array()).map(|a| a.iter().filter_map(|v| v.as_f64()).collect()).unwrap_or_default();
    if r.len() == 4 {
        // Sized from the player's window: a share of its width, never under the minimum or over the window.
        let w = (r[2] * OVERLAY_SHARE).max(OVERLAY_MIN_PX).min(r[2]);
        let _ = win.set_size(tauri::PhysicalSize::new(w, r[3]));
        let _ = win.set_position(tauri::PhysicalPosition::new(r[0] + r[2] - w, r[1]));
    }
    if !win.url().map(|u| u.query() == Some("overlay=1")).unwrap_or(false) {
        if let Ok(u) = format!("http://127.0.0.1:{port}/?overlay=1").parse() {
            let _ = win.navigate(u);
        }
    }
    set_owner(win, player);
    let _ = win.show();
    let _ = win.set_focus();
}

const OVERLAY_SHARE: f64 = 0.3;
const OVERLAY_MIN_PX: f64 = 420.0;
const MAX_RESTARTS: u32 = 3;
static PLAYER_HWND: std::sync::atomic::AtomicIsize = std::sync::atomic::AtomicIsize::new(0);

#[cfg(windows)]
fn set_owner(win: &WebviewWindow, player: isize) {
    use windows::Win32::UI::WindowsAndMessaging::{SetWindowLongPtrW, GWLP_HWNDPARENT};
    if let (Ok(h), true) = (win.hwnd(), player != 0) {
        unsafe { SetWindowLongPtrW(windows::Win32::Foundation::HWND(h.0 as _), GWLP_HWNDPARENT, player) };
    }
}

#[cfg(windows)]
fn focus_player(player: isize) {
    use windows::Win32::UI::WindowsAndMessaging::SetForegroundWindow;
    if player != 0 {
        unsafe {
            let _ = SetForegroundWindow(windows::Win32::Foundation::HWND(player as _));
        }
    }
}

#[cfg(not(windows))]
fn set_owner(_: &WebviewWindow, _: isize) {}
#[cfg(not(windows))]
fn focus_player(_: isize) {}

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
        .plugin(tauri_plugin_updater::Builder::new().build())
        .plugin(tauri_plugin_autostart::init(tauri_plugin_autostart::MacosLauncher::LaunchAgent, None))
        .setup(|app| {
            let dir = std::env::var("LS_DATA_DIR").map(PathBuf::from).or_else(|_| app.path().app_data_dir())?;
            std::fs::create_dir_all(&dir)?;
            log::info!("data folder: {}", dir.display());
            let core = AppCore::new(&dir, source_from_env());
            // the face's server port is bound before the window loads anything (served from it once the runtime starts)
            let pre = std::net::TcpListener::bind(("127.0.0.1", port_from_env())).map_err(|e| log::error!("cannot bind the local port: {e}")).ok();
            crate::lights::start(&dir, core.bus.clone());
            let win = app.get_webview_window("main").expect("main window");
            // The face's own camera use (Dim with the room) is allowed without asking: the owner turns it on in Station's settings,
            // and WebView2's "wants to use your cameras" prompt sat on the TV with no one to answer it (28 Nov recording).
            #[cfg(windows)]
            let _ = win.with_webview(|wv| unsafe {
                use webview2_com::{Microsoft::Web::WebView2::Win32::*, PermissionRequestedEventHandler};
                if let Ok(core) = wv.controller().CoreWebView2() {
                    let mut token = 0i64;
                    let h = PermissionRequestedEventHandler::create(Box::new(|_, args| {
                        if let Some(a) = args {
                            let mut kind = COREWEBVIEW2_PERMISSION_KIND::default();
                            a.PermissionKind(&mut kind)?;
                            if kind == COREWEBVIEW2_PERMISSION_KIND_CAMERA { a.SetState(COREWEBVIEW2_PERMISSION_STATE_ALLOW)?; }
                        }
                        Ok(())
                    }));
                    let _ = core.add_PermissionRequested(&h, &mut token);
                }
            });
            // the Dial is taken for this window here, on its own thread (dial.rs own_window)
            #[cfg(windows)]
            core.start_dial(win.hwnd().ok().map(|h| h.0 as isize));
            let (monitor, hide_cursor, autostart, player) = {
                let st = core.store.lock().unwrap();
                let player = st.get("system.player").and_then(|v| v.as_str()).unwrap_or("instrument").to_string();
                (st.get("system.monitor").and_then(|v| v.as_i64()).unwrap_or(-1), st.bool("system.hide_cursor"), st.bool("system.autostart"), player)
            };
            // Beta: the new turntable ships beside Station (bundle resource "turntable/"). When it is
            // there, Station stays windowed and starts it windowed (the owner presses F for full screen).
            if let Ok(r) = app.path().resource_dir() {
                readers::set_bundled(r.join("readers"));
            }
            let turntable = app.path().resource_dir().ok().map(|r| r.join("turntable")).filter(|r| r.join("godot").join("Godot.exe").exists()).filter(|_| player == "turntable");
            // The Instrument (docs/milestone-instrument.md): Station's own window shows the round-11 Lathe (docs/dots-11), the
            // Instrument in face mode, served by the engine on this port. Only one renderer runs.
            if player == "instrument" {
                let page = readers::entry("lathe").unwrap_or_else(|| "/dots/spin.html".into());   // the Lathe reader (readers/lathe)
                // LS_FACE_QUERY adds to the face's query (step 6: "measure&frames=states.jsonl" runs the measured checks)
                let extra = std::env::var("LS_FACE_QUERY").map(|q| format!("&{q}")).unwrap_or_default();
                if let Ok(u) = format!("http://127.0.0.1:{}{page}?face{extra}", port_from_env()).parse() {
                    let _ = win.navigate(u);
                }
                // `{"cmd":"reader_query","query":"measure&frames=states.jsonl"}` reopens the face with that query (step 7:
                // the measured checks on an installed build, which has no environment variables to set)
                let (w4, base) = (win.clone(), format!("http://127.0.0.1:{}{page}?face", port_from_env()));
                core.set_reader_nav(Box::new(move |c| {
                    // {"drag": true}: start moving the window (the face asks on a press when Station is not full screen;
                    // the window has no title bar to drag by, owner 27 Nov)
                    if c.get("drag").and_then(|v| v.as_bool()).unwrap_or(false) {
                        let w = w4.clone();
                        return w4.run_on_main_thread(move || { let _ = w.start_dragging(); }).map_err(|e| e.to_string());
                    }
                    let q = c.get("query").and_then(|v| v.as_str()).unwrap_or("");
                    let u = if q.is_empty() { base.clone() } else { format!("{base}&{q}") };
                    let w = w4.clone();
                    w4.run_on_main_thread(move || {
                        if let Ok(u) = u.parse() {
                            let _ = w.navigate(u);
                        }
                    })
                    .map_err(|e| e.to_string())
                }));
            }
            if std::env::var("LS_WINDOWED").is_err() && turntable.is_none() {
                place_window(&win, monitor, hide_cursor);
            }
            // The beta shows only the new turntable: Station's own window (the older built-in faces) stays
            // hidden, and closing the turntable closes Station too.
            if let Some(child) = turntable.as_deref().and_then(launch_turntable) {
                // One icon, one window: Station's window never shows by itself. It becomes the settings
                // sheet that slides over the player's window (command "overlay", key P in the player).
                let _ = win.set_skip_taskbar(true);
                // Until the sheet first opens the window holds a blank page: the older built-in face
                // would otherwise keep drawing, hidden, on the same GPU.
                if let Ok(blank) = "about:blank".parse() {
                    let _ = win.navigate(blank);
                }
                TURNTABLE_MODE.store(true, std::sync::atomic::Ordering::Relaxed);
                let h = app.handle().clone();
                let root = turntable.clone().unwrap();
                std::thread::spawn(move || {
                    // A crash restarts the player (three times at most); a normal close ends the app.
                    let mut child = child;
                    let mut restarts = 0;
                    loop {
                        let ok = child.wait().map(|s| s.success()).unwrap_or(true);
                        if ok || restarts >= MAX_RESTARTS {
                            break;
                        }
                        restarts += 1;
                        log::error!("turntable ended abnormally: restart {restarts}");
                        match launch_turntable(&root) {
                            Some(c) => child = c,
                            None => break,
                        }
                    }
                    log::info!("turntable closed: exiting");
                    h.exit(0);
                });
                let w3 = win.clone();
                let port = port_from_env();
                core.set_overlay(Box::new(move |c| {
                    let c = c.clone();
                    let w = w3.clone();
                    w3.run_on_main_thread(move || overlay(&w, &c, port)).map_err(|e| e.to_string())
                }));
            } else if player == "instrument" {
                // shown when the face has its song's cover and starts fading in from black (face.js), or after 8 s
                let (w5, c5) = (win.clone(), core.clone());
                std::thread::spawn(move || {
                    let t0 = std::time::Instant::now();
                    while !c5.face_ready.load(std::sync::atomic::Ordering::Relaxed) && t0.elapsed().as_secs_f64() < 8.0 { std::thread::sleep(std::time::Duration::from_millis(30)); }
                    log::info!("window shown {:.1} s after start ({})", t0.elapsed().as_secs_f64(), if c5.face_ready.load(std::sync::atomic::Ordering::Relaxed) { "face ready" } else { "face not ready, timed out" });
                    let w = w5.clone();
                    let _ = w5.run_on_main_thread(move || { let _ = w.show(); });
                });
            } else {
                let _ = win.show();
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

            // In-place updates (owner, 29 Nov): a check, and an install that downloads the signed installer, verifies it,
            // installs over this version quietly (no installer window on the TV) and restarts. Run off the server's threads.
            {
                use tauri_plugin_updater::UpdaterExt;
                let h = app.handle().clone();
                *core.updater.lock().unwrap() = Some(Box::new(move |install: bool| {
                    let h = h.clone();
                    let (tx, rx) = std::sync::mpsc::channel();
                    std::thread::spawn(move || {
                        let r: Result<serde_json::Value, String> = tauri::async_runtime::block_on(async {
                            let up = h.updater().map_err(|e| e.to_string())?;
                            match up.check().await.map_err(|e| e.to_string())? {
                                None => Ok(serde_json::json!({ "available": false })),
                                Some(u) if !install => Ok(serde_json::json!({ "available": true, "version": u.version })),
                                Some(u) => { log::info!("update: installing {}", u.version);
                                    let c = h.state::<std::sync::Arc<AppCore>>().inner().clone(); let c2 = c.clone(); let mut got = 0u64;
                                    let r = u.download_and_install(move |n, total| { got += n as u64; if let Some(t) = total { c.update_pm.store(((got * 999) / t.max(1)) as i64, std::sync::atomic::Ordering::Relaxed); } },
                                        move || c2.update_pm.store(1000, std::sync::atomic::Ordering::Relaxed)).await;
                                    if let Err(e) = r { h.state::<std::sync::Arc<AppCore>>().update_pm.store(-1, std::sync::atomic::Ordering::Relaxed); log::warn!("update failed: {e}"); return Err(e.to_string()); }
                                    h.restart(); }
                            }
                        });
                        let _ = tx.send(r);
                    });
                    rx.recv_timeout(std::time::Duration::from_secs(if install { 600 } else { 30 })).map_err(|_| "update: no answer".to_string())?
                }));
                // a click on Updates sets update_pm to 0: the install runs here, off the server's threads
                {
                    let c = core.clone();
                    std::thread::spawn(move || loop { std::thread::sleep(std::time::Duration::from_millis(300));
                        if c.update_pm.load(std::sync::atomic::Ordering::Relaxed) == 0 { let f = c.updater.lock().unwrap(); if let Some(f) = f.as_ref() { if let Err(e) = f(true) { log::warn!("update: {e}"); c.update_pm.store(-1, std::sync::atomic::Ordering::Relaxed); } } } });
                }
                // automatic updates: checked at start, while the window is still hidden, installed silently
                if core.store.lock().unwrap().bool("system.auto_update") {
                    let c = core.clone();
                    std::thread::spawn(move || { std::thread::sleep(std::time::Duration::from_secs(5));
                        let f = c.updater.lock().unwrap();
                        if let Some(f) = f.as_ref() { match f(false) { Ok(v) if v["available"] == true => { log::info!("update: {} found, installing", v["version"]); let _ = f(true); } Ok(_) => log::info!("update: up to date"), Err(e) => log::warn!("update check: {e}") } } });
                }
            }
            // The tray (owner, 29 Nov): another way into everything, without the Dial or the keyboard. Settings and Run setup
            // again open on the TV (the face hears them as Dial gestures); Check for updates becomes "Update to 0.4.x" and
            // shows the download; Show Station; Quit.
            {
                use tauri::menu::{Menu, MenuItem};
                use tauri::tray::TrayIconBuilder;
                let i_set = MenuItem::with_id(app, "settings", "Settings", true, None::<&str>)?;
                let i_upd = MenuItem::with_id(app, "update", "Check for updates", true, None::<&str>)?;
                let i_setup = MenuItem::with_id(app, "setup", "Run setup again", true, None::<&str>)?;
                let i_show = MenuItem::with_id(app, "show", "Show Station", true, None::<&str>)?;
                let i_quit = MenuItem::with_id(app, "quit", "Quit Station", true, None::<&str>)?;
                let menu = Menu::with_items(app, &[&i_set, &i_upd, &i_setup, &i_show, &i_quit])?;
                let (c, upd) = (core.clone(), i_upd.clone());
                let mut tb = TrayIconBuilder::with_id("station").tooltip("Listening Station").menu(&menu).show_menu_on_left_click(true);
                if let Some(ic) = app.default_window_icon() { tb = tb.icon(ic.clone()); }
                tb.on_menu_event(move |app, ev| {
                    let say = |event: &'static str| { let _ = c.bus.send(OutEvent::Dial { event, degrees: 0.0, value: 0.0, captured: false }); };
                    let front = || if let Some(w) = app.get_webview_window("main") { let _ = w.show(); let _ = w.set_focus(); };
                    match ev.id().as_ref() {
                        "settings" => { front(); say("open_settings"); }
                        "setup" => { front(); say("setup"); }
                        "show" => front(),
                        "quit" => app.exit(0),
                        "update" => {
                            let (c, upd) = (c.clone(), upd.clone());
                            std::thread::spawn(move || {
                                if upd.text().map(|t| t.starts_with("Update to")).unwrap_or(false) {
                                    c.update_pm.store(0, std::sync::atomic::Ordering::Relaxed);
                                    loop { std::thread::sleep(std::time::Duration::from_millis(400)); let pm = c.update_pm.load(std::sync::atomic::Ordering::Relaxed);
                                        if pm < 0 { let _ = upd.set_text("Could not update: try again"); break; }
                                        let _ = upd.set_text(if pm >= 1000 { "Installing…".to_string() } else { format!("Downloading {} %", pm / 10) }); }
                                    return;
                                }
                                let _ = upd.set_text("Checking…");
                                let r = { let f = c.updater.lock().unwrap(); f.as_ref().map(|f| f(false)) };
                                match r { Some(Ok(v)) if v["available"] == true => { let _ = upd.set_text(format!("Update to {}", v["version"].as_str().unwrap_or("?"))); }
                                    Some(Ok(_)) => { let _ = upd.set_text("Up to date"); std::thread::sleep(std::time::Duration::from_secs(6)); let _ = upd.set_text("Check for updates"); }
                                    _ => { let _ = upd.set_text("Cannot check now"); std::thread::sleep(std::time::Duration::from_secs(6)); let _ = upd.set_text("Check for updates"); } }
                            });
                        }
                        _ => {}
                    }
                }).build(app)?;
            }
            app.manage(core.clone());
            tauri::async_runtime::spawn(server::serve(core, port_from_env(), pre));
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
