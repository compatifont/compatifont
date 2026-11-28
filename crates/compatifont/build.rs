//! With the feature `known`, turns the descriptions of the repository's folders `fonts` (its own
//! fonts) and `examples` (other makers' fonts), the `compatifont.toml` of each font's folder, into
//! one JSON array in the build's output folder, which the crate compiles in, so that reading them
//! needs no TOML reader.

use std::error::Error;
use std::path::PathBuf;

fn main() -> Result<(), Box<dyn Error>> {
    if std::env::var_os("CARGO_FEATURE_KNOWN").is_none() {
        return Ok(());
    }
    let manifest = PathBuf::from(std::env::var("CARGO_MANIFEST_DIR")?);
    let mut paths: Vec<PathBuf> = Vec::new();
    for place in ["fonts", "examples"] {
        let folder = manifest.join("../..").join(place);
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
    let out = PathBuf::from(std::env::var("OUT_DIR")?).join("known.json");
    std::fs::write(out, serde_json::to_string(&descriptions)?)?;
    Ok(())
}
