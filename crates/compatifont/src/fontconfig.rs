use std::collections::BTreeMap;
use std::fmt::Write as _;

use crate::{Description, Level, choose};

/// A fontconfig configuration that offers, for each matched family, the described fonts that
/// reach at least `minimum`, best first as [`choose`] ranks them. Each family becomes one
/// `<alias binding="same">` whose `<accept>` list fontconfig uses when the family itself is
/// missing.
#[must_use]
pub fn fontconfig(descriptions: &[Description], minimum: Level) -> String {
    let mut families: BTreeMap<String, &str> = BTreeMap::new();
    for entry in descriptions.iter().flat_map(|d| &d.compatible_with) {
        families
            .entry(entry.family_name.to_ascii_lowercase())
            .or_insert(&entry.family_name);
    }
    let mut out = String::from(
        "<?xml version=\"1.0\"?>\n<!DOCTYPE fontconfig SYSTEM \"urn:fontconfig:fonts.dtd\">\n\
         <!-- Written by compatifont from its descriptions. -->\n<fontconfig>\n",
    );
    for family in families.values() {
        let mut accepted: Vec<&str> = Vec::new();
        for candidate in choose(descriptions, family, None) {
            let name = candidate.description.family_name.as_str();
            if candidate.level >= Some(minimum) && !accepted.contains(&name) {
                accepted.push(name);
            }
        }
        if accepted.is_empty() {
            continue;
        }
        // Writing to a String cannot fail.
        let _ = writeln!(
            out,
            "  <alias binding=\"same\">\n    <family>{}</family>\n    <accept>",
            escape(family)
        );
        for name in accepted {
            let _ = writeln!(out, "      <family>{}</family>", escape(name));
        }
        out.push_str("    </accept>\n  </alias>\n");
    }
    out.push_str("</fontconfig>\n");
    out
}

/// `text` with the characters that XML reserves written as entities.
fn escape(text: &str) -> String {
    text.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
}

#[cfg(all(test, feature = "toml"))]
mod tests {
    use super::*;
    use crate::description::tests::carlito;
    use crate::{Item, ItemResult};

    #[test]
    fn writes_an_alias_for_each_matched_family() {
        let mut other = carlito();
        other.family_name = "Carlito & Co".to_owned();
        let mut differs = carlito();
        differs.family_name = "Unlike".to_owned();
        differs.compatible_with[0].items = [(Item::HmtxAdvanceWidth, ItemResult::Differs)].into();
        let mut cambria = carlito();
        cambria.family_name = "Caladea".to_owned();
        cambria.compatible_with[0].family_name = "Cambria".to_owned();
        let descriptions = [carlito(), other, differs, cambria];
        let written = fontconfig(&descriptions, Level::Widths);
        assert!(
            written.contains(
                "<family>Calibri</family>\n    <accept>\n      <family>Carlito</family>\n      \
             <family>Carlito &amp; Co</family>\n    </accept>"
            ),
            "{written}"
        );
        assert!(written.contains("<family>Cambria</family>"));
        assert!(!written.contains("Unlike"));
        let layout_only = fontconfig(&descriptions, Level::Layout);
        assert!(!layout_only.contains("<alias"), "{layout_only}");
    }
}
