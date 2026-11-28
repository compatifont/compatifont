//! Intos Display CF, the open font that tracks the layout of Aptos Display: its outlines are its
//! own, and every value of Aptos Display that the layout reads, such as each glyph's advance, the
//! line values and the kerning, is Aptos Display's, so that a document set in Aptos Display breaks
//! its lines and pages in the same places with Intos Display CF.
//!
//! Behind the feature `files`, the crate holds the three faces of one build of Intos Display CF as
//! bytes compiled into the program, from its own folder, with the build's version and each file's
//! SHA-256. Without it, the crate holds Intos Display CF's description.

/// Intos Display CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name, the build's version and files with their SHA-256, and for Aptos Display the
/// result of each value that a check compared, whole and for the scripts whose values are all
/// Aptos Display's.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Intos Display CF's type `FontFile`, its build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
