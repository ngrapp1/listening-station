//! Smart Life (Tuya) and Tapo lamps over the local network, both ways: Station sets them and sees every change
//! (the app, a wall switch, Alexa). Lamps are listed in `<data dir>/lights.json`, the `devices.json`
//! that `python -m tinytuya wizard` writes: [{"name", "id", "key", "ip"?, "version"?}, ...].
//! Protocols 3.1 to 3.5 via the `rustuya` crate. Events: `{"type":"lights","lamps":[...]}` on the bus.
//! Tapo lamps (colour bulbs and RGB strips) come from `<data dir>/tapo.json`: {"username", "password"}, the
//! TP-Link login; every Tapo colour lamp on the network is found and logged in to once at start.
//! Command: `{"cmd":"lights", "id"?: id or name (absent = all), "on"?, "rgb"?: [r,g,b], "brightness"?: 0..1, "temp"?: 0..1}`.

use crate::core::OutEvent;
use rustuya::tokio::{Device, Discovery, Event, Version};
use serde::Deserialize;
use serde_json::{json, Map, Value};
use std::path::Path;
use std::sync::{Mutex, OnceLock};
use std::time::Duration;
use tokio::sync::{broadcast, mpsc};

// ponytail: fixed spacing between sends to one lamp; bulbs drop frames faster than this. Make it a
// registry param if a reader ever needs a faster lamp.
const MIN_GAP: Duration = Duration::from_millis(150);

