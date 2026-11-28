//! Curunír CF, the open font that tracks the layout of Courier New: its outlines are its own, and
//! every value of Courier New that the layout reads, such as each glyph's advance and the line
//! values, is Courier New's, so that a document set in Courier New breaks its lines and pages in
//! the same places with Curunír CF.
//!
//! Behind the feature `files`, the crate holds the four faces of one build of Curunír CF as bytes
//! compiled into the program, from its own folder, with the build's version and each file's
//! SHA-256. Without it, the crate holds Curunír CF's description.

/// Curunír CF's description in the Compatifont format, `compatifont.toml` of this folder: its
/// family name, the build's version and files with their SHA-256, and for Courier New the result
/// of each value that a check compared, whole and for the scripts whose values are all Courier
/// New's.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Curunír CF's type `FontFile`, its build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
