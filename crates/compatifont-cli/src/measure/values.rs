//! The items that hold one value for each face: the fields of `hhea`, `OS/2`, `post` and
//! `vhea`.

use compatifont::Item;
use read_fonts::TableProvider;

use super::{Difference, Pair, Tallies};
use crate::face::Face;

/// A field's value as read from a face.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Reading {
    /// A length in font units.
    Length(f64),
    /// A number compared as it is, such as a weight class or an angle in degrees.
    Number(f64),
    /// Bits compared for equality only, such as flags.
    Bits(u128),
}

type Read = fn(&Face) -> Option<Reading>;

fn length(value: impl Into<f64>) -> Reading {
    Reading::Length(value.into())
}

/// Every field item with the way to read it.
const FIELDS: [(Item, Read); 33] = [
    (Item::HheaAscender, |f| {
        Some(length(f.font.tables().hhea().ok()?.ascender().to_i16()))
    }),
    (Item::HheaDescender, |f| {
        Some(length(f.font.tables().hhea().ok()?.descender().to_i16()))
    }),
    (Item::HheaLineGap, |f| {
        Some(length(f.font.tables().hhea().ok()?.line_gap().to_i16()))
    }),
    (Item::Os2STypoAscender, |f| {
        Some(length(f.font.tables().os2().ok()?.s_typo_ascender()))
    }),
    (Item::Os2STypoDescender, |f| {
        Some(length(f.font.tables().os2().ok()?.s_typo_descender()))
    }),
    (Item::Os2STypoLineGap, |f| {
        Some(length(f.font.tables().os2().ok()?.s_typo_line_gap()))
    }),
    (Item::Os2UsWinAscent, |f| {
        Some(length(f.font.tables().os2().ok()?.us_win_ascent()))
    }),
    (Item::Os2UsWinDescent, |f| {
        Some(length(f.font.tables().os2().ok()?.us_win_descent()))
    }),
    (Item::Os2XAvgCharWidth, |f| {
        Some(length(f.font.tables().os2().ok()?.x_avg_char_width()))
    }),
    (Item::Os2SxHeight, |f| {
        Some(length(f.font.tables().os2().ok()?.sx_height()?))
    }),
    (Item::Os2SCapHeight, |f| {
        Some(length(f.font.tables().os2().ok()?.s_cap_height()?))
    }),
    (Item::PostUnderlinePosition, |f| {
        Some(length(
            f.font.tables().post().ok()?.underline_position().to_i16(),
        ))
    }),
    (Item::PostUnderlineThickness, |f| {
        Some(length(
            f.font.tables().post().ok()?.underline_thickness().to_i16(),
        ))
    }),
    (Item::Os2YStrikeoutPosition, |f| {
        Some(length(f.font.tables().os2().ok()?.y_strikeout_position()))
    }),
    (Item::Os2YStrikeoutSize, |f| {
        Some(length(f.font.tables().os2().ok()?.y_strikeout_size()))
    }),
    (Item::Os2YSubscriptXSize, |f| {
        Some(length(f.font.tables().os2().ok()?.y_subscript_x_size()))
    }),
    (Item::Os2YSubscriptYSize, |f| {
        Some(length(f.font.tables().os2().ok()?.y_subscript_y_size()))
    }),
    (Item::Os2YSubscriptXOffset, |f| {
        Some(length(f.font.tables().os2().ok()?.y_subscript_x_offset()))
    }),
    (Item::Os2YSubscriptYOffset, |f| {
        Some(length(f.font.tables().os2().ok()?.y_subscript_y_offset()))
    }),
    (Item::Os2YSuperscriptXSize, |f| {
        Some(length(f.font.tables().os2().ok()?.y_superscript_x_size()))
    }),
    (Item::Os2YSuperscriptYSize, |f| {
        Some(length(f.font.tables().os2().ok()?.y_superscript_y_size()))
    }),
    (Item::Os2YSuperscriptXOffset, |f| {
        Some(length(f.font.tables().os2().ok()?.y_superscript_x_offset()))
    }),
    (Item::Os2YSuperscriptYOffset, |f| {
        Some(length(f.font.tables().os2().ok()?.y_superscript_y_offset()))
    }),
    (Item::Os2UsWeightClass, |f| {
        Some(Reading::Number(
            f.font.tables().os2().ok()?.us_weight_class().into(),
        ))
    }),
    (Item::Os2UsWidthClass, |f| {
        Some(Reading::Number(
            f.font.tables().os2().ok()?.us_width_class().into(),
        ))
    }),
    (Item::Os2FsSelection, |f| {
        Some(Reading::Bits(
            f.font.tables().os2().ok()?.fs_selection().bits().into(),
        ))
    }),
    (Item::Os2Panose, |f| {
        let panose = f.font.tables().os2().ok()?.panose_10();
        Some(Reading::Bits(
            panose
                .iter()
                .fold(0, |bits, &byte| bits << 8 | u128::from(byte)),
        ))
    }),
    (Item::Os2UlCodePageRange, |f| {
        let os2 = f.font.tables().os2().ok()?;
        let (low, high) = (os2.ul_code_page_range_1()?, os2.ul_code_page_range_2()?);
        Some(Reading::Bits(u128::from(high) << 32 | u128::from(low)))
    }),
    (Item::PostItalicAngle, |f| {
        Some(Reading::Number(
            f.font.tables().post().ok()?.italic_angle().to_f64(),
        ))
    }),
    (Item::PostIsFixedPitch, |f| {
        Some(Reading::Bits(u128::from(
            f.font.tables().post().ok()?.is_fixed_pitch() != 0,
        )))
    }),
    (Item::Vhea, |f| {
        Some(length(f.font.tables().vhea().ok()?.ascender().to_i16()))
    }),
    (Item::Vhea, |f| {
        Some(length(f.font.tables().vhea().ok()?.descender().to_i16()))
    }),
    (Item::Vhea, |f| {
        Some(length(f.font.tables().vhea().ok()?.line_gap().to_i16()))
    }),
];

/// Measures the field items of `pair`.
pub fn measure(pair: &Pair<'_>, tallies: &mut Tallies) {
    for (item, read) in FIELDS {
        record(
            pair,
            tallies,
            item,
            read(pair.described),
            read(pair.matched),
        );
    }
}

fn record(
    pair: &Pair<'_>,
    tallies: &mut Tallies,
    item: Item,
    described: Option<Reading>,
    matched: Option<Reading>,
) {
    let difference = match (described, matched) {
        (None, None) => return tallies.absent(item),
        (Some(Reading::Length(d)), Some(Reading::Length(m))) => pair.length(d, m),
        (Some(Reading::Number(d)), Some(Reading::Number(m))) => Pair::exact(d, m),
        (Some(Reading::Bits(d)), Some(Reading::Bits(m))) if d == m => Difference::Size(0.0),
        _ => Difference::Unsized,
    };
    tallies.record(item, None, difference);
}
