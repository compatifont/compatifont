//! Compatifont is a format for a font to declare that it can replace another font, and in which
//! ways. This crate reads and checks the format's two kinds of files, descriptions and checks,
//! computes levels, chooses a font for a requested family, and writes fontconfig aliases.
//!
//! The crate reads no files and parses no fonts, so it also runs in a browser. The
//! `compatifont` command (crate `compatifont-cli`) reads the files and measures fonts. Its
//! features: `toml` (on by default), the TOML reader and writer; `known`, the descriptions of
//! the repository's folder `fonts` compiled in ([`known`]). Without `toml`, a program reads a
//! description with serde in another form and checks it with [`Description::checked`].
//!
//! ```
//! # #[cfg(feature = "toml")]
//! # {
//! let text = r#"
//! format = 1
//! family_name = "Carlito"
//! version = "1.104"
//!
//! [[fonts]]
//! filename = "Carlito-Regular.ttf"
//! subfamily_name = "Regular"
//! full_name = "Carlito Regular"
//! post_script_name = "Carlito-Regular"
//! weight = 400
//! style = "normal"
//! sha256 = "f6418f708baede9789daef5d458c0f53d2a888af9820e8062934e504fedc6595"
//!
//! [[compatible_with]]
//! family_name = "Calibri"
//! basis = "maker"
//! reference = "https://github.com/googlefonts/carlito"
//! subfamilies = { Regular = "Regular" }
//!
//! [compatible_with.items]
//! "hmtx.advanceWidth" = "equal"
//! "#;
//! let description = compatifont::Description::from_toml(text)?;
//! let chosen = compatifont::choose(std::slice::from_ref(&description), "Calibri", None);
//! assert_eq!(chosen[0].description.family_name, "Carlito");
//! assert_eq!(chosen[0].level, Some(compatifont::Level::Widths));
//! # }
//! # Ok::<(), compatifont::Error>(())
//! ```

mod check;
mod choose;
mod description;
mod error;
mod fontconfig;
mod item;
mod item_result;
#[cfg(feature = "known")]
mod known;
mod not_covered;
mod script;

pub use check::{Check, CheckedFamily, CheckedFont, CheckedItem};
pub use choose::{Candidate, choose};
pub use description::{Basis, CompatibleWith, Description, FontFile, Sha256, Style};
pub use error::Error;
pub use fontconfig::fontconfig;
pub use item::{Group, Item};
pub use item_result::{ItemResult, Level, items_block};
#[cfg(feature = "known")]
pub use known::known;
pub use not_covered::{Characters, NotCovered};
pub use script::Script;

/// The version of the format that this crate reads and writes, the value of every file's
/// `format` key.
pub const FORMAT: u32 = 1;