#[derive(Deserialize, Clone)]
struct Conf { id: String, key: String, #[serde(default)] name: String, ip: Option<String>, version: Option<Value> }

/// `dps`: a Tuya lamp's raw data points; for a Tapo lamp, its state already in Station's terms (`tapo`).
struct Lamp { name: String, online: bool, tapo: bool, dps: Map<String, Value>, tx: mpsc::UnboundedSender<Map<String, Value>> }

#[derive(Deserialize)]
struct TapoConf { username: String, password: String }

static LAMPS: OnceLock<Mutex<Vec<(String, Lamp)>>> = OnceLock::new();

/// Start every lamp in `lights.json` and `tapo.json` (no files: lights stay off, silently). Runs on its own thread.
pub fn start(dir: &Path, bus: broadcast::Sender<OutEvent>) {
    let confs: Vec<Conf> = match std::fs::read_to_string(dir.join("lights.json")) {
        Ok(t) => match serde_json::from_str(&t) { Ok(c) => c, Err(e) => { eprintln!("lights.json: {e}"); vec![] } },
        Err(_) => vec![],
    };
    let tapo: Option<TapoConf> = std::fs::read_to_string(dir.join("tapo.json")).ok().and_then(|t| serde_json::from_str(&t).map_err(|e| eprintln!("tapo.json: {e}")).ok());
    let confs: Vec<Conf> = confs.into_iter().filter(|c| !c.key.is_empty()).collect();
    if confs.is_empty() && tapo.is_none() { return; }
    let mut rxs = Vec::new();
    let lamps = confs.iter().map(|c| {
        let (tx, rx) = mpsc::unbounded_channel();
        rxs.push(rx);
        (c.id.clone(), Lamp { name: if c.name.is_empty() { c.id.clone() } else { c.name.clone() }, online: false, tapo: false, dps: Map::new(), tx })
    }).collect();
    if LAMPS.set(Mutex::new(lamps)).is_err() { return; }
    std::thread::spawn(move || {
        let rt = tokio::runtime::Builder::new_current_thread().enable_all().build().expect("lights runtime");
        rt.block_on(async move {
            let disco = Discovery::new().ok();
            let mut tasks: Vec<_> = confs.into_iter().zip(rxs).map(|(c, rx)| tokio::spawn(run(c, rx, bus.clone(), disco.clone()))).collect();
            if let Some(t) = tapo { tasks.push(tokio::spawn(tapo::start(t.username, t.password, bus.clone()))); }
            for t in tasks { let _ = t.await; }
        });
    });
}

async fn run(c: Conf, mut rx: mpsc::UnboundedReceiver<Map<String, Value>>, bus: broadcast::Sender<OutEvent>, disco: Option<Discovery>) {
    let mut b = Device::builder(c.id.clone(), c.key.as_bytes().to_vec());
    let ver = c.version.as_ref().map(|v| match v { Value::String(s) => s.clone(), v => v.to_string() });
    let dev = match (&c.ip, &ver, &disco) {
        (Some(ip), Some(v), _) if !ip.is_empty() && Version::parse(v).is_some() => b.address(ip.clone()).version(Version::parse(v).unwrap()).connect(),
        (_, _, Some(d)) => { if let Some(ip) = c.ip.clone().filter(|s| !s.is_empty()) { b = b.address(ip); } b.rediscover(d).discover(d, Duration::from_secs(30)).await }
        _ => { eprintln!("lights: {} has no ip and discovery is unavailable", c.id); return }
    };
    let dev = match dev { Ok(d) => d, Err(e) => { eprintln!("lights: {}: {e}", c.id); return } };
    let mut events = dev.listener();
    let mut up = dev.watch_connected();
    let _ = dev.query().await;
    let mut last = tokio::time::Instant::now() - MIN_GAP;
    loop {
        tokio::select! {
            ev = events.recv() => match ev {
                Some(Event::Frame(m)) => {
                    let Ok(v) = serde_json::from_slice::<Value>(&m.payload) else { continue };
                    let dps = v.get("dps").or_else(|| v.pointer("/data/dps")).and_then(|d| d.as_object());
                    if let Some(dps) = dps { update(&c.id, |l| for (k, x) in dps { l.dps.insert(k.clone(), x.clone()); }, &bus); }
                }
                Some(Event::Lagged(_)) => { let _ = dev.query().await; }
                None => break,
            },
            r = up.changed() => {
                if r.is_err() { break; }
                let on = *up.borrow();
                update(&c.id, |l| l.online = on, &bus);
                if on { let _ = dev.query().await; }
            }
            m = rx.recv() => {
                let Some(mut m) = m else { break };
                tokio::time::sleep_until(last + MIN_GAP).await;
                while let Ok(more) = rx.try_recv() { m.extend(more); }   // latest wins per DP
                last = tokio::time::Instant::now();
                if let Err(e) = dev.set_dps(Value::Object(m)).await { eprintln!("lights: {}: {e}", c.id); }
            }
        }
    }
}

fn update(id: &str, f: impl FnOnce(&mut Lamp), bus: &broadcast::Sender<OutEvent>) {
    let Some(all) = LAMPS.get() else { return };
    let mut g = all.lock().unwrap();
    if let Some((_, l)) = g.iter_mut().find(|(i, _)| i == id) { f(l); }
    let _ = bus.send(OutEvent::Lights { lamps: snapshot(&g) });
}

fn snapshot(g: &[(String, Lamp)]) -> Value {
    Value::Array(g.iter().map(|(id, l)| { let mut v = if l.tapo { Value::Object(l.dps.clone()) } else { read(&l.dps) }; v["id"] = json!(id); v["name"] = json!(l.name); v["online"] = json!(l.online); if !l.tapo { v["dps"] = Value::Object(l.dps.clone()); } v }).collect())
}

/// Every lamp's current state (for bootstrap and tools).
pub fn state() -> Value { LAMPS.get().map(|a| snapshot(&a.lock().unwrap())).unwrap_or(json!([])) }

/// The `lights` command: maps the request onto each matched lamp's data points and queues it.
pub fn command(c: &Value) -> Result<Value, String> {
    let all = LAMPS.get().ok_or("lights: no lamps configured (lights.json in the data folder)")?;
    let g = all.lock().unwrap();
    let want = c.get("id").and_then(|v| v.as_str());
    let mut sent = Vec::new();
    for (id, l) in g.iter().filter(|(id, l)| want.map_or(true, |w| w == id || w.eq_ignore_ascii_case(&l.name))) {
        let dps = if l.tapo { c.as_object().map(|o| o.iter().filter(|(k, _)| ["on", "rgb", "brightness", "temp"].contains(&k.as_str())).map(|(k, v)| (k.clone(), v.clone())).collect()).unwrap_or_default() }
            else { to_dps(&l.dps, c).map_err(|e| format!("lights: {}: {e}", l.name))? };
        if !dps.is_empty() { let _ = l.tx.send(dps); sent.push(id.clone()); }
    }
    if sent.is_empty() { return Err(format!("lights: no lamp matches {}", want.unwrap_or("(all)"))); }
    Ok(json!({ "sent": sent }))
}

// Tuya bulbs come in two schemas: v2 (DP 20 switch, 21 mode, 22 bright 10..1000, 23 temp 0..1000,
// 24 colour "hhhhssssvvvv" with h 0..360, s and v 0..1000) and v1 (DP 1 switch, 2 mode, 3 bright 25..255,
// 4 temp 0..255, 5 colour "rrggbb0hhhssvv"). The lamp's own status says which one it speaks.
fn v2(dps: &Map<String, Value>) -> Option<bool> {
    if dps.contains_key("20") || dps.contains_key("24") { Some(true) } else if dps.contains_key("1") && (dps.contains_key("5") || dps.contains_key("3")) { Some(false) } else { None }
}

fn to_dps(dps: &Map<String, Value>, c: &Value) -> Result<Map<String, Value>, String> {
    let new = v2(dps).ok_or("status not read yet (or not a bulb)")?;
    let f = |k: &str| c.get(k).and_then(|v| v.as_f64()).map(|x| x.clamp(0.0, 1.0));
    let mut m = Map::new();
    if let Some(on) = c.get("on").and_then(|v| v.as_bool()) { m.insert((if new { "20" } else { "1" }).into(), json!(on)); }
    if let Some(rgb) = c.get("rgb").and_then(|v| v.as_array()) {
        let ch = |i: usize| rgb.get(i).and_then(|x| x.as_f64()).unwrap_or(0.0).clamp(0.0, 255.0) / 255.0;
        let (h, s, mut v) = hsv(ch(0), ch(1), ch(2));
        if let Some(b) = f("brightness") { v = b; }
        m.insert((if new { "21" } else { "2" }).into(), json!("colour"));
        let col = if new { format!("{:04x}{:04x}{:04x}", h.round() as u32, (s * 1000.0).round() as u32, (v.max(0.01) * 1000.0).round() as u32) }
            else { let (r, g, b) = (ch(0), ch(1), ch(2)); format!("{:02x}{:02x}{:02x}{:04x}{:02x}{:02x}", (r * 255.0) as u8, (g * 255.0) as u8, (b * 255.0) as u8, h.round() as u32, (s * 255.0) as u8, (v * 255.0) as u8) };
        m.insert((if new { "24" } else { "5" }).into(), json!(col));
    } else if f("temp").is_some() || f("brightness").is_some() {
        let colour = dps.get(if new { "21" } else { "2" }).and_then(|v| v.as_str()) == Some("colour");
        if f("temp").is_some() || !colour {
            m.insert((if new { "21" } else { "2" }).into(), json!("white"));
            if let Some(b) = f("brightness") { m.insert((if new { "22" } else { "3" }).into(), json!(if new { 10 + (b * 990.0).round() as i64 } else { 25 + (b * 230.0).round() as i64 })); }
            if let Some(t) = f("temp") { m.insert((if new { "23" } else { "4" }).into(), json!(if new { (t * 1000.0).round() as i64 } else { (t * 255.0).round() as i64 })); }
        } else if let (Some(b), true) = (f("brightness"), new) {
            // brightness alone while in colour: keep hue and saturation, change value
            let cur = dps.get("24").and_then(|v| v.as_str()).unwrap_or("000003e803e8");
            let hs = cur.get(0..8).unwrap_or("000003e8");
            m.insert("24".into(), json!(format!("{hs}{:04x}", (b.max(0.01) * 1000.0).round() as u32)));
        }
    }
    Ok(m)
}

/// The lamp's state in Station's terms: on, mode, rgb (0..255), brightness and temp (0..1).
fn read(dps: &Map<String, Value>) -> Value {
    let Some(new) = v2(dps) else { return json!({}) };
    let g = |k: &str| dps.get(k);
    let num = |k: &str| g(k).and_then(|v| v.as_f64()).unwrap_or(0.0);
    let mode = g(if new { "21" } else { "2" }).and_then(|v| v.as_str()).unwrap_or("").to_string();
    let hex = |s: &str, a: usize, b: usize| s.get(a..b).and_then(|x| u32::from_str_radix(x, 16).ok()).unwrap_or(0) as f64;
    let col = g(if new { "24" } else { "5" }).and_then(|v| v.as_str()).unwrap_or("");
    let (h, s, v) = if new { (hex(col, 0, 4), hex(col, 4, 8) / 1000.0, hex(col, 8, 12) / 1000.0) } else { (hex(col, 6, 10), hex(col, 10, 12) / 255.0, hex(col, 12, 14) / 255.0) };
    let (r, gg, b) = rgb(h, s, 1.0);
    let bright = if mode == "colour" { v } else if new { (num("22") - 10.0) / 990.0 } else { (num("3") - 25.0) / 230.0 };
    json!({
        "on": g(if new { "20" } else { "1" }).and_then(|v| v.as_bool()).unwrap_or(false),
        "mode": mode,
        "rgb": [(r * 255.0).round(), (gg * 255.0).round(), (b * 255.0).round()],
        "brightness": bright.clamp(0.0, 1.0),
        "temp": if new { num("23") / 1000.0 } else { num("4") / 255.0 },
    })
}

fn hsv(r: f64, g: f64, b: f64) -> (f64, f64, f64) {
    let (mx, mn) = (r.max(g).max(b), r.min(g).min(b));
    let d = mx - mn;
    let h = if d == 0.0 { 0.0 } else if mx == r { 60.0 * (((g - b) / d).rem_euclid(6.0)) } else if mx == g { 60.0 * ((b - r) / d + 2.0) } else { 60.0 * ((r - g) / d + 4.0) };
    (h, if mx == 0.0 { 0.0 } else { d / mx }, mx)
}

fn rgb(h: f64, s: f64, v: f64) -> (f64, f64, f64) {
    let c = v * s; let x = c * (1.0 - ((h / 60.0).rem_euclid(2.0) - 1.0).abs()); let m = v - c;
    let (r, g, b) = match (h.rem_euclid(360.0) / 60.0) as u32 { 0 => (c, x, 0.0), 1 => (x, c, 0.0), 2 => (0.0, c, x), 3 => (0.0, x, c), 4 => (x, 0.0, c), _ => (c, 0.0, x) };
    (r + m, g + m, b + m)
}

/// Tapo colour bulbs (L530, L535, L630 ...) and RGB strips (L900). Tapo lamps never announce changes, so each
/// is polled (LS_TAPO_TARGET=<ip> limits discovery to one lamp, for testing); a wrong login is tried once per start, never retried (a lamp locks itself after a few).
mod tapo {
    use super::*;
    use ::tapo::requests::ColorLightSetDeviceInfoParams;
    use ::tapo::{ApiClient, ColorLightHandler, DiscoveryResult, RgbLightStripHandler, StreamExt};

