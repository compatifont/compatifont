//! The shaping items, `GSUB` and `GPOS`: short samples of the shared characters, shaped with
//! each face's default features, and the math forms that features outside the defaults give.

use std::collections::{BTreeMap, BTreeSet, HashMap};

use compatifont::Item;
use harfrust::{Buffer, Feature, Script, ShapeOptions, ShaperFont};
use read_fonts::TableProvider;
use read_fonts::tables::gsub::{LigatureSubst, SubstitutionSubtables};
use read_fonts::types::{GlyphId, Tag};
use unicode_properties::{GeneralCategory, UnicodeGeneralCategory};
use unicode_script::UnicodeScript;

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

/// The most characters of a ligature that takes two marks in its samples; a longer one takes one
/// mark at a time, as its pairs of places would multiply the samples many times.
const MOST_PARTS_FOR_TWO_MARKS: usize = 4;

/// The most threads that shape the samples of one pair.
const MOST_THREADS: usize = 8;

/// Measures the shaping items of `pair`, the samples split among threads.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    let samples = samples(pair);
    let threads = std::thread::available_parallelism()
        .map_or(1, std::num::NonZero::get)
        .min(MOST_THREADS);
    let chunk = samples.len().div_ceil(threads).max(1);
    std::thread::scope(|scope| {
        let running: Vec<_> = samples
            .chunks(chunk)
            .map(|part| scope.spawn(move || measure_samples(pair, part)))
            .collect();
        for thread in running {
            // A shaping thread panics only on a fault of this program; pass it on.
            match thread.join() {
                Ok(part) => tallies.merge(&part),
                Err(panic) => std::panic::resume_unwind(panic),
            }
        }
    });
}

/// The shaping tallies of `samples`.
fn measure_samples(pair: &Pair<'_>, samples: &[Sample]) -> Tallies {
    let mut tallies = Tallies::default();
    let (mut described, mut matched) = (Shaper::new(pair.described), Shaper::new(pair.matched));
    for sample in samples {
        let script = script_of_text(&sample.text);
        let (d, m) = (described.shape(sample), matched.shape(sample));
        let (gsub, gpos) = match (d, m) {
            (Some(d), Some(m)) => compare(pair, &d, &m),
            (None, None) => (Difference::Size(0.0), Difference::Size(0.0)),
            _ => (Difference::Unsized, Difference::Unsized),
        };
        if pair.list.is_some() && pair.list == script {
            list(pair, sample, gsub, gpos);
        }
        tallies.record(Item::Gsub, script, gsub);
        tallies.record(Item::Gpos, script, gpos);
    }
    tallies
}

/// Writes a line to the standard error for a sample whose `GSUB` or `GPOS` differs: the pair
/// of subfamilies, the sample's characters and feature, and each item's difference.
fn list(pair: &Pair<'_>, sample: &Sample, gsub: Difference, gpos: Difference) {
    let shown = |difference: Difference| match difference {
        Difference::Size(size) if size.abs() > 0.0 => Some(format!("{size}")),
        Difference::Size(_) => None,
        other => Some(format!("{other:?}")),
    };
    let (gsub, gpos) = (shown(gsub), shown(gpos));
    if gsub.is_none() && gpos.is_none() {
        return;
    }
    let characters: Vec<String> = sample
        .text
        .chars()
        .map(|c| format!("U+{:04X}", u32::from(c)))
        .collect();
    let feature = sample
        .feature
        .map_or(String::new(), |(tag, value)| format!(" {tag}={value}"));
    eprintln!(
        "{} > {}\t{}{feature}\tGSUB {}\tGPOS {}",
        pair.described.subfamily_name,
        pair.matched.subfamily_name,
        characters.join(" "),
        gsub.as_deref().unwrap_or("equal"),
        gpos.as_deref().unwrap_or("equal"),
    );
}

