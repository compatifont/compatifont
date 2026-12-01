//! The descriptions of the fonts that this repository describes, its own in its folder `fonts`
//! and other makers' in its folder `examples`, compiled in.

use crate::{Description, Error};

/// The descriptions as the build wrote them: one JSON array.
const KNOWN: &str = include_str!(concat!(env!("OUT_DIR"), "/known.json"));

/// The descriptions of the fonts that this repository describes, such as Arimo CF, Carlito and
/// Liberation Sans, with their entries, in the order of their folders' names.
///
/// # Errors
///
/// Returns an error when a description breaks a rule of the format; the repository's own check
/// (`compatifont validate`) keeps that from happening.
pub fn known() -> Result<Vec<Description>, Error> {
    let descriptions: Vec<Description> =
        serde_json::from_str(KNOWN).map_err(|error| Error::Syntax(error.to_string()))?;
    descriptions.into_iter().map(Description::checked).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_known_descriptions_read_and_keep_the_rules() {
        let known = known().unwrap_or_else(|error| panic!("{error}"));
        let names: Vec<&str> = known.iter().map(|d| d.family_name.as_str()).collect();
        assert!(names.contains(&"Carlito"), "{names:?}");
        assert!(names.contains(&"Liberation Sans"), "{names:?}");
        let chosen = crate::choose(&known, "Calibri", Some("6.27"));
        let order: Vec<&str> = chosen
            .iter()
            .map(|choice| choice.description.family_name.as_str())
            .collect();
        assert_eq!(order[..2], ["Celeborn CF", "Carlito"], "{order:?}");
        for (office, version, expected) in [
            ("SimSun", "5.21", "Noto Serif SC CF"),
            ("Microsoft YaHei", "6.30", "Noto Sans SC CF"),
            ("Yu Gothic", "1.93", "Noto Sans JP CF"),
            ("Malgun Gothic", "6.68", "Noto Sans KR CF"),
        ] {
            let best = crate::choose(&known, office, Some(version));
            assert_eq!(
                best.first().map(|c| c.description.family_name.as_str()),
                Some(expected),
                "expected {expected} for {office} {version}"
            );
        }
    }
}
