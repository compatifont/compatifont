//! The shaping items, `GSUB` and `GPOS`: short samples of the shared characters, shaped with
//! each face's default features, and the math forms that features outside the defaults give.

use std::collections::{BTreeMap, BTreeSet, HashMap};

use compatifont::Item;
use harfrust::{Buffer, Feature, Script, ShapeOptions, ShaperFont};
use read_fonts::TableProvider;
use read_fonts::tables::gsub::{LigatureSubst, SubstitutionSubtables};
use read_fonts::types::{GlyphId, Tag};
use skrifa::ScalerFont;

use super::glyphs::outline_bounds;
use super::{Difference, Pair, Tallies, script_of, script_of_text};
use crate::face::Face;

/// The most letters of one script for which every ordered pair of them is a sample.
const MOST_LETTERS_FOR_PAIRS: usize = 400;

/// The features that give a character its math forms, with their values: the script style
/// (`ssty`) for a script and for a script of a script, the flattened accent (`flac`), and the
/// dotless form (`dtls`).
const MATH_FORMS: [(&[u8; 4], u32); 4] = [(b"ssty", 1), (b"ssty", 2), (b"flac", 1), (b"dtls", 1)];

/// A text to shape.
#[derive(Clone, PartialEq, Eq, Hash, PartialOrd, Ord)]
struct Sample {
    text: String,
    /// A feature to turn on with its value, shaped in the math script; `None` for the
    /// default features in the text's own script.
    feature: Option<(Tag, u32)>,
}

impl Sample {
    fn plain(text: String) -> Self {
        Self {
            text,
            feature: None,
        }
    }
}

/// Measures the shaping items of `pair`.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    let (mut described, mut matched) = (Shaper::new(pair.described), Shaper::new(pair.matched));
    for sample in samples(pair) {
        let script = script_of_text(&sample.text);
        let (d, m) = (described.shape(&sample), matched.shape(&sample));
        let (gsub, gpos) = match (d, m) {
            (Some(d), Some(m)) => compare(pair, &d, &m),
            (None, None) => (Difference::Size(0.0), Difference::Size(0.0)),
            _ => (Difference::Unsized, Difference::Unsized),
        };
        tallies.record(Item::Gsub, script, gsub);
        tallies.record(Item::Gpos, script, gpos);
    }
}

/// The samples, each once: each shared character alone and three times in a row, which
/// gives a joining letter its first, middle and last forms; each ordered pair of the letters
/// of a script that has at most [`MOST_LETTERS_FOR_PAIRS`] of them; the first letter of each
/// script with each mark (script `Zinh`); each sequence of shared characters that a ligature
/// substitution of either face joins; and each shared character alone with each feature of
/// [`MATH_FORMS`] that either face has. Letters are the characters of one script outside the
/// presentation forms.
fn samples(pair: &Pair<'_>) -> Vec<Sample> {
    let mut letters: BTreeMap<String, Vec<char>> = BTreeMap::new();
    let mut marks = Vec::new();
    let mut texts = Vec::new();
    for &c in &pair.shared {
        texts.push(c.to_string());
        let code = script_of(c)
            .map(|s| s.code().to_owned())
            .unwrap_or_default();
        match code.as_str() {
            "Zinh" => marks.push(c),
            "Zyyy" | "Zzzz" | "" => {}
            _ if is_presentation_form(c) => {}
            _ => letters.entry(code).or_default().push(c),
        }
    }
    for script in letters.values() {
        texts.extend(script.iter().map(|&c| String::from_iter([c, c, c])));
        if script.len() <= MOST_LETTERS_FOR_PAIRS {
            for &a in script {
                texts.extend(script.iter().map(|&b| String::from_iter([a, b])));
            }
        }
        texts.extend(marks.iter().map(|&m| String::from_iter([script[0], m])));
    }
    for face in [pair.described, pair.matched] {
        texts.extend(ligature_texts(face, pair));
    }
    let mut seen = BTreeSet::new();
    let mut samples: Vec<Sample> = texts
        .into_iter()
        .map(Sample::plain)
        .filter(|sample| seen.insert(sample.clone()))
        .collect();
    let features = gsub_features(pair.described)
        .into_iter()
        .chain(gsub_features(pair.matched))
        .collect::<BTreeSet<Tag>>();
    for (tag, value) in MATH_FORMS {
        let tag = Tag::new(tag);
        if features.contains(&tag) {
            samples.extend(pair.shared.iter().map(|c| Sample {
                text: c.to_string(),
                feature: Some((tag, value)),
            }));
        }
    }
    samples
}

