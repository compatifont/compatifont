//! The items of small sizes and device heights: `hdmx`, `gasp` and `VDMX`.

use std::collections::{BTreeMap, BTreeSet};

use compatifont::{Item, PpemRange};
use read_fonts::TableProvider;
use read_fonts::model::glyph::outline::PathSink;
use read_fonts::types::GlyphId;
use skrifa::{DrawMemory, HintOptions, RasterTarget, ScalerFont};

use super::{Difference, Pair, Tallies, script_of};
use crate::face::Face;
use crate::raw;

/// Measures the small-size and device items of `pair`.
pub fn measure(pair: &Pair<'_>, ppem: PpemRange, tallies: &mut Tallies) {
    device_widths(pair, ppem, tallies);
    let gasp = |face: &Face| {
        let gasp = face.font.tables().gasp().ok()?;
        Some(
            gasp.gasp_ranges()
                .iter()
                .map(|r| (r.range_max_ppem(), (r.range_gasp_behavior().bits(), 0)))
                .collect::<BTreeMap<_, _>>(),
        )
    };
    compare_records(
        tallies,
        Item::Gasp,
        gasp(pair.described),
        gasp(pair.matched),
    );
    compare_records(
        tallies,
        Item::Vdmx,
        raw::vdmx(pair.described),
        raw::vdmx(pair.matched),
    );
}

/// `hdmx`: each shared character's advance in whole pixels at each size, from the face's
/// `hdmx` record for the size, else from its hinted outline.
fn device_widths(pair: &Pair<'_>, ppem: PpemRange, tallies: &mut Tallies) {
    let glyphs: Vec<(char, GlyphId, GlyphId)> = pair
        .shared
        .iter()
        .map(|&c| {
            let (d, m) = pair.glyphs(c);
            (c, d, m)
        })
        .collect();
    let (described_records, matched_records) =
        (hdmx_records(pair.described), hdmx_records(pair.matched));
    for size in ppem.first..=ppem.last {
        let described = widths_at(
            pair.described,
            &described_records,
            size,
            glyphs.iter().map(|g| g.1),
        );
        let matched = widths_at(
            pair.matched,
            &matched_records,
            size,
            glyphs.iter().map(|g| g.2),
        );
        for ((c, _, _), (d, m)) in glyphs.iter().zip(described.into_iter().zip(matched)) {
            tallies.record(Item::Hdmx, script_of(*c), Pair::exact(d, m));
        }
    }
}

/// The `hdmx` widths of each size that the face records.
fn hdmx_records(face: &Face) -> BTreeMap<u16, Vec<u8>> {
    let Ok(hdmx) = face.font.tables().hdmx() else {
        return BTreeMap::new();
    };
    hdmx.records()
        .iter()
        .filter_map(Result::ok)
        .map(|record| (u16::from(record.pixel_size()), record.widths().to_vec()))
        .collect()
}

/// The advances of `glyphs` in whole pixels at `size` pixels per em.
fn widths_at(
    face: &Face,
    records: &BTreeMap<u16, Vec<u8>>,
    size: u16,
    glyphs: impl Iterator<Item = GlyphId>,
) -> Vec<f64> {
    if let Some(widths) = records.get(&size) {
        return glyphs
            .map(|glyph| {
                widths
                    .get(glyph.to_u32() as usize)
                    .map_or(0.0, |&w| f64::from(w))
            })
            .collect();
    }
    let options = HintOptions::interpreter().with_target(RasterTarget::Mono);
    let scaler = ScalerFont::hinted(face.font.clone(), f32::from(size), options);
    let linear = scaler.linear_glyph_metrics();
    glyphs
        .map(|glyph| {
            let hinted = scaler.outline(glyph).and_then(|outline| {
                outline
                    .draw(DrawMemory::Scratch, &mut NoSink)
                    .ok()?
                    .h_advance
            });
            f64::from(hinted.unwrap_or_else(|| linear.h_advance(glyph))).round()
        })
        .collect()
}

/// Compares records keyed by a size or a range: a record that both faces have compares its
/// two numbers, in pixels; a record that one face lacks differs without a size.
fn compare_records<K, A, B>(
    tallies: &mut Tallies,
    item: Item,
    described: Option<BTreeMap<K, (A, B)>>,
    matched: Option<BTreeMap<K, (A, B)>>,
) where
    K: Ord + Copy,
    A: Into<i32> + Copy,
    B: Into<i32> + Copy,
{
    let (described, matched) = match (described, matched) {
        (None, None) => return tallies.absent(item),
        (Some(d), Some(m)) => (d, m),
        _ => return tallies.record(item, None, Difference::Unsized),
    };
    let keys: BTreeSet<K> = described.keys().chain(matched.keys()).copied().collect();
    for key in keys {
        let difference = match (described.get(&key), matched.get(&key)) {
            (Some(&(d0, d1)), Some(&(m0, m1))) => {
                let gap = |d: i32, m: i32| f64::from(d - m).abs();
                Difference::Size(gap(d0.into(), m0.into()).max(gap(d1.into(), m1.into())))
            }
            _ => Difference::Unsized,
        };
        tallies.record(item, None, difference);
    }
}

/// A path sink that throws its points away, for hinting an outline only for its advance.
struct NoSink;

impl PathSink for NoSink {
    fn move_to(&mut self, _: f32, _: f32) {}
    fn line_to(&mut self, _: f32, _: f32) {}
    fn quad_to(&mut self, _: f32, _: f32, _: f32, _: f32) {}
    fn curve_to(&mut self, _: f32, _: f32, _: f32, _: f32, _: f32, _: f32) {}
    fn close(&mut self) {}
}
