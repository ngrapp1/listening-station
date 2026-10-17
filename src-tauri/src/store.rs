//! Working parameter values, presets and A/B (PLAN.md §3b).
//!
//! * Working values live in memory and are persisted to `state.json` so they
//!   survive a restart.
//! * Presets are named snapshots per scope ("global" or a face), stored as
//!   plain JSON files in `presets/<scope>/<name>.json` — diffable and safe to
//!   hand-edit. One preset per scope is marked as the default.
//! * A/B: two preset names per scope; toggling swaps the working values.
//!   Presets are cached in memory so a toggle never touches the disk.

use crate::registry::Registry;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;

pub type Values = BTreeMap<String, Value>;

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct ScopeState {
    #[serde(default)]
    pub default_preset: Option<String>,
    #[serde(default)]
    pub active_preset: Option<String>,
    /// Working values differ from the active preset.
    #[serde(default)]
    pub modified: bool,
    #[serde(default)]
    pub ab: [Option<String>; 2],
    #[serde(default)]
    pub ab_current: usize,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
struct StateFile {
    #[serde(default)]
    version: u32,
    #[serde(default)]
    values: Values,
    #[serde(default)]
    face: Option<String>,
    #[serde(default)]
    scopes: BTreeMap<String, ScopeState>,
    #[serde(default)]
    lan_token: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct PresetFile {
    pub scope: String,
    pub name: String,
    pub values: Values,
}

pub struct ParamStore {
    reg: Arc<Registry>,
    dir: PathBuf,
    values: Values,
    pub face: String,
    pub scopes: BTreeMap<String, ScopeState>,
    pub lan_token: Option<String>,
    presets: BTreeMap<String, BTreeMap<String, Values>>,
    dirty: bool,
}

pub const FACTORY: &str = "factory";

pub fn sanitize_name(name: &str) -> Option<String> {
    let n: String = name.trim().chars().filter(|c| c.is_ascii_alphanumeric() || " _-".contains(*c)).collect();
    let n = n.trim().to_string();
    (!n.is_empty() && n.len() <= 64).then_some(n)
}

fn write_atomic(path: &Path, bytes: &[u8]) -> std::io::Result<()> {
    if let Some(p) = path.parent() {
        fs::create_dir_all(p)?;
    }
    let tmp = path.with_extension("tmp");
    fs::write(&tmp, bytes)?;
    fs::rename(&tmp, path)
}

impl ParamStore {
    pub fn open(reg: Arc<Registry>, dir: &Path, default_face: &str) -> Self {
        let mut s = ParamStore {
            values: reg.defaults(),
            reg,
            dir: dir.to_path_buf(),
            face: default_face.to_string(),
            scopes: BTreeMap::new(),
            lan_token: None,
            presets: BTreeMap::new(),
            dirty: false,
        };
        let mut scopes = vec!["global".to_string()];
        scopes.extend(s.reg.face_scopes());
        for scope in &scopes {
            s.scopes.entry(scope.clone()).or_default();
            s.load_presets_from_disk(scope);
            if s.presets.get(scope).map_or(true, |m| m.is_empty()) {
                // First run: write the registry defaults as the factory preset.
                let vals = s.scope_values_from(&s.reg.defaults(), scope);
                let _ = s.write_preset_file(scope, FACTORY, &vals);
                s.presets.entry(scope.clone()).or_default().insert(FACTORY.into(), vals);
                s.scopes.get_mut(scope).unwrap().default_preset = Some(FACTORY.into());
            }
        }
        match fs::read(s.state_path()).ok().and_then(|b| serde_json::from_slice::<StateFile>(&b).ok()) {
            Some(st) => {
                for (id, v) in &st.values {
                    if let Some(v) = s.reg.normalize(id, v) {
                        s.values.insert(id.clone(), v);
                    }
                }
                for (scope, ss) in st.scopes {
                    if s.scopes.contains_key(&scope) {
                        s.scopes.insert(scope, ss);
                    }
                }
                if let Some(f) = st.face {
                    s.face = f;
                }
                s.lan_token = st.lan_token;
            }
            None => {
                // No saved state: start from each scope's default preset.
                for scope in &scopes {
                    let name = s.scopes[scope].default_preset.clone();
                    if let Some(name) = name {
                        let _ = s.load_preset(scope, &name);
                    }
                }
                s.dirty = true;
            }
        }
        s
    }

    fn state_path(&self) -> PathBuf {
        self.dir.join("state.json")
    }

    fn preset_path(&self, scope: &str, name: &str) -> PathBuf {
        self.dir.join("presets").join(scope).join(format!("{name}.json"))
    }

    fn load_presets_from_disk(&mut self, scope: &str) {
        let map = self.presets.entry(scope.to_string()).or_default();
        map.clear();
        let Ok(rd) = fs::read_dir(self.dir.join("presets").join(scope)) else { return };
        for e in rd.flatten() {
            let p = e.path();
            if p.extension().and_then(|x| x.to_str()) != Some("json") {
                continue;
            }
            let Some(name) = p.file_stem().and_then(|x| x.to_str()).and_then(sanitize_name) else { continue };
            match fs::read(&p).map_err(|e| e.to_string()).and_then(|b| serde_json::from_slice::<PresetFile>(&b).map_err(|e| e.to_string())) {
                Ok(pf) => {
                    map.insert(name, pf.values);
                }
                Err(e) => log::warn!("ignoring preset {}: {e}", p.display()),
            }
        }
    }

    pub fn reload_presets(&mut self) {
        let scopes: Vec<String> = self.scopes.keys().cloned().collect();
        for s in scopes {
            self.load_presets_from_disk(&s);
        }
    }

    fn write_preset_file(&self, scope: &str, name: &str, vals: &Values) -> Result<(), String> {
        let pf = PresetFile { scope: scope.into(), name: name.into(), values: vals.clone() };
        let json = serde_json::to_vec_pretty(&pf).map_err(|e| e.to_string())?;
        write_atomic(&self.preset_path(scope, name), &json).map_err(|e| e.to_string())
    }

    /// Values belonging to `scope` that presets capture.
    fn scope_values_from(&self, src: &Values, scope: &str) -> Values {
        self.reg
            .params
            .iter()
            .filter(|p| p.scope == scope && p.preset)
            .filter_map(|p| src.get(&p.id).map(|v| (p.id.clone(), v.clone())))
            .collect()
    }

    pub fn values(&self) -> &Values {
        &self.values
    }

    pub fn get(&self, id: &str) -> Option<&Value> {
        self.values.get(id)
    }

    pub fn f64(&self, id: &str) -> f64 {
        self.values.get(id).and_then(|v| v.as_f64()).unwrap_or(0.0)
    }

    pub fn bool(&self, id: &str) -> bool {
        self.values.get(id).and_then(|v| v.as_bool()).unwrap_or(false)
    }

    /// Set one value. Returns the normalised value actually stored.
    pub fn set(&mut self, id: &str, v: &Value) -> Option<Value> {
        let nv = self.reg.normalize(id, v)?;
        let def = self.reg.get(id)?;
        if self.values.get(id) != Some(&nv) {
            self.values.insert(id.to_string(), nv.clone());
            self.dirty = true;
            if def.preset {
                if let Some(ss) = self.scopes.get_mut(&def.scope) {
                    ss.modified = true;
                }
            }
        }
        Some(nv)
    }

    /// Apply a map of values (unknown ids ignored). Returns what changed.
    /// `set`, plus the graphics tiers: choosing a tier in `render.quality`
    /// sets its levers; moving a lever by hand makes the quality "custom".
    /// Returns every value that changed.
    pub fn set_with_tiers(&mut self, id: &str, v: &Value) -> Option<Values> {
        use crate::registry::{CUSTOM, QUALITY};
        let before = self.values.get(id).cloned();
        let nv = self.set(id, v)?;
        let mut changed = Values::new();
        if before.as_ref() != Some(&nv) {
            changed.insert(id.to_string(), nv.clone());
        }
        if id == QUALITY {
            if let Some(t) = nv.as_str().and_then(|n| self.reg.tiers.get(n)).cloned() {
                changed.extend(self.apply(&t));
            }
        } else if before.as_ref() != Some(&nv) && self.reg.tiers.values().next().is_some_and(|t| t.contains_key(id)) {
            changed.extend(self.apply(&[(QUALITY.to_string(), Value::from(CUSTOM))].into_iter().collect()));
        }
        Some(changed)
    }

    pub fn apply(&mut self, vals: &Values) -> Values {
        let mut changed = Values::new();
        for (id, v) in vals {
            let Some(nv) = self.reg.normalize(id, v) else { continue };
            if self.values.get(id) != Some(&nv) {
                self.values.insert(id.clone(), nv.clone());
                changed.insert(id.clone(), nv);
            }
        }
        if !changed.is_empty() {
            self.dirty = true;
        }
        changed
    }

    pub fn preset_names(&self, scope: &str) -> Vec<String> {
        self.presets.get(scope).map(|m| m.keys().cloned().collect()).unwrap_or_default()
    }

    pub fn save_preset(&mut self, scope: &str, name: &str) -> Result<String, String> {
        let name = sanitize_name(name).ok_or("invalid preset name")?;
        if !self.scopes.contains_key(scope) {
            return Err(format!("unknown scope {scope}"));
        }
        let vals = self.scope_values_from(&self.values, scope);
        self.write_preset_file(scope, &name, &vals)?;
        self.presets.entry(scope.into()).or_default().insert(name.clone(), vals);
        let ss = self.scopes.get_mut(scope).unwrap();
        ss.active_preset = Some(name.clone());
        ss.modified = false;
        self.dirty = true;
        Ok(name)
    }

    /// Load a preset into the working values. Params missing from the preset
    /// fall back to registry defaults so a hand-trimmed file is still complete.
    pub fn load_preset(&mut self, scope: &str, name: &str) -> Result<Values, String> {
        let pv = self.presets.get(scope).and_then(|m| m.get(name)).ok_or(format!("no preset {scope}/{name}"))?.clone();
        let mut full = self.scope_values_from(&self.reg.defaults(), scope);
        full.extend(pv);
        let changed = self.apply(&full);
        let ss = self.scopes.get_mut(scope).unwrap();
        ss.active_preset = Some(name.to_string());
        ss.modified = false;
        self.dirty = true;
        Ok(changed)
    }

    pub fn delete_preset(&mut self, scope: &str, name: &str) -> Result<(), String> {
        if self.presets.get_mut(scope).and_then(|m| m.remove(name)).is_none() {
            return Err(format!("no preset {scope}/{name}"));
        }
        let _ = fs::remove_file(self.preset_path(scope, name));
        let ss = self.scopes.get_mut(scope).unwrap();
        if ss.default_preset.as_deref() == Some(name) {
            ss.default_preset = None;
        }
        if ss.active_preset.as_deref() == Some(name) {
            ss.active_preset = None;
        }
        for slot in ss.ab.iter_mut() {
            if slot.as_deref() == Some(name) {
                *slot = None;
            }
        }
        self.dirty = true;
        Ok(())
    }

    pub fn set_default(&mut self, scope: &str, name: &str) -> Result<(), String> {
        if !self.presets.get(scope).is_some_and(|m| m.contains_key(name)) {
            return Err(format!("no preset {scope}/{name}"));
        }
        self.scopes.get_mut(scope).unwrap().default_preset = Some(name.into());
        self.dirty = true;
        Ok(())
    }

    pub fn ab_assign(&mut self, scope: &str, slot: usize, name: &str) -> Result<(), String> {
        if slot > 1 {
            return Err("slot must be 0 (A) or 1 (B)".into());
        }
        if !self.presets.get(scope).is_some_and(|m| m.contains_key(name)) {
            return Err(format!("no preset {scope}/{name}"));
        }
        self.scopes.get_mut(scope).ok_or("unknown scope")?.ab[slot] = Some(name.into());
        self.dirty = true;
        Ok(())
    }

    /// Switch to the other A/B slot. Returns the changed values.
    ///
    /// If the working values are exactly one slot's preset, the other slot is
    /// loaded, so the first press always changes what is on screen.
    pub fn ab_toggle(&mut self, scope: &str) -> Result<Values, String> {
        let ss = self.scopes.get(scope).ok_or("unknown scope")?;
        let showing = if ss.modified { None } else { ss.active_preset.as_ref() };
        let next = match showing {
            Some(a) if ss.ab[0].as_ref() == Some(a) => 1,
            Some(a) if ss.ab[1].as_ref() == Some(a) => 0,
            _ => 1 - ss.ab_current,
        };
        let name = ss.ab[next].clone().ok_or("assign both A and B first")?;
        let changed = self.load_preset(scope, &name)?;
        self.scopes.get_mut(scope).unwrap().ab_current = next;
        Ok(changed)
    }

    pub fn set_face(&mut self, face: &str) {
        if self.face != face {
            self.face = face.to_string();
            self.dirty = true;
        }
    }

    pub fn set_lan_token(&mut self, t: Option<String>) {
        self.lan_token = t;
        self.dirty = true;
    }

    /// All look values (every scope, preset-able params only), for reference frames.
    pub fn look_snapshot(&self) -> Values {
        self.reg
            .params
            .iter()
            .filter(|p| p.preset)
            .filter_map(|p| self.values.get(&p.id).map(|v| (p.id.clone(), v.clone())))
            .collect()
    }

    /// Persist working state if it changed. Called periodically.
    pub fn flush(&mut self) -> Result<bool, String> {
        if !self.dirty {
            return Ok(false);
        }
        let st = StateFile {
            version: 1,
            values: self.values.clone(),
            face: Some(self.face.clone()),
            scopes: self.scopes.clone(),
            lan_token: self.lan_token.clone(),
        };
        let json = serde_json::to_vec_pretty(&st).map_err(|e| e.to_string())?;
        write_atomic(&self.state_path(), &json).map_err(|e| e.to_string())?;
        self.dirty = false;
        Ok(true)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::Instant;

    fn tmpdir(tag: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("ls-store-{tag}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&d);
        d
    }

    #[test]
    fn graphics_tiers_set_levers_and_hand_edits_go_custom() {
        let dir = tmpdir("tiers");
        let reg = Arc::new(Registry::load().unwrap());
        let mut st = ParamStore::open(reg, &dir, "debug");
        use serde_json::json;
        let ch = st.set_with_tiers("render.quality", &json!("efficient")).unwrap();
        assert_eq!(ch.get("render.max_fps"), Some(&json!(30)));
        assert_eq!(st.values()["render.fsr_mode"], json!(4));
        let ch = st.set_with_tiers("render.max_fps", &json!(45)).unwrap();
        assert_eq!(ch.get("render.quality"), Some(&json!("custom")));
        let ch = st.set_with_tiers("render.quality", &json!("balanced")).unwrap();
        assert_eq!(ch.get("render.max_fps"), Some(&json!(60)));
        assert_eq!(st.values()["render.quality"], json!("balanced"));
    }

    #[test]
    fn values_persist_across_restart() {
        let dir = tmpdir("persist");
        let reg = Arc::new(Registry::load().unwrap());
        {
            let mut s = ParamStore::open(reg.clone(), &dir, "debug");
            assert_eq!(s.f64("ground.luma"), 0.012);
            s.set("ground.luma", &Value::from(0.03)).unwrap();
            s.flush().unwrap();
        }
        let s = ParamStore::open(reg, &dir, "debug");
        assert_eq!(s.f64("ground.luma"), 0.03);
    }

    #[test]
    fn presets_and_ab_toggle() {
        let dir = tmpdir("ab");
        let reg = Arc::new(Registry::load().unwrap());
        let mut s = ParamStore::open(reg, &dir, "debug");
        assert!(s.preset_names("global").contains(&FACTORY.to_string()));
        s.set("ground.luma", &Value::from(0.02)).unwrap();
        s.save_preset("global", "dim").unwrap();
        s.set("ground.luma", &Value::from(0.05)).unwrap();
        s.save_preset("global", "bright").unwrap();
        s.ab_assign("global", 0, "dim").unwrap();
        s.ab_assign("global", 1, "bright").unwrap();
        // "bright" (B) is showing, so the first toggle must switch to A.
        let t = Instant::now();
        let ch = s.ab_toggle("global").unwrap();
        let first = t.elapsed();
        assert_eq!(s.f64("ground.luma"), 0.02);
        assert_eq!(ch.get("ground.luma"), Some(&Value::from(0.02)));
        s.ab_toggle("global").unwrap();
        assert_eq!(s.f64("ground.luma"), 0.05);
        s.ab_toggle("global").unwrap();
        assert_eq!(s.f64("ground.luma"), 0.02);
        assert!(first.as_millis() < 100, "A/B took {first:?}");
        // hand-edited preset: unknown key and out-of-range value
        let p = dir.join("presets/global/hand.json");
        fs::write(&p, r#"{"scope":"global","name":"hand","values":{"ground.luma":9,"bogus":1}}"#).unwrap();
        s.reload_presets();
        s.load_preset("global", "hand").unwrap();
        assert_eq!(s.f64("ground.luma"), 0.08);
        // system params are not captured by presets
        let f: PresetFile = serde_json::from_slice(&fs::read(dir.join("presets/global/dim.json")).unwrap()).unwrap();
        assert!(!f.values.contains_key("system.lan_panel"));
        assert!(f.values.contains_key("ground.luma"));
    }
}
