//! With the feature `known`, turns the descriptions of the repository's folders `fonts` (its own
//! fonts) and `examples` (other makers' fonts), the `compatifont.toml` of each font's folder, into
//! one JSON array in the build's output folder, which the crate compiles in, so that reading them
//! needs no TOML reader. When packaged outside the workspace (such as from crates.io), falls back
//! to the bundled `data/known.json` snapshot included in the crate.

use std::error::Error;
use std::path::{Path, PathBuf};

fn main() -> Result<(), Box<dyn Error>> {
    if std::env::var_os("CARGO_FEATURE_KNOWN").is_none() {
        return Ok(());
    }
    let manifest = PathBuf::from(std::env::var("CARGO_MANIFEST_DIR")?);
    let out = PathBuf::from(std::env::var("OUT_DIR")?).join("known.json");
    let workspace_root = manifest.join("../..");
    if workspace_root.join("fonts").is_dir() && workspace_root.join("examples").is_dir() {
        let json = collect_workspace_descriptions(&workspace_root)?;
        std::fs::write(out, json)?;
        return Ok(());
    }
    let bundled = manifest.join("data/known.json");
    println!("cargo::rerun-if-changed={}", bundled.display());
    std::fs::copy(&bundled, &out)?;
    Ok(())
}

fn collect_workspace_descriptions(workspace_root: &Path) -> Result<String, Box<dyn Error>> {
    let mut paths: Vec<PathBuf> = Vec::new();
    for place in ["fonts", "examples"] {
        let folder = workspace_root.join(place);
        println!("cargo::rerun-if-changed={}", folder.display());
        for entry in std::fs::read_dir(&folder)? {
            paths.push(entry?.path().join("compatifont.toml"));
        }
    }
    paths.retain(|path| path.is_file());
    paths.sort_by_key(|path| {
        path.parent()
            .and_then(|folder| folder.file_name())
            .map(ToOwned::to_owned)
    });
    let mut descriptions = Vec::new();
    for path in &paths {
        let text = std::fs::read_to_string(path)?;
        let value: toml::Value =
            toml::from_str(&text).map_err(|error| format!("{}: {error}", path.display()))?;
        descriptions.push(serde_json::to_value(value)?);
    }
    Ok(serde_json::to_string(&descriptions)?)
}
