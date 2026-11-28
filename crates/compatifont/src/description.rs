use std::collections::{BTreeMap, BTreeSet};
use std::fmt;

use serde::{Deserialize, Deserializer, Serialize, Serializer};

use crate::{Error, FORMAT, Item, ItemResult, Level, NotCovered, Script};

/// One TOML file about one font family, the described font, and the fonts that it can
/// replace.
#[derive(Clone, Debug, PartialEq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Description {
    /// The version of the format, [`FORMAT`].
    pub format: u32,
    /// The typographic family name in the font files: name ID 16, else 1.
    pub family_name: String,
    /// The version in the font files: name ID 5, without the word "Version".
    pub version: String,
    /// An SPDX license expression.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub spdx_license: Option<String>,
    /// Where the family is published.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub homepage: Option<String>,
    /// The name of the family's Fontist formula.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub fontist_formula: Option<String>,
    /// One entry for each font file of the family.
    pub fonts: Vec<FontFile>,
    /// One entry for each matched font; none for a family that stands in for other fonts by a map
    /// of their characters rather than by equal values, such as a font for the symbols of
    /// symbol fonts.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub compatible_with: Vec<CompatibleWith>,
}

/// One font file of a described family.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct FontFile {
    /// The file name.
    pub filename: String,
    /// The typographic subfamily name: name ID 17, else 2.
    pub subfamily_name: String,
    /// The full name: name ID 4.
    pub full_name: String,
    /// The PostScript name: name ID 6.
    pub post_script_name: String,
    /// `OS/2.usWeightClass`.
    pub weight: u16,
    /// Whether the face is italic: bit 0 of `OS/2.fsSelection`.
    pub style: Style,
    /// The SHA-256 of the file.
    pub sha256: Sha256,
}

/// Whether a face is upright or italic, as Google Fonts and CSS name it.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Style {
    /// Upright.
    Normal,
    /// Italic or oblique.
    Italic,
}

/// A SHA-256 in lowercase hexadecimal.
#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Sha256(String);

impl Sha256 {
    /// Reads 64 lowercase hexadecimal digits.
    ///
    /// # Errors
    ///
    /// Returns an error for any other text.
    pub fn new(hex: &str) -> Result<Self, Error> {
        let well_formed = hex.len() == 64
            && hex
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b));
        if well_formed {
            Ok(Self(hex.to_owned()))
        } else {
            Err(Error::rule(format!(
                "{hex:?} is no SHA-256 in lowercase hexadecimal"
            )))
        }
    }

    /// The 64 digits.
    #[must_use]
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl fmt::Display for Sha256 {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

impl Serialize for Sha256 {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.serialize_str(&self.0)
    }
}

impl<'de> Deserialize<'de> for Sha256 {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let hex = String::deserialize(deserializer)?;
        Self::new(&hex).map_err(serde::de::Error::custom)
    }
}

/// Why a description claims its results.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Basis {
    /// The maker of the described font says so.
    Maker,
    /// A known list says so.
    List,
    /// A check measured the results.
    Check,
}

/// One matched font that the described font can replace, with the results of its items.
#[derive(Clone, Debug, PartialEq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct CompatibleWith {
    /// The matched font's family: its typographic family name, or its name ID 1 where documents
    /// name that, such as Arial Narrow, whose typographic family is Arial.
    pub family_name: String,
    /// The matched font's version for which the results hold; without it, they hold for every
    /// version that the basis covers.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub version: Option<String>,
    /// Which subfamily of the described font replaces which of the matched font.
    pub subfamilies: BTreeMap<String, String>,
    /// The scripts that limit every result to their characters.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub scripts: Option<Vec<Script>>,
    /// Why the results are claimed.
    pub basis: Basis,
    /// The address of the maker's statement or the list, or the path of the check file.
    pub reference: String,
    /// The results, one for each item; an item that is not listed is unchecked.
    pub items: BTreeMap<Item, ItemResult>,
    /// The characters of the matched font that the described font leaves unmapped on purpose,
    /// each with its reason. A check counts every other character that the described font
    /// lacks as uncovered.
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    pub not_covered: Vec<NotCovered>,
}

impl CompatibleWith {
    /// The highest level that the items reach.
    #[must_use]
    pub fn level(&self) -> Option<Level> {
        Level::of(&self.items)
    }

    /// The number of items whose result is `equal`.
    #[must_use]
    pub fn equal_items(&self) -> usize {
        self.items
            .values()
            .filter(|result| **result == ItemResult::Equal)
            .count()
    }

