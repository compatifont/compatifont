//! The kerning items: the pairs of the `kern` table, and the pair positioning lookups of the
//! `GPOS` feature `kern`.

use std::collections::{BTreeSet, HashMap};

use compatifont::Item;
use read_fonts::TableProvider;
use read_fonts::tables::gpos::{PairPos, PositionSubtables};
use read_fonts::tables::kern::{Subtable0, SubtableKind};
use read_fonts::types::{BigEndian, GlyphId, Tag};

use super::{Difference, Pair, Tallies, script_of_text};
use crate::face::Face;

/// Measures the kerning items of `pair`.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    let (described, matched) = (
        Glyphs::new(pair, pair.described),
        Glyphs::new(pair, pair.matched),
    );
    kern_table(pair, tallies, &described, &matched);
    gpos_kern(pair, tallies, &described, &matched);
}

/// The glyphs of the shared characters of one face, both ways.
struct Glyphs {
    characters: HashMap<GlyphId, Vec<char>>,
    glyph: HashMap<char, GlyphId>,
}

impl Glyphs {
    fn new(pair: &Pair<'_>, face: &Face) -> Self {
        let mut characters: HashMap<GlyphId, Vec<char>> = HashMap::new();
        let mut glyph = HashMap::new();
        for &c in &pair.shared {
            if let Some(&g) = face.characters.get(&c) {
                characters.entry(g).or_default().push(c);
                glyph.insert(c, g);
            }
        }
        Self { characters, glyph }
    }

    /// Every pair of shared characters whose glyphs are `left` and `right`.
    fn pairs(&self, left: GlyphId, right: GlyphId, into: &mut BTreeSet<(char, char)>) {
        let (Some(lefts), Some(rights)) = (self.characters.get(&left), self.characters.get(&right))
        else {
            return;
        };
        for &l in lefts {
            into.extend(rights.iter().map(|&r| (l, r)));
        }
    }

    fn of(&self, (l, r): (char, char)) -> (GlyphId, GlyphId) {
        (
            self.glyph.get(&l).copied().unwrap_or_default(),
            self.glyph.get(&r).copied().unwrap_or_default(),
        )
    }
}

/// The horizontal subtables of format 0 of the face's `kern` table, which hold its pairs.
fn kern_subtables(face: &Face) -> Option<Vec<Subtable0<'_>>> {
    let kern = face.font.tables().kern().ok()?;
    let subtables = kern
        .subtables()
        .filter_map(Result::ok)
        .filter(|subtable| subtable.is_horizontal() && !subtable.is_cross_stream())
        .filter_map(|subtable| match subtable.kind() {
            Ok(SubtableKind::Format0(format0)) => Some(format0),
            _ => None,
        })
        .collect();
    Some(subtables)
}

/// `kern`: each pair of shared characters that either face's `kern` table lists, with the sum
/// of its values in the face's subtables.
fn kern_table(pair: &Pair<'_>, tallies: &mut Tallies, described: &Glyphs, matched: &Glyphs) {
    let (d_tables, m_tables) = (kern_subtables(pair.described), kern_subtables(pair.matched));
    if d_tables.is_none() && m_tables.is_none() {
        return tallies.absent(Item::Kern);
    }
    tallies.present(Item::Kern);
    let mut candidates = BTreeSet::new();
    for (tables, glyphs) in [(&d_tables, described), (&m_tables, matched)] {
        for table in tables.iter().flatten() {
            for listed in table.pairs() {
                glyphs.pairs(listed.left().into(), listed.right().into(), &mut candidates);
            }
        }
    }
    let value = |tables: &Option<Vec<Subtable0<'_>>>, (l, r): (GlyphId, GlyphId)| -> f64 {
        tables
            .iter()
            .flatten()
            .filter_map(|table| table.kerning(l, r))
            .map(f64::from)
            .sum()
    };
    for candidate in candidates {
        let difference = pair.length(
            value(&d_tables, described.of(candidate)),
            value(&m_tables, matched.of(candidate)),
        );
        tallies.record(
            Item::Kern,
            script_of_text(&String::from_iter([candidate.0, candidate.1])),
            difference,
        );
    }
}

/// The pair positioning subtables of each lookup of the `GPOS` feature `kern`, `None` when
/// the face has no such feature.
fn kern_lookups(face: &Face) -> Option<Vec<Vec<PairPos<'_>>>> {
    let gpos = face.font.tables().gpos().ok()?;
    let features = gpos.feature_list().ok()?;
    let kern: Vec<_> = features
        .feature_records()
        .iter()
        .filter(|record| record.feature_tag() == Tag::new(b"kern"))
        .collect();
    if kern.is_empty() {
        return None;
    }
    let lookups = gpos.lookup_list().ok()?;
    let indices: BTreeSet<u16> = kern
        .into_iter()
        .filter_map(|record| record.feature(features.offset_data()).ok())
        .flat_map(|feature| {
            feature
                .lookup_list_indices()
                .iter()
                .map(BigEndian::get)
                .collect::<Vec<_>>()
        })
        .collect();
    let pair_subtables = |index: u16| -> Option<Vec<PairPos<'_>>> {
        let lookup = lookups.lookups().get(usize::from(index)).ok()?;
        match lookup.subtables().ok()? {
            PositionSubtables::Pair(subtables) => {
                Some(subtables.iter().filter_map(Result::ok).collect())
            }
            _ => None,
        }
    };
    Some(indices.into_iter().filter_map(pair_subtables).collect())
}

