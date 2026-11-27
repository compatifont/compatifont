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
        sha256: "a8b031a3bbfc2d6bb59850645e5a6e4c66fbb4f2de6335208d9f14e1296db21f",
    },
    FontFile {
        name: "ArimoCF-Bold.ttf",
        bytes: include_bytes!("../files/ArimoCF-Bold.ttf"),
        sha256: "f4d4a00de54f7c0358ce3d60e683fb4c533d675fd65ee3946e627e1f29f627eb",
    },
    FontFile {
        name: "ArimoCF-Italic.ttf",
        bytes: include_bytes!("../files/ArimoCF-Italic.ttf"),
        sha256: "8a52538e4e9668844b5dd0610ca9c9548cde83f2d994f5a90389c26ae1571ecc",
    },
    FontFile {
        name: "ArimoCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        sha256: "8aa3830029dd15f844b84274372f3c563f5d72498203166c5d18e325351fb8c6",
    },
];
