//! Comparing a described face with a matched face, item by item.

mod device;
mod glyphs;
mod kerning;
mod math;
mod shaping;
mod tally;
mod values;

use std::collections::{BTreeMap, BTreeSet};

use compatifont::{CheckedItem, Item, Script};
use read_fonts::types::GlyphId;

use crate::face::Face;
pub use tally::{Difference, Tallies};

/// A described face and the matched face that it replaces.
pub struct Pair<'a> {
    /// The described face.
    pub described: &'a Face,
    /// The matched face.
    pub matched: &'a Face,
    /// The factor that turns the described face's units into the matched face's units.
    scale: f64,
    /// The characters that both faces map.
    shared: BTreeSet<char>,
    /// The script whose differing shaping samples the check lists (`--list`).
    list: Option<Script>,
}

impl<'a> Pair<'a> {
    /// Pairs `described` with `matched`.
    pub fn new(described: &'a Face, matched: &'a Face) -> Self {
        let shared = described
            .characters
            .keys()
            .filter(|c| matched.characters.contains_key(c))
            .copied()
            .collect();
        Self {
            described,
            matched,
            scale: f64::from(matched.units_per_em()) / f64::from(described.units_per_em()),
            shared,
            list: None,
        }
    }

    /// The pair, listing the shaping samples of `script` whose `GSUB` or `GPOS` differs.
    #[must_use]
    pub fn listing(self, script: Option<Script>) -> Self {
        Self {
            list: script,
            ..self
        }
    }

    /// The difference of two lengths in font units, in the matched face's units. A described
    /// value that is the matched value rounded to the described face's units has no difference:
    /// it is the nearest value that the described face can hold.
    fn length(&self, described: f64, matched: f64) -> Difference {
        let difference = described * self.scale - matched;
        if difference.abs() <= self.scale / 2.0 {
            Difference::Size(0.0)
        } else {
            Difference::Size(difference)
        }
    }

    /// The difference of two values that are compared as they are, such as pixels, flags and
    /// classes.
    fn exact(described: f64, matched: f64) -> Difference {
        Difference::Size(described - matched)
    }

    /// The glyphs of a shared character in the described and the matched face.
    fn glyphs(&self, c: char) -> (GlyphId, GlyphId) {
        (
            self.described
                .characters
                .get(&c)
                .copied()
                .unwrap_or_default(),
            self.matched.characters.get(&c).copied().unwrap_or_default(),
        )
    }

    /// Measures every item of the pair.
    pub fn measure(&self) -> Tallies {
        let mut tallies = Tallies::default();
        values::measure(self, &mut tallies);
        glyphs::measure(self, &mut tallies);
        device::measure(self, &mut tallies);
        kerning::measure(self, &mut tallies);
        math::measure(self, &mut tallies);
        shaping::measure(self, &mut tallies);
        tallies
    }
}

/// The ISO 15924 script of `c`: `Zyyy` for characters that many scripts share and `Zinh` for
/// marks that take the script of their base.
pub fn script_of(c: char) -> Option<Script> {
    use unicode_script::UnicodeScript;
    c.script().short_name().parse().ok()
}

/// The script of a sequence of characters: that of its first character of one script, else
/// that of its first character.
pub fn script_of_text(text: &str) -> Option<Script> {
    let mut scripts = text.chars().filter_map(script_of);
    let first = scripts.clone().next();
    scripts
        .find(|script| !matches!(script.code(), "Zyyy" | "Zinh"))
        .or(first)
}

