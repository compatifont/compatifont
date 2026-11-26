use std::fmt;
use std::str::FromStr;

use serde::{Deserialize, Deserializer, Serialize, Serializer};

use crate::Error;

/// A group of items, as the format's item table lists them.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Group {
    /// The advance widths in font units.
    Widths,
    /// The bounds of each glyph's outline.
    GlyphBounds,
    /// The advance widths in whole pixels at small sizes.
    SmallSizes,
    /// The kerning of pairs of characters.
    Kerning,
    /// The values that set the height of a line.
    Line,
    /// The values that place the x-height, the cap height, lines through text, and super- and
    /// subscripts.
    Placement,
    /// The values that describe the style of a face.
    Style,
    /// The characters that a face maps.
    Characters,
    /// The glyphs that shaping gives, and their positions.
    Shaping,
    /// The tables for mathematics and vertical text.
    SpecialTables,
}

/// One value or table of a font that two fonts can share, named as the OpenType specification
/// names it.
///
/// The set is closed: a reader refuses a name that is not here. The order of the variants is
/// the order of the format's item table, which is also the order of items in written files.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
#[expect(
    missing_docs,
    reason = "each variant is documented by its name in ITEMS"
)]
pub enum Item {
    HmtxAdvanceWidth,
    GlyfXMin,
    GlyfYMin,
    GlyfXMax,
    GlyfYMax,
    Hdmx,
    Ltsh,
    Gasp,
    Kern,
    GposKern,
    HheaAscender,
    HheaDescender,
    HheaLineGap,
    Os2STypoAscender,
    Os2STypoDescender,
    Os2STypoLineGap,
    Os2UsWinAscent,
    Os2UsWinDescent,
    Vdmx,
    Os2XAvgCharWidth,
    Os2SxHeight,
    Os2SCapHeight,
    PostUnderlinePosition,
    PostUnderlineThickness,
    Os2YStrikeoutPosition,
    Os2YStrikeoutSize,
    Os2YSubscriptXSize,
    Os2YSubscriptYSize,
    Os2YSubscriptXOffset,
    Os2YSubscriptYOffset,
    Os2YSuperscriptXSize,
    Os2YSuperscriptYSize,
    Os2YSuperscriptXOffset,
    Os2YSuperscriptYOffset,
    Os2UsWeightClass,
    Os2UsWidthClass,
    Os2FsSelection,
    Os2Panose,
    Os2UlCodePageRange,
    PostItalicAngle,
    PostIsFixedPitch,
    Cmap,
    Gsub,
    Gpos,
    Math,
    Vhea,
    Vmtx,
    Vorg,
}

