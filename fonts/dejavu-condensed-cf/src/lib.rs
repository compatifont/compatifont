//! DejaVu Condensed CF, the open font that tracks the layout of Tahoma: its outlines are its own,
//! and every value of Tahoma that the layout reads, such as each glyph's advance, the line values
//! and the kerning, is Tahoma's, so that a document set in Tahoma breaks its lines and pages in
//! the same places with DejaVu Condensed CF.
//!
//! Behind the feature `files`, the crate holds the two faces of one build of DejaVu Condensed CF
//! as bytes compiled into the program, from its own folder, with the build's version and each
//! file's SHA-256. Without it, the crate holds DejaVu Condensed CF's description.

/// DejaVu Condensed CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name, the build's version and files with their SHA-256 values, and for Tahoma the
/// result of each value that a check compared.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// DejaVu Condensed CF's build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
