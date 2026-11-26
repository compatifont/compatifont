//! The items of small sizes and device heights: `hdmx`, `gasp` and `VDMX`.

use std::collections::{BTreeMap, BTreeSet};

use compatifont::Item;
use read_fonts::TableProvider;
use read_fonts::types::GlyphId;

use super::{Difference, Pair, Tallies, script_of};
use crate::face::Face;
use crate::raw;

/// Measures the small-size and device items of `pair`.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    device_widths(pair, tallies);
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

/// `hdmx`: each shared character's advance in whole pixels at each size that either face's
/// `hdmx` table records; a size that one face records and the other does not differs. No size is
/// hinted here, because the widths that a hinter gives are the hinter's, not the font's.
fn device_widths(pair: &Pair<'_>, tallies: &mut Tallies) {
    let (described, matched) = (hdmx_records(pair.described), hdmx_records(pair.matched));
    if described.is_empty() && matched.is_empty() {
        return tallies.absent(Item::Hdmx);
    }
    let glyphs: Vec<(char, GlyphId, GlyphId)> = pair
        .shared
        .iter()
        .map(|&c| {
            let (d, m) = pair.glyphs(c);
            (c, d, m)
        })
        .collect();
    let sizes: BTreeSet<u16> = described.keys().chain(matched.keys()).copied().collect();
    for size in sizes {
        let width = |records: &BTreeMap<u16, Vec<u8>>, glyph: GlyphId| {
            let widths = records.get(&size)?;
            widths.get(glyph.to_u32() as usize).map(|&w| f64::from(w))
        };
        for &(c, d, m) in &glyphs {
            let difference = match (width(&described, d), width(&matched, m)) {
                (Some(d), Some(m)) => Pair::exact(d, m),
                _ => Difference::Unsized,
            };
            tallies.record(Item::Hdmx, script_of(c), difference);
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