/// Every item with its name and group, in the order of [`Item`].
const ITEMS: [(Item, &str, Group); 48] = [
    (Item::HmtxAdvanceWidth, "hmtx.advanceWidth", Group::Widths),
    (Item::GlyfXMin, "glyf.xMin", Group::GlyphBounds),
    (Item::GlyfYMin, "glyf.yMin", Group::GlyphBounds),
    (Item::GlyfXMax, "glyf.xMax", Group::GlyphBounds),
    (Item::GlyfYMax, "glyf.yMax", Group::GlyphBounds),
    (Item::Hdmx, "hdmx", Group::SmallSizes),
    (Item::Ltsh, "LTSH", Group::SmallSizes),
    (Item::Gasp, "gasp", Group::SmallSizes),
    (Item::Kern, "kern", Group::Kerning),
    (Item::GposKern, "GPOS.kern", Group::Kerning),
    (Item::HheaAscender, "hhea.ascender", Group::Line),
    (Item::HheaDescender, "hhea.descender", Group::Line),
    (Item::HheaLineGap, "hhea.lineGap", Group::Line),
    (Item::Os2STypoAscender, "OS/2.sTypoAscender", Group::Line),
    (Item::Os2STypoDescender, "OS/2.sTypoDescender", Group::Line),
    (Item::Os2STypoLineGap, "OS/2.sTypoLineGap", Group::Line),
    (Item::Os2UsWinAscent, "OS/2.usWinAscent", Group::Line),
    (Item::Os2UsWinDescent, "OS/2.usWinDescent", Group::Line),
    (Item::Vdmx, "VDMX", Group::Line),
    (
        Item::Os2XAvgCharWidth,
        "OS/2.xAvgCharWidth",
        Group::Placement,
    ),
    (Item::Os2SxHeight, "OS/2.sxHeight", Group::Placement),
    (Item::Os2SCapHeight, "OS/2.sCapHeight", Group::Placement),
    (
        Item::PostUnderlinePosition,
        "post.underlinePosition",
        Group::Placement,
    ),
    (
        Item::PostUnderlineThickness,
        "post.underlineThickness",
        Group::Placement,
    ),
    (
        Item::Os2YStrikeoutPosition,
        "OS/2.yStrikeoutPosition",
        Group::Placement,
    ),
    (
        Item::Os2YStrikeoutSize,
        "OS/2.yStrikeoutSize",
        Group::Placement,
    ),
    (
        Item::Os2YSubscriptXSize,
        "OS/2.ySubscriptXSize",
        Group::Placement,
    ),
    (
        Item::Os2YSubscriptYSize,
        "OS/2.ySubscriptYSize",
        Group::Placement,
    ),
    (
        Item::Os2YSubscriptXOffset,
        "OS/2.ySubscriptXOffset",
        Group::Placement,
    ),
    (
        Item::Os2YSubscriptYOffset,
        "OS/2.ySubscriptYOffset",
        Group::Placement,
    ),
    (
        Item::Os2YSuperscriptXSize,
        "OS/2.ySuperscriptXSize",
        Group::Placement,
    ),
    (
        Item::Os2YSuperscriptYSize,
        "OS/2.ySuperscriptYSize",
        Group::Placement,
    ),
    (
        Item::Os2YSuperscriptXOffset,
        "OS/2.ySuperscriptXOffset",
        Group::Placement,
    ),
    (
        Item::Os2YSuperscriptYOffset,
        "OS/2.ySuperscriptYOffset",
        Group::Placement,
    ),
    (Item::Os2UsWeightClass, "OS/2.usWeightClass", Group::Style),
    (Item::Os2UsWidthClass, "OS/2.usWidthClass", Group::Style),
    (Item::Os2FsSelection, "OS/2.fsSelection", Group::Style),
    (Item::Os2Panose, "OS/2.panose", Group::Style),
    (
        Item::Os2UlCodePageRange,
        "OS/2.ulCodePageRange",
        Group::Style,
    ),
    (Item::PostItalicAngle, "post.italicAngle", Group::Style),
    (Item::PostIsFixedPitch, "post.isFixedPitch", Group::Style),
    (Item::Cmap, "cmap", Group::Characters),
    (Item::Gsub, "GSUB", Group::Shaping),
    (Item::Gpos, "GPOS", Group::Shaping),
    (Item::Math, "MATH", Group::SpecialTables),
    (Item::Vhea, "vhea", Group::SpecialTables),
    (Item::Vmtx, "vmtx", Group::SpecialTables),
    (Item::Vorg, "VORG", Group::SpecialTables),
];

impl Item {
    /// Every item, in the order of the format's item table.
    pub fn all() -> impl Iterator<Item = Self> {
        ITEMS.iter().map(|&(item, _, _)| item)
    }

    /// The item's name in files: the OpenType table tag, with the field after a full stop.
    #[must_use]
    pub fn name(self) -> &'static str {
        ITEMS[self as usize].1
    }

    /// The item's group.
    #[must_use]
    pub fn group(self) -> Group {
        ITEMS[self as usize].2
    }

    /// Whether the item holds one value for each character, pair or sample, so that a check
    /// gives its result for each script.
    #[must_use]
    pub fn per_character(self) -> bool {
        matches!(
            self.group(),
            Group::Widths
                | Group::GlyphBounds
                | Group::Kerning
                | Group::Characters
                | Group::Shaping
        ) || matches!(self, Self::Hdmx | Self::Ltsh | Self::Vmtx | Self::Vorg)
    }
}

impl fmt::Display for Item {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.name())
    }
}

impl FromStr for Item {
    type Err = Error;

    fn from_str(name: &str) -> Result<Self, Error> {
        ITEMS
            .iter()
            .find(|&&(_, known, _)| known == name)
            .map(|&(item, _, _)| item)
            .ok_or_else(|| Error::rule(format!("unknown item {name:?}")))
    }
}

impl Serialize for Item {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.serialize_str(self.name())
    }
}

impl<'de> Deserialize<'de> for Item {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let name = String::deserialize(deserializer)?;
        name.parse().map_err(serde::de::Error::custom)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_table_follows_the_order_of_the_variants() {
        for (index, &(item, _, _)) in ITEMS.iter().enumerate() {
            assert_eq!(item as usize, index, "{item:?}");
        }
    }

    #[test]
    fn every_name_reads_back_as_its_item() {
        for item in Item::all() {
            assert_eq!(item.name().parse::<Item>(), Ok(item));
            assert_eq!(item.to_string(), item.name());
        }
    }

    #[test]
    fn an_unknown_name_is_refused() {
        assert!("hmtx.lsb".parse::<Item>().is_err());
        assert!("GSUB.liga".parse::<Item>().is_err());
    }

    #[test]
    fn items_of_characters_have_results_per_script() {
        assert!(Item::HmtxAdvanceWidth.per_character());
        assert!(Item::Hdmx.per_character());
        assert!(Item::Gsub.per_character());
        assert!(!Item::HheaAscender.per_character());
        assert!(!Item::Gasp.per_character());
        assert_eq!(Item::Vdmx.group(), Group::Line);
    }
}