/// Whether `c` is in a block of presentation forms, which text holds only as already shaped
/// glyphs.
fn is_presentation_form(c: char) -> bool {
    matches!(u32::from(c), 0xFB00..=0xFDFF | 0xFE70..=0xFEFF)
}

/// The feature tags of a face's `GSUB` table.
fn gsub_features(face: &Face) -> Vec<Tag> {
    let read = || -> Option<Vec<Tag>> {
        let gsub = face.font.tables().gsub().ok()?;
        let features = gsub.feature_list().ok()?;
        Some(
            features
                .feature_records()
                .iter()
                .map(read_fonts::tables::layout::FeatureRecord::feature_tag)
                .collect(),
        )
    };
    read().unwrap_or_default()
}

/// The texts of the glyph sequences that the ligature substitutions of `face` join, where
/// every glyph is the glyph of a shared character in `face`.
fn ligature_texts(face: &Face, pair: &Pair<'_>) -> Vec<String> {
    let mut nominal: HashMap<GlyphId, char> = HashMap::new();
    for (&c, &glyph) in &face.characters {
        if pair.shared.contains(&c) {
            nominal.entry(glyph).or_insert(c);
        }
    }
    ligature_sequences(face)
        .into_iter()
        .filter_map(|glyphs| {
            glyphs
                .iter()
                .map(|glyph| nominal.get(glyph))
                .collect::<Option<String>>()
        })
        .collect()
}

/// Pushes onto `$sequences` every glyph sequence of the ligature substitution subtable
/// `$table`, of either format: the covered first glyph, then each ligature's components.
macro_rules! push_sequences {
    ($table:expr, $sequences:expr) => {
        if let Ok(coverage) = $table.coverage() {
            for (first, set) in coverage.iter().zip($table.ligature_sets().iter()) {
                for ligature in set.iter().flat_map(|set| set.ligatures().iter()).flatten() {
                    let rest = ligature.component_glyph_ids().iter();
                    $sequences.push(
                        std::iter::once(GlyphId::from(first))
                            .chain(rest.map(|glyph| GlyphId::from(glyph.get())))
                            .collect(),
                    );
                }
            }
        }
    };
}

/// Every glyph sequence that a ligature substitution of the face's `GSUB` joins, in either
/// subtable format.
fn ligature_sequences(face: &Face) -> Vec<Vec<GlyphId>> {
    let mut sequences = Vec::new();
    let Ok(lookups) = face
        .font
        .tables()
        .gsub()
        .and_then(|gsub| gsub.lookup_list())
    else {
        return sequences;
    };
    for lookup in lookups.lookups().iter().flatten() {
        let Ok(SubstitutionSubtables::Ligature(subtables)) = lookup.subtables() else {
            continue;
        };
        for subtable in subtables.iter().flatten() {
            match subtable {
                LigatureSubst::Format1(table) => push_sequences!(table, sequences),
                LigatureSubst::Format2(table) => push_sequences!(table, sequences),
            }
        }
    }
    sequences
}

/// One glyph of a shaped sample, in font units.
struct Glyph {
    cluster: u32,
    /// The character whose glyph this is in the face's `cmap`, `None` for another glyph.
    nominal: Option<char>,
    /// The glyph's advance before positioning.
    advance: f64,
    /// The bounds of another glyph's outline as `[xMin, yMin, xMax, yMax]`; `None` for a
    /// character's own glyph, whose bounds the `glyf` items compare, and for a glyph without
    /// points.
    bounds: Option<[f64; 4]>,
    /// The change of the advance by positioning, then the x and y offsets.
    position: [f64; 3],
}

/// A face's shaper with a buffer to reuse.
struct Shaper<'a> {
    face: &'a Face,
    font: ShaperFont<'a, 'a>,
    scaler: ScalerFont,
    nominal: HashMap<u32, char>,
    bounds: HashMap<u32, Option<[f64; 4]>>,
    buffer: Option<Buffer>,
}

