//! Arimo CF, the open font with the layout of Arial: its outlines are its own, and every value of
//! Arial that the layout reads, such as each glyph's advance, the line values and the kerning,
//! is Arial's, so that a document set in Arial breaks its lines and pages in the same places
//! with Arimo CF.
//!
//! Behind the feature `files`, the crate holds the four faces of one build of Arimo CF as bytes
//! compiled into the program, from its folder `fonts`, with the build's version and each file's
//! SHA-256. Without it, the crate holds Arimo CF's description.

/// Arimo CF's description in the Compatifont format, from the folder `fonts` of this repository:
/// its family name, the build's version and files with their SHA-256, and for Arial the result
/// of each value that a check compared, whole and for the scripts whose values are all Arial's.
pub const DESCRIPTION: &str = include_str!("../../../fonts/arimo-cf.toml");

// Arimo CF's type `FontFile`, its build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/fonts/files.rs"));
