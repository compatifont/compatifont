//! Plumeria CF, the open font that tracks the layout of Leelawadee UI: its outlines are its
//! own, and every value of Leelawadee UI that the layout reads, such as each glyph's advance, the
//! line values and the kerning, is Leelawadee UI's, so that a document set in Leelawadee UI breaks
//! its lines and pages in the same places with Plumeria CF.
//!
//! Behind the feature `files`, the crate holds the two faces of one build of Plumeria CF as
//! bytes compiled into the program, from its own folder, with the build's version and each file's
//! SHA-256. Without it, the crate holds Plumeria CF's description.

/// Plumeria CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name, the build's version and files with their SHA-256, and for Leelawadee UI the
/// result of each value that a check compared.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Plumeria CF's build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
