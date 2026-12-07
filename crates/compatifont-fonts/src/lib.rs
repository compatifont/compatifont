//! The open fonts of Compatifont: families with the layout of another font, and a family for the
//! symbols of symbol fonts, compiled into the program, each behind its own feature (`arimo-cf`,
//! `arimo-black-cf`, `arimo-narrow-cf`, `tinos-cf`, `celeborn-cf`, `caladea-cf`,
//! `caladea-math-cf`, `intos-cf`, `intos-display-cf`, `curunir-cf`, `gelasio-cf`, `sindar-cf`,
//! `comic-relief-cf`, `tulkas-cf`, `plumeria-cf`, `noto-indic-cf`, `noto-symbols-cf`), with their descriptions in the
//! Compatifont format.

/// An open font: a family compiled into the program that carries the layout of another family,
/// or stands in for other families by a map of their characters.
#[derive(Clone, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct OpenFont {
    /// The family's description in the Compatifont format, as TOML: the family name, the
    /// build's version and files, and the families whose layout it carries, if any.
    pub description: &'static str,
    /// The version of the build, such as "7.06.1".
    pub version: &'static str,
    /// The font files, one for each face.
    pub files: Vec<FontFile>,
}

/// A font file of an open font.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[non_exhaustive]
pub struct FontFile {
    /// The file's name, such as "ArimoCF-Regular.ttf".
    pub name: &'static str,
    /// The file's bytes.
    pub bytes: &'static [u8],
    /// The SHA-256 of the bytes, in lowercase hexadecimal.
    pub sha256: &'static str,
}

impl FontFile {
    /// The file `name` with `bytes` and their SHA-256 `sha256`.
    #[must_use]
    pub const fn new(name: &'static str, bytes: &'static [u8], sha256: &'static str) -> Self {
        Self {
            name,
            bytes,
            sha256,
        }
    }
}

impl OpenFont {
    /// The font with `description`, `version` and `files`.
    #[must_use]
    pub const fn new(
        description: &'static str,
        version: &'static str,
        files: Vec<FontFile>,
    ) -> Self {
        Self {
            description,
            version,
            files,
        }
    }

    /// Every open font of this build: the families whose features are on.
    #[must_use]
    pub fn all() -> Vec<Self> {
        vec![
            #[cfg(feature = "arimo-cf")]
            open_font!(compatifont_arimo_cf),
            #[cfg(feature = "arimo-black-cf")]
            open_font!(compatifont_arimo_black_cf),
            #[cfg(feature = "arimo-narrow-cf")]
            open_font!(compatifont_arimo_narrow_cf),
            #[cfg(feature = "tinos-cf")]
            open_font!(compatifont_tinos_cf),
            #[cfg(feature = "celeborn-cf")]
            open_font!(compatifont_celeborn_cf),
            #[cfg(feature = "caladea-cf")]
            open_font!(compatifont_caladea_cf),
            #[cfg(feature = "caladea-math-cf")]
            open_font!(compatifont_caladea_math_cf),
            #[cfg(feature = "intos-cf")]
            open_font!(compatifont_intos_cf),
            #[cfg(feature = "intos-display-cf")]
            open_font!(compatifont_intos_display_cf),
            #[cfg(feature = "curunir-cf")]
            open_font!(compatifont_curunir_cf),
            #[cfg(feature = "gelasio-cf")]
            open_font!(compatifont_gelasio_cf),
            #[cfg(feature = "sindar-cf")]
            open_font!(compatifont_sindar_cf),
            #[cfg(feature = "comic-relief-cf")]
            open_font!(compatifont_comic_relief_cf),
            #[cfg(feature = "tulkas-cf")]
            open_font!(compatifont_tulkas_cf),
            #[cfg(feature = "plumeria-cf")]
            open_font!(compatifont_plumeria_cf),
            #[cfg(feature = "noto-indic-cf")]
            open_font!(compatifont_noto_indic_cf),
            #[cfg(feature = "noto-symbols-cf")]
            open_font!(compatifont_noto_symbols_cf),
        ]
    }
}

/// The open font of a font crate, which gives the same constants for each family.
#[cfg(any(
    feature = "arimo-cf",
    feature = "arimo-black-cf",
    feature = "arimo-narrow-cf",
    feature = "tinos-cf",
    feature = "celeborn-cf",
    feature = "caladea-cf",
    feature = "caladea-math-cf",
    feature = "intos-cf",
    feature = "intos-display-cf",
    feature = "curunir-cf",
    feature = "gelasio-cf",
    feature = "sindar-cf",
    feature = "comic-relief-cf",
    feature = "tulkas-cf",
    feature = "plumeria-cf",
    feature = "noto-indic-cf",
    feature = "noto-symbols-cf"
))]
macro_rules! open_font {
    ($font:ident) => {
        OpenFont::new(
            $font::DESCRIPTION,
            $font::VERSION,
            ($font::FILES.iter())
                .map(|&(name, bytes, sha256)| FontFile::new(name, bytes, sha256))
                .collect(),
        )
    };
}
#[cfg(any(
    feature = "arimo-cf",
    feature = "arimo-black-cf",
    feature = "arimo-narrow-cf",
    feature = "tinos-cf",
    feature = "celeborn-cf",
    feature = "caladea-cf",
    feature = "caladea-math-cf",
    feature = "intos-cf",
    feature = "intos-display-cf",
    feature = "curunir-cf",
    feature = "gelasio-cf",
    feature = "sindar-cf",
    feature = "comic-relief-cf",
    feature = "tulkas-cf",
    feature = "plumeria-cf",
    feature = "noto-indic-cf",
    feature = "noto-symbols-cf"
))]
use open_font;

#[cfg(test)]
mod tests;
