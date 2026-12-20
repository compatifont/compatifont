//! A repository of fonts such as this one: one folder in `fonts` for each font that the repository
//! publishes and one in `examples` for each font of another maker that it describes. Each folder
//! holds the font's description `compatifont.toml` and, in its folder `checks`, the checks that
//! measured it.

use std::path::{Path, PathBuf};

use compatifont::{Basis, Check, Description};

use crate::Failure;
use crate::face::Face;

/// The paths of `folder` that `keep` keeps, sorted; none when the folder does not exist.
fn entries(folder: &Path, keep: impl Fn(&Path) -> bool) -> Result<Vec<PathBuf>, Failure> {
    if !folder.exists() {
        return Ok(Vec::new());
    }
    let found = std::fs::read_dir(folder)
        .map_err(|error| Failure::input(format!("{}: {error}", folder.display())))?;
    let mut paths: Vec<PathBuf> = found
        .filter_map(Result::ok)
        .map(|entry| entry.path())
        .filter(|path| keep(path))
        .collect();
    paths.sort();
    Ok(paths)
}

/// The folders of a repository that hold one folder for each font: its own fonts, then the fonts
/// of other makers.
const FONT_PLACES: [&str; 2] = ["fonts", "examples"];

/// The folder of each font in `root`/fonts, then in `root`/examples.
fn font_folders(root: &Path) -> Result<Vec<PathBuf>, Failure> {
    let mut folders = Vec::new();
    for place in FONT_PLACES {
        folders.extend(entries(&root.join(place), Path::is_dir)?);
    }
    Ok(folders)
}

/// The font files of each font that `root` publishes, in the folder `files` of its folder in
/// `root`/fonts.
fn published_files(root: &Path) -> Result<Vec<PathBuf>, Failure> {
    let mut files = Vec::new();
    for folder in entries(&root.join(FONT_PLACES[0]), Path::is_dir)? {
        files.extend(entries(&folder.join("files"), |path| {
            path.extension()
                .is_some_and(|extension| extension == "ttf" || extension == "otf")
        })?);
    }
    Ok(files)
}

/// The problem of a published font file: a visible character that it maps to a glyph without
/// ink, which a program draws as nothing rather than with another font.
fn inkless_problem(path: &Path) -> Option<String> {
    match Face::read(&path.to_string_lossy()) {
        Err(failure) => Some(failure.message),
        Ok(face) => {
            let found = crate::ink::inkless(&face);
            (!found.is_empty()).then(|| {
                format!(
                    "{}: maps {} visible characters to glyphs without ink, which a program \
                     draws as nothing rather than with another font: {}",
                    path.display(),
                    found.len(),
                    crate::check::ranges(&found)
                )
            })
        }
    }
}

/// The description of each font of `root` that has one.
fn description_files(root: &Path) -> Result<Vec<PathBuf>, Failure> {
    Ok(font_folders(root)?
        .into_iter()
        .map(|folder| folder.join("compatifont.toml"))
        .filter(|path| path.is_file())
        .collect())
}

/// The checks of every font of `root`.
fn check_files(root: &Path) -> Result<Vec<PathBuf>, Failure> {
    let mut checks = Vec::new();
    for folder in font_folders(root)? {
        checks.extend(entries(&folder.join("checks"), |path| {
            path.extension()
                .is_some_and(|extension| extension == "toml")
        })?);
    }
    Ok(checks)
}

fn read(path: &Path) -> Result<String, Failure> {
    std::fs::read_to_string(path)
        .map_err(|error| Failure::input(format!("{}: {error}", path.display())))
}

/// Reads one description.
pub fn description(path: &Path) -> Result<Description, Failure> {
    Description::from_toml(&read(path)?)
        .map_err(|error| Failure::input(format!("{}: {error}", path.display())))
}

/// Every description of `root`, with its path.
pub fn descriptions(root: &Path) -> Result<Vec<(PathBuf, Description)>, Failure> {
    description_files(root)?
        .into_iter()
        .map(|path| description(&path).map(|d| (path, d)))
        .collect()
}

