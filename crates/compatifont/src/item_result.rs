use std::collections::BTreeMap;
use std::fmt::{self, Write as _};

use serde::{Deserialize, Deserializer, Serialize, Serializer};

use crate::{Error, Group, Item};

/// What holds for one item between the described font and the matched font.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub enum ItemResult {
    /// The same value or the same shaping result.
    Equal,
    /// The values differ by at most `tolerance` units of the matched font's em, or pixels for
    /// items in pixels.
    Within {
        /// The largest difference, at least 1.
        tolerance: u32,
    },
    /// The values differ by more than a tolerance.
    Differs,
    /// Neither font has the item.
    Absent,
    /// For `cmap`: the described font lacks `missing` characters that the matched font maps.
    Subset {
        /// The number of characters, at least 1.
        missing: u32,
    },
    /// For `cmap`: the described font maps `extra` characters more, and lacks none.
    Superset {
        /// The number of characters, at least 1.
        extra: u32,
    },
}

/// The parts of a result as files write them: a name and the number that goes with it.
#[derive(Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(crate) struct ResultParts {
    pub(crate) result: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub(crate) tolerance: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub(crate) missing: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub(crate) extra: Option<u32>,
}

impl ItemResult {
    /// The result's name in files.
    #[must_use]
    pub fn name(self) -> &'static str {
        match self {
            Self::Equal => "equal",
            Self::Within { .. } => "within",
            Self::Differs => "differs",
            Self::Absent => "absent",
            Self::Subset { .. } => "subset",
            Self::Superset { .. } => "superset",
        }
    }

    /// Whether the result lets an item count toward a level: `equal` or `absent`.
    #[must_use]
    pub fn is_same(self) -> bool {
        matches!(self, Self::Equal | Self::Absent)
    }

    pub(crate) fn from_parts(parts: &ResultParts) -> Result<Self, Error> {
        let result = match (
            parts.result.as_str(),
            parts.tolerance,
            parts.missing,
            parts.extra,
        ) {
            ("equal", None, None, None) => Self::Equal,
            ("differs", None, None, None) => Self::Differs,
            ("absent", None, None, None) => Self::Absent,
            ("within", Some(tolerance), None, None) if tolerance > 0 => Self::Within { tolerance },
            ("subset", None, Some(missing), None) if missing > 0 => Self::Subset { missing },
            ("superset", None, None, Some(extra)) if extra > 0 => Self::Superset { extra },
            _ => {
                return Err(Error::rule(format!(
                    "result {:?} needs exactly its own number above 0: \"within\" a tolerance, \
                     \"subset\" missing, \"superset\" extra, the others none",
                    parts.result
                )));
            }
        };
        Ok(result)
    }

    pub(crate) fn to_parts(self) -> ResultParts {
        let mut parts = ResultParts {
            result: self.name().to_owned(),
            ..ResultParts::default()
        };
        match self {
            Self::Within { tolerance } => parts.tolerance = Some(tolerance),
            Self::Subset { missing } => parts.missing = Some(missing),
            Self::Superset { extra } => parts.extra = Some(extra),
            Self::Equal | Self::Differs | Self::Absent => {}
        }
        parts
    }

    /// Combines the results of one item over several scripts: `differs` when one differs, the
    /// sum of the missing characters when one is a subset, else the largest tolerance, else
    /// the sum of the extra characters, else `equal`, and `absent` only when all are absent.
    #[must_use]
    pub fn combine(results: impl IntoIterator<Item = Self>) -> Option<Self> {
        let mut all = results.into_iter().peekable();
        all.peek()?;
        let (mut tolerance, mut missing, mut extra, mut present) = (0, 0, 0, false);
        for result in all {
            match result {
                Self::Differs => return Some(Self::Differs),
                Self::Within { tolerance: t } => tolerance = tolerance.max(t),
                Self::Subset { missing: m } => missing += m,
                Self::Superset { extra: e } => extra += e,
                Self::Equal => {}
                Self::Absent => continue,
            }
            present = true;
        }
        Some(match (missing, tolerance, extra) {
            _ if !present => Self::Absent,
            (1.., _, _) => Self::Subset { missing },
            (0, 1.., _) => Self::Within { tolerance },
            (0, 0, 1..) => Self::Superset { extra },
            (0, 0, 0) => Self::Equal,
        })
    }
}

