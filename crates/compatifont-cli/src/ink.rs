//! Glyphs without ink. A program draws a character that a face maps to such a glyph as nothing,
//! where it would draw the character with another font if the face left it unmapped.

use std::collections::{BTreeSet, HashMap};

use read_fonts::TableProvider;
use read_fonts::collections::IntSet;
use read_fonts::model::glyph::outline::PathSink;
use read_fonts::types::GlyphId;
use skrifa::{DrawMemory, ScalerFont};
use unicode_properties::{GeneralCategory, UnicodeGeneralCategory};

use crate::face::Face;

/// The default ignorable code points of Unicode (`Default_Ignorable_Code_Point` in
/// `DerivedCoreProperties.txt`), first and last of each range: a program draws them as nothing
/// whatever their category.
const IGNORABLE: [(u32, u32); 17] = [
    (0x00AD, 0x00AD),
    (0x034F, 0x034F),
    (0x061C, 0x061C),
    (0x115F, 0x1160),
    (0x17B4, 0x17B5),
    (0x180B, 0x180F),
    (0x200B, 0x200F),
    (0x202A, 0x202E),
    (0x2060, 0x206F),
    (0x3164, 0x3164),
    (0xFE00, 0xFE0F),
    (0xFEFF, 0xFEFF),
    (0xFFA0, 0xFFA0),
    (0xFFF0, 0xFFF8),
    (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A),
    (0xE0000, 0xE0FFF),
];

/// Whether a program draws `c` with ink: a character outside the categories of controls, format
/// characters, surrogates, private use, unassigned code points and separators, which is not a
/// default ignorable code point.
pub fn visible(c: char) -> bool {
    let value = u32::from(c);
    let hidden = matches!(
        c.general_category(),
        GeneralCategory::Control
            | GeneralCategory::Format
            | GeneralCategory::Surrogate
            | GeneralCategory::PrivateUse
            | GeneralCategory::Unassigned
            | GeneralCategory::SpaceSeparator
            | GeneralCategory::LineSeparator
            | GeneralCategory::ParagraphSeparator
    );
    !hidden
        && !IGNORABLE
            .iter()
            .any(|&(first, last)| (first..=last).contains(&value))
}

/// The visible characters that `face` maps to a glyph without ink, from which no glyph
/// substitution of the face's `GSUB` leads to a glyph with ink.
pub fn inkless(face: &Face) -> BTreeSet<char> {
    let scaler = ScalerFont::unhinted(face.font.clone(), None);
    let mut inked: HashMap<GlyphId, bool> = HashMap::new();
    let mut has_ink = |glyph: GlyphId| *inked.entry(glyph).or_insert_with(|| draws(&scaler, glyph));
    let mut found = BTreeSet::new();
    for (&c, &glyph) in &face.characters {
        if visible(c) && !has_ink(glyph) && !reaches_ink(face, glyph, &mut has_ink) {
            found.insert(c);
        }
    }
    found
}

/// Whether some glyph that the substitutions of the face's `GSUB` reach from `glyph` alone draws
/// ink, by `has_ink`; none for a face without a readable `GSUB`.
fn reaches_ink(face: &Face, glyph: GlyphId, has_ink: &mut impl FnMut(GlyphId) -> bool) -> bool {
    let tables = face.font.tables();
    let (Ok(gsub), Ok(maxp)) = (tables.gsub(), tables.maxp()) else {
        return false;
    };
    let mut reached = IntSet::empty();
    reached.insert(glyph);
    let glyphs = u32::from(maxp.num_glyphs());
    if gsub
        .closure_glyphs_with_num_glyphs(&IntSet::all(), &mut reached, glyphs)
        .is_err()
    {
        return false;
    }
    reached.iter().any(|other| other != glyph && has_ink(other))
}

/// Whether the glyph's outline draws ink: a contour with more than one point. A contour of one
/// point draws none, and some fonts draw their spaces with one.
fn draws(scaler: &ScalerFont, glyph: GlyphId) -> bool {
    let mut sink = InkSink::default();
    scaler
        .outline(glyph)
        .is_some_and(|outline| outline.draw(DrawMemory::Scratch, &mut sink).is_ok())
        && sink.ink
}

