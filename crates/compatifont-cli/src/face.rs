//! One face of a font file, with the names and values that the command compares.

use std::collections::BTreeMap;
use std::fmt::Write as _;
use std::path::Path;

use read_fonts::TableProvider;
use read_fonts::model::Font;
use read_fonts::types::{GlyphId, NameId, Tag};
use sha2::{Digest, Sha256};

use crate::Failure;

/// One face of a font file.
pub struct Face {
    /// The file name, with `#N` after it for the N-th face of a collection.
    pub label: String,
    /// The SHA-256 of the whole file, in lowercase hexadecimal.
    pub sha256: String,
    /// The face.
    pub font: Font,
    /// The file's bytes and the face's index in it, for the tables that `font` does not give.
    file: (Vec<u8>, u32),
    /// The typographic family name: name ID 16, else 1.
    pub family_name: String,
    /// The typographic subfamily name: name ID 17, else 2.
    pub subfamily_name: String,
    /// The family and subfamily names of name IDs 1 and 2.
    legacy: (String, String),
    /// Name ID 4.
    pub full_name: String,
    /// Name ID 6.
    pub post_script_name: String,
    /// Name ID 5, without the word "Version" and anything after the number.
    pub version: String,
    /// `OS/2.usWeightClass`, 400 without an `OS/2` table.
    pub weight: u16,
    /// Bit 0 of `OS/2.fsSelection`.
    pub italic: bool,
    /// The characters that the face maps, with their glyphs.
    pub characters: BTreeMap<char, GlyphId>,
}

impl Face {
    /// Reads the face that `spec` names: a path, with `#N` after it for the N-th face of a
    /// collection.
    pub fn read(spec: &str) -> Result<Self, Failure> {
        let (path, index) = match spec.rsplit_once('#') {
            Some((path, index)) => (
                path,
                index
                    .parse::<u32>()
                    .map_err(|_| Failure::usage(format!("{spec}: #N must be a number")))?,
            ),
            None => (spec, 0),
        };
        let bytes =
            std::fs::read(path).map_err(|error| Failure::input(format!("{path}: {error}")))?;
        let name = Path::new(path).file_name().map_or_else(
            || path.to_owned(),
            |name| name.to_string_lossy().into_owned(),
        );
        let label = if spec.contains('#') {
            format!("{name}#{index}")
        } else {
            name
        };
        Self::from_bytes(label, bytes, index)
    }

    /// Reads face `index` of `bytes`.
    pub fn from_bytes(label: String, bytes: Vec<u8>, index: u32) -> Result<Self, Failure> {
        let sha256 = hex(&Sha256::digest(&bytes));
        let font = Font::new(bytes.clone(), index)
            .ok_or_else(|| Failure::input(format!("{label}: no font")))?;
        let name = |ids: &[NameId]| -> String {
            ids.iter()
                .find_map(|&id| {
                    let text: String = font
                        .names()
                        .get(id)?
                        .english_or_first()?
                        .name()
                        .chars()
                        .collect();
                    (!text.is_empty()).then_some(text)
                })
                .unwrap_or_default()
        };
        let family_name = name(&[NameId::TYPOGRAPHIC_FAMILY_NAME, NameId::FAMILY_NAME]);
        let subfamily_name = name(&[NameId::TYPOGRAPHIC_SUBFAMILY_NAME, NameId::SUBFAMILY_NAME]);
        let legacy = (
            name(&[NameId::FAMILY_NAME]),
            name(&[NameId::SUBFAMILY_NAME]),
        );
        let full_name = name(&[NameId::FULL_NAME]);
        let post_script_name = name(&[NameId::POSTSCRIPT_NAME]);
        let version = version_number(&name(&[NameId::VERSION_STRING])).to_owned();
        let (weight, italic) = font.tables().os2().map_or((400, false), |os2| {
            (os2.us_weight_class(), os2.fs_selection().bits() & 1 == 1)
        });
        let characters = font
            .charmap()
            .unicodes()
            .filter_map(|(code, glyph)| char::from_u32(code).map(|c| (c, glyph)))
            .collect();
        Ok(Self {
            label,
            sha256,
            font,
            file: (bytes, index),
            family_name,
            subfamily_name,
            legacy,
            full_name,
            post_script_name,
            version,
            weight,
            italic,
            characters,
        })
    }

    /// The face under the names by which `family` names it: its typographic names, else its
    /// names of name IDs 1 and 2, by which documents name a family such as Arial Narrow, whose
    /// typographic family is Arial; None when neither is `family`.
    pub fn named(mut self, family: &str) -> Option<Self> {
        if self.family_name.eq_ignore_ascii_case(family) {
            return Some(self);
        }
        if !self.legacy.0.eq_ignore_ascii_case(family) {
            return None;
        }
        let (family_name, subfamily_name) = std::mem::take(&mut self.legacy);
        Some(Self {
            family_name,
            subfamily_name,
            ..self
        })
    }

    /// The face's units per em.
    pub fn units_per_em(&self) -> u16 {
        self.font.units_per_em()
    }

    /// The bytes of the table `tag`, `None` when the face lacks it.
    pub fn table(&self, tag: [u8; 4]) -> Option<&[u8]> {
        let (bytes, index) = &self.file;
        let font = read_fonts::FontRef::from_index(bytes, *index).ok()?;
        font.data_for_tag(Tag::new(&tag))
            .map(|data| data.as_bytes())
    }
}

/// The version number in a version string: without a leading "Version", up to the first
/// semicolon or space.
pub fn version_number(text: &str) -> &str {
    let text = text.trim();
    let text = if text.len() >= 8 && text[..8].eq_ignore_ascii_case("version ") {
        text[8..].trim_start()
    } else {
        text
    };
    text.split([';', ' ']).next().unwrap_or_default()
}

/// `bytes` in lowercase hexadecimal.
pub fn hex(bytes: &[u8]) -> String {
    bytes
        .iter()
        .fold(String::with_capacity(2 * bytes.len()), |mut text, byte| {
            let _ = write!(text, "{byte:02x}");
            text
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn version_numbers_lose_the_word_and_the_rest() {
        assert_eq!(version_number("Version 2.1.5"), "2.1.5");
        assert_eq!(version_number("version 7.06; 2019"), "7.06");
        assert_eq!(
            version_number("1.103; Beta1; all basic design good"),
            "1.103"
        );
        assert_eq!(version_number(""), "");
    }

    #[test]
    fn a_missing_file_or_no_font_is_an_input_failure() {
        assert!(Face::read("/nonexistent/file.ttf").is_err());
        assert!(Face::read("file.ttc#x").is_err());
        assert!(Face::from_bytes("x".to_owned(), vec![0; 12], 0).is_err());
    }
}
