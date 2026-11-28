//! Noto Symbols CF, the open font for the symbols of Symbol, Wingdings, Wingdings 2, Wingdings 3
//! and Webdings: it holds each symbol at its own Unicode character, with the outline of a Noto font,
//! so that a layout that maps a symbol font's code to its character can draw the symbol without
//! the symbol font.
//!
//! Behind the feature `files`, the crate holds the face of one build of Noto Symbols CF as bytes
//! compiled into the program, from its own folder, with the build's version and the file's
//! SHA-256. Without it, the crate holds Noto Symbols CF's description.

/// Noto Symbols CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name and the build's version and file with its SHA-256. It names no matched font,
/// since the font stands in for the symbol fonts by a map of their characters.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Noto Symbols CF's type `FontFile`, its build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
