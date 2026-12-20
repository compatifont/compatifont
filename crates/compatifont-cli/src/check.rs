//! `compatifont check`: compares a described font with a matched font and writes the check.

use std::collections::{BTreeMap, BTreeSet};
use std::fmt::Write as _;
use std::path::PathBuf;

use compatifont::{
    Basis, Check, CheckedFamily, CheckedFont, Description, FORMAT, Level, NotCovered, Script,
    items_block,
};

use crate::face::Face;
use crate::measure::{Pair, measure_all, script_of};
use crate::{Failure, repository};

/// The arguments of `compatifont check`.
#[derive(Clone, clap::Args)]
pub struct Request {
    /// The description of the described font.
    description: PathBuf,
    /// The matched font's family, its typographic family or the family of name ID 1 that
    /// documents name, such as Arial Narrow; the description's first entry for it that pairs a
    /// subfamily of the faces in `--matched` gives the pairs of subfamilies, else, when no entry
    /// names the family, equal subfamily names pair. Only the pairs whose matched face is in
    /// `--matched` are compared, so one family with faces of two versions takes two checks, each
    /// with its own entry.
    #[arg(long)]
    family: String,
    /// The folder of the described font's files.
    #[arg(long)]
    described: PathBuf,
    /// The matched font's files, each with `#N` after it for the N-th face of a collection.
    /// Faces of other families are left out.
    #[arg(long, required = true, num_args = 1..)]
    matched: Vec<String>,
    /// The largest difference, in units of the matched font's em, that counts as within.
    #[arg(long, default_value_t = 0)]
    tolerance: u32,
    /// The file to write the check to; without it, the check goes to the standard output.
    #[arg(long)]
    out: Option<PathBuf>,
    /// An ISO 15924 script code, such as Zyyy: lists on the standard error each shaping sample
    /// of that script whose `GSUB` or `GPOS` differs, with the pair of subfamilies.
    #[arg(long)]
    list: Option<Script>,
}

/// Which subfamily of the described font replaces which of the `matched` subfamilies: the pairs
/// of the first entry for `family` that pairs one of them, or, when no entry names the family,
/// the pairs of equal subfamily names.
fn subfamilies(
    description: &Description,
    family: &str,
    matched: &BTreeSet<String>,
) -> BTreeMap<String, String> {
    let of_matched = |pairs: &BTreeMap<String, String>| -> BTreeMap<String, String> {
        pairs
            .iter()
            .filter(|(_, matched_subfamily)| matched.contains(*matched_subfamily))
            .map(|(described, matched_subfamily)| (described.clone(), matched_subfamily.clone()))
            .collect()
    };
    let entries: Vec<_> = description
        .compatible_with
        .iter()
        .filter(|entry| entry.family_name.eq_ignore_ascii_case(family))
        .collect();
    if entries.is_empty() {
        let equal = description
            .fonts
            .iter()
            .map(|font| (font.subfamily_name.clone(), font.subfamily_name.clone()))
            .collect();
        return of_matched(&equal);
    }
    entries
        .iter()
        .map(|entry| of_matched(&entry.subfamilies))
        .find(|pairs| !pairs.is_empty())
        .unwrap_or_default()
}

/// The matched faces of `family` in `specs`, by subfamily.
fn matched_faces(specs: &[String], family: &str) -> Result<BTreeMap<String, Face>, Failure> {
    let mut faces = BTreeMap::new();
    for spec in specs {
        if let Some(face) = Face::read(spec)?.named(family) {
            faces.insert(face.subfamily_name.clone(), face);
        }
    }
    let versions: std::collections::BTreeSet<&str> =
        faces.values().map(|face| face.version.as_str()).collect();
    match versions.len() {
        0 => Err(Failure::usage(format!(
            "no file of --matched is a face of {family}"
        ))),
        1 => Ok(faces),
        _ => Err(Failure::usage(format!(
            "the faces of {family} have several versions: {versions:?}"
        ))),
    }
}

