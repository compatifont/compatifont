//! Caladea Math CF, the open font that tracks the layout of Cambria Math: its outlines are its
//! own, and every value of Cambria Math that the layout reads, such as each glyph's advance, the
//! line values, the kerning and the numbers of its `MATH` table, is Cambria Math's, so that a
//! document set in Cambria Math breaks its lines and pages in the same places with Caladea Math CF.
//!
//! Behind the feature `files`, the crate holds the one face of one build of Caladea Math CF as
//! bytes compiled into the program, from its own folder, with the build's version and the file's
//! SHA-256. Without it, the crate holds Caladea Math CF's description.

/// Caladea Math CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name, the build's version and file with its SHA-256, and for Cambria Math the result
/// of each value that a check compared, whole and for the scripts whose values are all Cambria
/// Math's.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Caladea Math CF's build's `VERSION` and its `FILES`, one for its face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