/// The adjustment that a lookup's first subtable that covers the pair gives it:
/// the first glyph's x placement and x advance, then the second glyph's.
fn adjustment(subtables: &[PairPos<'_>], left: GlyphId, right: GlyphId) -> Option<[i16; 4]> {
    subtables.iter().find_map(|subtable| {
        let records = match subtable {
            PairPos::Format1(format1) => {
                let index = format1.coverage().ok()?.get(left)?;
                let set = format1.pair_sets().get(index as usize).ok()?;
                let found = set
                    .pair_value_records()
                    .iter()
                    .filter_map(Result::ok)
                    .find(|record| GlyphId::from(record.second_glyph()) == right)?;
                [*found.value_record1(), *found.value_record2()]
            }
            PairPos::Format2(format2) => {
                format2.coverage().ok()?.get(left)?;
                let class1 = u16::try_from(format2.class_def1().ok()?.get(left)).ok()?;
                let class2 = u16::try_from(format2.class_def2().ok()?.get(right)).ok()?;
                format2.class_value_records().get(class1, class2)?
            }
            _ => return None,
        };
        let [first, second] = records;
        Some([
            first.x_placement().unwrap_or(0),
            first.x_advance().unwrap_or(0),
            second.x_placement().unwrap_or(0),
            second.x_advance().unwrap_or(0),
        ])
    })
}

/// The sum of the adjustments of every lookup.
fn gpos_value(lookups: Option<&[Vec<PairPos<'_>>]>, (left, right): (GlyphId, GlyphId)) -> [f64; 4] {
    let mut sum = [0.0; 4];
    for lookup in lookups.unwrap_or_default() {
        if let Some(adjustment) = adjustment(lookup, left, right) {
            for (total, part) in sum.iter_mut().zip(adjustment) {
                *total += f64::from(part);
            }
        }
    }
    sum
}

/// The pairs of shared characters that a lookup's subtables cover: for format 1 its listed
/// pairs, for format 2 each covered first glyph with each glyph of a second class other
/// than 0.
fn gpos_candidates(
    lookups: &[Vec<PairPos<'_>>],
    glyphs: &Glyphs,
    into: &mut BTreeSet<(char, char)>,
) {
    for subtable in lookups.iter().flatten() {
        match subtable {
            PairPos::Format1(format1) => {
                let Ok(coverage) = format1.coverage() else {
                    continue;
                };
                for (left, set) in coverage.iter().zip(format1.pair_sets().iter()) {
                    let Ok(set) = set else { continue };
                    for record in set.pair_value_records().iter().filter_map(Result::ok) {
                        glyphs.pairs(left, record.second_glyph().into(), into);
                    }
                }
            }
            PairPos::Format2(format2) => {
                let (Ok(coverage), Ok(class2)) = (format2.coverage(), format2.class_def2()) else {
                    continue;
                };
                let seconds: Vec<GlyphId> = glyphs
                    .characters
                    .keys()
                    .copied()
                    .filter(|&g| class2.get(g) != 0)
                    .collect();
                for left in coverage.iter() {
                    for &right in &seconds {
                        glyphs.pairs(left, right, into);
                    }
                }
            }
            _ => {}
        }
    }
}

/// `GPOS.kern`: each pair of shared characters that either face's `kern` lookups cover, with
/// the placements and advances that the lookups give the two glyphs.
fn gpos_kern(pair: &Pair<'_>, tallies: &mut Tallies, described: &Glyphs, matched: &Glyphs) {
    let (d_lookups, m_lookups) = (kern_lookups(pair.described), kern_lookups(pair.matched));
    if d_lookups.is_none() && m_lookups.is_none() {
        return tallies.absent(Item::GposKern);
    }
    tallies.present(Item::GposKern);
    let mut candidates = BTreeSet::new();
    for (lookups, glyphs) in [(&d_lookups, described), (&m_lookups, matched)] {
        if let Some(lookups) = lookups {
            gpos_candidates(lookups, glyphs, &mut candidates);
        }
    }
    for candidate in candidates {
        let (d, m) = (
            gpos_value(d_lookups.as_deref(), described.of(candidate)),
            gpos_value(m_lookups.as_deref(), matched.of(candidate)),
        );
        let difference = d
            .iter()
            .zip(m)
            .map(|(&d, m)| pair.length(d, m))
            .fold(Difference::Size(0.0), largest);
        tallies.record(
            Item::GposKern,
            script_of_text(&String::from_iter([candidate.0, candidate.1])),
            difference,
        );
    }
}

/// The larger of two differences of sizes.
fn largest(a: Difference, b: Difference) -> Difference {
    match (a, b) {
        (Difference::Size(a), Difference::Size(b)) => {
            Difference::Size(if a.abs() >= b.abs() { a } else { b })
        }
        (Difference::Size(_), other) | (other, _) => other,
    }
}