/// Reads the described face of `subfamily` and checks its SHA-256 against the description.
fn described_face(
    request: &Request,
    description: &Description,
    subfamily: &str,
) -> Result<Face, Failure> {
    let font = description.font(subfamily).ok_or_else(|| {
        Failure::usage(format!(
            "{} has no subfamily {subfamily}",
            description.family_name
        ))
    })?;
    let face = Face::read(&request.described.join(&font.filename).to_string_lossy())?;
    if face.sha256 != font.sha256.as_str() {
        return Err(Failure::disagree(&[format!(
            "{}: the file's SHA-256 is not the description's",
            font.filename
        )]));
    }
    Ok(face)
}

fn checked(face: &Face) -> Result<CheckedFont, Failure> {
    Ok(CheckedFont {
        subfamily_name: face.subfamily_name.clone(),
        filename: face.label.clone(),
        sha256: compatifont::Sha256::new(&face.sha256)
            .map_err(|error| Failure::input(error.to_string()))?,
    })
}

/// The script of `c`, `Zzzz` for a character of none.
fn script_or_unknown(c: char) -> Script {
    script_of(c).unwrap_or_else(|| "Zzzz".parse().unwrap_or_else(|_| unreachable!()))
}

/// The characters not covered that the description's entry with basis `check` for `family`
/// lists.
fn not_covered(description: &Description, family: &str) -> Vec<NotCovered> {
    description
        .compatible_with
        .iter()
        .find(|entry| entry.family_name == family && entry.basis == Basis::Check)
        .map(|entry| entry.not_covered.clone())
        .unwrap_or_default()
}

/// The characters that a matched face of `faces` maps and its described face does not, outside
/// `listed`, by script.
fn uncovered(faces: &[(Face, &Face)], listed: &[NotCovered]) -> BTreeMap<Script, BTreeSet<char>> {
    let mut found: BTreeMap<Script, BTreeSet<char>> = BTreeMap::new();
    for (described, matched) in faces {
        for &c in matched.characters.keys() {
            let script = script_or_unknown(c);
            let skipped = described.characters.contains_key(&c)
                || listed
                    .iter()
                    .any(|entry| entry.characters.contains(c, script));
            if !skipped {
                found.entry(script).or_default().insert(c);
            }
        }
    }
    found
}

/// `characters` as code points and ranges of consecutive ones, such as `U+05D0-U+05EA, U+05EF`.
pub fn ranges(characters: &BTreeSet<char>) -> String {
    let mut runs: Vec<(u32, u32)> = Vec::new();
    for value in characters.iter().map(|&c| u32::from(c)) {
        match runs.last_mut() {
            Some((_, last)) if *last + 1 == value => *last = value,
            _ => runs.push((value, value)),
        }
    }
    let written: Vec<String> = runs
        .into_iter()
        .map(|(first, last)| {
            if first == last {
                format!("U+{first:04X}")
            } else {
                format!("U+{first:04X}-U+{last:04X}")
            }
        })
        .collect();
    written.join(", ")
}

/// A line for each script with uncovered characters: its count and the code points.
fn uncovered_lines(found: &BTreeMap<Script, BTreeSet<char>>) -> String {
    let mut text = String::new();
    for (script, characters) in found {
        let _ = writeln!(
            text,
            "uncovered {script}: {} characters: {}",
            characters.len(),
            ranges(characters)
        );
    }
    text
}

