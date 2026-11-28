//! Intos CF, the open font that tracks the layout of Aptos: its outlines are its own, and every
//! value of Aptos that the layout reads, such as each glyph's advance, the line values and the
//! kerning, is Aptos's, so that a document set in Aptos breaks its lines and pages in the same
//! places with Intos CF.
//!
//! Behind the feature `files`, the crate holds the four faces of one build of Intos CF as bytes
//! compiled into the program, from its own folder, with the build's version and each file's
//! SHA-256. Without it, the crate holds Intos CF's description.

/// Intos CF's description in the Compatifont format, `compatifont.toml` of this folder: its
/// family name, the build's version and files with their SHA-256, and for Aptos the result of
/// each value that a check compared, whole and for the scripts whose values are all Aptos's.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Intos CF's type `FontFile`, its build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
