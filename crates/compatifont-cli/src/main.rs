//! The `compatifont` command: validates descriptions and checks, verifies a description
//! against its font files, compares a described font with a matched font item by item, and
//! writes fontconfig aliases.

mod check;
mod face;
mod ink;
mod measure;
mod raw;
mod repository;
#[cfg(test)]
mod testfont;
mod verify;

use std::path::PathBuf;
use std::process::ExitCode;

use clap::{Parser, Subcommand, ValueEnum};

/// Why a command failed, with the exit code that says so.
#[derive(Debug)]
pub struct Failure {
    message: String,
    code: u8,
}

impl Failure {
    /// A file or a font that cannot be read, or a description or check that breaks the
    /// format: exit code 2.
    #[must_use]
    pub fn input(message: impl Into<String>) -> Self {
        Self {
            message: message.into(),
            code: 2,
        }
    }

    /// Arguments that do not fit together: exit code 2.
    #[must_use]
    pub fn usage(message: impl Into<String>) -> Self {
        Self {
            message: message.into(),
            code: 2,
        }
    }

    /// Files that disagree with a description or a check: exit code 1.
    #[must_use]
    pub fn disagree(messages: &[String]) -> Self {
        Self {
            message: messages.join("\n"),
            code: 1,
        }
    }
}

#[derive(Parser)]
#[command(
    name = "compatifont",
    version,
    about = "Fonts that declare which other fonts they can replace, and in which ways"
)]
struct Arguments {
    #[command(subcommand)]
    command: Command,
}

#[derive(Subcommand)]
enum Command {
    /// Reads every description in ROOT/fonts and every check in ROOT/checks, and checks that
    /// each entry with basis "check" lists exactly the results of its check.
    Validate {
        /// The folder that holds `fonts` and `checks`.
        #[arg(default_value = ".")]
        root: PathBuf,
    },
    /// Checks that the font files in FOLDER have the names, version, weight, style and
    /// SHA-256 that the description gives.
    Verify {
        /// The description.
        description: PathBuf,
        /// The folder of the described font's files.
        folder: PathBuf,
    },
    /// Compares the described font with a matched font item by item, writes the check, and
    /// prints the results as a `[compatible_with.items]` table.
    Check(check::Request),
    /// Prints the level and the `[[compatible_with]]` entry of a check, for the characters of
    /// some scripts when `--scripts` names them.
    Entry {
        /// The check.
        check: PathBuf,
        /// ISO 15924 script codes, such as `Latn,Cyrl`, that limit the results of the
        /// character items to those scripts' characters.
        #[arg(long, value_delimiter = ',')]
        scripts: Option<Vec<compatifont::Script>>,
    },
    /// Writes the aliases of every description in ROOT/fonts for another program.
    Export {
        /// The form to write.
        #[arg(value_enum)]
        form: ExportForm,
        /// The lowest level that a described font must reach to be offered.
        #[arg(long, value_enum, default_value_t = LevelArgument::Widths)]
        level: LevelArgument,
        /// The folder that holds `fonts`.
        #[arg(default_value = ".")]
        root: PathBuf,
    },
}

#[derive(Clone, Copy, ValueEnum)]
enum ExportForm {
    /// A fontconfig configuration of `<alias binding="same">` elements.
    Fontconfig,
}

#[derive(Clone, Copy, ValueEnum)]
enum LevelArgument {
    Widths,
    Layout,
}

fn run(arguments: Arguments) -> Result<String, Failure> {
    match arguments.command {
        Command::Validate { root } => repository::validate(&root),
        Command::Verify {
            description,
            folder,
        } => verify::run(&description, &folder),
        Command::Check(request) => check::run(&request),
        Command::Entry { check, scripts } => {
            let text = std::fs::read_to_string(&check)
                .map_err(|error| Failure::input(format!("{}: {error}", check.display())))?;
            let read = compatifont::Check::from_toml(&text)
                .map_err(|error| Failure::input(format!("{}: {error}", check.display())))?;
            Ok(check::entry(
                &read,
                &check.to_string_lossy(),
                scripts.as_deref(),
            ))
        }
        Command::Export {
            form: ExportForm::Fontconfig,
            level,
            root,
        } => {
            let level = match level {
                LevelArgument::Widths => compatifont::Level::Widths,
                LevelArgument::Layout => compatifont::Level::Layout,
            };
            let descriptions = repository::descriptions(&root)?;
            Ok(compatifont::fontconfig(
                &descriptions.into_iter().map(|(_, d)| d).collect::<Vec<_>>(),
                level,
            ))
        }
    }
}

fn main() -> ExitCode {
    match run(Arguments::parse()) {
        Ok(output) => {
            print!("{output}");
            ExitCode::SUCCESS
        }
        Err(failure) => {
            eprintln!("compatifont: {}", failure.message);
            ExitCode::from(failure.code)
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::testfont::{TestFont, entry, folder};

    fn run_with(arguments: &[&str]) -> Result<String, Failure> {
        run(Arguments::try_parse_from(
            std::iter::once("compatifont").chain(arguments.iter().copied()),
        )
        .unwrap())
    }

    #[test]
    fn the_commands_run_on_a_repository() {
        let root = folder("main");
        std::fs::create_dir_all(root.join("fonts/test-sans")).unwrap();
        let font = TestFont::default();
        let sha256 = font.write(&root);
        let description = font.description(&sha256)
            + &entry(
                "Other Sans",
                "maker",
                "https://example.org",
                "\"hmtx.advanceWidth\" = \"equal\"\n",
            );
        let path = root.join("fonts/test-sans/compatifont.toml");
        std::fs::write(&path, description).unwrap();
        let root_text = root.to_string_lossy().into_owned();
        let path_text = path.to_string_lossy().into_owned();
        assert!(
            run_with(&["validate", &root_text])
                .unwrap()
                .starts_with("1 descriptions")
        );
        assert!(
            run_with(&["verify", &path_text, &root_text])
                .unwrap()
                .starts_with("1 files")
        );
        let fontconfig = run_with(&["export", "fontconfig", &root_text]).unwrap();
        assert!(
            fontconfig.contains("<family>Other Sans</family>"),
            "{fontconfig}"
        );
        let layout = run_with(&["export", "fontconfig", "--level", "layout", &root_text]).unwrap();
        assert!(!layout.contains("Other Sans"), "{layout}");
        assert_eq!(
            run_with(&["verify", "missing.toml", &root_text])
                .err()
                .unwrap()
                .code,
            2
        );
    }

    #[test]
    fn failures_carry_their_exit_code() {
        assert_eq!(Failure::input("x").code, 2);
        assert_eq!(Failure::usage("x").code, 2);
        let failure = Failure::disagree(&["a".to_owned(), "b".to_owned()]);
        assert_eq!((failure.code, failure.message.as_str()), (1, "a\nb"));
    }
}
