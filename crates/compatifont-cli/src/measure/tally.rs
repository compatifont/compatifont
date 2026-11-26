//! Counting compared and differing places, and turning the counts into results.

use std::collections::BTreeMap;

use compatifont::{CheckedItem, Item, ItemResult, Script};

/// The smallest difference that counts: values closer than this are equal. Scaling between
/// two units per em leaves rounding errors far below it.
const EQUAL_WITHIN: f64 = 1e-6;

/// The counts of one item, over all places or over the places of one script.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Tally {
    compared: u64,
    differing: u64,
    largest: f64,
    differs_without_size: bool,
    missing: u32,
    extra: u32,
}

impl Tally {
    fn record(&mut self, difference: Difference) {
        self.compared += 1;
        match difference {
            Difference::Size(size) if size.abs() < EQUAL_WITHIN => {}
            Difference::Size(size) => {
                self.differing += 1;
                self.largest = self.largest.max(size.abs());
            }
            Difference::Unsized => {
                self.differing += 1;
                self.differs_without_size = true;
            }
            Difference::Missing => {
                self.differing += 1;
                self.missing += 1;
            }
            Difference::Extra => self.extra += 1,
        }
    }

    fn merge(&mut self, other: &Self) {
        self.compared += other.compared;
        self.differing += other.differing;
        self.largest = self.largest.max(other.largest);
        self.differs_without_size |= other.differs_without_size;
        self.missing += other.missing;
        self.extra += other.extra;
    }

    fn result(&self, present: bool, tolerance: u32) -> ItemResult {
        let largest = self.largest.ceil();
        match self {
            _ if !present => ItemResult::Absent,
            Tally { missing: 1.., .. } => ItemResult::Subset {
                missing: self.missing,
            },
            Tally {
                differing: 0,
                extra: 1..,
                ..
            } => ItemResult::Superset { extra: self.extra },
            Tally { differing: 0, .. } => ItemResult::Equal,
            _ if !self.differs_without_size && largest <= f64::from(tolerance) => {
                ItemResult::Within {
                    tolerance: tolerance.max(1),
                }
            }
            _ => ItemResult::Differs,
        }
    }
}

/// How the values of one place differ.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Difference {
    /// By this much, in the item's unit; 0 for equal values.
    Size(f64),
    /// In a way with no size, such as a glyph that one face has and the other lacks.
    Unsized,
    /// A character that the matched face maps and the described face lacks.
    Missing,
    /// A character that the described face maps and the matched face lacks.
    Extra,
}

/// The counts of every item measured, over every pair of faces.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Tallies {
    items: BTreeMap<Item, ItemTally>,
}

#[derive(Clone, Debug, Default, PartialEq)]
struct ItemTally {
    present: bool,
    all: Tally,
    scripts: BTreeMap<Script, Tally>,
}

impl Tallies {
    /// Records one place of `item`. The script counts only for an item of characters.
    pub fn record(&mut self, item: Item, script: Option<Script>, difference: Difference) {
        let tally = self.items.entry(item).or_default();
        tally.present = true;
        tally.all.record(difference);
        if let Some(script) = script.filter(|_| item.per_character()) {
            tally.scripts.entry(script).or_default().record(difference);
        }
    }

    /// Records that `item` was looked for and neither face has it.
    pub fn absent(&mut self, item: Item) {
        self.items.entry(item).or_default();
    }

    /// Records that `item` is present in a face, also when no place of it was compared.
    pub fn present(&mut self, item: Item) {
        self.items.entry(item).or_default().present = true;
    }

    /// Adds the counts of `other`.
    pub fn merge(&mut self, other: &Self) {
        for (item, theirs) in &other.items {
            let ours = self.items.entry(*item).or_default();
            ours.present |= theirs.present;
            ours.all.merge(&theirs.all);
            for (script, tally) in &theirs.scripts {
                ours.scripts.entry(*script).or_default().merge(tally);
            }
        }
    }

    /// The checked items, with `tolerance` as the largest difference that counts as within.
    pub fn into_items(self, tolerance: u32) -> BTreeMap<Item, CheckedItem> {
        self.items
            .into_iter()
            .map(|(item, tally)| {
                let largest = tally.all.largest;
                let checked = CheckedItem {
                    result: tally.all.result(tally.present, tolerance),
                    compared: tally.all.compared,
                    differing: tally.all.differing,
                    #[expect(
                        clippy::cast_possible_truncation,
                        clippy::cast_sign_loss,
                        reason = "a difference of font values fits in u32"
                    )]
                    largest_difference: (largest > 0.0).then(|| largest.ceil() as u32),
                    scripts: tally
                        .scripts
                        .iter()
                        .map(|(script, part)| (*script, part.result(true, tolerance)))
                        .collect(),
                };
                (item, checked)
            })
            .collect()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn results(differences: &[Difference], tolerance: u32) -> CheckedItem {
        let mut tallies = Tallies::default();
        let latin: Script = "Latn".parse().unwrap_or_else(|error| panic!("{error}"));
        for &difference in differences {
            tallies.record(Item::HmtxAdvanceWidth, Some(latin), difference);
        }
        let mut other = Tallies::default();
        other.record(Item::HmtxAdvanceWidth, None, Difference::Size(0.0));
        tallies.merge(&other);
        tallies
            .into_items(tolerance)
            .remove(&Item::HmtxAdvanceWidth)
            .unwrap_or_else(|| panic!("no item"))
    }

    #[test]
    fn differences_become_results() {
        use Difference::{Extra, Missing, Size, Unsized};
        assert_eq!(
            results(&[Size(0.0), Size(1e-9)], 0).result,
            ItemResult::Equal
        );
        let within = results(&[Size(0.0), Size(-1.5)], 2);
        assert_eq!(within.result, ItemResult::Within { tolerance: 2 });
        assert_eq!(
            (within.compared, within.differing, within.largest_difference),
            (3, 1, Some(2))
        );
        assert_eq!(results(&[Size(1.5)], 1).result, ItemResult::Differs);
        assert_eq!(
            results(&[Size(0.5), Unsized], 5).result,
            ItemResult::Differs
        );
        assert_eq!(
            results(&[Extra, Size(0.0)], 0).result,
            ItemResult::Superset { extra: 1 }
        );
        let subset = results(&[Extra, Missing, Missing], 0);
        assert_eq!(subset.result, ItemResult::Subset { missing: 2 });
        assert_eq!(subset.largest_difference, None);
        assert_eq!(
            subset.scripts.values().next(),
            Some(&ItemResult::Subset { missing: 2 })
        );
    }

    #[test]
    fn an_item_that_no_face_has_is_absent() {
        let mut tallies = Tallies::default();
        tallies.absent(Item::Ltsh);
        tallies.absent(Item::Kern);
        tallies.present(Item::Kern);
        let items = tallies.into_items(0);
        assert_eq!(items[&Item::Ltsh].result, ItemResult::Absent);
        assert_eq!(items[&Item::Kern].result, ItemResult::Equal);
        assert_eq!(items[&Item::Kern].compared, 0);
    }

    #[test]
    fn values_of_a_face_have_no_scripts() {
        let mut tallies = Tallies::default();
        let latin: Script = "Latn".parse().unwrap_or_else(|error| panic!("{error}"));
        tallies.record(Item::HheaAscender, Some(latin), Difference::Size(3.0));
        let items = tallies.into_items(0);
        assert!(items[&Item::HheaAscender].scripts.is_empty());
        assert_eq!(items[&Item::HheaAscender].result, ItemResult::Differs);
    }
}
