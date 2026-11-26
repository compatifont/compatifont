//! Reading big-endian numbers from tables that the font library does not parse, `LTSH` and
//! `VDMX`, and from the `MATH` constants, which it gives only as 56 separate accessors.

use std::collections::BTreeMap;

use crate::face::Face;

/// A table's bytes, read with bounds checks; a read past the end gives `None`.
pub struct Raw<'a>(&'a [u8]);

impl<'a> Raw<'a> {
    /// The bytes of the table `tag` of `face`, `None` when the face lacks it.
    pub fn of(face: &'a Face, tag: [u8; 4]) -> Option<Self> {
        face.table(tag).map(Self)
    }

    pub fn u8(&self, at: usize) -> Option<u8> {
        self.0.get(at).copied()
    }

    pub fn u16(&self, at: usize) -> Option<u16> {
        Some(u16::from_be_bytes([self.u8(at)?, self.u8(at + 1)?]))
    }

    pub fn i16(&self, at: usize) -> Option<i16> {
        Some(i16::from_be_bytes([self.u8(at)?, self.u8(at + 1)?]))
    }
}

/// The `yPels` of each glyph in `LTSH`.
pub fn ltsh(face: &Face) -> Option<Vec<u8>> {
    let raw = Raw::of(face, *b"LTSH")?;
    let count = usize::from(raw.u16(2)?);
    (0..count).map(|glyph| raw.u8(4 + glyph)).collect()
}

/// The `VDMX` records, keyed by their ratio (`bCharSet`, `xRatio`, `yStartRatio`,
/// `yEndRatio`) and `yPelHeight`, each with its `yMax` and `yMin`.
pub type VdmxRecords = BTreeMap<([u8; 4], u16), (i16, i16)>;

/// The `VDMX` records of `face`.
pub fn vdmx(face: &Face) -> Option<VdmxRecords> {
    let raw = Raw::of(face, *b"VDMX")?;
    let ratios = usize::from(raw.u16(4)?);
    let mut records = BTreeMap::new();
    for index in 0..ratios {
        let at = 6 + 4 * index;
        let ratio = [
            raw.u8(at)?,
            raw.u8(at + 1)?,
            raw.u8(at + 2)?,
            raw.u8(at + 3)?,
        ];
        let group = usize::from(raw.u16(6 + 4 * ratios + 2 * index)?);
        for entry in 0..usize::from(raw.u16(group)?) {
            let at = group + 4 + 6 * entry;
            records.insert((ratio, raw.u16(at)?), (raw.i16(at + 2)?, raw.i16(at + 4)?));
        }
    }
    Some(records)
}

/// The number of values in `MathConstants`: four numbers, 51 value records, one number.
const MATH_CONSTANTS: usize = 56;

/// The `MATH` constants in order, each with whether it is a length in font units; the others
/// are percentages.
pub fn math_constants(face: &Face) -> Option<Vec<(i16, bool)>> {
    let raw = Raw::of(face, *b"MATH")?;
    let base = usize::from(raw.u16(4)?);
    (0..MATH_CONSTANTS)
        .map(|index| {
            let at = match index {
                0..4 => base + 2 * index,
                55 => base + 8 + 4 * 51,
                _ => base + 8 + 4 * (index - 4),
            };
            Some((raw.i16(at)?, !matches!(index, 0 | 1 | 55)))
        })
        .collect()
}
