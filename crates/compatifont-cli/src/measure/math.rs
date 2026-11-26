//! The `MATH` item: the constants and the least connector overlap, and each shared
//! character's italics correction, top accent attachment, extended shape flag, kerning at
//! each corner, and vertical and horizontal variants and assembly.

use std::collections::HashMap;

use compatifont::Item;
use read_fonts::TableProvider;
use read_fonts::tables::math::{MathGlyphConstruction, MathGlyphInfo, MathKern, MathVariants};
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
    let overlap = match (
        connector_overlap(pair.described),
        connector_overlap(pair.matched),
    ) {
        (Some(d), Some(m)) => pair.length(d.into(), m.into()),
        (None, None) => Difference::Size(0.0),
        _ => Difference::Unsized,
    };
    tallies.record(Item::Math, None, overlap);
    for kind in GlyphValue::ALL {
        let (d_values, m_values) = (
            glyph_values(pair.described, kind),
            glyph_values(pair.matched, kind),
        );
        for &c in &pair.shared {
            let (d, m) = pair.glyphs(c);
            let difference = match (d_values.get(&d), m_values.get(&m)) {
                (None, None) => continue,
                (Some(d), Some(m)) => d.difference(pair, m),
                _ => Difference::Unsized,
            };
            tallies.record(Item::Math, None, difference);
        }
    }
}

/// `MathVariants.minConnectorOverlap`, `None` without the subtable.
fn connector_overlap(face: &Face) -> Option<u16> {
    let math = face.font.tables().math().ok()?;
    Some(math.math_variants().ok()?.min_connector_overlap().to_u16())
}

/// A corner of a glyph for math kerning.
#[derive(Clone, Copy)]
enum Corner {
    TopRight,
    TopLeft,
    BottomRight,
    BottomLeft,
}

/// A value that `MATH` gives some glyphs.
#[derive(Clone, Copy)]
enum GlyphValue {
    ItalicsCorrection,
    TopAccentAttachment,
    ExtendedShape,
    Kern(Corner),
    Vertical,
    Horizontal,
}

impl GlyphValue {
    const ALL: [Self; 9] = [
        Self::ItalicsCorrection,
        Self::TopAccentAttachment,
        Self::ExtendedShape,
        Self::Kern(Corner::TopRight),
        Self::Kern(Corner::TopLeft),
        Self::Kern(Corner::BottomRight),
        Self::Kern(Corner::BottomLeft),
        Self::Vertical,
        Self::Horizontal,
    ];
}

/// One glyph's value: lengths in font units, and the counts and flags that say what the
/// lengths are. Two values compare when their counts and flags are equal.
#[derive(Debug, Default, PartialEq)]
struct Value {
    lengths: Vec<f64>,
    counts: Vec<u16>,
}

impl Value {
    fn length(value: impl Into<f64>) -> Self {
        Self {
            lengths: vec![value.into()],
            counts: Vec::new(),
        }
    }

    /// The largest difference of the lengths, or a difference without a size when the
    /// counts or flags differ.
    fn difference(&self, pair: &Pair<'_>, matched: &Self) -> Difference {
        if self.counts != matched.counts || self.lengths.len() != matched.lengths.len() {
            return Difference::Unsized;
        }
        let largest = self
            .lengths
            .iter()
            .zip(&matched.lengths)
            .map(|(&d, &m)| match pair.length(d, m) {
                Difference::Size(size) => size.abs(),
                _ => 0.0,
            })
            .fold(0.0, f64::max);
        Difference::Size(largest)
    }
}

/// The glyphs that have the value `kind`, with it.
fn glyph_values(face: &Face, kind: GlyphValue) -> HashMap<GlyphId, Value> {
    let read = || -> Option<HashMap<GlyphId, Value>> {
        let math = face.font.tables().math().ok()?;
        match kind {
            GlyphValue::Vertical | GlyphValue::Horizontal => {
                constructions(&math.math_variants().ok()?, kind)
            }
            _ => glyph_info_values(&math.math_glyph_info().ok()?, kind),
        }
    };
    read().unwrap_or_default()
}

