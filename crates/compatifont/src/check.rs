use std::collections::BTreeMap;

use serde::{Deserialize, Deserializer, Serialize, Serializer};

use crate::description::{CompatibleWith, Description, Sha256};
use crate::item_result::ResultParts;
use crate::{Error, FORMAT, Item, ItemResult, NotCovered, Script};

/// What a check measured for one described font and one version of one matched font. A check
/// stores results and counts, and never a value of either font.
#[derive(Clone, Debug, PartialEq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Check {
    /// The version of the format, [`FORMAT`].
    pub format: u32,
    /// The program and version that measured, such as `compatifont 0.1.0`.
    pub checker: String,
    /// The largest difference that counts as `within`, in units of the matched font's em; 0
    /// when every difference counts as `differs`.
    pub tolerance: u32,
    /// The described font's files.
    pub described: CheckedFamily,
    /// The matched font's files.
    pub matched: CheckedFamily,
    /// Which subfamily of the described font was compared with which of the matched font.
    pub subfamilies: BTreeMap<String, String>,
    /// The characters that the matched font maps and the described font does not, outside
    /// `not_covered`, counted by script (`Zzzz` for a character of no script); `None` in a
    /// check made before the format counted them.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub uncovered: Option<BTreeMap<Script, u64>>,
    /// The description's characters not covered, which the check left out of `uncovered`.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub not_covered: Vec<NotCovered>,
    /// The result of each item that the check measured.
    pub items: BTreeMap<Item, CheckedItem>,
}

/// The files of one family in a check.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct CheckedFamily {
    /// The typographic family name in the files.
    pub family_name: String,
    /// The version in the files.
    pub version: String,
    /// One entry for each file compared.
    pub fonts: Vec<CheckedFont>,
}

/// One file in a check.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct CheckedFont {
    /// The typographic subfamily name in the file.
    pub subfamily_name: String,
    /// The file name, with `#N` after it for the N-th font of a collection.
    pub filename: String,
    /// The SHA-256 of the file.
    pub sha256: Sha256,
}

/// The result of one item in a check, with its counts.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct CheckedItem {
    /// The result over every character and every pair of subfamilies.
    pub result: ItemResult,
    /// The number of places compared: characters, pairs, samples, sizes or values.
    pub compared: u64,
    /// The number of places whose values differ.
    pub differing: u64,
    /// The largest difference, rounded up, in units of the matched font's em, or in pixels
    /// for `hdmx`, `LTSH` and `VDMX`, or in degrees for `post.italicAngle`; `None` when no
    /// place differs or the differing places have no size, such as a glyph that one font
    /// lacks.
    pub largest_difference: Option<u32>,
    /// The result for each script, for an item of characters.
    pub scripts: BTreeMap<Script, ItemResult>,
}

/// A checked item as files write it: the result's parts beside the counts.
#[derive(Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
struct CheckedItemForm {
    result: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    tolerance: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    missing: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    extra: Option<u32>,
    compared: u64,
    differing: u64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    largest_difference: Option<u32>,
    #[serde(default, skip_serializing_if = "BTreeMap::is_empty")]
    scripts: BTreeMap<Script, ItemResult>,
}

impl Serialize for CheckedItem {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        let parts = self.result.to_parts();
        CheckedItemForm {
            result: parts.result,
            tolerance: parts.tolerance,
            missing: parts.missing,
            extra: parts.extra,
            compared: self.compared,
            differing: self.differing,
            largest_difference: self.largest_difference,
            scripts: self.scripts.clone(),
        }
        .serialize(serializer)
    }
}

impl<'de> Deserialize<'de> for CheckedItem {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let form = CheckedItemForm::deserialize(deserializer)?;
        let parts = ResultParts {
            result: form.result,
            tolerance: form.tolerance,
            missing: form.missing,
            extra: form.extra,
        };
        Ok(Self {
            result: ItemResult::from_parts(&parts).map_err(serde::de::Error::custom)?,
            compared: form.compared,
            differing: form.differing,
            largest_difference: form.largest_difference,
            scripts: form.scripts,
        })
    }
}

