//! Readers (PLAN.md §1a item 6; docs/reader-contract.md): each is a folder `readers/<id>/` with a `manifest.toml`,
//! its own `params.toml` (merged into the registry at build, see build.rs) and its page. Station lists them from
//! their manifests and serves their files at `/readers/<id>/<file>`.
use serde_json::Value;
use std::path::PathBuf;

static BUNDLED: std::sync::OnceLock<PathBuf> = std::sync::OnceLock::new();

/// The installed app's copy (bundle resource `readers/`), used when no working-folder copy is found.
pub fn set_bundled(p: PathBuf) {
    let _ = BUNDLED.set(p);
}

/// The readers folder: `LS_READERS_DIR`, else beside the working folder in development (`readers` or `../readers`),
/// else the installed app's bundled copy.
pub fn dir() -> Option<PathBuf> {
    if let Ok(d) = std::env::var("LS_READERS_DIR") {
        return Some(PathBuf::from(d));
    }
    ["readers", "../readers"].into_iter().map(PathBuf::from).find(|p| p.is_dir()).or_else(|| BUNDLED.get().filter(|p| p.is_dir()).cloned())
}

/// Every reader's manifest, as JSON, sorted by id.
pub fn list() -> Vec<Value> {
    let Some(d) = dir() else { return vec![] };
    let mut out: Vec<Value> = std::fs::read_dir(d)
        .map(|it| {
            it.flatten()
                .filter_map(|e| std::fs::read_to_string(e.path().join("manifest.toml")).ok())
                .filter_map(|s| toml::from_str::<toml::Value>(&s).ok())
                .filter_map(|t| serde_json::to_value(t).ok())
                .collect()
        })
        .unwrap_or_default();
    out.sort_by(|a, b| a["id"].as_str().cmp(&b["id"].as_str()));
    out
}

/// The page that opens a reader, as a path Station serves.
pub fn entry(id: &str) -> Option<String> {
    list().into_iter().find(|m| m["id"] == id).and_then(|m| m["entry"].as_str().map(|e| format!("/readers/{id}/{e}")))
}

/// A file inside a reader's folder (no path tricks).
pub fn file(id: &str, name: &str) -> Option<PathBuf> {
    let ok = |s: &str| !s.is_empty() && !s.contains(['/', char::from(92u8)]) && !s.contains("..");
    (ok(id) && ok(name)).then(|| dir().map(|d| d.join(id).join(name))).flatten().filter(|p| p.is_file())
}
