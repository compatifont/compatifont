//! Checking a description against the font files that it describes.

use std::path::Path;

use compatifont::{Description, FontFile, Style};

use crate::face::Face;
use crate::{Failure, repository};

/// The differences between one font entry and the face of its file.
fn differences(description: &Description, font: &FontFile, face: &Face) -> Vec<String> {
    let style = if face.italic {
        Style::Italic
    } else {
        Style::Normal
    };
    let fields: [(&str, String, String); 8] = [
        (
            "family_name",
            description.family_name.clone(),
            face.family_name.clone(),
        ),
        ("version", description.version.clone(), face.version.clone()),
        (
            "subfamily_name",
            font.subfamily_name.clone(),
            face.subfamily_name.clone(),
        ),
        ("full_name", font.full_name.clone(), face.full_name.clone()),
        (
            "post_script_name",
            font.post_script_name.clone(),
            face.post_script_name.clone(),
        ),
        ("weight", font.weight.to_string(), face.weight.to_string()),
        ("style", format!("{:?}", font.style), format!("{style:?}")),
        ("sha256", font.sha256.to_string(), face.sha256.clone()),
    ];
    fields
        .into_iter()
        .filter(|(_, given, found)| given != found)
        .map(|(key, given, found)| {
            format!(
                "{}: {key} is {given:?} in the description and {found:?} in the file",
                font.filename
            )
        })
        .collect()
}

/// Checks every font of the description at `path` against its file in `folder`.
pub fn run(path: &Path, folder: &Path) -> Result<String, Failure> {
    let description = repository::description(path)?;
    let mut problems = Vec::new();
    for font in &description.fonts {
        let file = folder.join(&font.filename);
        match Face::read(&file.to_string_lossy()) {
            Ok(face) => problems.extend(differences(&description, font, &face)),
            Err(failure) => problems.push(failure.message),
        }
    }
    if problems.is_empty() {
        Ok(format!(
            "{} files of {} match the description\n",
            description.fonts.len(),
            description.family_name
        ))
    } else {
        Err(Failure::disagree(&problems))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testfont::{TestFont, entry, folder};

    fn write_description(root: &Path, font: &TestFont, sha256: &str) -> std::path::PathBuf {
        let path = root.join("description.toml");
        let text = font.description(sha256)
            + &entry(
                "Other Sans",
                "maker",
                "https://example.org",
                "\"cmap\" = \"equal\"\n",
            );
        std::fs::write(&path, text).unwrap();
        path
    }

    #[test]
    fn a_description_that_equals_its_files_verifies() {
        let root = folder("verify-equal");
        let font = TestFont {
            italic: true,
            ..TestFont::default()
        };
        let sha256 = font.write(&root);
        let path = write_description(&root, &font, &sha256);
        assert_eq!(
            run(&path, &root).unwrap(),
            "1 files of Test Sans match the description\n"
        );
    }

    #[test]
    fn each_field_that_differs_is_named() {
        let root = folder("verify-differs");
        let font = TestFont::default();
        let sha256 = font.write(&root);
        let path = write_description(
            &root,
            &TestFont {
                weight: 700,
                ..TestFont::default()
            },
            &sha256,
        );
        let failure = run(&path, &root).err().unwrap();
        assert_eq!(failure.code, 1);
        assert_eq!(
            failure.message,
            "TestSans-Regular.ttf: weight is \"700\" in the description and \"400\" in the file"
        );
        std::fs::remove_file(root.join(font.file_name())).unwrap();
        assert!(
            run(&path, &root)
                .err()
                .unwrap()
                .message
                .contains("TestSans-Regular.ttf")
        );
    }
}
