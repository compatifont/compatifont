use std::fmt;
use std::str::FromStr;

use serde::{Deserialize, Deserializer, Serialize, Serializer};

use crate::{Error, Script};

/// Characters that the matched font maps and the described font leaves unmapped on purpose,
/// with the reason; a program draws them with another font.
#[derive(Clone, Debug, PartialEq, Eq, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct NotCovered {
    /// The characters: a whole script, or a range of code points.
    pub characters: Characters,
    /// Why the described font does not map them.
    pub reason: String,
}

/// A set of characters that a [`NotCovered`] names: written as a script code such as `Geor`,
/// as one code point such as `U+05EF`, or as a range such as `U+10A0-U+10FF`.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Characters {
    /// Every character of the script.
    Script(Script),
    /// The code points from the first to the last, both included.
    Range(u32, u32),
}

impl Characters {
    /// Whether the set holds the character `c`, whose script is `script`.
    #[must_use]
    pub fn contains(&self, c: char, script: Script) -> bool {
        match *self {
            Self::Script(own) => own == script,
            Self::Range(first, last) => (first..=last).contains(&u32::from(c)),
        }
    }
}

fn code_point(text: &str) -> Result<u32, Error> {
    text.strip_prefix("U+")
        .filter(|digits| (4..=6).contains(&digits.len()))
        .and_then(|digits| u32::from_str_radix(digits, 16).ok())
        .filter(|&value| value <= 0x0010_FFFF)
        .ok_or_else(|| Error::rule(format!("{text:?} is no code point written as U+05EF")))
}

impl FromStr for Characters {
    type Err = Error;

    fn from_str(text: &str) -> Result<Self, Error> {
        if !text.starts_with("U+") {
            return text.parse().map(Self::Script);
        }
        let (first, last) = match text.split_once('-') {
            Some((first, last)) => (code_point(first)?, code_point(last)?),
            None => (code_point(text)?, code_point(text)?),
        };
        if first > last {
            return Err(Error::rule(format!("the range {text:?} is reversed")));
        }
        Ok(Self::Range(first, last))
    }
}

impl fmt::Display for Characters {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match *self {
            Self::Script(script) => write!(f, "{script}"),
            Self::Range(first, last) if first == last => write!(f, "U+{first:04X}"),
            Self::Range(first, last) => write!(f, "U+{first:04X}-U+{last:04X}"),
        }
    }
}

impl Serialize for Characters {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.collect_str(self)
    }
}

impl<'de> Deserialize<'de> for Characters {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let text = String::deserialize(deserializer)?;
        text.parse().map_err(serde::de::Error::custom)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parsed(text: &str) -> Characters {
        text.parse().unwrap_or_else(|error| panic!("{error}"))
    }

    #[test]
    fn reads_and_writes_scripts_code_points_and_ranges() {
        for text in ["Geor", "U+05EF", "U+10A0-U+10FF", "U+1F600"] {
            assert_eq!(parsed(text).to_string(), text);
        }
        assert_eq!(parsed("U+0041-U+0041").to_string(), "U+0041");
    }

    #[test]
    fn refuses_other_forms() {
        for text in [
            "U+5EF",
            "U+05EF-",
            "U+05FF-U+05EF",
            "U+110000",
            "geor",
            "U+ZZZZ",
        ] {
            assert!(text.parse::<Characters>().is_err(), "{text}");
        }
    }

    #[test]
    fn holds_the_characters_of_its_script_or_range() {
        let hebrew = parsed("Hebr");
        let script = |code: &str| code.parse::<Script>().unwrap_or_else(|e| panic!("{e}"));
        assert!(hebrew.contains('\u{05D0}', script("Hebr")));
        assert!(!hebrew.contains('A', script("Latn")));
        let range = parsed("U+05EF");
        assert!(range.contains('\u{05EF}', script("Hebr")));
        assert!(!range.contains('\u{05D0}', script("Hebr")));
    }
}