/// Reads every description and check of `root`, and checks each entry whose basis is a check
/// against that check, and that each font's folder has a description. For a font that the
/// repository builds (its folder has a `recipe.toml`), each such check must also find every
/// character of the matched font mapped, or listed in the entry as not covered. Every font file
/// that the repository publishes must map no visible character to a glyph without ink, unless a
/// glyph substitution leads from that glyph to one with ink. Gives a line that counts them.
pub fn validate(root: &Path) -> Result<String, Failure> {
    let mut problems: Vec<String> = font_folders(root)?
        .into_iter()
        .filter(|folder| !folder.join("compatifont.toml").is_file())
        .map(|folder| format!("{}: no compatifont.toml", folder.display()))
        .collect();
    let mut descriptions = Vec::new();
    for path in description_files(root)? {
        match description(&path) {
            Ok(description) => descriptions.push((path, description)),
            Err(failure) => problems.push(failure.message),
        }
    }
    let checks = check_files(root)?;
    for path in &checks {
        if let Err(error) = Check::from_toml(&read(path)?) {
            problems.push(format!("{}: {error}", path.display()));
        }
    }
    for (description_path, description) in &descriptions {
        let built = description_path.with_file_name("recipe.toml").is_file();
        for entry in description
            .compatible_with
            .iter()
            .filter(|entry| entry.basis == Basis::Check)
        {
            let path = root.join(&entry.reference);
            let confirmed = read(&path)
                .and_then(|text| {
                    Check::from_toml(&text)
                        .map_err(|error| Failure::input(format!("{}: {error}", path.display())))
                })
                .and_then(|check| {
                    check
                        .confirms(description, entry)
                        .and_then(|()| if built { check.covers() } else { Ok(()) })
                        .map_err(|error| {
                            let at = description_path.display();
                            Failure::input(format!("{at}: {}: {error}", entry.reference))
                        })
                });
            if let Err(failure) = confirmed {
                problems.push(failure.message);
            }
        }
    }
    let files = published_files(root)?;
    problems.extend(files.iter().filter_map(|path| inkless_problem(path)));
    problems.dedup();
    if problems.is_empty() {
        Ok(format!(
            "{} descriptions and {} checks follow the format, and {} font files map no visible \
             character to a glyph without ink\n",
            descriptions.len(),
            checks.len(),
            files.len()
        ))
    } else {
        Err(Failure::disagree(&problems))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testfont::{TestFont, entry, folder};

    /// A repository with one font, whose description has an entry with basis "check", and that
    /// check in the font's folder.
    fn repository(test: &str, items: &str) -> PathBuf {
        written(test, items, "", "")
    }

    /// A repository with one font that the repository builds, whose entry adds `entry` and whose
    /// check adds `check`.
    fn built(test: &str, entry: &str, check: &str) -> PathBuf {
        let root = written(test, "\"cmap\" = \"equal\"\n", entry, check);
        std::fs::write(root.join("fonts/test-sans/recipe.toml"), "").unwrap();
        root
    }

    /// The repository of `repository`, with `extra_entry` after the entry's items and `extra_check`
    /// after the check's.
    fn written(test: &str, items: &str, extra_entry: &str, extra_check: &str) -> PathBuf {
        let root = folder(test);
        std::fs::create_dir_all(root.join("fonts/test-sans/checks")).unwrap();
        let font = TestFont::default();
        let sha256 = font.write(&root);
        let reference = "fonts/test-sans/checks/test.toml";
        let description = font.description(&sha256)
            + &entry("Other Sans", "check", reference, items)
            + extra_entry;
        std::fs::write(root.join("fonts/test-sans/compatifont.toml"), description).unwrap();
        let check = format!(
            "format = 1\nchecker = \"compatifont 0.1.0\"\ntolerance = 0\n\n\
             [described]\nfamily_name = \"Test Sans\"\nversion = \"1.000\"\n\
             fonts = [{{ subfamily_name = \"Regular\", filename = \"TestSans-Regular.ttf\", sha256 = \"{sha256}\" }}]\n\n\
             [matched]\nfamily_name = \"Other Sans\"\nversion = \"1.000\"\n\
             fonts = [{{ subfamily_name = \"Regular\", filename = \"OtherSans-Regular.ttf\", sha256 = \"{sha256}\" }}]\n\n\
             [subfamilies]\nRegular = \"Regular\"\n\n\
             [items.cmap]\nresult = \"equal\"\ncompared = 5\ndiffering = 0\n{extra_check}"
        );
        std::fs::write(root.join(reference), check).unwrap();
        root
    }

    #[test]
    fn an_entry_that_lists_its_check_results_validates() {
        let root = repository("validate-equal", "\"cmap\" = \"equal\"\n");
        assert_eq!(
            validate(&root).unwrap(),
            "1 descriptions and 1 checks follow the format, and 0 font files map no visible \
             character to a glyph without ink\n"
        );
        let found = descriptions(&root).unwrap();
        assert_eq!(found[0].0, root.join("fonts/test-sans/compatifont.toml"));
    }

    #[test]
    fn an_entry_that_disagrees_with_its_check_fails() {
        let root = repository("validate-differs", "\"cmap\" = \"differs\"\n");
        let failure = validate(&root).err().unwrap();
        assert_eq!(failure.code, 1);
        std::fs::create_dir_all(root.join("fonts/broken/checks")).unwrap();
        std::fs::write(root.join("fonts/broken/compatifont.toml"), "format = 2\n").unwrap();
        std::fs::write(root.join("fonts/broken/checks/broken.toml"), "format = 1\n").unwrap();
        std::fs::create_dir_all(root.join("fonts/no-description")).unwrap();
        std::fs::create_dir_all(root.join("examples/other/checks")).unwrap();
        std::fs::write(
            root.join("examples/other/checks/other.toml"),
            "format = 1\n",
        )
        .unwrap();
        let message = validate(&root).err().unwrap().message;
        for part in [
            "fonts/broken/compatifont.toml",
            "fonts/broken/checks/broken.toml",
            "fonts/test-sans/checks/test.toml",
            "fonts/no-description: no compatifont.toml",
            "examples/other: no compatifont.toml",
            "examples/other/checks/other.toml",
        ] {
            assert!(message.contains(part), "{part}: {message}");
        }
    }

    const HEBREW: &str =
        "\n[[compatible_with.not_covered]]\ncharacters = \"Hebr\"\nreason = \"r\"\n";
    const HEBREW_CHECKED: &str = "\n[[not_covered]]\ncharacters = \"Hebr\"\nreason = \"r\"\n";

    #[test]
    fn a_built_font_that_lacks_whole_scripts_fails() {
        // The case of a draft that mapped no Arabic and no Hebrew of the font that it replaces.
        let root = built(
            "validate-uncovered",
            "",
            "\n[uncovered]\nArab = 1346\nHebr = 536\n",
        );
        let message = validate(&root).err().unwrap().message;
        assert!(
            message.contains(
                "Test Sans lacks characters of Other Sans that its description does not list as \
                 not covered: Arab 1346, Hebr 536"
            ),
            "{message}"
        );
        assert_eq!(message.matches("lacks characters").count(), 1, "{message}");
    }

    #[test]
    fn a_built_font_passes_with_its_gaps_listed_as_not_covered() {
        let check = format!("\n[uncovered]{HEBREW_CHECKED}");
        let root = built("validate-listed", HEBREW, &check);
        assert!(validate(&root).is_ok());
    }

    #[test]
    fn a_built_font_needs_a_check_that_counts_its_gaps() {
        let message = validate(&built("validate-old", "", ""))
            .err()
            .unwrap()
            .message;
        assert!(message.contains("run it again"), "{message}");
    }

    #[test]
    fn a_check_must_leave_out_the_characters_that_the_entry_lists() {
        let root = built("validate-other-list", HEBREW, "\n[uncovered]\n");
        let message = validate(&root).err().unwrap().message;
        assert!(
            message.contains("the characters not covered differs"),
            "{message}"
        );
    }

    #[test]
    fn only_a_built_font_must_cover_the_matched_font() {
        let root = written(
            "validate-open",
            "\"cmap\" = \"equal\"\n",
            "",
            "\n[uncovered]\nArab = 3\n",
        );
        assert!(validate(&root).is_ok());
    }

    #[test]
    fn a_published_file_must_draw_each_visible_character_that_it_maps() {
        let root = repository("validate-inkless", "\"cmap\" = \"equal\"\n");
        let files = root.join("fonts/test-sans/files");
        std::fs::create_dir_all(&files).unwrap();
        let mut font = TestFont::default();
        font.write(&files);
        assert!(validate(&root).unwrap().contains(", and 1 font files map"));
        font.glyphs[4].bounds = [0; 4];
        font.write(&files);
        std::fs::write(files.join("Broken-Regular.ttf"), b"no font").unwrap();
        std::fs::write(files.join("FONTLOG.txt"), b"text").unwrap();
        let message = validate(&root).err().unwrap().message;
        assert!(
            message.contains(
                "TestSans-Regular.ttf: maps 1 visible characters to glyphs without ink, which a \
                 program draws as nothing rather than with another font: U+05D0"
            ),
            "{message}"
        );
        assert!(message.contains("Broken-Regular.ttf: no font"), "{message}");
        assert!(!message.contains("FONTLOG"), "{message}");
    }

    #[test]
    fn a_folder_without_descriptions_is_empty() {
        let root = folder("validate-empty");
        assert_eq!(
            validate(&root).unwrap(),
            "0 descriptions and 0 checks follow the format, and 0 font files map no visible \
             character to a glyph without ink\n"
        );
    }
}
