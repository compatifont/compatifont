//! The shaping items, `GSUB` and `GPOS`: short samples of the shared characters, shaped with
//! each face's default features.

use std::collections::{BTreeMap, HashMap};

use compatifont::Item;
use harfrust::{Buffer, ShapeOptions, ShaperFont};

use super::{Difference, Pair, Tallies, script_of, script_of_text};
use crate::face::Face;

/// The most letters of one script for which every ordered pair of them is a sample.
const MOST_LETTERS_FOR_PAIRS: usize = 400;

/// Measures the shaping items of `pair`.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    let (mut described, mut matched) = (Shaper::new(pair.described), Shaper::new(pair.matched));
    for sample in samples(pair) {
        let script = script_of_text(&sample);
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

/// The samples: each shared character alone and three times in a row, which gives a joining
/// letter its first, middle and last forms; each ordered pair of the letters of a script that
/// has at most [`MOST_LETTERS_FOR_PAIRS`] of them; and the first letter of each script with
/// each mark (script `Zinh`). Letters are the characters of one script outside the
/// presentation forms.
fn samples(pair: &Pair<'_>) -> Vec<String> {
    let mut letters: BTreeMap<String, Vec<char>> = BTreeMap::new();
    let mut marks = Vec::new();
    let mut samples = Vec::new();
    for &c in &pair.shared {
        samples.push(c.to_string());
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
        samples.extend(script.iter().map(|&c| String::from_iter([c, c, c])));
        if script.len() <= MOST_LETTERS_FOR_PAIRS {
            for &a in script {
                samples.extend(script.iter().map(|&b| String::from_iter([a, b])));
            }
        }
        samples.extend(marks.iter().map(|&m| String::from_iter([script[0], m])));
    }
    samples
}

/// Whether `c` is in a block of presentation forms, which text holds only as already shaped
/// glyphs.
fn is_presentation_form(c: char) -> bool {
    matches!(u32::from(c), 0xFB00..=0xFDFF | 0xFE70..=0xFEFF)
}

/// One glyph of a shaped sample, in font units.
struct Glyph {
    cluster: u32,
    /// The character whose glyph this is in the face's `cmap`, `None` for another glyph.
    nominal: Option<char>,
    /// The glyph's advance before positioning.
    advance: f64,
    /// The change of the advance by positioning, then the x and y offsets.
    position: [f64; 3],
}

/// A face's shaper with a buffer to reuse.
struct Shaper<'a> {
    face: &'a Face,
    font: ShaperFont<'a, 'a>,
    nominal: HashMap<u32, char>,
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
            nominal,
            buffer: Some(Buffer::new()),
        }
    }

    /// The glyphs of `text`, `None` when shaping fails.
    fn shape(&mut self, text: &str) -> Option<Vec<Glyph>> {
        let mut buffer = self.buffer.take().unwrap_or_default();
        buffer.clear();
        buffer.push_str(text);
        buffer.guess_segment_properties();
        let shaped = harfrust::shape(&self.font, &mut buffer, ShapeOptions::new())
            .ok()
            .map(|()| {
                let metrics = self.face.font.glyph_metrics();
                buffer
                    .glyph_infos()
                    .iter()
                    .zip(buffer.glyph_positions())
                    .map(|(info, position)| {
                        let advance = f64::from(metrics.h_advance(info.glyph_id.into()));
                        Glyph {
                            cluster: info.cluster,
                            nominal: self.nominal.get(&info.glyph_id).copied(),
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
        shaped
    }
}

/// The `GSUB` and `GPOS` differences of one sample. `GSUB` compares which glyph each cluster
/// gets, a character's own glyph or another glyph, and the advances of the other glyphs;
/// `GPOS` compares the positioning of every glyph. When the glyphs differ, both differ
/// without a size.
fn compare(pair: &Pair<'_>, described: &[Glyph], matched: &[Glyph]) -> (Difference, Difference) {
    let same_glyphs = described.len() == matched.len()
        && described
            .iter()
            .zip(matched)
            .all(|(d, m)| d.cluster == m.cluster && d.nominal == m.nominal);
    if !same_glyphs {
        return (Difference::Unsized, Difference::Unsized);
    }
    let mut gsub: f64 = 0.0;
    let mut gpos: f64 = 0.0;
    for (d, m) in described.iter().zip(matched) {
        let size = |difference: Difference| match difference {
            Difference::Size(size) => size.abs(),
            _ => 0.0,
        };
        if d.nominal.is_none() {
            gsub = gsub.max(size(pair.length(d.advance, m.advance)));
        }
        for (dp, mp) in d.position.iter().zip(m.position) {
            gpos = gpos.max(size(pair.length(*dp, mp)));
        }
    }
    (Difference::Size(gsub), Difference::Size(gpos))
}
