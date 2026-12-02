//! Arimo Black CF, the open font that tracks the layout of Arial Black: its outlines are its own,
//! and every value of Arial Black that the layout reads, such as each glyph's advance, the line
//! values and the kerning, is Arial Black's, so that a document set in Arial Black breaks its
//! lines and pages in the same places with Arimo Black CF.
//!
//! Behind the feature `files`, the crate holds the one face of one build of Arimo Black CF as
//! bytes compiled into the program, from its own folder, with the build's version and the file's
//! SHA-256. Without it, the crate holds Arimo Black CF's description.

/// Arimo Black CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name, the build's version and file with its SHA-256, and for Arial Black the result
/// of each value that a check compared.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Arimo Black CF's build's `VERSION` and its `FILES`, one for its face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
