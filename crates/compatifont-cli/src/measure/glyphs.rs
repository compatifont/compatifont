//! The items of characters that come straight from a glyph: `cmap`, `hmtx.advanceWidth`, the
//! glyph bounds, `vmtx`, `VORG` and `LTSH`.

use compatifont::Item;
use read_fonts::TableProvider;
use read_fonts::model::glyph::outline::PathSink;
use read_fonts::types::GlyphId;
use skrifa::{DrawMemory, ScalerFont};

use super::{Difference, Pair, Tallies, script_of};
use crate::face::Face;
use crate::raw;

/// Measures the glyph items of `pair`.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    characters(pair, tallies);
    advances(pair, tallies);
    bounds(pair, tallies);
    per_glyph(
        pair,
        tallies,
        Item::Vmtx,
        vmtx(pair.described).as_ref(),
        vmtx(pair.matched).as_ref(),
    );
    per_glyph(
        pair,
        tallies,
        Item::Vorg,
        vorg(pair.described).as_ref(),
        vorg(pair.matched).as_ref(),
    );
    per_glyph(
        pair,
        tallies,
        Item::Ltsh,
        ltsh(pair.described).as_ref(),
        ltsh(pair.matched).as_ref(),
    );
}

/// Each glyph's advance height in `vmtx`, `None` for a face without the table.
fn vmtx(face: &Face) -> Option<impl Fn(GlyphId) -> Option<f64> + '_> {
    face.table(*b"vmtx")?;
    let metrics = face.font.glyph_metrics();
    Some(move |glyph: GlyphId| Some(f64::from(metrics.v_advance(glyph))))
}

/// Each glyph's vertical origin in `VORG`, `None` for a face without the table.
fn vorg(face: &Face) -> Option<impl Fn(GlyphId) -> Option<f64> + '_> {
    let vorg = face.font.tables().vorg().ok()?;
    Some(move |glyph: GlyphId| Some(f64::from(vorg.vertical_origin_y(glyph))))
}

/// Each glyph's `yPels` in `LTSH`, `None` for a face without the table.
fn ltsh(face: &Face) -> Option<impl Fn(GlyphId) -> Option<f64>> {
    let pels = raw::ltsh(face)?;
    Some(move |glyph: GlyphId| pels.get(glyph.to_u32() as usize).map(|&p| f64::from(p)))
}

/// `cmap`: each character of either face, missing from the described face, extra in it, or
/// in both.
fn characters(pair: &Pair<'_>, tallies: &mut Tallies) {
    let (described, matched) = (&pair.described.characters, &pair.matched.characters);
    for &c in matched.keys() {
        let difference = if described.contains_key(&c) {
            Difference::Size(0.0)
        } else {
            Difference::Missing
        };
        tallies.record(Item::Cmap, script_of(c), difference);
    }
    for &c in described.keys().filter(|c| !matched.contains_key(c)) {
        tallies.record(Item::Cmap, script_of(c), Difference::Extra);
    }
}

/// `hmtx.advanceWidth`: the advance of each shared character's glyph.
fn advances(pair: &Pair<'_>, tallies: &mut Tallies) {
    let (described, matched) = (
        pair.described.font.glyph_metrics(),
        pair.matched.font.glyph_metrics(),
    );
    for &c in &pair.shared {
        let (d, m) = pair.glyphs(c);
        let difference = pair.length(described.h_advance(d).into(), matched.h_advance(m).into());
        tallies.record(Item::HmtxAdvanceWidth, script_of(c), difference);
    }
}

/// The glyph bounds: the least and greatest x and y of every point of each shared character's
/// outline, control points too.
fn bounds(pair: &Pair<'_>, tallies: &mut Tallies) {
    const ITEMS: [Item; 4] = [
        Item::GlyfXMin,
        Item::GlyfYMin,
        Item::GlyfXMax,
        Item::GlyfYMax,
    ];
    let described = ScalerFont::unhinted(pair.described.font.clone(), None);
    let matched = ScalerFont::unhinted(pair.matched.font.clone(), None);
    for &c in &pair.shared {
        let (d, m) = pair.glyphs(c);
        let differences: [Difference; 4] =
            match (outline_bounds(&described, d), outline_bounds(&matched, m)) {
                (Some(d), Some(m)) => {
                    std::array::from_fn(|i| pair.length(d[i].into(), m[i].into()))
                }
                (None, None) => [Difference::Size(0.0); 4],
                _ => [Difference::Unsized; 4],
            };
        for (item, difference) in ITEMS.into_iter().zip(differences) {
            tallies.record(item, script_of(c), difference);
        }
    }
}

/// Compares a value of each shared character's glyph, read by each face's reader; a face
/// without a reader lacks the item.
fn per_glyph<D, M>(
    pair: &Pair<'_>,
    tallies: &mut Tallies,
    item: Item,
    described: Option<&D>,
    matched: Option<&M>,
) where
    D: Fn(GlyphId) -> Option<f64>,
    M: Fn(GlyphId) -> Option<f64>,
{
    if described.is_none() && matched.is_none() {
        return tallies.absent(item);
    }
    let in_pixels = item == Item::Ltsh;
    for &c in &pair.shared {
        let (d, m) = pair.glyphs(c);
        let values = (
            described.as_ref().and_then(|read| read(d)),
            matched.as_ref().and_then(|read| read(m)),
        );
        let difference = match values {
            (Some(d), Some(m)) if in_pixels => Pair::exact(d, m),
            (Some(d), Some(m)) => pair.length(d, m),
            _ => Difference::Unsized,
        };
        tallies.record(item, script_of(c), difference);
    }
}

/// The bounds of a glyph's outline as `[xMin, yMin, xMax, yMax]`, `None` for a glyph without
/// points, such as a space.
pub(super) fn outline_bounds(scaler: &ScalerFont, glyph: GlyphId) -> Option<[f32; 4]> {
    let mut sink = BoundsSink::default();
    scaler
        .outline(glyph)?
        .draw(DrawMemory::Scratch, &mut sink)
        .ok()?;
    sink.bounds
}

/// A path sink that keeps the bounds of every point it receives.
#[derive(Default)]
struct BoundsSink {
    bounds: Option<[f32; 4]>,
}

impl BoundsSink {
    fn point(&mut self, x: f32, y: f32) {
        let [x0, y0, x1, y1] = self.bounds.get_or_insert([x, y, x, y]);
        *x0 = x0.min(x);
        *y0 = y0.min(y);
        *x1 = x1.max(x);
        *y1 = y1.max(y);
    }
}

impl PathSink for BoundsSink {
    fn move_to(&mut self, x: f32, y: f32) {
        self.point(x, y);
    }

    fn line_to(&mut self, x: f32, y: f32) {
        self.point(x, y);
    }

    fn quad_to(&mut self, cx0: f32, cy0: f32, x: f32, y: f32) {
        self.point(cx0, cy0);
        self.point(x, y);
    }

    fn curve_to(&mut self, cx0: f32, cy0: f32, cx1: f32, cy1: f32, x: f32, y: f32) {
        self.point(cx0, cy0);
        self.point(cx1, cy1);
        self.point(x, y);
    }

    fn close(&mut self) {}
}