/// A path sink that notes whether it receives a segment.
#[derive(Default)]
struct InkSink {
    ink: bool,
}

impl PathSink for InkSink {
    fn move_to(&mut self, _x: f32, _y: f32) {}

    fn line_to(&mut self, _x: f32, _y: f32) {
        self.ink = true;
    }

    fn quad_to(&mut self, _cx0: f32, _cy0: f32, _x: f32, _y: f32) {
        self.ink = true;
    }

    fn curve_to(&mut self, _cx0: f32, _cy0: f32, _cx1: f32, _cy1: f32, _x: f32, _y: f32) {
        self.ink = true;
    }

    fn close(&mut self) {}
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testfont::{TestFont, TestGlyph};

    const INK: [i16; 4] = [20, 0, 480, 700];
    const NO_INK: [i16; 4] = [0; 4];

    fn glyph(character: Option<char>, bounds: [i16; 4]) -> TestGlyph {
        TestGlyph {
            character,
            advance: 500,
            bounds,
        }
    }

    /// The inkless characters of a test font with `glyphs`, changed by `change`.
    fn inkless_of(glyphs: Vec<TestGlyph>, change: impl FnOnce(&mut TestFont)) -> BTreeSet<char> {
        let mut font = TestFont {
            glyphs,
            ..TestFont::default()
        };
        change(&mut font);
        let face = Face::from_bytes("test.ttf".to_owned(), font.build(), 0).unwrap();
        inkless(&face)
    }

    #[test]
    fn only_characters_that_a_program_draws_are_visible() {
        for c in ['A', '\u{301}', '\u{66A}', '\u{6D4}', '\u{FDFD}', '\u{20BF}'] {
            assert!(visible(c), "U+{:04X}", u32::from(c));
        }
        let hidden = [
            '\0',
            ' ',
            '\u{A0}',
            '\u{AD}',
            '\u{378}',
            '\u{61C}',
            '\u{200B}',
            '\u{200D}',
            '\u{2028}',
            '\u{2029}',
            '\u{3164}',
            '\u{E000}',
            '\u{FE0F}',
            '\u{E0041}',
        ];
        for c in hidden {
            assert!(!visible(c), "U+{:04X}", u32::from(c));
        }
    }

    #[test]
    fn a_visible_character_of_a_glyph_without_ink_is_inkless() {
        let glyphs = vec![
            glyph(Some('A'), INK),
            glyph(Some('\u{66A}'), NO_INK),
            glyph(Some(' '), NO_INK),
            glyph(Some('\u{200B}'), NO_INK),
        ];
        assert_eq!(inkless_of(glyphs, |_| ()), BTreeSet::from(['\u{66A}']));
    }

    #[test]
    fn a_substitution_to_a_glyph_with_ink_draws_the_character() {
        let glyphs = || {
            vec![
                glyph(Some('A'), INK),
                glyph(Some('\u{FDFD}'), NO_INK),
                glyph(None, INK),
                glyph(None, NO_INK),
            ]
        };
        let ink = inkless_of(glyphs(), |font| font.forms = vec![(b"ccmp", 2, 3)]);
        assert!(ink.is_empty(), "{ink:?}");
        let none = inkless_of(glyphs(), |font| font.forms = vec![(b"ccmp", 2, 4)]);
        assert_eq!(none, BTreeSet::from(['\u{FDFD}']));
    }

    #[test]
    fn a_ligature_with_another_character_leaves_the_character_alone_inkless() {
        let glyphs = vec![
            glyph(Some('A'), INK),
            glyph(Some('\u{FDFD}'), NO_INK),
            glyph(None, INK),
        ];
        let found = inkless_of(glyphs, |font| font.ligature = Some([2, 1, 3]));
        assert_eq!(found, BTreeSet::from(['\u{FDFD}']));
    }
}
