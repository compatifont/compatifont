use std::fmt;
use std::str::FromStr;

use serde::{Deserialize, Deserializer, Serialize, Serializer};

use crate::Error;

/// A script, by its four-letter ISO 15924 code, such as `Latn` or `Arab`.
#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub struct Script([u8; 4]);

impl Script {
    /// The code, such as `Latn`.
    #[must_use]
    pub fn code(&self) -> &str {
        // The constructor admits ASCII letters only.
        std::str::from_utf8(&self.0).unwrap_or_default()
    }
}

impl FromStr for Script {
    type Err = Error;

    /// Reads a code of one capital ASCII letter and three small ones.
    fn from_str(code: &str) -> Result<Self, Error> {
        let bytes: [u8; 4] = code
            .as_bytes()
            .try_into()
            .map_err(|_| Error::rule(format!("script {code:?} is no four-letter code")))?;
        let well_formed =
            bytes[0].is_ascii_uppercase() && bytes[1..].iter().all(u8::is_ascii_lowercase);
        if well_formed {
            Ok(Self(bytes))
        } else {
            Err(Error::rule(format!(
                "script {code:?} is not written as ISO 15924 writes it, such as \"Latn\""
            )))
        }
    }
}

impl fmt::Display for Script {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.code())
    }
}

impl Serialize for Script {
    fn serialize<S: Serializer>(&self, serializer: S) -> Result<S::Ok, S::Error> {
        serializer.serialize_str(self.code())
    }
}

impl<'de> Deserialize<'de> for Script {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let code = String::deserialize(deserializer)?;
        code.parse().map_err(serde::de::Error::custom)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reads_iso_15924_codes() {
        let script: Script = "Arab".parse().unwrap_or_else(|error| panic!("{error}"));
        assert_eq!(script.code(), "Arab");
        assert_eq!(script.to_string(), "Arab");
    }

    #[test]
    fn refuses_other_forms() {
        for code in ["arab", "ARAB", "Ara", "Arabic", "Ar4b", ""] {
            assert!(code.parse::<Script>().is_err(), "{code}");
        }
    }
}