/// The samples, each once: each shared character alone and three times in a row, which
/// gives a joining letter its first, middle and last forms; each ordered pair of the letters
/// of a script that has at most [`MOST_LETTERS_FOR_PAIRS`] of them; the first letter of each
/// script with each mark (script `Zinh`); each sequence of shared characters that a ligature
/// substitution of either face joins; and each shared character alone with each feature of
/// [`MATH_FORMS`] that either face has. Letters are the characters of one script outside the
/// presentation forms. In a script with at most [`MOST_LETTERS_FOR_PAIRS`] letters, each
/// letter that is no mark also takes each mark of the script ([`script_marks`]) alone and in
/// its first, middle and last form, and each ordered pair of them alone; and each ligature's
/// sequence takes each mark of its script after each of its characters, and each ordered pair
/// of them after two of its characters when it has at most [`MOST_PARTS_FOR_TWO_MARKS`].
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
    for (code, script) in &letters {
        if script.len() <= MOST_LETTERS_FOR_PAIRS {
            texts.extend(letters_with_marks(script, &script_marks(code, pair)));
        }
    }
    for face in [pair.described, pair.matched] {
        for text in ligature_texts(face, pair) {
            if let Some(script) = script_of_text(&text) {
                texts.extend(ligatures_with_marks(
                    &text,
                    &script_marks(script.code(), pair),
                ));
            }
            texts.push(text);
        }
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

/// The shared marks (general category Mn or Me) of the script `code`: those of that script,
/// and those of the inherited or common script whose script extensions name it.
fn script_marks(code: &str, pair: &Pair<'_>) -> Vec<char> {
    pair.shared
        .iter()
        .copied()
        .filter(|&c| is_mark(c))
        .filter(|&c| {
            let extension = c.script_extension();
            c.script().short_name() == code
                || !extension.is_common()
                    && !extension.is_inherited()
                    && extension.iter().any(|script| script.short_name() == code)
        })
        .collect()
}

/// Whether `c` is a nonspacing or enclosing mark.
fn is_mark(c: char) -> bool {
    matches!(
        c.general_category(),
        GeneralCategory::NonspacingMark | GeneralCategory::EnclosingMark
    )
}

/// Each letter of `script` that is no mark with each of `marks` alone, in its first, middle
/// and last form (in a run of three), and with each ordered pair of `marks`.
fn letters_with_marks(script: &[char], marks: &[char]) -> Vec<String> {
    let mut texts = Vec::new();
    for &letter in script.iter().filter(|&&c| !is_mark(c)) {
        for &mark in marks {
            texts.push(String::from_iter([letter, mark]));
            texts.push(String::from_iter([letter, mark, letter, letter]));
            texts.push(String::from_iter([letter, letter, mark, letter]));
            texts.push(String::from_iter([letter, letter, letter, mark]));
            texts.extend(
                marks
                    .iter()
                    .map(|&second| String::from_iter([letter, mark, second])),
            );
        }
    }
    texts
}

/// The ligature sequence `text` with each of `marks` after each of its characters, and, when it
/// has at most [`MOST_PARTS_FOR_TWO_MARKS`] characters, with each ordered pair of `marks` after
/// two of its characters.
fn ligatures_with_marks(text: &str, marks: &[char]) -> Vec<String> {
    let characters: Vec<char> = text.chars().collect();
    let with = |places: &[(usize, char)]| -> String {
        let mut out = String::new();
        for (index, &c) in characters.iter().enumerate() {
            out.push(c);
            out.extend(
                places
                    .iter()
                    .filter(|(at, _)| *at == index)
                    .map(|&(_, mark)| mark),
            );
        }
        out
    };
    let mut texts = Vec::new();
    for first in 0..characters.len() {
        for &mark in marks {
            texts.push(with(&[(first, mark)]));
            if characters.len() > MOST_PARTS_FOR_TWO_MARKS {
                continue;
            }
            for second in first + 1..characters.len() {
                texts.extend(
                    marks
                        .iter()
                        .map(|&other| with(&[(first, mark), (second, other)])),
                );
            }
        }
    }
    texts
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
/// every glyph is a glyph that a shared character shapes to in `face` ([`shaped_characters`]).
fn ligature_texts(face: &Face, pair: &Pair<'_>) -> Vec<String> {
    let characters = shaped_characters(face, pair);
    ligature_sequences(face)
        .into_iter()
        .filter_map(|glyphs| {
            glyphs
                .iter()
                .map(|glyph| characters.get(&glyph.to_u32()))
                .collect::<Option<String>>()
        })
        .collect()
}

/// The shared character of each glyph of `face`: the first that shapes to it alone or in a run
/// of three, which gives the glyph of a joining form its letter, else the first that the
/// `cmap` maps to it. Presentation forms shape to no glyph here, as text holds them only as
/// already shaped glyphs.
fn shaped_characters(face: &Face, pair: &Pair<'_>) -> HashMap<u32, char> {
    let mut shaper = Shaper::new(face);
    let mut characters = HashMap::new();
    for &c in pair.shared.iter().filter(|&&c| !is_presentation_form(c)) {
        for text in [c.to_string(), String::from_iter([c, c, c])] {
            let sample = Sample::plain(text);
            for glyph in shaper.shape(&sample).unwrap_or_default() {
                characters.entry(glyph.id).or_insert(c);
            }
        }
    }
    for (&c, glyph) in &face.characters {
        if pair.shared.contains(&c) {
            characters.entry(glyph.to_u32()).or_insert(c);
        }
    }
    characters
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
    id: u32,
    cluster: u32,
    /// The glyph's advance before positioning.
    advance: f64,
    /// The change of the advance by positioning, then the x and y offsets.
    position: [f64; 3],
}

/// A face's shaper with a buffer to reuse.
struct Shaper<'a> {
    face: &'a Face,
    font: ShaperFont<'a, 'a>,
    buffer: Option<Buffer>,
}

impl<'a> Shaper<'a> {
    fn new(face: &'a Face) -> Self {
        Self {
            face,
            font: ShaperFont::new(&face.font),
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
                    Glyph {
                        id,
                        cluster,
                        advance,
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
}

/// The `GSUB` and `GPOS` differences of one sample. `GSUB` compares what layout reads of the
/// substituted glyphs: how many there are, the cluster of each and its advance. Which glyph it
/// is, the character's own or another, is no part of it, and its outline belongs to the `glyf`
/// items. `GPOS` compares the positioning of every glyph. When the counts or clusters differ,
/// both differ without a size.
fn compare(pair: &Pair<'_>, described: &[Glyph], matched: &[Glyph]) -> (Difference, Difference) {
    let same_glyphs = described.len() == matched.len()
        && described
            .iter()
            .zip(matched)
            .all(|(d, m)| d.cluster == m.cluster);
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
        gsub = gsub.max(size(pair.length(d.advance, m.advance)));
        for (dp, mp) in d.position.iter().zip(m.position) {
            gpos = gpos.max(size(pair.length(*dp, mp)));
        }
    }
    (Difference::Size(gsub), Difference::Size(gpos))
}
