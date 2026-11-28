/// A font file of the family.
#[derive(Clone, Copy, Debug)]
pub struct FontFile {
    /// The file's name in the crate's folder.
    pub name: &'static str,
    /// The file's bytes.
    pub bytes: &'static [u8],
    /// The SHA-256 of the bytes, in lowercase hexadecimal.
    pub sha256: &'static str,
}

/// The version of the build.
pub const VERSION: &str = "7.06.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "ArimoCF-Regular.ttf",
        bytes: include_bytes!("../files/ArimoCF-Regular.ttf"),
        sha256: "455018ee266b43488897c07e9715ebb23ce45a6054df6ce65e89919540c0fa87",
    },
    FontFile {
        name: "ArimoCF-Bold.ttf",
        bytes: include_bytes!("../files/ArimoCF-Bold.ttf"),
        sha256: "13683147dca490948febe71a7b8fc494c0832a59281307bba65fd4aaaabe5762",
    },
    FontFile {
        name: "ArimoCF-Italic.ttf",
        bytes: include_bytes!("../files/ArimoCF-Italic.ttf"),
        sha256: "240863854b6266daf5bb9efdf32527907b73157a22d5acc6097663828bac320d",
    },
    FontFile {
        name: "ArimoCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        sha256: "d672e4430df584aeedc1b8b9bbe8b7b49f42ac3aba394ed069cbc6f91ab4655f",
    },
];
