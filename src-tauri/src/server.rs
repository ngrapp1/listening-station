//! HTTP + WebSocket server.
//!
//! * `127.0.0.1:<port>` — the command endpoint (PLAN.md §2) and the tuning
//!   panel. Never bound to any other interface.
//! * Optional LAN listener for the panel only (PLAN.md §3b): off by default;
//!   when `system.lan_panel` is on it binds to the machine's LAN address and
//!   every request must carry the pairing token. Transport commands are not
//!   available there.

use crate::core::{AppCore, OutEvent};
use axum::extract::ws::{Message, WebSocket, WebSocketUpgrade};
use axum::extract::{Query, State};
use axum::http::{header, StatusCode};
use axum::response::{Html, IntoResponse, Response};
use axum::routing::{get, post};
use axum::{Json, Router};
use futures_util::{SinkExt, StreamExt};
use rand::Rng;
use serde::Deserialize;
use serde_json::{json, Value};
use std::collections::HashMap;
use std::net::{IpAddr, Ipv4Addr, SocketAddr, UdpSocket};
use std::sync::Arc;

pub const DEFAULT_PORT: u16 = 47800;
pub const PANEL_HTML: &str = include_str!("../../panel/index.html");

/// Commands the LAN panel may issue. Everything else stays on 127.0.0.1.
const LAN_COMMANDS: &[&str] = &[
    "set", "set_many", "preset_save", "preset_load", "preset_delete", "preset_default", "preset_reload", "ab_assign", "ab_toggle",
    "face", "source", "capture", "screenshot", "restore_frame", "state", "bootstrap",
];

#[derive(Clone)]
struct Ctx {
    core: Arc<AppCore>,
    /// Some(token) on the LAN listener.
    token: Option<String>,
}

impl Ctx {
    fn authorised(&self, q: &HashMap<String, String>) -> bool {
        match &self.token {
            None => true,
            Some(t) => q.get("t").is_some_and(|x| x == t),
        }
    }
    fn allowed(&self, cmd: &Value) -> bool {
        self.token.is_none() || cmd.get("cmd").and_then(|c| c.as_str()).is_some_and(|c| LAN_COMMANDS.contains(&c))
    }
}

fn router(ctx: Ctx) -> Router {
    Router::new()
        .route("/", get(panel))
        .route("/api/bootstrap", get(bootstrap))
        .route("/api/state", get(state))
        .route("/api/cmd", post(cmd))
        .route("/ws", get(ws))
        .route("/pcm", get(pcm))
        .route("/signals", get(signals))
        .route("/api/evening", get(evening))
        .route("/api/readers", get(readers_list))
        .route("/readers/{id}/{name}", get(reader_file))
        .route("/dots/{name}", get(dots))
        .route("/art", get(art))
        .with_state(ctx)
}

fn forbidden() -> Response {
    (StatusCode::FORBIDDEN, "pairing token required").into_response()
}

async fn panel(State(ctx): State<Ctx>, Query(q): Query<HashMap<String, String>>) -> Response {
    if !ctx.authorised(&q) {
        return forbidden();
    }
    ([(header::CACHE_CONTROL, "no-store")], Html(PANEL_HTML)).into_response()
}

async fn bootstrap(State(ctx): State<Ctx>, Query(q): Query<HashMap<String, String>>) -> Response {
    if !ctx.authorised(&q) {
        return forbidden();
    }
    Json(ctx.core.bootstrap()).into_response()
}

async fn state(State(ctx): State<Ctx>, Query(q): Query<HashMap<String, String>>) -> Response {
    if !ctx.authorised(&q) {
        return forbidden();
    }
    Json(ctx.core.state_value()).into_response()
}

fn run_cmd(ctx: &Ctx, body: &Value) -> Value {
    if !ctx.allowed(body) {
        return json!({ "ok": false, "error": "command not available on the LAN panel" });
    }
    let core = ctx.core.clone();
    match core.command(body) {
        Ok(v) => json!({ "ok": true, "result": v }),
        Err(e) => json!({ "ok": false, "error": e }),
    }
}

async fn cmd(State(ctx): State<Ctx>, Query(q): Query<HashMap<String, String>>, Json(body): Json<Value>) -> Response {
    if !ctx.authorised(&q) {
        return forbidden();
    }
    let ctx2 = ctx.clone();
    // Commands may block briefly (screenshots, media transport).
    let out = tokio::task::spawn_blocking(move || run_cmd(&ctx2, &body)).await.unwrap_or_else(|e| json!({ "ok": false, "error": e.to_string() }));
    let code = if out["ok"].as_bool() == Some(true) { StatusCode::OK } else { StatusCode::BAD_REQUEST };
    (code, Json(out)).into_response()
}

