//! Developer tool.
//!
//!   ls-tool wavs <dir>                  write test WAVs (1 kHz at −18 dBFS, …)
//!   ls-tool level <file.lscap|.wav>     offline level reading of a file
//!   ls-tool headless [data_dir]         engine + server without a window
//!                                       (face preview in a browser, CI checks)

use listening_station_lib::core::AppCore;
use listening_station_lib::engine::capture::Capture;
use listening_station_lib::engine::level::LevelMeter;
use listening_station_lib::{port_from_env, server, source_from_env, testsignals};
use std::path::{Path, PathBuf};

fn read_wav(p: &Path) -> Result<(u32, Vec<f32>), String> {
    let b = std::fs::read(p).map_err(|e| e.to_string())?;
    if b.len() < 44 || &b[0..4] != b"RIFF" || &b[8..12] != b"WAVE" {
        return Err("not a WAV file".into());
    }
    let mut i = 12;
    let (mut rate, mut ch, mut bits, mut data) = (0u32, 0u16, 0u16, None);
    while i + 8 <= b.len() {
        let id = &b[i..i + 4];
        let n = u32::from_le_bytes(b[i + 4..i + 8].try_into().unwrap()) as usize;
        let body = &b[i + 8..(i + 8 + n).min(b.len())];
        if id == b"fmt " {
            ch = u16::from_le_bytes([body[2], body[3]]);
            rate = u32::from_le_bytes(body[4..8].try_into().unwrap());
            bits = u16::from_le_bytes([body[14], body[15]]);
        } else if id == b"data" {
            data = Some(body);
        }
        i += 8 + n + (n & 1);
    }
    let data = data.ok_or("no data chunk")?;
    if bits != 16 || ch != 2 {
        return Err(format!("only 16-bit stereo supported here (got {bits}-bit, {ch} ch)"));
    }
    Ok((rate, data.chunks_exact(2).map(|c| i16::from_le_bytes([c[0], c[1]]) as f32 / 32767.0).collect()))
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("wavs") => {
            let dir = PathBuf::from(args.get(2).map(String::as_str).unwrap_or("."));
            std::fs::create_dir_all(&dir).unwrap();
            let r = testsignals::RATE;
            let files = [
                ("sine-1k-minus18dbfs-30s.wav", testsignals::sine(r, 1000.0, -18.0, 30.0)),
                ("sine-1k-minus6dbfs-30s.wav", testsignals::sine(r, 1000.0, -6.0, 30.0)),
            ];
            for (name, pcm) in files {
                let p = dir.join(name);
                std::fs::write(&p, testsignals::wav16(&pcm, r)).unwrap();
                println!("wrote {}", p.display());
            }
        }
        Some("level") => {
            let p = PathBuf::from(args.get(2).expect("file"));
            let (rate, pcm) = if p.extension().and_then(|e| e.to_str()) == Some("lscap") {
                let c = Capture::read(&p).unwrap();
                (c.header.sample_rate, c.pcm)
            } else {
                read_wav(&p).unwrap()
            };
            let mut m = LevelMeter::new(rate, 300.0, 3000.0);
            m.push(&pcm);
            let r = m.read();
            println!(
                "{}: {} Hz, {:.2} s, last 300 ms RMS L {:.3} R {:.3} dBFS (AES17), peak L {:.3} R {:.3} dBFS",
                p.display(),
                rate,
                pcm.len() as f64 / 2.0 / rate as f64,
                r.rms_dbfs[0],
                r.rms_dbfs[1],
                r.peak_dbfs[0],
                r.peak_dbfs[1]
            );
        }
        Some("headless") => {
            env_logger::Builder::from_env(env_logger::Env::default().default_filter_or("info")).init();
            let dir = PathBuf::from(args.get(2).cloned().unwrap_or_else(|| "ls-data".into()));
            std::fs::create_dir_all(&dir).unwrap();
            let core = AppCore::new(&dir, source_from_env());
            #[cfg(windows)]
            core.start_dial(None);
            listening_station_lib::lights::start(&dir, core.bus.clone());
            core.set_screenshot(Box::new(|path, meta| listening_station_lib::refframe::capture_rect(path, None, meta)));
            let rt = tokio::runtime::Runtime::new().unwrap();
            rt.block_on(server::serve(core, port_from_env(), None));
        }
        Some("lights") => {
            // ls-tool lights <data_dir> ['{"on":true}']: connects every lamp in lights.json and tapo.json, prints their state after
            // 15 s, then (optionally) sends one lights command and prints the state again 3 s later.
            let dir = PathBuf::from(args.get(2).cloned().unwrap_or_else(|| "ls-data".into()));
            let (bus, mut rx) = tokio::sync::broadcast::channel(256);
            listening_station_lib::lights::start(&dir, bus);
            std::thread::sleep(std::time::Duration::from_secs(15));   // Tapo discovery takes 10 s
            println!("{}", serde_json::to_string_pretty(&listening_station_lib::lights::state()).unwrap());
            if args.get(3).map(String::as_str) == Some("watch") {
                // ls-tool lights <data_dir> watch: prints each lamp whose state changes, for 90 s.
                let mut last = std::collections::HashMap::new();
                let end = std::time::Instant::now() + std::time::Duration::from_secs(90);
                while std::time::Instant::now() < end {
                    let Ok(listening_station_lib::core::OutEvent::Lights { lamps }) = rx.try_recv() else { std::thread::sleep(std::time::Duration::from_millis(100)); continue };
                    for l in lamps.as_array().into_iter().flatten() {
                        let k = l["id"].to_string(); let mut v = l.clone(); v.as_object_mut().map(|o| o.remove("dps"));
                        if last.get(&k).is_some_and(|p| p != &v) { println!("{:?} changed: {}", std::time::SystemTime::now(), v); }
                        last.insert(k, v);
                    }
                }
            } else if let Some(c) = args.get(3) {
                let c: serde_json::Value = serde_json::from_str(c).expect("command json");
                println!("command: {:?}", listening_station_lib::lights::command(&c));
                std::thread::sleep(std::time::Duration::from_secs(3));
                println!("{}", serde_json::to_string_pretty(&listening_station_lib::lights::state()).unwrap());
            }
        }
        Some("dial") => {
            // Listens to the Surface Dial for 30 s (works unfocused): prints each change of the button byte and the
            // running sum of rotation counts, so one full turn shows the counts per revolution.
            for l in listening_station_lib::dial::describe() { println!("descriptor: {l}"); }
            use std::sync::atomic::{AtomicI64, AtomicU8, Ordering::Relaxed};
            static SUM: AtomicI64 = AtomicI64::new(0); static B1: AtomicU8 = AtomicU8::new(0xff);
            listening_station_lib::dial::listen_raw(|r| {
                if r.len() < 4 { return; }
                SUM.fetch_add(i16::from_le_bytes([r[2], r[3]]) as i64, Relaxed);
                if B1.swap(r[1], Relaxed) != r[1] { println!("byte1 = {:02x}  (sum {})", r[1], SUM.load(Relaxed)); }
            }).unwrap_or_else(|e| { eprintln!("{e}"); std::process::exit(1) });
            println!("listening");
            let secs: u64 = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(30); for _ in 0..secs { std::thread::sleep(std::time::Duration::from_secs(1)); }
            println!("rotation sum {}", SUM.load(Relaxed));
        }
        _ => {
            eprintln!("usage: ls-tool wavs <dir> | level <file> | headless [data_dir] | dial");
            std::process::exit(2);
        }
    }
}
