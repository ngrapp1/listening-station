//! The evening (docs/milestone-instrument.md step 4): the listening session kept by the engine, on disk, so it survives
//! a restart of Station and every reader sees the same one. A port of the round-10 Evening board's `eveUpdate`
//! (docs/dots-10/i2.js), fed by the shared signals instead of the page's own analysis:
//! one record per track (title, artist, key, tempo, start, length) with its loudness and brightness every half second.
//! Differences from the page: a track is only recorded once sound is arriving and the player has said what it is (no
//! "Windows audio" records); a track joined part-way records the part not heard as 0, not as the level on arrival; and a
//! gap of more than `gap_h` hours without sound starts a new evening (the previous one is kept as `evening-<start>.json`).

use super::signals::SignalFrame;
use serde::{Deserialize, Serialize};
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

const MAX_TRACKS: usize = 40; // as the page
const SAVE_EVERY_S: f64 = 10.0; // as the page

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct TrackRec {
    /// The track's identity (name and rounded length), so a restart continues the same record.
    #[serde(default)]
    pub k: String,
    pub title: String,
    pub artist: String,
    pub album: String,
    pub key: String,
    pub bpm: f64,
    /// Unix milliseconds when the track started this evening.
    pub start: u64,
    pub dur: f64,
    /// Level and spectral centroid (0..1), one value per half second of song time.
    pub lv: Vec<f32>,
    pub cn: Vec<f32>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct EveningFile {
    /// Unix milliseconds of the evening's first sound, and of its latest.
    pub started: u64,
    pub last_sound: u64,
    pub tracks: Vec<TrackRec>,
}

pub struct Evening {
    path: PathBuf,
    gap_ms: u64,
    pub file: EveningFile,
    saved: f64,
}

fn now_ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis() as u64).unwrap_or(0)
}

impl Evening {
    /// Opens `<dir>/evening.json`, continuing it if its last sound is within `gap_h` hours.
    pub fn open(dir: &std::path::Path, gap_h: f64) -> Evening {
        let path = dir.join("evening.json");
        let gap_ms = (gap_h.max(0.0) * 3_600_000.0) as u64;
        let file = std::fs::read_to_string(&path).ok().and_then(|s| serde_json::from_str::<EveningFile>(&s).ok()).unwrap_or_default();
        let mut e = Evening { path, gap_ms, file, saved: 0.0 };
        if !e.file.tracks.is_empty() && now_ms().saturating_sub(e.file.last_sound) > gap_ms {
            e.archive();
        }
        e
    }

    fn archive(&mut self) {
        let old = std::mem::take(&mut self.file);
        if !old.tracks.is_empty() {
            let to = self.path.with_file_name(format!("evening-{}.json", old.started));
            let _ = std::fs::write(to, serde_json::to_string(&old).unwrap_or_default());
        }
        self.save_now();
    }

    fn save_now(&self) {
        let (path, s) = (self.path.clone(), serde_json::to_string(&self.file).unwrap_or_default());
        // off the audio thread; the file is small (40 tracks at most)
        std::thread::spawn(move || {
            let tmp = path.with_extension("json.tmp");
            if std::fs::write(&tmp, s).is_ok() {
                let _ = std::fs::rename(&tmp, &path);
            }
        });
    }

    /// One shared-signals frame. `dt` is the frame's length in seconds.
    pub fn update(&mut self, f: &SignalFrame, dt: f64) {
        if !f.active || f.name == "Live · Windows audio" {
            return;
        }
        let now = now_ms();
        if !self.file.tracks.is_empty() && now.saturating_sub(self.file.last_sound) > self.gap_ms {
            self.archive();
        }
        if self.file.started == 0 {
            self.file.started = now;
        }
        self.file.last_sound = now;
        // a track is its name (not its length, which a browser stream grows every second); the same name played again
        // from the start is a new record
        let key = f.name.clone();
        let again = self.file.tracks.last().is_some_and(|c| c.k == key && f.time < 5.0 && (c.lv.len() as f64) / 2.0 > f.time + 10.0);
        let new_track = again || self.file.tracks.last().is_none_or(|c| c.k != key);
        if new_track {
            let title = if f.title.is_empty() { "Untitled".to_string() } else { f.title.clone() };
            self.file.tracks.push(TrackRec { k: key, title, artist: f.artist.clone(), album: f.album.clone(), key: String::new(), bpm: 0.0, start: now, dur: f.duration, lv: vec![], cn: vec![] });
            if self.file.tracks.len() > MAX_TRACKS {
                self.file.tracks.remove(0);
            }
        }
        let unheard = new_track;
        let c = self.file.tracks.last_mut().unwrap();
        c.key = f.key.clone();
        c.bpm = f.bpm.round();
        c.dur = f.duration;
        let (mut w, mut t) = (0f32, 0f32);
        for (k, b) in f.bands.iter().enumerate() {
            w += b;
            t += b * k as f32 / 63.0;
        }
        let cn = if w > 0.01 { t / w } else { 0.3 };
        let want = ((f.time * 2.0).floor().max(0.0) as usize).min(2 * 3600 * 2);
        if unheard && want > 0 {
            // joined part-way: what came before was not heard
            c.lv.resize(want - 1, 0.0);
            c.cn.resize(want - 1, 0.0);
        }
        while c.lv.len() < want {
            c.lv.push((f.level * 100.0).round() / 100.0);
            c.cn.push((cn * 100.0).round() / 100.0);
        }
        self.saved += dt;
        if new_track || self.saved > SAVE_EVERY_S {
            self.saved = 0.0;
            self.save_now();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::engine::signals::{Analyzer, MediaIn};

    fn music(secs: f64, hz: f64) -> Vec<f32> {
        (0..(48_000.0 * secs) as usize).flat_map(|i| { let s = (2.0 * std::f64::consts::PI * hz * i as f64 / 48_000.0).sin() as f32 * 0.3; [s, s] }).collect()
    }

    #[test]
    fn tracks_are_recorded_saved_and_continued_after_a_restart() {
        let dir = std::env::temp_dir().join(format!("ls-evening-{}", now_ms()));
        std::fs::create_dir_all(&dir).unwrap();
        let mut a = Analyzer::new(48_000);
        let mut e = Evening::open(&dir, 3.0);
        for (title, hz) in [("One", 220.0), ("Two", 330.0)] {
            let m = MediaIn { available: true, playing: true, title: title.into(), artist: "A".into(), duration_s: 100.0, ..Default::default() };
            for f in a.push(&music(3.0, hz), &m) {
                e.update(&f, 1.0 / 120.0);
            }
        }
        assert_eq!(e.file.tracks.iter().map(|t| t.title.as_str()).collect::<Vec<_>>(), ["One", "Two"]);
        assert!((5..=7).contains(&e.file.tracks[0].lv.len()), "half-second samples: {}", e.file.tracks[0].lv.len());
        std::thread::sleep(std::time::Duration::from_millis(300)); // the save runs off the calling thread
        let again = Evening::open(&dir, 3.0);
        assert_eq!(again.file.tracks.len(), 2, "continued after a restart");
        let fresh = Evening::open(&dir, 0.0);
        assert!(fresh.file.tracks.is_empty(), "a long gap starts a new evening");
        assert!(std::fs::read_dir(&dir).unwrap().any(|d| d.unwrap().file_name().to_string_lossy().starts_with("evening-")), "the old one is kept");
        let _ = std::fs::remove_dir_all(&dir);
    }
}