#[derive(Deserialize)]
struct WsQuery {
    #[serde(default)]
    frames: Option<String>,
    #[serde(default)]
    t: Option<String>,
}

async fn ws(State(ctx): State<Ctx>, Query(q): Query<WsQuery>, up: WebSocketUpgrade) -> Response {
    let mut m = HashMap::new();
    if let Some(t) = &q.t {
        m.insert("t".to_string(), t.clone());
    }
    if !ctx.authorised(&m) {
        return forbidden();
    }
    let frames = q.frames.as_deref() == Some("1");
    up.on_upgrade(move |sock| ws_session(ctx, sock, frames))
}

async fn ws_session(ctx: Ctx, sock: WebSocket, frames: bool) {
    let (mut tx, mut rx) = sock.split();
    let mut bus = ctx.core.bus.subscribe();
    let hello = json!({ "type": "hello", "bootstrap": ctx.core.bootstrap() }).to_string();
    if tx.send(Message::Text(hello.into())).await.is_err() {
        return;
    }
    loop {
        tokio::select! {
            ev = bus.recv() => {
                let ev = match ev {
                    Ok(ev) => ev,
                    Err(tokio::sync::broadcast::error::RecvError::Lagged(_)) => continue,
                    Err(_) => break,
                };
                if matches!(ev, OutEvent::Frame(_)) && !frames {
                    continue;
                }
                let Ok(s) = serde_json::to_string(&ev) else { continue };
                if tx.send(Message::Text(s.into())).await.is_err() {
                    break;
                }
            }
            msg = rx.next() => {
                let Some(Ok(msg)) = msg else { break };
                let Message::Text(t) = msg else { continue };
                let Ok(body) = serde_json::from_str::<Value>(t.as_str()) else { continue };
                // Replies are correlated by `req` (not `id`: `set` uses `id` for the parameter).
                let req = body.get("req").cloned().unwrap_or(Value::Null);
                let ctx2 = ctx.clone();
                let mut out = tokio::task::spawn_blocking(move || run_cmd(&ctx2, &body)).await.unwrap_or_default();
                out["type"] = json!("reply");
                out["req"] = req;
                if tx.send(Message::Text(out.to_string().into())).await.is_err() {
                    break;
                }
            }
        }
    }
}

/// Raw audio for test pages (local only): the stereo float PCM the engine is measuring, as binary
/// messages of interleaved little-endian f32, plus a JSON text message twice a second with the
/// sample rate and the track.
async fn pcm(State(ctx): State<Ctx>, up: WebSocketUpgrade) -> Response {
    if ctx.token.is_some() {
        return forbidden();
    }
    up.on_upgrade(move |sock| pcm_session(ctx, sock))
}

/// The readers Station has, from their manifests (readers.rs).
async fn readers_list() -> Response {
    Json(crate::readers::list()).into_response()
}

/// A file from a reader's folder.
async fn reader_file(State(ctx): State<Ctx>, axum::extract::Path((id, name)): axum::extract::Path<(String, String)>) -> Response {
    if ctx.token.is_some() {
        return forbidden();
    }
    let Some(p) = crate::readers::file(&id, &name) else { return (StatusCode::NOT_FOUND, "not found").into_response() };
    let mime = match name.rsplit('.').next() {
        Some("html") => "text/html; charset=utf-8",
        Some("js") => "text/javascript; charset=utf-8",
        Some("json") => "application/json",
        Some("png") => "image/png",
        Some("jpg") => "image/jpeg",
        Some("ttf") => "font/ttf",
        Some("txt") => "text/plain; charset=utf-8",
        _ => "application/octet-stream",
    };
    match tokio::fs::read(p).await {
        Ok(b) => ([(header::CONTENT_TYPE, mime), (header::CACHE_CONTROL, "no-store")], b).into_response(),
        Err(_) => (StatusCode::NOT_FOUND, "not found").into_response(),
    }
}

/// The evening the engine keeps (engine/evening.rs).
async fn evening(State(ctx): State<Ctx>, Query(q): Query<HashMap<String, String>>) -> Response {
    if !ctx.authorised(&q) {
        return forbidden();
    }
    Json(ctx.core.engine.evening().unwrap_or_default()).into_response()
}

