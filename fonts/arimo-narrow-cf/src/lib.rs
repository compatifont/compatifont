//! Arimo Narrow CF, the open font with the layout of Arial Narrow: its outlines are Arimo's,
//! squeezed across by one factor for the whole font, and every value of Arial Narrow that the
//! layout reads, such as each glyph's advance, the line values and the kerning, is Arial
//! Narrow's, so that a document set in Arial Narrow breaks its lines and pages in the same places
//! with Arimo Narrow CF.
//!
//! Behind the feature `files`, the crate holds the four faces of one build of Arimo Narrow CF as
//! bytes compiled into the program, from its own folder, with the build's version and each file's
//! SHA-256. Without it, the crate holds Arimo Narrow CF's description.

/// Arimo Narrow CF's description in the Compatifont format, `compatifont.toml` of this folder:
/// its family name, the build's version and files with their SHA-256, and for Arial Narrow the
/// result of each value that a check compared, whole and for the scripts whose values are all
/// Arial Narrow's.
pub const DESCRIPTION: &str = include_str!("../compatifont.toml");

// Arimo Narrow CF's build's `VERSION` and its `FILES`, one for each face.
#[cfg(feature = "files")]
include!(concat!(env!("CARGO_MANIFEST_DIR"), "/src/files.rs"));