impl Check {
    /// Reads a check and checks the format's rules.
    ///
    /// # Errors
    ///
    /// Returns an error when the text is no check of format 1, or breaks a rule: an empty or
    /// reversed range of sizes, no items, more differing places than compared ones, results
    /// by script for an item that is not one of characters, or a subset or a superset of an
    /// item other than `cmap`.
    #[cfg(feature = "toml")]
    pub fn from_toml(text: &str) -> Result<Self, Error> {
        let check: Self = toml::from_str(text)?;
        check.checked()
    }

    /// The check, when it keeps the format's rules, such as one that a program read with serde
    /// from another form than TOML.
    ///
    /// # Errors
    ///
    /// Returns an error when it breaks a rule, as [`Check::from_toml`] gives them.
    pub fn checked(self) -> Result<Self, Error> {
        self.check_rules()?;
        Ok(self)
    }

    /// Writes the check as TOML.
    ///
    /// # Errors
    ///
    /// Returns an error when the TOML writer refuses a value.
    #[cfg(feature = "toml")]
    pub fn to_toml(&self) -> Result<String, Error> {
        toml::to_string(self).map_err(|error| Error::Syntax(error.to_string()))
    }

    fn check_rules(&self) -> Result<(), Error> {
        if self.format != FORMAT {
            return Err(Error::Format(self.format));
        }
        if self.items.is_empty() {
            return Err(Error::rule("a check needs at least one item"));
        }
        self.items
            .iter()
            .try_for_each(|(item, checked)| check_item(*item, checked))
    }

    /// The results of the items, as a `[compatible_with.items]` table lists them for
    /// `scripts`: for an absent item or a per-character item with zero compared entries, its
    /// whole-font result (which holds for every script); for any other item of characters, the
    /// results of those scripts combined, and no entry when the check has none of them; for
    /// every other item, its result. With `None`, every item's result.
    #[must_use]
    pub fn results(&self, scripts: Option<&[Script]>) -> BTreeMap<Item, ItemResult> {
        self.items
            .iter()
            .filter_map(|(item, checked)| {
                let result = match scripts {
                    Some(_)
                        if checked.result == ItemResult::Absent
                            || (checked.scripts.is_empty() && checked.compared == 0) =>
                    {
                        checked.result
                    }
                    Some(scripts) if item.per_character() => ItemResult::combine(
                        scripts
                            .iter()
                            .filter_map(|script| checked.scripts.get(script).copied()),
                    )?,
                    _ => checked.result,
                };
                Some((*item, result))
            })
            .collect()
    }

    /// Whether this check is the basis of `entry` of `description`: the check compared the
    /// described files and the matched version with the entry's pairs of subfamilies, and the
    /// entry lists exactly the check's results for its scripts and the characters that the check
    /// left out as not covered.
    ///
    /// # Errors
    ///
    /// Returns an error that names the first disagreement.
    pub fn confirms(&self, description: &Description, entry: &CompatibleWith) -> Result<(), Error> {
        let disagree = |what: &str| {
            Err(Error::rule(format!(
                "{} for {}: {what} differs from its check",
                description.family_name, entry.family_name
            )))
        };
        if self.described.family_name != description.family_name
            || self.described.version != description.version
        {
            return disagree("the described family or version");
        }
        if self.matched.family_name != entry.family_name
            || entry.version.as_deref() != Some(self.matched.version.as_str())
        {
            return disagree("the matched family or version");
        }
        if self.subfamilies != entry.subfamilies {
            return disagree("subfamilies");
        }
        let files_match = self.described.fonts.iter().all(|checked| {
            description
                .font(&checked.subfamily_name)
                .is_some_and(|font| {
                    font.filename == checked.filename && font.sha256 == checked.sha256
                })
        });
        if !files_match {
            return disagree("a font file");
        }
        if self.results(entry.scripts.as_deref()) != entry.items {
            return disagree("items");
        }
        if self.not_covered != entry.not_covered {
            return disagree("the characters not covered");
        }
        Ok(())
    }

