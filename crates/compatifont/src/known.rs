//! The descriptions of the fonts that this repository describes, in its folder `fonts`,
//! compiled in.

use crate::{Description, Error};

/// The descriptions as the build wrote them: one JSON array.
const KNOWN: &str = include_str!(concat!(env!("OUT_DIR"), "/known.json"));

/// The descriptions of the fonts that this repository describes, such as Carlito and
/// Liberation Sans, with their entries, in the order of their file names.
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
        assert_eq!(chosen[0].description.family_name, "Carlito");
    }
}