impl<'a> Shaper<'a> {
    fn new(face: &'a Face) -> Self {
        let mut nominal = HashMap::new();
        for (&c, glyph) in &face.characters {
            nominal.entry(glyph.to_u32()).or_insert(c);
        }
        Self {
            face,
            font: ShaperFont::new(&face.font),
            scaler: ScalerFont::unhinted(face.font.clone(), None),
            nominal,
            bounds: HashMap::new(),
            buffer: Some(Buffer::new()),
        }
    }

    /// The glyphs of `sample`, `None` when shaping fails.
    fn shape(&mut self, sample: &Sample) -> Option<Vec<Glyph>> {
        let mut buffer = self.buffer.take().unwrap_or_default();
        buffer.clear();
        buffer.push_str(&sample.text);
        buffer.guess_segment_properties();
        let features: Vec<Feature> = sample
            .feature
            .iter()
            .map(|&(tag, value)| Feature::new(tag, value, ..))
            .collect();
        if sample.feature.is_some() {
            buffer.set_script(Some(Script::MATH));
        }
        let options = ShapeOptions::new().features(&features);
        let shaped = harfrust::shape(&self.font, &mut buffer, options).is_ok();
        let glyphs = shaped.then(|| {
            let metrics = self.face.font.glyph_metrics();
            let infos: Vec<_> = buffer
                .glyph_infos()
                .iter()
                .zip(buffer.glyph_positions())
                .map(|(info, position)| (info.glyph_id, info.cluster, *position))
                .collect();
            infos
                .into_iter()
                .map(|(id, cluster, position)| {
                    let advance = f64::from(metrics.h_advance(id.into()));
                    let nominal = self.nominal.get(&id).copied();
                    Glyph {
                        cluster,
                        nominal,
                        advance,
                        bounds: nominal.is_none().then(|| self.bounds(id)).flatten(),
                        position: [
                            f64::from(position.x_advance) - advance,
                            f64::from(position.x_offset),
                            f64::from(position.y_offset),
                        ],
                    }
                })
                .collect()
        });
        self.buffer = Some(buffer);
        glyphs
    }

    /// The bounds of glyph `id`'s outline, read once.
    fn bounds(&mut self, id: u32) -> Option<[f64; 4]> {
        *self.bounds.entry(id).or_insert_with(|| {
            outline_bounds(&self.scaler, GlyphId::new(id)).map(|b| b.map(f64::from))
        })
    }
}

/// The `GSUB` and `GPOS` differences of one sample. `GSUB` compares which glyph each cluster
/// gets, a character's own glyph or another glyph, and the advance and bounds of each other
/// glyph; `GPOS` compares the positioning of every glyph. When the glyphs differ, both differ
/// without a size.
fn compare(pair: &Pair<'_>, described: &[Glyph], matched: &[Glyph]) -> (Difference, Difference) {
    let same_glyphs = described.len() == matched.len()
        && described.iter().zip(matched).all(|(d, m)| {
            d.cluster == m.cluster
                && d.nominal == m.nominal
                && d.bounds.is_some() == m.bounds.is_some()
        });
    if !same_glyphs {
        return (Difference::Unsized, Difference::Unsized);
    }
    let size = |difference: Difference| match difference {
        Difference::Size(size) => size.abs(),
        _ => 0.0,
    };
    let mut gsub: f64 = 0.0;
    let mut gpos: f64 = 0.0;
    for (d, m) in described.iter().zip(matched) {
        if d.nominal.is_none() {
            gsub = gsub.max(size(pair.length(d.advance, m.advance)));
            if let (Some(db), Some(mb)) = (d.bounds, m.bounds) {
                for (dv, mv) in db.into_iter().zip(mb) {
                    gsub = gsub.max(size(pair.length(dv, mv)));
                }
            }
        }
        for (dp, mp) in d.position.iter().zip(m.position) {
            gpos = gpos.max(size(pair.length(*dp, mp)));
        }
    }
    (Difference::Size(gsub), Difference::Size(gpos))
}