    // ponytail: fixed poll; 2 s keeps 13 lamps light on the network. A registry param if a reader needs faster.
    const POLL: Duration = Duration::from_secs(2);
    const RELOGIN_GAP: Duration = Duration::from_secs(300);

    enum H { Bulb(ColorLightHandler), Strip(RgbLightStripHandler) }
    impl H {
        async fn info(&self) -> Result<Value, ::tapo::Error> { Ok(match self { H::Bulb(h) => serde_json::to_value(h.get_device_info().await?), H::Strip(h) => serde_json::to_value(h.get_device_info().await?) }.unwrap_or_default()) }
        async fn refresh(&mut self) -> bool { match self { H::Bulb(h) => h.refresh_session().await.is_ok(), H::Strip(h) => h.refresh_session().await.is_ok() } }
        async fn apply(&self, m: &Map<String, Value>) -> Result<(), ::tapo::Error> {
            if m.get("on").and_then(|v| v.as_bool()) == Some(false) {
                return match self { H::Bulb(h) => h.off().await, H::Strip(h) => h.off().await };
            }
            let mut p: ColorLightSetDeviceInfoParams = match self { H::Bulb(h) => h.set(), H::Strip(h) => h.set() };
            if m.get("on").and_then(|v| v.as_bool()) == Some(true) { p = p.on(); }
            let f = |k: &str| m.get(k).and_then(|v| v.as_f64()).map(|x| x.clamp(0.0, 1.0));
            let mut bright = f("brightness");
            if let Some(c) = m.get("rgb").and_then(|v| v.as_array()) {
                let ch = |i: usize| c.get(i).and_then(|x| x.as_f64()).unwrap_or(0.0).clamp(0.0, 255.0) / 255.0;
                let (h, s, v) = hsv(ch(0), ch(1), ch(2));
                p = p.hue_saturation(h.round() as u16 % 360, ((s * 100.0).round() as u8).max(1));
                bright.get_or_insert(v);
            } else if let Some(t) = f("temp") {
                p = p.color_temperature(2500 + (t * 4000.0).round() as u16);
            }
            if let Some(b) = bright { p = p.brightness(((b * 100.0).round() as u8).clamp(1, 100)); }
            match self { H::Bulb(h) => p.send(h).await, H::Strip(h) => p.send(h).await }
        }
    }