    /// Whether the described font maps every character of the matched font that `not_covered`
    /// does not list.
    ///
    /// # Errors
    ///
    /// Returns an error that counts the uncovered characters by script, or says that the check
    /// was made before the format counted them.
    pub fn covers(&self) -> Result<(), Error> {
        let Some(uncovered) = &self.uncovered else {
            return Err(Error::rule(
                "the check does not count the uncovered characters; run it again",
            ));
        };
        let counts: Vec<String> = uncovered
            .iter()
            .filter(|(_, count)| **count > 0)
            .map(|(script, count)| format!("{script} {count}"))
            .collect();
        if counts.is_empty() {
            return Ok(());
        }
        Err(Error::rule(format!(
            "{} lacks characters of {} that its description does not list as not covered: {}",
            self.described.family_name,
            self.matched.family_name,
            counts.join(", ")
        )))
    }
}

fn check_item(item: Item, checked: &CheckedItem) -> Result<(), Error> {
    if checked.differing > checked.compared {
        return Err(Error::rule(format!(
            "{item}: more differing places than compared"
        )));
    }
    if !checked.scripts.is_empty() && !item.per_character() {
        return Err(Error::rule(format!("{item} has no results by script")));
    }
    let set_result = std::iter::once(&checked.result)
        .chain(checked.scripts.values())
        .any(|result| {
            matches!(
                result,
                ItemResult::Subset { .. } | ItemResult::Superset { .. }
            )
        });
    if set_result && item != Item::Cmap {
        return Err(Error::rule(format!(
            "only cmap can be a subset or a superset, not {item}"
        )));
    }
    Ok(())
}

#[cfg(all(test, feature = "toml"))]
mod tests {
    use super::*;
    use crate::description::tests::carlito;

    pub(crate) const CHECK: &str = r#"
format = 1
checker = "compatifont 0.1.0"
tolerance = 0

[described]
family_name = "Carlito"
version = "1.104"
fonts = [
  { subfamily_name = "Regular", filename = "Carlito-Regular.ttf", sha256 = "f6418f708baede9789daef5d458c0f53d2a888af9820e8062934e504fedc6595" },
  { subfamily_name = "Italic", filename = "Carlito-Italic.ttf", sha256 = "0b019225e58d702bfedcbd35c21696769f8ee115cb6343f84c2f240312450d1c" },
]

[matched]
family_name = "Calibri"
version = "6.23"
fonts = [
  { subfamily_name = "Regular", filename = "calibri.ttf", sha256 = "1111111111111111111111111111111111111111111111111111111111111111" },
  { subfamily_name = "Italic", filename = "calibrii.ttf", sha256 = "2222222222222222222222222222222222222222222222222222222222222222" },
]

[subfamilies]
Regular = "Regular"
Italic = "Italic"

[items."hmtx.advanceWidth"]
result = "equal"
compared = 20
differing = 0
scripts = { Latn = "equal", Grek = "equal" }

[items.cmap]
result = "subset"
missing = 12
compared = 32
differing = 12
scripts = { Latn = { result = "subset", missing = 2 }, Grek = { result = "subset", missing = 10 } }

[items."hhea.lineGap"]
result = "within"
tolerance = 2
compared = 2
differing = 2
largest_difference = 2
"#;

    fn check() -> Check {
        Check::from_toml(CHECK).unwrap_or_else(|error| panic!("{error}"))
    }

    #[test]
    fn reads_and_writes_the_uncovered_characters_and_those_not_covered() {
        let text = format!(
            "{CHECK}\n[uncovered]\nArab = 3\n\n[[not_covered]]\ncharacters = \"U+05EF\"\nreason = \"r\"\n"
        );
        let check = Check::from_toml(&text).unwrap_or_else(|error| panic!("{error}"));
        assert_eq!(check.not_covered[0].characters.to_string(), "U+05EF");
        let written = check.to_toml().unwrap_or_else(|error| panic!("{error}"));
        assert_eq!(Check::from_toml(&written).as_ref(), Ok(&check));
        assert_eq!(
            check.covers(),
            Err(Error::rule(
                "Carlito lacks characters of Calibri that its description does not list as not \
                 covered: Arab 3"
            ))
        );
    }

    #[test]
    fn reads_and_writes_a_check() {
        let check = check();
        assert_eq!(check.items[&Item::HheaLineGap].largest_difference, Some(2));
        let written = check.to_toml().unwrap_or_else(|error| panic!("{error}"));
        assert_eq!(Check::from_toml(&written), Ok(check));
    }

