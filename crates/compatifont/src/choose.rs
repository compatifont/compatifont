use std::cmp::Reverse;

use crate::{Basis, CompatibleWith, Description, Level};

/// A described font that can replace a requested family, with the entry that says so.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Candidate<'a> {
    /// The described font.
    pub description: &'a Description,
    /// The entry for the requested family.
    pub compatible_with: &'a CompatibleWith,
    /// The level that the entry's items reach.
    pub level: Option<Level>,
}

/// The described fonts that can replace `family`, best first, as the format recommends:
/// `layout` before `widths` before no level, then more `equal` items first, then an entry for
/// `version` (the matched font's version that the document was made with, when known) before
/// one for another version. When a description has an entry with basis `check` for `version`,
/// that measurement replaces the description's other entries for the family. Family names
/// compare without regard to ASCII case, as font programs compare them. Equal candidates keep
/// the order of `descriptions`.
#[must_use]
pub fn choose<'a>(
    descriptions: &'a [Description],
    family: &str,
    version: Option<&str>,
) -> Vec<Candidate<'a>> {
    let measured = |entry: &CompatibleWith| {
        entry.basis == Basis::Check && version.is_some() && entry.version.as_deref() == version
    };
    let mut candidates: Vec<Candidate<'a>> = descriptions
        .iter()
        .flat_map(|description| {
            let entries: Vec<&CompatibleWith> = description
                .compatible_with
                .iter()
                .filter(|entry| entry.family_name.eq_ignore_ascii_case(family))
                .collect();
            let any_measured = entries.iter().any(|entry| measured(entry));
            entries
                .into_iter()
                .filter(move |entry| !any_measured || measured(entry))
                .map(move |entry| Candidate {
                    description,
                    compatible_with: entry,
                    level: entry.level(),
                })
        })
        .collect();
    candidates.sort_by_key(|candidate| {
        let same_version =
            version.is_some() && candidate.compatible_with.version.as_deref() == version;
        Reverse((
            candidate.level,
            candidate.compatible_with.equal_items(),
            same_version,
        ))
    });
    candidates
}

#[cfg(all(test, feature = "toml"))]
mod tests {
    use super::*;
    use crate::description::tests::carlito;
    use crate::{Item, ItemResult};

    fn variant(family: &str, version: Option<&str>, items: &[(Item, ItemResult)]) -> Description {
        let mut description = carlito();
        family.clone_into(&mut description.family_name);
        let entry = &mut description.compatible_with[0];
        entry.version = version.map(str::to_owned);
        entry.items = items.iter().copied().collect();
        description
    }

    fn families(chosen: &[Candidate<'_>]) -> Vec<String> {
        chosen
            .iter()
            .map(|c| c.description.family_name.clone())
            .collect()
    }

    #[test]
    fn ranks_by_level_then_equal_items_then_version() {
        use ItemResult::{Differs, Equal};
        let widths = (Item::HmtxAdvanceWidth, Equal);
        let descriptions = [
            variant(
                "None",
                None,
                &[(Item::HmtxAdvanceWidth, Differs), (Item::Kern, Equal)],
            ),
            variant("Widths", None, &[widths]),
            variant("Widths kern", None, &[widths, (Item::Kern, Equal)]),
            variant("Widths 6.23", Some("6.23"), &[widths]),
        ];
        let chosen = choose(&descriptions, "calibri", Some("6.23"));
        assert_eq!(
            families(&chosen),
            ["Widths kern", "Widths 6.23", "Widths", "None"]
        );
        assert_eq!(chosen[3].level, None);
        let chosen = choose(&descriptions, "Calibri", None);
        assert_eq!(
            families(&chosen),
            ["Widths kern", "Widths", "Widths 6.23", "None"]
        );
        assert_eq!(
            families(&choose(&descriptions, "Cambria", None)),
            [] as [&str; 0]
        );
    }

    #[test]
    fn a_check_for_the_asked_version_replaces_the_claims_of_its_description() {
        let mut description = variant(
            "Carlito",
            None,
            &[(Item::HmtxAdvanceWidth, ItemResult::Equal)],
        );
        let mut measured = description.compatible_with[0].clone();
        measured.basis = Basis::Check;
        measured.version = Some("6.27".to_owned());
        measured.items = [(Item::HmtxAdvanceWidth, ItemResult::Differs)]
            .into_iter()
            .collect();
        description.compatible_with.push(measured);
        let descriptions = [description];
        let chosen = choose(&descriptions, "Calibri", Some("6.27"));
        assert_eq!(chosen.len(), 1);
        assert_eq!(
            (chosen[0].compatible_with.basis, chosen[0].level),
            (Basis::Check, None)
        );
        let chosen = choose(&descriptions, "Calibri", Some("6.23"));
        assert_eq!(chosen.len(), 2);
        assert_eq!(chosen[0].level, Some(Level::Widths));
    }
}
