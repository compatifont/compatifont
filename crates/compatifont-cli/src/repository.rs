//! A repository of fonts such as this one: one folder for each font in `fonts`, which holds the
//! font's description `compatifont.toml` and, in its folder `checks`, the checks that measured
//! it.

use std::path::{Path, PathBuf};

use compatifont::{Basis, Check, Description};

use crate::Failure;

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

/// The folder of each font in `root`/fonts.
fn font_folders(root: &Path) -> Result<Vec<PathBuf>, Failure> {
    entries(&root.join("fonts"), Path::is_dir)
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

/// Every description in `root`/fonts, with its path.
pub fn descriptions(root: &Path) -> Result<Vec<(PathBuf, Description)>, Failure> {
    description_files(root)?
        .into_iter()
        .map(|path| description(&path).map(|d| (path, d)))
        .collect()
}

/// Reads every description and check of `root`, and checks each entry whose basis is a check
/// against that check, and that each font's folder has a description. Gives a line that counts
/// them.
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
                    check.confirms(description, entry).map_err(|error| {
                        let at = description_path.display();
                        Failure::input(format!("{at}: {}: {error}", entry.reference))
                    })
                });
            if let Err(failure) = confirmed {
                problems.push(failure.message);
            }
        }
    }
    if problems.is_empty() {
        Ok(format!(
            "{} descriptions and {} checks follow the format\n",
            descriptions.len(),
            checks.len()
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
        let root = folder(test);
        std::fs::create_dir_all(root.join("fonts/test-sans/checks")).unwrap();
        let font = TestFont::default();
        let sha256 = font.write(&root);
        let reference = "fonts/test-sans/checks/test.toml";
        let description =
            font.description(&sha256) + &entry("Other Sans", "check", reference, items);
        std::fs::write(root.join("fonts/test-sans/compatifont.toml"), description).unwrap();
        let check = format!(
            "format = 1\nchecker = \"compatifont 0.1.0\"\ntolerance = 0\n\n\
             [described]\nfamily_name = \"Test Sans\"\nversion = \"1.000\"\n\
             fonts = [{{ subfamily_name = \"Regular\", filename = \"TestSans-Regular.ttf\", sha256 = \"{sha256}\" }}]\n\n\
             [matched]\nfamily_name = \"Other Sans\"\nversion = \"1.000\"\n\
             fonts = [{{ subfamily_name = \"Regular\", filename = \"OtherSans-Regular.ttf\", sha256 = \"{sha256}\" }}]\n\n\
             [subfamilies]\nRegular = \"Regular\"\n\n\
             [items.cmap]\nresult = \"equal\"\ncompared = 5\ndiffering = 0\n"
        );
        std::fs::write(root.join(reference), check).unwrap();
        root
    }

    #[test]
    fn an_entry_that_lists_its_check_results_validates() {
        let root = repository("validate-equal", "\"cmap\" = \"equal\"\n");
        assert_eq!(
            validate(&root).unwrap(),
            "1 descriptions and 1 checks follow the format\n"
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
        let message = validate(&root).err().unwrap().message;
        for part in [
            "fonts/broken/compatifont.toml",
            "fonts/broken/checks/broken.toml",
            "fonts/test-sans/checks/test.toml",
            "fonts/no-description: no compatifont.toml",
        ] {
            assert!(message.contains(part), "{part}: {message}");
        }
    }

    #[test]
    fn a_folder_without_descriptions_is_empty() {
        let root = folder("validate-empty");
        assert_eq!(
            validate(&root).unwrap(),
            "0 descriptions and 0 checks follow the format\n"
        );
    }
}
