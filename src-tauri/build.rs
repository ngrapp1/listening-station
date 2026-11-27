// The registry the engine embeds: registry/params.toml plus every reader's own readers/<id>/params.toml (PLAN.md §1a:
// a reader is a folder; adding one never edits the engine).
fn main() {
    let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let mut reg = std::fs::read_to_string(root.join("registry/params.toml")).expect("registry/params.toml");
    println!("cargo:rerun-if-changed=../registry/params.toml");
    println!("cargo:rerun-if-changed=../readers");
    let mut dirs: Vec<_> = std::fs::read_dir(root.join("readers")).map(|d| d.flatten().map(|e| e.path()).collect()).unwrap_or_default();
    dirs.sort();
    for d in dirs {
        let p = d.join("params.toml");
        if let Ok(s) = std::fs::read_to_string(&p) {
            println!("cargo:rerun-if-changed={}", p.display());
            reg.push_str(&format!("\n# ---- {} ----\n", p.display()));
            reg.push_str(&s);
        }
    }
    std::fs::write(std::path::Path::new(&std::env::var("OUT_DIR").unwrap()).join("registry.toml"), reg).unwrap();
    tauri_build::build()
}