    fn check_rules(&self, subfamilies: &BTreeSet<&str>) -> Result<(), Error> {
        let family = &self.family_name;
        if self.subfamilies.is_empty() {
            return Err(Error::rule(format!("{family}: subfamilies is empty")));
        }
        if let Some(unknown) = self
            .subfamilies
            .keys()
            .find(|s| !subfamilies.contains(s.as_str()))
        {
            return Err(Error::rule(format!(
                "{family}: subfamily {unknown:?} is no subfamily of the fonts"
            )));
        }
        if self.items.is_empty() {
            return Err(Error::rule(format!("{family}: items is empty")));
        }
        if let Some((item, _)) = self.items.iter().find(|(item, result)| {
            matches!(
                result,
                ItemResult::Subset { .. } | ItemResult::Superset { .. }
            ) && **item != Item::Cmap
        }) {
            return Err(Error::rule(format!(
                "{family}: only cmap can be a subset or a superset, not {item}"
            )));
        }
        self.check_scripts()?;
        if self.basis == Basis::Check && self.version.is_none() {
            return Err(Error::rule(format!(
                "{family}: a check measures one version, so version is required"
            )));
        }
        Ok(())
    }

    fn check_scripts(&self) -> Result<(), Error> {
        let Some(scripts) = &self.scripts else {
            return Ok(());
        };
        let distinct: BTreeSet<&Script> = scripts.iter().collect();
        if scripts.is_empty() || distinct.len() != scripts.len() {
            return Err(Error::rule(format!(
                "{}: scripts must name each script once, and at least one",
                self.family_name
            )));
        }
        Ok(())
    }
}

impl Description {
    /// Reads a description and checks the format's rules.
    ///
    /// # Errors
    ///
    /// Returns an error when the text is no description of format 1, or breaks a rule: no
    /// fonts, two fonts with one file name or one subfamily, no matched font, a subfamily that
    /// no font has, no items, a subset or a superset of an item other than `cmap`, a check
    /// without a version, or an empty or repeating list of scripts.
    #[cfg(feature = "toml")]
    pub fn from_toml(text: &str) -> Result<Self, Error> {
        let description: Self = toml::from_str(text)?;
        description.checked()
    }

    /// The description, when it keeps the format's rules, such as one that a program read with
    /// serde from another form than TOML, such as JSON.
    ///
    /// # Errors
    ///
    /// Returns an error when it breaks a rule, as [`Description::from_toml`] gives them.
    pub fn checked(self) -> Result<Self, Error> {
        self.check_rules()?;
        Ok(self)
    }

    fn check_rules(&self) -> Result<(), Error> {
        if self.format != FORMAT {
            return Err(Error::Format(self.format));
        }
        if self.fonts.is_empty() {
            return Err(Error::rule("fonts needs an entry"));
        }
        let filenames: BTreeSet<&str> = self.fonts.iter().map(|f| f.filename.as_str()).collect();
        let subfamilies: BTreeSet<&str> = self
            .fonts
            .iter()
            .map(|f| f.subfamily_name.as_str())
            .collect();
        if filenames.len() != self.fonts.len() || subfamilies.len() != self.fonts.len() {
            return Err(Error::rule("two fonts have one file name or one subfamily"));
        }
        self.compatible_with
            .iter()
            .try_for_each(|entry| entry.check_rules(&subfamilies))
    }

    /// The font of the subfamily `subfamily_name`.
    #[must_use]
    pub fn font(&self, subfamily_name: &str) -> Option<&FontFile> {
        self.fonts
            .iter()
            .find(|f| f.subfamily_name == subfamily_name)
    }
}

#[cfg(all(test, feature = "toml"))]
pub(crate) mod tests {
    use super::*;

    pub(crate) const CARLITO: &str = r#"
format = 1
family_name = "Carlito"
version = "1.104"
spdx_license = "OFL-1.1"

[[fonts]]
filename = "Carlito-Regular.ttf"
subfamily_name = "Regular"
full_name = "Carlito Regular"
post_script_name = "Carlito-Regular"
weight = 400
style = "normal"
sha256 = "f6418f708baede9789daef5d458c0f53d2a888af9820e8062934e504fedc6595"

[[fonts]]
filename = "Carlito-Italic.ttf"
subfamily_name = "Italic"
full_name = "Carlito Italic"
post_script_name = "Carlito-Italic"
weight = 400
style = "italic"
sha256 = "0b019225e58d702bfedcbd35c21696769f8ee115cb6343f84c2f240312450d1c"

[[compatible_with]]
family_name = "Calibri"
basis = "maker"
reference = "https://github.com/googlefonts/carlito"
subfamilies = { Regular = "Regular", Italic = "Italic" }

[compatible_with.items]
"hmtx.advanceWidth" = "equal"
"cmap" = { result = "subset", missing = 12 }
"#;

