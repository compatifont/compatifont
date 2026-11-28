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
        sha256: "96d3595d3cc61cd52ae03061e67dbbb86629121ca723f880b51a529510fcdfee",
    },
    FontFile {
        name: "ArimoCF-Bold.ttf",
        bytes: include_bytes!("../files/ArimoCF-Bold.ttf"),
        sha256: "c6efc100fd4e027cd0861eb13c87017d812c3b6720de3143ac05761d379d6703",
    },
    FontFile {
        name: "ArimoCF-Italic.ttf",
        bytes: include_bytes!("../files/ArimoCF-Italic.ttf"),
        sha256: "f847cc3aa337daad601bf6e2a5a28f575cce2841a508125695664fcd406db8c3",
    },
    FontFile {
        name: "ArimoCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        sha256: "6315c0e8d90bfbc90339b6006b4e3c46ab8e48c05d0e0711d5204099ae3a13e4",
    },
];