/// Runs the check of `request`.
pub fn run(request: &Request) -> Result<String, Failure> {
    let description = repository::description(&request.description)?;
    let matched = matched_faces(&request.matched, &request.family)?;
    let pairs_of_subfamilies = subfamilies(
        &description,
        &request.family,
        &matched.keys().cloned().collect(),
    );
    let mut faces = Vec::new();
    for (described, matched_subfamily) in &pairs_of_subfamilies {
        faces.push((
            described_face(request, &description, described)?,
            &matched[matched_subfamily],
        ));
    }
    if faces.is_empty() {
        return Err(Failure::usage(format!(
            "no subfamily of {} pairs with one of {}",
            description.family_name, request.family
        )));
    }
    let pairs: Vec<Pair<'_>> = faces
        .iter()
        .map(|(described, matched)| Pair::new(described, matched).listing(request.list))
        .collect();
    let items = measure_all(&pairs, request.tolerance);
    let listed = not_covered(&description, &request.family);
    let missing = uncovered(&faces, &listed);
    let first_matched = faces[0].1;
    let check = Check {
        format: FORMAT,
        checker: format!("compatifont {}", env!("CARGO_PKG_VERSION")),
        tolerance: request.tolerance,
        described: CheckedFamily {
            family_name: description.family_name.clone(),
            version: description.version.clone(),
            fonts: faces
                .iter()
                .map(|(described, _)| checked(described))
                .collect::<Result<_, _>>()?,
        },
        matched: CheckedFamily {
            family_name: first_matched.family_name.clone(),
            version: first_matched.version.clone(),
            fonts: faces
                .iter()
                .map(|(_, matched)| checked(matched))
                .collect::<Result<_, _>>()?,
        },
        subfamilies: pairs_of_subfamilies,
        uncovered: Some(
            missing
                .iter()
                .map(|(script, characters)| (*script, characters.len() as u64))
                .collect(),
        ),
        not_covered: listed,
        items,
    };
    let text = check
        .to_toml()
        .map_err(|error| Failure::input(error.to_string()))?;
    let Some(out) = &request.out else {
        return Ok(text);
    };
    std::fs::write(out, &text)
        .map_err(|error| Failure::input(format!("{}: {error}", out.display())))?;
    Ok(format!(
        "wrote {}; {}{}",
        out.display(),
        entry(&check, &out.to_string_lossy(), None),
        uncovered_lines(&missing)
    ))
}