    pub(crate) fn carlito() -> Description {
        Description::from_toml(CARLITO).unwrap_or_else(|error| panic!("{error}"))
    }

    fn refused(from: &str, to: &str) -> Error {
        assert!(CARLITO.contains(from), "{from}");
        match Description::from_toml(&CARLITO.replacen(from, to, 1)) {
            Ok(_) => panic!("{to:?} was read"),
            Err(error) => error,
        }
    }

    #[test]
    fn reads_a_description() {
        let description = carlito();
        assert_eq!(description.family_name, "Carlito");
        assert_eq!(description.fonts[1].style, Style::Italic);
        assert_eq!(description.font("Italic").map(|f| f.weight), Some(400));
        assert!(description.font("Bold").is_none());
        let entry = &description.compatible_with[0];
        assert_eq!(entry.level(), Some(Level::Widths));
        assert_eq!(entry.equal_items(), 1);
        assert_eq!(entry.items[&Item::Cmap], ItemResult::Subset { missing: 12 });
    }

    #[test]
    fn writes_what_it_reads() {
        let description = carlito();
        let written = toml::to_string(&description).unwrap_or_else(|error| panic!("{error}"));
        assert_eq!(Description::from_toml(&written), Ok(description));
    }

    #[test]
    fn refuses_unknown_keys_items_and_formats() {
        assert!(matches!(
            refused("format = 1", "format = 2"),
            Error::Format(2)
        ));
        assert!(matches!(
            refused("spdx_license", "license"),
            Error::Syntax(_)
        ));
        assert!(matches!(
            refused("\"hmtx.advanceWidth\"", "\"hmtx.lsb\""),
            Error::Syntax(_)
        ));
        assert!(matches!(
            refused("style = \"italic\"", "style = \"oblique\""),
            Error::Syntax(_)
        ));
        assert!(matches!(
            refused("basis = \"maker\"", "basis = \"rumor\""),
            Error::Syntax(_)
        ));
        assert!(matches!(
            refused("f6418f708b", "F6418F708B"),
            Error::Syntax(_)
        ));
    }

    #[test]
    fn refuses_values_that_break_the_rules() {
        let rules = [
            ("Italic = \"Italic\"", "Oblique = \"Italic\""),
            (
                "subfamilies = { Regular = \"Regular\", Italic = \"Italic\" }",
                "subfamilies = {}",
            ),
            (
                "filename = \"Carlito-Italic.ttf\"",
                "filename = \"Carlito-Regular.ttf\"",
            ),
            (
                "subfamily_name = \"Italic\"",
                "subfamily_name = \"Regular\"",
            ),
            (
                "\"cmap\" = { result = \"subset\", missing = 12 }",
                "\"kern\" = { result = \"subset\", missing = 12 }",
            ),
            ("basis = \"maker\"", "basis = \"check\""),
            ("basis = \"maker\"", "scripts = []\nbasis = \"maker\""),
            (
                "basis = \"maker\"",
                "scripts = [\"Latn\", \"Latn\"]\nbasis = \"maker\"",
            ),
        ];
        for (from, to) in rules {
            assert!(matches!(refused(from, to), Error::Rule(_)), "{to}");
        }
        let no_items = CARLITO
            .split_once("[compatible_with.items]")
            .map_or(String::new(), |(head, _)| {
                format!("{head}[compatible_with.items]\n")
            });
        assert!(matches!(
            Description::from_toml(&no_items),
            Err(Error::Rule(_))
        ));
        let no_fonts =
            "format = 1\nfamily_name = \"X\"\nversion = \"1\"\nfonts = []\ncompatible_with = []\n";
        assert!(matches!(
            Description::from_toml(no_fonts),
            Err(Error::Rule(_))
        ));
    }

    #[test]
    fn a_family_may_match_no_font() {
        let fonts_only = CARLITO
            .split_once("[[compatible_with]]")
            .map_or(String::new(), |(head, _)| head.to_owned());
        let description = Description::from_toml(&fonts_only).unwrap();
        assert_eq!(description.compatible_with, [] as [CompatibleWith; 0]);
        let written = toml::to_string(&description).unwrap_or_else(|error| panic!("{error}"));
        assert!(!written.contains("compatible_with"), "{written}");
    }

    #[test]
    fn errors_say_what_is_wrong() {
        assert!(
            refused("format = 1", "format = 7")
                .to_string()
                .contains("format 7")
        );
        assert!(Sha256::new("abc").is_err());
        let error = refused("Italic = \"Italic\"", "Oblique = \"Italic\"");
        assert!(error.to_string().contains("Oblique"), "{error}");
    }
}
