//! `compatifont check`: compares a described font with a matched font and writes the check.

use std::collections::BTreeMap;
use std::fmt::Write as _;
use std::path::PathBuf;

use compatifont::{
    Check, CheckedFamily, CheckedFont, Description, FORMAT, Level, Script, items_block,
};

use crate::face::Face;
use crate::measure::{Pair, measure_all};
use crate::{Failure, repository};

/// The arguments of `compatifont check`.
#[derive(Clone, clap::Args)]
pub struct Request {
    /// The description of the described font.
    description: PathBuf,
    /// The matched font's family, its typographic family or the family of name ID 1 that
    /// documents name, such as Arial Narrow; the description's first entry for it gives the
    /// pairs of subfamilies, else equal subfamily names pair. Only the pairs whose matched face is in
    /// `--matched` are compared, so one family with faces of two versions takes two checks.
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

/// Which subfamily of the described font replaces which of the matched font.
fn subfamilies(
    description: &Description,
    family: &str,
    matched: &BTreeMap<String, Face>,
) -> BTreeMap<String, String> {
    let entry = description
        .compatible_with
        .iter()
        .find(|entry| entry.family_name.eq_ignore_ascii_case(family));
    let pairs = match entry {
        Some(entry) => entry.subfamilies.clone(),
        None => description
            .fonts
            .iter()
            .map(|font| (font.subfamily_name.clone(), font.subfamily_name.clone()))
            .collect(),
    };
    pairs
        .into_iter()
        .filter(|(_, matched_subfamily)| matched.contains_key(matched_subfamily))
        .collect()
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

/// Runs the check of `request`.
pub fn run(request: &Request) -> Result<String, Failure> {
    let description = repository::description(&request.description)?;
    let matched = matched_faces(&request.matched, &request.family)?;
    let pairs_of_subfamilies = subfamilies(&description, &request.family, &matched);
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
        "wrote {}; {}",
        out.display(),
        entry(&check, &out.to_string_lossy(), None)
    ))
}

/// The level that the results of `check` reach, for `scripts` when given, and the
/// `[[compatible_with]]` entry with basis `check` that lists them, with `reference` as the
/// check's path.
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
    text
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testfont::{TestFont, entry, folder};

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
