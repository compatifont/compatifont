//! Tinos CF, the open font with the layout of Times New Roman: its outlines are its own, and every
//! value of Times New Roman that the layout reads, such as each glyph's advance, the line values
//! and the kerning, is Times New Roman's, so that a document set in Times New Roman breaks its
//! lines and pages in the same places with Tinos CF.
//!
//! Behind the feature `files`, the crate holds the four faces of one build of Tinos CF as bytes
//! compiled into the program, from its folder `fonts`, with the build's version and each file's
//! SHA-256. Without it, the crate holds Tinos CF's description.

/// Tinos CF's description in the Compatifont format, from the folder `fonts` of this repository:
/// its family name, the build's version and files with their SHA-256, and for Times New Roman the
/// result of each value that a check compared, whole and for the scripts whose values are all
/// Times New Roman's.
pub const DESCRIPTION: &str = include_str!("../../../fonts/tinos-cf.toml");

// Tinos CF's type `FontFile`, its build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/fonts/files.rs"));