    pub async fn start(user: String, pass: String, bus: broadcast::Sender<OutEvent>) {
        let mut found = match ApiClient::new(user, pass).discover_devices(std::env::var("LS_TAPO_TARGET").unwrap_or_else(|_| "255.255.255.255".into()), 10).await {
            Ok(d) => d, Err(e) => { eprintln!("tapo: {e}"); return }
        };
        let mut tasks = Vec::new();
        while let Some(r) = found.next().await {
            let r = match r { Ok(r) => r, Err(e) => { eprintln!("tapo: {e}"); continue } };
            let (id, name) = (r.device_id().to_string(), r.nickname().to_string());
            let h = match r { DiscoveryResult::ColorLight { handler, .. } => H::Bulb(handler), DiscoveryResult::RgbLightStrip { handler, .. } => H::Strip(handler), _ => continue };
            let (tx, rx) = mpsc::unbounded_channel();
            // listed only with its first reading, so nobody sees a lamp with no state
            let first = h.info().await.map(|v| read(&v)).unwrap_or_default();
            if let Some(all) = LAMPS.get() { all.lock().unwrap().push((id.clone(), Lamp { name, online: true, tapo: true, dps: first, tx })); }
            tasks.push(tokio::spawn(run(id, h, rx, bus.clone())));
        }
        for t in tasks { let _ = t.await; }
    }