/// Shared signals (engine/signals.rs): one JSON frame per 1/120 s of audio.
async fn signals(State(ctx): State<Ctx>, up: WebSocketUpgrade) -> Response {
    if ctx.token.is_some() {
        return forbidden();
    }
    up.on_upgrade(move |mut sock| async move {
        let mut rx = ctx.core.engine.signals();
        let mut bus = ctx.core.bus.subscribe();
        loop {
            // signal frames, and the Surface Dial's events ({"type":"dial",...}) for a reader that uses the Dial
            let s = tokio::select! {
                f = rx.recv() => match f {
                    Ok(f) => serde_json::to_string(&*f),
                    Err(tokio::sync::broadcast::error::RecvError::Lagged(_)) => continue,
                    Err(_) => break,
                },
                ev = bus.recv() => match ev {
                    Ok(ev @ crate::core::OutEvent::Dial { .. }) => serde_json::to_string(&ev),
                    Ok(_) | Err(tokio::sync::broadcast::error::RecvError::Lagged(_)) => continue,
                    Err(_) => break,
                },
            };
            let Ok(s) = s else { continue };
            if sock.send(Message::Text(s.into())).await.is_err() {
                break;
            }
        }
    })
}

async fn pcm_session(ctx: Ctx, mut sock: WebSocket) {
    let mut rx = ctx.core.engine.pcm();
    let mut bus = ctx.core.bus.subscribe();
    let mut tick = tokio::time::interval(std::time::Duration::from_millis(500));
    // Lamp state is only published on change, so a new page gets the current state first.
    let hello = json!({ "type": "lights", "lamps": crate::lights::state() }).to_string();
    if sock.send(Message::Text(hello.into())).await.is_err() { return; }
    loop {
        tokio::select! {
            ev = bus.recv() => {
                if let Ok(ev @ (crate::core::OutEvent::Dial { .. } | crate::core::OutEvent::Lights { .. })) = ev {
                    let Ok(s) = serde_json::to_string(&ev) else { continue };
                    if sock.send(Message::Text(s.into())).await.is_err() { break; }
                }
            }
            _ = tick.tick() => {
                let (m, _) = ctx.core.engine.media();
                let msg = json!({ "rate": ctx.core.engine.rate(), "available": m.available, "app": m.app, "title": m.title, "artist": m.artist,
                    "album": m.album, "duration_s": m.duration_s, "position_s": m.position_s, "playing": m.playing,
                    "album_artist": m.album_artist, "subtitle": m.subtitle, "genres": m.genres, "kind": m.kind, "station": m.station, "title_from": m.title_from });
                if sock.send(Message::Text(msg.to_string().into())).await.is_err() {
                    break;
                }
            }
            b = rx.recv() => {
                let b = match b {
                    Ok(b) => b,
                    Err(tokio::sync::broadcast::error::RecvError::Lagged(_)) => continue,
                    Err(_) => break,
                };
                let mut bytes = Vec::with_capacity(b.len() * 4);
                for s in b.iter() {
                    bytes.extend_from_slice(&s.to_le_bytes());
                }
                if sock.send(Message::Binary(bytes.into())).await.is_err() {
                    break;
                }
            }
        }
    }
}

/// The current track's cover, as the player published it (404 when there is none).
async fn art(State(ctx): State<Ctx>) -> Response {
    use base64::Engine as _;
    let (m, _) = ctx.core.engine.media();
    match m.artwork.and_then(|a| base64::engine::general_purpose::STANDARD.decode(&a.b64).ok().map(|b| (a.mime, b))) {
        Some((mime, b)) => ([(header::CONTENT_TYPE, mime), (header::CACHE_CONTROL, "no-store".to_string())], b).into_response(),
        None => (StatusCode::NOT_FOUND, "no cover").into_response(),
    }
}