/// Writes the result as a TOML value: a bare name, or an inline table with its number.
impl fmt::Display for ItemResult {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match *self {
            Self::Within { tolerance } => {
                write!(f, "{{ result = \"within\", tolerance = {tolerance} }}")
            }
            Self::Subset { missing } => write!(f, "{{ result = \"subset\", missing = {missing} }}"),
            Self::Superset { extra } => write!(f, "{{ result = \"superset\", extra = {extra} }}"),
            Self::Equal | Self::Differs | Self::Absent => write!(f, "\"{}\"", self.name()),
        }
    }
}

impl Serialize for ItemResult {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        match self {
            Self::Equal | Self::Differs | Self::Absent => serializer.serialize_str(self.name()),
            _ => self.to_parts().serialize(serializer),
        }
    }
}

impl<'de> Deserialize<'de> for ItemResult {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        #[derive(Deserialize)]
        #[serde(untagged)]
        enum Form {
            Name(String),
            Table(ResultParts),
        }
        let parts = match Form::deserialize(deserializer)? {
            Form::Name(result) => ResultParts {
                result,
                ..ResultParts::default()
            },
            Form::Table(parts) => parts,
        };
        Self::from_parts(&parts).map_err(serde::de::Error::custom)
    }
}

/// A name for a set of items that are all `equal` or `absent`. Readers compute levels; files
/// never store them.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Level {
    /// The advance widths are equal, so lines break in the same places.
    Widths,
    /// Every value that text layout reads is equal, so glyphs stand in the same places.
    Layout,
}

/// The groups whose items must all be listed and the same for [`Level::Layout`].
const LAYOUT_GROUPS: [Group; 6] = [
    Group::Widths,
    Group::SmallSizes,
    Group::Kerning,
    Group::Line,
    Group::Placement,
    Group::Shaping,
];

impl Level {
    /// The level's name, as the command line takes it.
    #[must_use]
    pub fn name(self) -> &'static str {
        match self {
            Self::Widths => "widths",
            Self::Layout => "layout",
        }
    }

    /// The highest level that `items` reach, `None` when they reach none. An item that is not
    /// listed is unchecked and reaches no level.
    #[must_use]
    pub fn of(items: &BTreeMap<Item, ItemResult>) -> Option<Self> {
        let same = |item: &Item| items.get(item).is_some_and(|result| result.is_same());
        if !same(&Item::HmtxAdvanceWidth) {
            return None;
        }
        let layout_items_same = Item::all()
            .filter(|item| LAYOUT_GROUPS.contains(&item.group()))
            .all(|item| same(&item));
        let characters_kept = matches!(
            items.get(&Item::Cmap),
            Some(ItemResult::Equal | ItemResult::Superset { .. })
        );
        Some(if layout_items_same && characters_kept {
            Self::Layout
        } else {
            Self::Widths
        })
    }
}

/// Writes `items` as the body of a `[compatible_with.items]` table, one line for each item,
/// in the order of the format's item table.
#[must_use]
pub fn items_block(items: &BTreeMap<Item, ItemResult>) -> String {
    let mut block = String::new();
    for (item, result) in items {
        // Writing to a String cannot fail.
        let _ = writeln!(block, "\"{item}\" = {result}");
    }
    block
}

#[cfg(all(test, feature = "toml"))]
mod tests {
    use super::*;

    fn read(value: &str) -> Result<ItemResult, toml::de::Error> {
        #[derive(Deserialize)]
        struct One {
            result: ItemResult,
        }
        toml::from_str::<One>(&format!("result = {value}")).map(|one| one.result)
    }