    async fn run(id: String, mut h: H, mut rx: mpsc::UnboundedReceiver<Map<String, Value>>, bus: broadcast::Sender<OutEvent>) {
        let mut tick = tokio::time::interval(POLL);
        let mut last = tokio::time::Instant::now() - MIN_GAP;
        let mut relogin = tokio::time::Instant::now();
        let mut prev: Option<(bool, Map<String, Value>)> = None;
        loop {
            tokio::select! {
                _ = tick.tick() => {
                    let now = match h.info().await {
                        Ok(v) => (true, read(&v)),
                        Err(_) => {
                            // Sessions expire; log in again, but rarely, so a changed password can't lock the lamp.
                            if tokio::time::Instant::now() >= relogin { relogin = tokio::time::Instant::now() + RELOGIN_GAP; h.refresh().await; }
                            (false, prev.as_ref().map(|p| p.1.clone()).unwrap_or_default())
                        }
                    };
                    if prev.as_ref() != Some(&now) {
                        let (on, st) = now.clone();
                        update(&id, |l| { l.online = on; l.dps = st; }, &bus);
                        prev = Some(now);
                    }
                }
                m = rx.recv() => {
                    let Some(mut m) = m else { break };
                    tokio::time::sleep_until(last + MIN_GAP).await;
                    while let Ok(more) = rx.try_recv() { m.extend(more); }
                    last = tokio::time::Instant::now();
                    if let Err(e) = h.apply(&m).await { eprintln!("tapo: {id}: {e}"); }
                    tick.reset_immediately();   // read the result back now
                }
            }
        }
    }

