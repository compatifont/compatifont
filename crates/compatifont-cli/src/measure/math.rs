//! The `MATH` item: the constants, and each shared character's italics correction and top
//! accent attachment.

use std::collections::HashMap;

use compatifont::Item;
use read_fonts::TableProvider;
use read_fonts::types::GlyphId;

use super::{Difference, Pair, Tallies};
use crate::face::Face;
use crate::raw;

/// Measures the `MATH` item of `pair`.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    let (described, matched) = match (
        raw::math_constants(pair.described),
        raw::math_constants(pair.matched),
    ) {
        (None, None) => return tallies.absent(Item::Math),
        (Some(described), Some(matched)) => (described, matched),
        _ => return tallies.record(Item::Math, None, Difference::Unsized),
    };
    for ((d, is_length), (m, _)) in described.into_iter().zip(matched) {
        let difference = if is_length {
            pair.length(d.into(), m.into())
        } else {
            Pair::exact(d.into(), m.into())
        };
        tallies.record(Item::Math, None, difference);
    }
    for kind in [
        GlyphValue::ItalicsCorrection,
        GlyphValue::TopAccentAttachment,
    ] {
        let (d_values, m_values) = (
            glyph_values(pair.described, kind),
            glyph_values(pair.matched, kind),
        );
        for &c in &pair.shared {
            let (d, m) = pair.glyphs(c);
            let difference = match (d_values.get(&d), m_values.get(&m)) {
                (None, None) => continue,
                (Some(&d), Some(&m)) => pair.length(d.into(), m.into()),
                _ => Difference::Unsized,
            };
            tallies.record(Item::Math, None, difference);
        }
    }
}

/// A value that `MATH` gives some glyphs.
#[derive(Clone, Copy)]
enum GlyphValue {
    ItalicsCorrection,
    TopAccentAttachment,
}

/// The glyphs that have the value `kind`, with it.
fn glyph_values(face: &Face, kind: GlyphValue) -> HashMap<GlyphId, i16> {
    let read = || -> Option<HashMap<GlyphId, i16>> {
        let info = face.font.tables().math().ok()?.math_glyph_info().ok()?;
        let (coverage, records) = match kind {
            GlyphValue::ItalicsCorrection => {
                let table = info.math_italics_correction_info()?.ok()?;
                (table.coverage().ok()?, table.italics_correction())
            }
            GlyphValue::TopAccentAttachment => {
                let table = info.math_top_accent_attachment()?.ok()?;
                (
                    table.top_accent_coverage().ok()?,
                    table.top_accent_attachment(),
                )
            }
        };
        Some(
            coverage
                .iter()
                .zip(records)
                .map(|(glyph, record)| (glyph, record.value().to_i16()))
                .collect(),
        )
    };
    read().unwrap_or_default()
}