    #[test]
    fn gives_the_results_for_scripts() {
        let check = check();
        let latin: Script = "Latn".parse().unwrap_or_else(|error| panic!("{error}"));
        let arabic: Script = "Arab".parse().unwrap_or_else(|error| panic!("{error}"));
        let all = check.results(None);
        assert_eq!(all[&Item::Cmap], ItemResult::Subset { missing: 12 });
        let only_latin = check.results(Some(&[latin]));
        assert_eq!(only_latin[&Item::Cmap], ItemResult::Subset { missing: 2 });
        assert_eq!(
            only_latin[&Item::HheaLineGap],
            ItemResult::Within { tolerance: 2 }
        );
        let only_arabic = check.results(Some(&[arabic]));
        assert!(!only_arabic.contains_key(&Item::Cmap));
        assert!(only_arabic.contains_key(&Item::HheaLineGap));

        let mut with_absent = check;
        with_absent.items.insert(
            Item::Kern,
            CheckedItem {
                result: ItemResult::Absent,
                compared: 0,
                differing: 0,
                largest_difference: None,
                scripts: BTreeMap::new(),
            },
        );
        with_absent.items.insert(
            Item::GposKern,
            CheckedItem {
                result: ItemResult::Equal,
                compared: 0,
                differing: 0,
                largest_difference: None,
                scripts: BTreeMap::new(),
            },
        );
        let scoped = with_absent.results(Some(&[latin]));
        assert_eq!(scoped.get(&Item::Kern), Some(&ItemResult::Absent));
        assert_eq!(scoped.get(&Item::GposKern), Some(&ItemResult::Equal));
    }

    fn entry_for(check: &Check) -> (Description, CompatibleWith) {
        let description = carlito();
        let mut entry = description.compatible_with[0].clone();
        entry.version = Some("6.23".to_owned());
        entry.items = check.results(None);
        (description, entry)
    }

    #[test]
    fn confirms_an_entry_that_lists_its_results() {
        let check = check();
        let (description, entry) = entry_for(&check);
        assert_eq!(check.confirms(&description, &entry), Ok(()));
    }

    #[test]
    fn names_each_disagreement() {
        let check = check();
        let (description, entry) = entry_for(&check);
        let mut changes: Vec<(&str, Description, CompatibleWith)> = Vec::new();
        let mut other = description.clone();
        other.version = "1.103".to_owned();
        changes.push(("described family", other, entry.clone()));
        let mut other = entry.clone();
        other.version = None;
        changes.push(("matched family", description.clone(), other));
        let mut other = entry.clone();
        other.subfamilies.remove("Italic");
        changes.push(("subfamilies", description.clone(), other));
        let mut other = description.clone();
        other.fonts[1].filename = "Carlito-It.ttf".to_owned();
        changes.push(("font file", other, entry.clone()));
        let mut other = entry.clone();
        other.items.insert(Item::Kern, ItemResult::Equal);
        changes.push(("items", description.clone(), other));
        for (what, description, entry) in changes {
            let error = check
                .confirms(&description, &entry)
                .err()
                .map(|e| e.to_string());
            assert!(
                error.as_deref().is_some_and(|e| e.contains(what)),
                "{what}: {error:?}"
            );
        }
    }

    #[test]
    fn refuses_checks_that_break_the_rules() {
        let changes = [
            ("format = 1", "format = 3"),
            (
                "tolerance = 0",
                "tolerance = 0\nppem = { first = 6, last = 72 }",
            ),
            ("compared = 2\n", "compared = 1\n"),
            (
                "largest_difference = 2",
                "largest_difference = 2\nscripts = { Latn = \"equal\" }",
            ),
            (
                "result = \"within\"\ntolerance = 2",
                "result = \"subset\"\nmissing = 2",
            ),
            ("result = \"within\"\ntolerance = 2", "result = \"within\""),
            (
                "scripts = { Latn = \"equal\", Grek = \"equal\" }",
                "scripts = { Latn = { result = \"superset\", extra = 1 } }",
            ),
        ];
        for (from, to) in changes {
            assert!(CHECK.contains(from), "{from}");
            assert!(
                Check::from_toml(&CHECK.replacen(from, to, 1)).is_err(),
                "{to}"
            );
        }
        let no_items = CHECK.split_once("[items.").map_or("", |(head, _)| head);
        assert!(Check::from_toml(no_items).is_err());
    }
}