/// The pixel study boards (docs/dots-2, or LS_DOTS_DIR), served locally so they can read `/pcm`.
async fn dots(State(ctx): State<Ctx>, axum::extract::Path(name): axum::extract::Path<String>) -> Response {
    if ctx.token.is_some() || name.contains('/') || name.contains(char::from(92u8)) || name.contains("..") {
        return forbidden();
    }
    // Newest round first; earlier rounds stay reachable under the same address.
    let dir = std::env::var("LS_DOTS_DIR").unwrap_or_else(|_| ["docs/settings-1", "docs/dots-11", "docs/lights-1", "docs/native-1", "docs/dots-10", "docs/dots-9", "docs/dots-8", "docs/dots-7", "docs/dots-6", "docs/dots-5", "docs/dots-4", "docs/dots-3"].into_iter().flat_map(|d| [d.to_string(), format!("../{d}")]).find(|d| std::path::Path::new(d).join(&name).exists()).unwrap_or_else(|| "docs/dots-2".into()));
    let mime = match name.rsplit('.').next() {
        Some("html") => "text/html; charset=utf-8",
        Some("js") => "text/javascript; charset=utf-8",
        Some("jpg") => "image/jpeg",
        Some("png") => "image/png",
        Some("json") => "application/json",
        _ => "application/octet-stream",
    };
    match tokio::fs::read(std::path::Path::new(&dir).join(&name)).await {
        Ok(b) => ([(header::CONTENT_TYPE, mime), (header::CACHE_CONTROL, "no-store")], b).into_response(),
        Err(_) => (StatusCode::NOT_FOUND, "not found").into_response(),
    }
}

/// The address other devices on the LAN can reach this machine at.
/// (Connecting a UDP socket sends nothing; it only selects a route.)
pub fn lan_ip() -> Option<IpAddr> {
    let s = UdpSocket::bind((Ipv4Addr::UNSPECIFIED, 0)).ok()?;
    s.connect((Ipv4Addr::new(192, 0, 2, 1), 9)).ok()?;
    let ip = s.local_addr().ok()?.ip();
    (!ip.is_loopback() && !ip.is_unspecified()).then_some(ip)
}

fn new_token() -> String {
    const A: &[u8] = b"abcdefghjkmnpqrstuvwxyz23456789";
    let mut r = rand::rng();
    (0..8).map(|_| A[r.random_range(0..A.len())] as char).collect()
}

/// `pre`: the local port already bound by Station's setup, before its window loads the face (28 Nov: loading first raced
/// the server and showed WebView's "can't reach this page" on the TV).
pub async fn serve(core: Arc<AppCore>, port: u16, pre: Option<std::net::TcpListener>) {
    let local = SocketAddr::from((Ipv4Addr::LOCALHOST, port));
    let bound = match pre.and_then(|l| l.set_nonblocking(true).ok().map(|_| l)).and_then(|l| tokio::net::TcpListener::from_std(l).ok()) {
        Some(l) => Ok(l),
        None => tokio::net::TcpListener::bind(local).await,
    };
    match bound {
        Ok(l) => {
            log::info!("command endpoint and panel on http://{local}/");
            let app = router(Ctx { core: core.clone(), token: None });
            tokio::spawn(async move {
                if let Err(e) = axum::serve(l, app).await {
                    log::error!("local server stopped: {e}");
                }
            });
        }
        Err(e) => log::error!("cannot bind {local}: {e}"),
    }

    // LAN panel, following the system.lan_panel parameter.
    let mut lan_rx = core.lan.subscribe();
    let mut running: Option<tokio::sync::oneshot::Sender<()>> = None;
    loop {
        let want = *lan_rx.borrow_and_update();
        if want && running.is_none() {
            let token = {
                let mut st = core.store.lock().unwrap();
                if st.lan_token.is_none() {
                    st.set_lan_token(Some(new_token()));
                }
                st.lan_token.clone().unwrap()
            };
            match lan_ip() {
                Some(ip) => {
                    let addr = SocketAddr::new(ip, port + 1);
                    match tokio::net::TcpListener::bind(addr).await {
                        Ok(l) => {
                            let (stop_tx, stop_rx) = tokio::sync::oneshot::channel::<()>();
                            let app = router(Ctx { core: core.clone(), token: Some(token.clone()) });
                            tokio::spawn(async move {
                                let _ = axum::serve(l, app).with_graceful_shutdown(async move {
                                    let _ = stop_rx.await;
                                }).await;
                            });
                            *core.lan_url.lock().unwrap() = Some(format!("http://{addr}/?t={token}"));
                            log::info!("LAN panel on http://{addr}/ (token required)");
                            running = Some(stop_tx);
                        }
                        Err(e) => log::error!("cannot bind LAN panel on {addr}: {e}"),
                    }
                }
                None => log::warn!("LAN panel requested but no LAN address found"),
            }
            core.publish_state();
        } else if !want {
            if let Some(stop) = running.take() {
                let _ = stop.send(());
                *core.lan_url.lock().unwrap() = None;
                log::info!("LAN panel stopped");
                core.publish_state();
            }
        }
        if lan_rx.changed().await.is_err() {
            break;
        }
    }
}
