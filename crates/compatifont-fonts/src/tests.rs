//! Tests of the open fonts: their files, their descriptions and the features that carry them.

use compatifont::{Description, Level};

use super::OpenFont;

/// The SHA-256 of `bytes`, in lowercase hexadecimal.
fn sha256(bytes: &[u8]) -> String {
    use sha2::{Digest, Sha256};
    use std::fmt::Write;
    Sha256::digest(bytes)
        .iter()
        .fold(String::new(), |mut hex, byte| {
            let _ = write!(hex, "{byte:02x}");
            hex
        })
}

#[test]
fn carries_the_open_fonts_whose_features_are_on() {
    let families: Vec<_> = OpenFont::all()
        .iter()
        .map(|font| {
            Description::from_toml(font.description)
                .unwrap()
                .family_name
        })
        .collect();
    let expected: &[&str] = &[
        #[cfg(feature = "arimo-cf")]
        "Arimo CF",
        #[cfg(feature = "arimo-black-cf")]
        "Arimo Black CF",
        #[cfg(feature = "arimo-narrow-cf")]
        "Arimo Narrow CF",
        #[cfg(feature = "tinos-cf")]
        "Tinos CF",
        #[cfg(feature = "celeborn-cf")]
        "Celeborn CF",
        #[cfg(feature = "caladea-cf")]
        "Caladea CF",
        #[cfg(feature = "caladea-math-cf")]
        "Caladea Math CF",
        #[cfg(feature = "intos-cf")]
        "Intos CF",
        #[cfg(feature = "intos-display-cf")]
        "Intos Display CF",
        #[cfg(feature = "curunir-cf")]
        "Curunír CF",
        #[cfg(feature = "gelasio-cf")]
        "Gelasio CF",
        #[cfg(feature = "sindar-cf")]
        "Sindar CF",
        #[cfg(feature = "comic-relief-cf")]
        "Comic Relief CF",
        #[cfg(feature = "tulkas-cf")]
        "Tulkas CF",
        #[cfg(feature = "plumeria-cf")]
        "Plumeria CF",
        #[cfg(feature = "noto-indic-cf")]
        "Noto Indic CF",
        #[cfg(feature = "noto-symbols-cf")]
        "Noto Symbols CF",
    ];
    assert_eq!(families, expected);
}

#[test]
fn holds_the_described_faces_of_each_open_font_with_the_checksums_of_their_bytes() {
    for font in OpenFont::all() {
        let description = Description::from_toml(font.description).unwrap();
        assert_eq!(
            font.files.len(),
            description.fonts.len(),
            "{}",
            font.version
        );
        for file in &font.files {
            assert_eq!(sha256(file.bytes), file.sha256, "{}", file.name);
        }
    }
}

#[test]
fn describes_each_open_font_with_its_build_and_files() {
    for font in OpenFont::all() {
        let description = Description::from_toml(font.description).unwrap();
        assert_eq!(description.version, font.version);
        for file in &font.files {
            let described = description.fonts.iter().find(|d| d.filename == file.name);
            let checksum = described.map(|d| d.sha256.as_str());
            assert_eq!(checksum, Some(file.sha256), "{}", file.name);
        }
    }
}

#[test]
fn describes_each_open_font_with_the_layout_of_its_family_for_some_scripts() {
    for text in [
        compatifont_arimo_cf::DESCRIPTION,
        compatifont_tinos_cf::DESCRIPTION,
    ] {
        let description = Description::from_toml(text).unwrap();
        let levels: Vec<_> = (description.compatible_with.iter())
            .map(|entry| (entry.scripts.is_some(), entry.level()))
            .collect();
        assert_eq!(
            levels,
            [(false, Some(Level::Widths)), (true, Some(Level::Layout))],
            "{}",
            description.family_name
        );
    }
}

#[test]
fn describes_the_symbol_font_with_its_one_face_and_no_matched_font() {
    let description = Description::from_toml(compatifont_noto_symbols_cf::DESCRIPTION).unwrap();
    assert_eq!(description.family_name, "Noto Symbols CF");
    assert_eq!(description.fonts.len(), 1);
    assert_eq!(
        description.compatible_with,
        [] as [compatifont::CompatibleWith; 0]
    );
}