    /// A Tapo lamp's info in Station's terms (hue 0..360, saturation and brightness 0..100, colour_temp 0 in colour mode).
    pub(super) fn read(v: &Value) -> Map<String, Value> {
        let n = |k: &str| v.get(k).and_then(|x| x.as_f64()).unwrap_or(0.0);
        let ct = n("color_temp");
        let (r, g, b) = rgb(n("hue"), n("saturation") / 100.0, 1.0);
        let j = json!({
            "on": v.get("device_on").and_then(|x| x.as_bool()).unwrap_or(false),
            "mode": if ct > 0.0 { "white" } else { "colour" },
            "rgb": [(r * 255.0).round(), (g * 255.0).round(), (b * 255.0).round()],
            "brightness": n("brightness") / 100.0,
            "temp": if ct > 0.0 { ((ct - 2500.0) / 4000.0).clamp(0.0, 1.0) } else { 0.0 },
        });
        j.as_object().cloned().unwrap_or_default()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn round_trip_v2_and_v1() {
        let mut d2 = Map::new(); d2.insert("20".into(), json!(true));
        let m = to_dps(&d2, &json!({"rgb": [255, 128, 0], "brightness": 0.5})).unwrap();
        assert_eq!(m["21"], json!("colour"));
        assert_eq!(m["24"], json!(format!("{:04x}{:04x}{:04x}", 30, 1000, 500)));
        d2.extend(m);
        let r = read(&d2);
        assert_eq!(r["rgb"], json!([255.0, 128.0, 0.0]));
        assert!((r["brightness"].as_f64().unwrap() - 0.5).abs() < 1e-9);
        let w = to_dps(&d2, &json!({"temp": 0.25, "brightness": 1.0})).unwrap();
        assert_eq!((w["21"].clone(), w["22"].clone(), w["23"].clone()), (json!("white"), json!(1000), json!(250)));
        let mut d1 = Map::new(); d1.insert("1".into(), json!(true)); d1.insert("3".into(), json!(25));
        let m1 = to_dps(&d1, &json!({"on": false})).unwrap();
        assert_eq!(m1["1"], json!(false));
        assert!(to_dps(&Map::new(), &json!({"on": true})).is_err());
        let t = tapo::read(&json!({"device_on": true, "brightness": 40, "hue": 30, "saturation": 100, "color_temp": 0}));
        assert_eq!((t["mode"].clone(), t["rgb"].clone(), t["brightness"].clone()), (json!("colour"), json!([255.0, 128.0, 0.0]), json!(0.4)));
        assert_eq!(tapo::read(&json!({"color_temp": 4500}))["temp"], json!(0.5));
    }
}