/// Measures every pair, one thread for each, and gives the checked items.
pub fn measure_all(pairs: &[Pair<'_>], tolerance: u32) -> BTreeMap<Item, CheckedItem> {
    let mut all = Tallies::default();
    std::thread::scope(|scope| {
        let running: Vec<_> = pairs
            .iter()
            .map(|pair| scope.spawn(move || pair.measure()))
            .collect();
        for thread in running {
            // A measuring thread panics only on a fault of this program; pass it on.
            match thread.join() {
                Ok(tallies) => all.merge(&tallies),
                Err(panic) => std::panic::resume_unwind(panic),
            }
        }
    });
    all.into_items(tolerance)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testfont::{TestFont, TestGlyph, TestMath};
    use compatifont::ItemResult;

    fn face(font: &TestFont) -> Face {
        Face::from_bytes("test.ttf".to_owned(), font.build(), 0).unwrap()
    }

    /// The results of comparing `described` with `matched`.
    fn results(
        described: &TestFont,
        matched: &TestFont,
        tolerance: u32,
    ) -> BTreeMap<Item, CheckedItem> {
        let (described, matched) = (face(described), face(matched));
        measure_all(&[Pair::new(&described, &matched)], tolerance)
    }

    fn result(items: &BTreeMap<Item, CheckedItem>, item: Item) -> ItemResult {
        items[&item].result
    }

    #[test]
    fn a_font_equals_itself_in_every_item_it_has() {
        let items = results(&TestFont::full(), &TestFont::full(), 0);
        assert_eq!(items.len(), Item::all().count());
        for (item, checked) in &items {
            assert_eq!(checked.result, ItemResult::Equal, "{item:?}");
        }
        let plain = results(&TestFont::default(), &TestFont::default(), 0);
        for item in [
            Item::Kern,
            Item::GposKern,
            Item::Hdmx,
            Item::Gasp,
            Item::Vdmx,
            Item::Ltsh,
            Item::Vhea,
            Item::Vmtx,
            Item::Vorg,
            Item::Math,
        ] {
            assert_eq!(result(&plain, item), ItemResult::Absent, "{item:?}");
        }
    }

    #[test]
    fn lengths_compare_in_the_matched_units() {
        let mut scaled = TestFont::full();
        scaled.units_per_em = 2000;
        scaled.ascender = 1600;
        scaled.x_height = 1000;
        for glyph in &mut scaled.glyphs {
            glyph.advance *= 2;
            glyph.bounds = glyph.bounds.map(|v| v * 2);
        }
        let items = results(&TestFont::full(), &scaled, 0);
        for item in [
            Item::HheaAscender,
            Item::Os2XAvgCharWidth,
            Item::Os2SxHeight,
            Item::HmtxAdvanceWidth,
            Item::GlyfXMin,
            Item::GlyfYMax,
        ] {
            assert_eq!(result(&items, item), ItemResult::Equal, "{item:?}");
        }
        assert_eq!(result(&items, Item::HheaDescender), ItemResult::Differs);
    }

    #[test]
    fn a_length_rounded_to_the_described_units_is_equal() {
        // The matched face has 2048 units per em; 600 / 1000 em is 1228.8 of its units.
        let mut matched = TestFont {
            units_per_em: 2048,
            ..TestFont::default()
        };
        matched.glyphs[0].advance = 1229;
        let mut described = TestFont::default();
        described.glyphs.truncate(1);
        matched.glyphs.truncate(1);
        let equal = results(&described, &matched, 0);
        assert_eq!(result(&equal, Item::HmtxAdvanceWidth), ItemResult::Equal);
        matched.glyphs[0].advance = 1231;
        let off = results(&described, &matched, 0);
        assert_eq!(result(&off, Item::HmtxAdvanceWidth), ItemResult::Differs);
    }

    #[test]
    fn one_wider_glyph_differs_in_widths_and_device_widths() {
        let mut wider = TestFont::full();
        wider.glyphs[2].advance = 600;
        wider.hdmx.clear();
        let items = results(&TestFont::full(), &wider, 0);
        let widths = &items[&Item::HmtxAdvanceWidth];
        assert_eq!(
            (widths.result, widths.compared, widths.differing),
            (ItemResult::Differs, 5, 1)
        );
        assert_eq!(widths.largest_difference, Some(100));
        assert_eq!(
            widths.scripts.get(&"Latn".parse().unwrap()),
            Some(&ItemResult::Differs)
        );
        assert_eq!(
            widths.scripts.get(&"Hebr".parse().unwrap()),
            Some(&ItemResult::Equal)
        );
        assert_eq!(result(&items, Item::Hdmx), ItemResult::Differs);
        let within = results(&TestFont::full(), &wider, 100);
        assert_eq!(
            result(&within, Item::HmtxAdvanceWidth),
            ItemResult::Within { tolerance: 100 }
        );
    }

    #[test]
    fn characters_that_only_one_face_maps_make_a_subset_or_a_superset() {
        let mut fewer = TestFont::default();
        fewer.glyphs.pop();
        let missing = results(&fewer, &TestFont::default(), 0);
        assert_eq!(
            result(&missing, Item::Cmap),
            ItemResult::Subset { missing: 1 }
        );
        let extra = results(&TestFont::default(), &fewer, 0);
        assert_eq!(
            result(&extra, Item::Cmap),
            ItemResult::Superset { extra: 1 }
        );
    }

    #[test]
    fn kerning_differs_when_a_pair_value_differs() {
        let mut other = TestFont::full();
        other.kern = vec![(1, 2, -70)];
        other.gpos_pairs = vec![(1, 2, -60), (3, 1, -10)];
        other.gpos_classes = Some((vec![2], vec![1, 3], -40));
        let items = results(&TestFont::full(), &other, 0);
        let kern = &items[&Item::Kern];
        assert_eq!(
            (kern.result, kern.compared, kern.differing),
            (ItemResult::Differs, 1, 1)
        );
        let gpos = &items[&Item::GposKern];
        assert_eq!((gpos.compared, gpos.differing), (4, 3));
        assert_eq!(result(&items, Item::Gpos), ItemResult::Differs);
        assert_eq!(result(&items, Item::Gsub), ItemResult::Equal);
        let without = results(&TestFont::default(), &TestFont::full(), 0);
        assert_eq!(result(&without, Item::Kern), ItemResult::Differs);
        assert_eq!(result(&without, Item::GposKern), ItemResult::Differs);
    }

    #[test]
    fn device_and_vertical_tables_compare_their_records() {
        let mut other = TestFont::full();
        other.gasp = vec![(8, 2), (0xFFFF, 10)];
        other.vdmx = Some(8);
        other.ltsh = Some(2);
        other.vertical = Some((1100, 870));
        other.math = Some(TestMath {
            value: 60,
            ..TestMath::default()
        });
        let items = results(&TestFont::full(), &other, 0);
        for item in [
            Item::Gasp,
            Item::Vdmx,
            Item::Ltsh,
            Item::Vhea,
            Item::Vmtx,
            Item::Vorg,
            Item::Math,
        ] {
            assert_eq!(result(&items, item), ItemResult::Differs, "{item:?}");
        }
        let missing = results(&TestFont::default(), &TestFont::full(), 0);
        for item in [
            Item::Gasp,
            Item::Vdmx,
            Item::Ltsh,
            Item::Vhea,
            Item::Vmtx,
            Item::Vorg,
            Item::Math,
        ] {
            assert_eq!(result(&missing, item), ItemResult::Differs, "{item:?}");
        }
    }

    #[test]
    fn math_compares_variants_assemblies_and_kerning() {
        let equal = results(&TestFont::full(), &TestFont::full(), 0);
        assert_eq!(result(&equal, Item::Math), ItemResult::Equal);
        for math in [
            TestMath {
                variant: 700,
                ..TestMath::default()
            },
            TestMath {
                kern: 30,
                ..TestMath::default()
            },
        ] {
            let other = TestFont {
                math: Some(math),
                ..TestFont::full()
            };
            let items = results(&TestFont::full(), &other, 0);
            assert_eq!(result(&items, Item::Math), ItemResult::Differs, "{math:?}");
        }
    }

    #[test]
    fn ligatures_outside_the_letter_pairs_are_shaped() {
        let with_ligature = |advance: u16| {
            let mut font = TestFont::default();
            let glyph = |character, advance| TestGlyph {
                character,
                advance,
                bounds: [20, 0, 280, 500],
            };
            font.glyphs.extend([
                glyph(Some('-'), 300),
                glyph(Some('>'), 300),
                glyph(None, advance),
            ]);
            font.ligature = Some([6, 7, 8]);
            font
        };
        let equal = results(&with_ligature(600), &with_ligature(600), 0);
        assert_eq!(result(&equal, Item::Gsub), ItemResult::Equal);
        let wider = results(&with_ligature(600), &with_ligature(700), 0);
        assert_eq!(result(&wider, Item::Gsub), ItemResult::Differs);
    }

    #[test]
    fn a_substitution_compares_the_advance_and_not_which_glyph_comes_out() {
        let substituted = |advance: u16| {
            let mut font = TestFont::default();
            font.glyphs.push(TestGlyph {
                character: None,
                advance,
                bounds: [40, 0, 460, 500],
            });
            font.forms = vec![(b"ccmp", 3, 6)];
            font
        };
        let other_glyph = results(&substituted(500), &TestFont::default(), 0);
        assert_eq!(result(&other_glyph, Item::Gsub), ItemResult::Equal);
        let wider = results(&substituted(550), &TestFont::default(), 0);
        assert_eq!(result(&wider, Item::Gsub), ItemResult::Differs);
    }

    #[test]
    fn math_forms_compare_the_advances_of_their_glyphs_not_their_outlines() {
        let with_form = |advance: u16, y_max: i16| {
            let mut font = TestFont::default();
            font.glyphs.push(TestGlyph {
                character: None,
                advance,
                bounds: [40, 0, 460, y_max],
            });
            font.forms = vec![(b"dtls", 3, 6)];
            font
        };
        let taller = results(&with_form(500, 400), &with_form(500, 450), 0);
        assert_eq!(result(&taller, Item::Gsub), ItemResult::Equal);
        let wider = results(&with_form(500, 400), &with_form(550, 400), 0);
        assert_eq!(result(&wider, Item::Gsub), ItemResult::Differs);
    }

    #[test]
    fn style_fields_compare_exactly() {
        let bold = TestFont {
            weight: 700,
            italic: true,
            ..TestFont::default()
        };
        let items = results(&TestFont::default(), &bold, 0);
        assert_eq!(result(&items, Item::Os2UsWeightClass), ItemResult::Differs);
        assert_eq!(result(&items, Item::Os2FsSelection), ItemResult::Differs);
        assert_eq!(result(&items, Item::Os2Panose), ItemResult::Equal);
    }

    #[test]
    fn a_glyph_of_another_shape_differs_in_bounds_only() {
        let mut other = TestFont::default();
        other.glyphs[0] = TestGlyph {
            bounds: [30, 0, 570, 710],
            ..other.glyphs[0]
        };
        let items = results(&TestFont::default(), &other, 0);
        assert_eq!(result(&items, Item::GlyfXMin), ItemResult::Differs);
        assert_eq!(result(&items, Item::GlyfYMin), ItemResult::Equal);
        assert_eq!(result(&items, Item::HmtxAdvanceWidth), ItemResult::Equal);
    }

    #[test]
    fn texts_take_the_script_of_their_letters() {
        let code = |text: &str| script_of_text(text).map(|s| s.code().to_owned());
        assert_eq!(code("a.").as_deref(), Some("Latn"));
        assert_eq!(code(".a").as_deref(), Some("Latn"));
        assert_eq!(code("\u{628}\u{64e}").as_deref(), Some("Arab"));
        assert_eq!(code("1.").as_deref(), Some("Zyyy"));
        assert_eq!(code("\u{301}").as_deref(), Some("Zinh"));
    }
}