/// The level that the results of `check` reach, for `scripts` when given, and the
/// `[[compatible_with]]` entry with basis `check` that lists them and the characters that the
/// check left out as not covered, with `reference` as the check's path.
pub fn entry(check: &Check, reference: &str, scripts: Option<&[Script]>) -> String {
    let results = check.results(scripts);
    let level = Level::of(&results).map_or("no level", Level::name);
    let subfamilies: Vec<String> = check
        .subfamilies
        .iter()
        .map(|(described, matched)| format!("{described:?} = {matched:?}"))
        .collect();
    let scripts = scripts.map_or(String::new(), |scripts| {
        let codes: Vec<String> = scripts.iter().map(|s| format!("{:?}", s.code())).collect();
        format!("scripts = [{}]\n", codes.join(", "))
    });
    let mut text = format!(
        "level: {level}\n\n[[compatible_with]]\nfamily_name = {family:?}\n\
         version = {version:?}\n{scripts}basis = \"check\"\nreference = {reference:?}\n\
         subfamilies = {{ {subfamilies} }}\n\n[compatible_with.items]\n",
        family = check.matched.family_name,
        version = check.matched.version,
        subfamilies = subfamilies.join(", "),
    );
    let _ = write!(text, "{}", items_block(&results));
    for listed in &check.not_covered {
        let _ = write!(
            text,
            "\n[[compatible_with.not_covered]]\ncharacters = \"{}\"\nreason = {:?}\n",
            listed.characters, listed.reason
        );
    }
    text
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testfont::{TestFont, TestGlyph, entry, folder};

    /// A folder with the described font, its description, and a matched font of the family
    /// "Other Sans" in `matched/`.
    fn setup(test: &str, matched: &TestFont) -> (PathBuf, Request) {
        let root = folder(test);
        for sub in ["fonts", "checks", "files", "matched"] {
            std::fs::create_dir_all(root.join(sub)).unwrap();
        }
        let described = TestFont::full();
        let sha256 = described.write(&root.join("files"));
        let reference = "checks/test-sans-other-sans.toml";
        let description = described.description(&sha256)
            + &entry("Other Sans", "list", reference, "\"cmap\" = \"equal\"\n");
        std::fs::write(root.join("fonts/test-sans.toml"), description).unwrap();
        matched.write(&root.join("matched"));
        let request = Request {
            description: root.join("fonts/test-sans.toml"),
            family: "Other Sans".to_owned(),
            described: root.join("files"),
            matched: vec![
                root.join("matched")
                    .join(matched.file_name())
                    .to_string_lossy()
                    .into_owned(),
            ],
            tolerance: 0,
            out: Some(root.join(reference)),
            list: None,
        };
        (root, request)
    }

    fn other() -> TestFont {
        TestFont {
            family: "Other Sans",
            ..TestFont::full()
        }
    }

    /// "Other Sans" with two Arabic letters and a Hebrew letter that the described font lacks.
    fn wider() -> TestFont {
        let mut font = other();
        for character in ['\u{628}', '\u{627}', '\u{5EF}'] {
            font.glyphs.push(TestGlyph {
                character: Some(character),
                advance: 500,
                bounds: [20, 0, 480, 500],
            });
        }
        font
    }

    /// The test font's description with an entry for "Other Sans" of `version` for each of
    /// `pairs`, and one for "Third Sans".
    fn with_entries(pairs: &[(&str, &str)]) -> Description {
        let mut text = TestFont::full().description(&"0".repeat(64));
        for (version, matched) in pairs {
            write!(
                text,
                "\n[[compatible_with]]\nfamily_name = \"Other Sans\"\nversion = \"{version}\"\n\
                 basis = \"check\"\nreference = \"checks/{version}.toml\"\n\
                 subfamilies = {{ Regular = \"{matched}\" }}\n\n[compatible_with.items]\n\"cmap\" = \"equal\"\n"
            )
            .unwrap();
        }
        text += &entry(
            "Third Sans",
            "list",
            "https://example.org",
            "\"cmap\" = \"equal\"\n",
        );
        Description::from_toml(&text).unwrap()
    }

    fn set(subfamilies: &[&str]) -> BTreeSet<String> {
        subfamilies.iter().map(|&name| name.to_owned()).collect()
    }

    #[test]
    fn pairs_the_subfamilies_of_the_first_entry_that_pairs_a_matched_face() {
        let two = with_entries(&[("2.0", "Regular"), ("1.0", "Bold")]);
        let pairs = |matched: &[&str]| subfamilies(&two, "other sans", &set(matched));
        assert_eq!(
            pairs(&["Regular"]),
            [("Regular".to_owned(), "Regular".to_owned())].into()
        );
        assert_eq!(
            pairs(&["Bold", "Italic"]),
            [("Regular".to_owned(), "Bold".to_owned())].into()
        );
        assert_eq!(pairs(&["Italic"]), BTreeMap::new());
        let none = with_entries(&[]);
        assert_eq!(
            subfamilies(&none, "Other Sans", &set(&["Regular", "Bold"])),
            [("Regular".to_owned(), "Regular".to_owned())].into()
        );
    }

    #[test]
    fn a_check_counts_and_prints_the_characters_that_the_described_font_lacks() {
        let (_, request) = setup("check-uncovered", &wider());
        let report = run(&request).unwrap();
        assert!(
            report.contains("uncovered Arab: 2 characters: U+0627-U+0628\n"),
            "{report}"
        );
        assert!(
            report.contains("uncovered Hebr: 1 characters: U+05EF\n"),
            "{report}"
        );
        let check =
            Check::from_toml(&std::fs::read_to_string(request.out.as_ref().unwrap()).unwrap())
                .unwrap();
        let counts: Vec<(String, u64)> = check
            .uncovered
            .clone()
            .unwrap()
            .into_iter()
            .map(|(script, count)| (script.to_string(), count))
            .collect();
        assert_eq!(counts, [("Arab".to_owned(), 2), ("Hebr".to_owned(), 1)]);
        assert!(check.covers().is_err());
    }

    #[test]
    fn a_check_leaves_out_the_characters_that_the_entry_lists_as_not_covered() {
        let (root, request) = setup("check-listed", &wider());
        let listed = entry(
            "Other Sans",
            "check",
            "checks/x.toml",
            "\"cmap\" = \"equal\"\n",
        ) + "\n[[compatible_with.not_covered]]\ncharacters = \"Arab\"\nreason = \"later\"\n\
               \n[[compatible_with.not_covered]]\ncharacters = \"U+05EF\"\nreason = \"no base\"\n";
        let path = root.join("fonts/test-sans.toml");
        let description = std::fs::read_to_string(&path).unwrap() + &listed;
        std::fs::write(&path, description).unwrap();
        let report = run(&request).unwrap();
        assert!(!report.contains("uncovered"), "{report}");
        assert!(
            report.contains("characters = \"U+05EF\"\nreason = \"no base\"\n"),
            "{report}"
        );
        let check =
            Check::from_toml(&std::fs::read_to_string(request.out.as_ref().unwrap()).unwrap())
                .unwrap();
        assert_eq!(check.not_covered.len(), 2);
        assert!(check.covers().is_ok());
    }

    #[test]
    fn a_check_of_equal_fonts_reaches_the_layout_level() {
        let (_, request) = setup("check-equal", &other());
        let report = run(&request).unwrap();
        assert!(report.starts_with("wrote "), "{report}");
        assert!(report.contains("level: layout"), "{report}");
        let check =
            Check::from_toml(&std::fs::read_to_string(request.out.as_ref().unwrap()).unwrap())
                .unwrap();
        assert_eq!(check.matched.family_name, "Other Sans");
        assert_eq!(check.described.fonts[0].filename, "TestSans-Regular.ttf");
        assert!(
            check
                .results(None)
                .values()
                .all(|result| *result == compatifont::ItemResult::Equal)
        );
        let printed = run(&Request {
            out: None,
            ..request
        })
        .unwrap();
        assert!(printed.starts_with("format = 1"), "{printed}");
    }

    #[test]
    fn a_check_needs_a_matched_face_of_the_family() {
        let (_, request) = setup("check-family", &TestFont::full());
        let failure = run(&request).err().unwrap();
        assert_eq!(failure.code, 2);
        assert!(
            failure
                .message
                .contains("no file of --matched is a face of Other Sans"),
            "{}",
            failure.message
        );
    }

    #[test]
    fn a_check_takes_a_matched_face_by_the_family_that_documents_name() {
        let narrow = TestFont {
            family: "Other Sans Narrow",
            typographic: Some(("Other Sans", "Narrow")),
            ..TestFont::full()
        };
        let (_, request) = setup("check-legacy", &narrow);
        let request = Request {
            family: "Other Sans Narrow".to_owned(),
            ..request
        };
        run(&request).unwrap();
        let check =
            Check::from_toml(&std::fs::read_to_string(request.out.as_ref().unwrap()).unwrap())
                .unwrap();
        assert_eq!(check.matched.fonts[0].subfamily_name, "Regular");
    }

    #[test]
    fn a_check_refuses_a_described_file_with_another_sha256() {
        let (root, request) = setup("check-sha", &other());
        TestFont {
            weight: 500,
            ..TestFont::full()
        }
        .write(&root.join("files"));
        let failure = run(&request).err().unwrap();
        assert_eq!(failure.code, 1);
        assert!(failure.message.contains("SHA-256"), "{}", failure.message);
    }

    #[test]
    fn a_check_refuses_matched_faces_of_several_versions() {
        let (root, mut request) = setup("check-versions", &other());
        let bold = TestFont {
            subfamily: "Bold",
            version: "2.000",
            ..other()
        };
        bold.write(&root.join("matched"));
        request.matched.push(
            root.join("matched")
                .join(bold.file_name())
                .to_string_lossy()
                .into_owned(),
        );
        let failure = run(&request).err().unwrap();
        assert!(
            failure.message.contains("several versions"),
            "{}",
            failure.message
        );
    }

    #[test]
    fn an_entry_of_a_check_names_the_scripts_that_limit_it() {
        let (_, request) = setup("check-entry", &other());
        run(&request).unwrap();
        let check =
            Check::from_toml(&std::fs::read_to_string(request.out.as_ref().unwrap()).unwrap())
                .unwrap();
        let latin: Script = "Latn".parse().unwrap();
        let limited = super::entry(&check, "checks/x.toml", Some(&[latin]));
        assert!(limited.starts_with("level: layout\n"), "{limited}");
        assert!(
            limited.contains("version = \"1.000\"\nscripts = [\"Latn\"]\nbasis = \"check\""),
            "{limited}"
        );
        assert!(!super::entry(&check, "checks/x.toml", None).contains("scripts ="));
    }

    #[test]
    fn listing_the_samples_of_a_script_leaves_the_check_as_it_is() {
        let (_, request) = setup("check-list", &other());
        let printed = |list| {
            run(&Request {
                out: None,
                list,
                ..request.clone()
            })
            .unwrap()
        };
        assert_eq!(printed(None), printed(Some("Latn".parse().unwrap())));
    }
}
