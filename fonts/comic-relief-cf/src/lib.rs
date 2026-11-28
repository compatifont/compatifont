//! Comic Relief CF, the open font that tracks the layout of Comic Sans MS: its outlines are its
//! own, and every value of Comic Sans MS that the layout reads, such as each glyph's advance, the
//! line values and the kerning, is Comic Sans MS's, so that a document set in Comic Sans MS breaks
//! its lines and pages in the same places with Comic Relief CF.
//!
//! Behind the feature `files`, the crate holds the four faces of one build of Comic Relief CF as
//! bytes compiled into the program, from its own folder, with the build's version and each file's
//! SHA-256. Without it, the crate holds Comic Relief CF's description.

/// Comic Relief CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name, the build's version and files with their SHA-256, and for Comic Sans MS the
/// result of each value that a check compared, whole and for the scripts whose values are all
/// Comic Sans MS's.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Comic Relief CF's build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