/// The values of `kind` from `MathGlyphInfo`.
fn glyph_info_values(
    info: &MathGlyphInfo<'_>,
    kind: GlyphValue,
) -> Option<HashMap<GlyphId, Value>> {
    let values = match kind {
        GlyphValue::ItalicsCorrection => {
            let table = info.math_italics_correction_info()?.ok()?;
            let records = table.italics_correction();
            table
                .coverage()
                .ok()?
                .iter()
                .zip(records)
                .map(|(glyph, record)| (glyph, Value::length(record.value().to_i16())))
                .collect()
        }
        GlyphValue::TopAccentAttachment => {
            let table = info.math_top_accent_attachment()?.ok()?;
            let records = table.top_accent_attachment();
            table
                .top_accent_coverage()
                .ok()?
                .iter()
                .zip(records)
                .map(|(glyph, record)| (glyph, Value::length(record.value().to_i16())))
                .collect()
        }
        GlyphValue::ExtendedShape => info
            .extended_shape_coverage()?
            .ok()?
            .iter()
            .map(|glyph| (glyph, Value::default()))
            .collect(),
        GlyphValue::Kern(corner) => kerns(info, corner)?,
        GlyphValue::Vertical | GlyphValue::Horizontal => return None,
    };
    Some(values)
}

/// The math kerning of each glyph at `corner`: its correction heights and kern values.
fn kerns(info: &MathGlyphInfo<'_>, corner: Corner) -> Option<HashMap<GlyphId, Value>> {
    let table = info.math_kern_info()?.ok()?;
    let data = table.offset_data();
    let records = table.math_kern_info_records();
    let coverage = table.math_kern_coverage().ok()?;
    let values = coverage.iter().zip(records).filter_map(|(glyph, record)| {
        let kern: MathKern<'_> = match corner {
            Corner::TopRight => record.top_right_math_kern(data),
            Corner::TopLeft => record.top_left_math_kern(data),
            Corner::BottomRight => record.bottom_right_math_kern(data),
            Corner::BottomLeft => record.bottom_left_math_kern(data),
        }?
        .ok()?;
        let lengths = kern
            .correction_height()
            .iter()
            .chain(kern.kern_values())
            .map(|record| f64::from(record.value().to_i16()))
            .collect();
        let counts = vec![kern.height_count()];
        Some((glyph, Value { lengths, counts }))
    });
    Some(values.collect())
}

/// The vertical or horizontal construction of each glyph that has one.
fn constructions(variants: &MathVariants<'_>, kind: GlyphValue) -> Option<HashMap<GlyphId, Value>> {
    let (coverage, constructions) = match kind {
        GlyphValue::Vertical => (
            variants.vert_glyph_coverage()?.ok()?,
            variants.vert_glyph_constructions(),
        ),
        _ => (
            variants.horiz_glyph_coverage()?.ok()?,
            variants.horiz_glyph_constructions(),
        ),
    };
    let values = coverage
        .iter()
        .zip(constructions.iter())
        .filter_map(|(glyph, construction)| Some((glyph, construction_value(&construction.ok()?))));
    Some(values.collect())
}

/// A construction's value: the advance of each variant, then the assembly's italics
/// correction and each part's connector lengths and full advance; the counts are the number
/// of variants, whether there is an assembly, the number of parts and each part's flags.
fn construction_value(construction: &MathGlyphConstruction<'_>) -> Value {
    let mut lengths: Vec<f64> = construction
        .math_glyph_variant_records()
        .iter()
        .map(|record| f64::from(record.advance_measurement().to_u16()))
        .collect();
    let mut counts = vec![construction.variant_count()];
    match construction.glyph_assembly() {
        Some(Ok(assembly)) => {
            counts.extend([1, assembly.part_count()]);
            lengths.push(f64::from(assembly.italics_correction().value().to_i16()));
            for part in assembly.part_records() {
                counts.push(part.part_flags().bits());
                lengths.extend(
                    [
                        part.start_connector_length(),
                        part.end_connector_length(),
                        part.full_advance(),
                    ]
                    .map(|length| f64::from(length.to_u16())),
                );
            }
        }
        _ => counts.push(0),
    }
    Value { lengths, counts }
}