    #[test]
    fn every_result_reads_back_from_its_written_form() {
        let all = [
            ItemResult::Equal,
            ItemResult::Within { tolerance: 2 },
            ItemResult::Differs,
            ItemResult::Absent,
            ItemResult::Subset { missing: 412 },
            ItemResult::Superset { extra: 3 },
        ];
        for result in all {
            assert_eq!(read(&result.to_string()).ok(), Some(result), "{result}");
        }
    }

    #[test]
    fn a_result_needs_exactly_its_own_number() {
        for value in [
            "\"within\"",
            "{ result = \"within\", tolerance = 0 }",
            "{ result = \"equal\", tolerance = 1 }",
            "{ result = \"subset\", extra = 1 }",
            "{ result = \"superset\", extra = 1, missing = 1 }",
            "{ result = \"same\" }",
            "\"close\"",
        ] {
            assert!(read(value).is_err(), "{value}");
        }
    }

    #[test]
    fn combining_takes_the_weakest_result() {
        use ItemResult::{Absent, Differs, Equal, Subset, Superset, Within};
        assert_eq!(ItemResult::combine([]), None);
        assert_eq!(ItemResult::combine([Absent, Absent]), Some(Absent));
        assert_eq!(ItemResult::combine([Equal, Absent]), Some(Equal));
        assert_eq!(
            ItemResult::combine([Within { tolerance: 1 }, Equal, Within { tolerance: 3 }]),
            Some(Within { tolerance: 3 })
        );
        assert_eq!(
            ItemResult::combine([
                Superset { extra: 2 },
                Subset { missing: 1 },
                Subset { missing: 4 }
            ]),
            Some(Subset { missing: 5 })
        );
        assert_eq!(
            ItemResult::combine([Superset { extra: 2 }, Superset { extra: 1 }]),
            Some(Superset { extra: 3 })
        );
        assert_eq!(ItemResult::combine([Equal, Differs, Equal]), Some(Differs));
    }

    fn layout_items() -> BTreeMap<Item, ItemResult> {
        Item::all()
            .filter(|item| LAYOUT_GROUPS.contains(&item.group()) || *item == Item::Cmap)
            .map(|item| (item, ItemResult::Equal))
            .collect()
    }

    #[test]
    fn levels_come_from_the_items() {
        let mut items = BTreeMap::new();
        assert_eq!(Level::of(&items), None);
        items.insert(Item::HmtxAdvanceWidth, ItemResult::Equal);
        assert_eq!(Level::of(&items), Some(Level::Widths));
        items.insert(Item::HmtxAdvanceWidth, ItemResult::Within { tolerance: 1 });
        assert_eq!(Level::of(&items), None);

        let mut items = layout_items();
        assert_eq!(Level::of(&items), Some(Level::Layout));
        items.insert(Item::Cmap, ItemResult::Superset { extra: 9 });
        items.insert(Item::Kern, ItemResult::Absent);
        assert_eq!(Level::of(&items), Some(Level::Layout));
        items.insert(Item::Cmap, ItemResult::Subset { missing: 1 });
        assert_eq!(Level::of(&items), Some(Level::Widths));
        items.insert(Item::Cmap, ItemResult::Equal);
        items.remove(&Item::Vdmx);
        assert_eq!(Level::of(&items), Some(Level::Widths));
        assert_eq!(Level::Layout.name(), "layout");
    }

    #[test]
    fn the_block_has_one_line_for_each_item() {
        let items = BTreeMap::from([
            (Item::Cmap, ItemResult::Subset { missing: 2 }),
            (Item::HmtxAdvanceWidth, ItemResult::Equal),
        ]);
        assert_eq!(
            items_block(&items),
            "\"hmtx.advanceWidth\" = \"equal\"\n\"cmap\" = { result = \"subset\", missing = 2 }\n"
        );
    }
}
