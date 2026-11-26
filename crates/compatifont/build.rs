//! With the feature `known`, turns the descriptions of the repository's folder `fonts` into one
//! JSON array in the build's output folder, which the crate compiles in, so that reading them
//! needs no TOML reader.

use std::error::Error;
use std::path::PathBuf;

fn main() -> Result<(), Box<dyn Error>> {
    if std::env::var_os("CARGO_FEATURE_KNOWN").is_none() {
        return Ok(());
    }
    let manifest = PathBuf::from(std::env::var("CARGO_MANIFEST_DIR")?);
    let fonts = manifest.join("../../fonts");
    println!("cargo::rerun-if-changed={}", fonts.display());
    let mut paths: Vec<PathBuf> = std::fs::read_dir(&fonts)?
        .map(|entry| entry.map(|entry| entry.path()))
        .collect::<Result<_, _>>()?;
    paths.retain(|path| {
        path.extension()
            .is_some_and(|extension| extension == "toml")
    });
    paths.sort();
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
