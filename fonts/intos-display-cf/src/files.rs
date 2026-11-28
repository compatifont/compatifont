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
pub const VERSION: &str = "2.01.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "IntosDisplayCF-Regular.ttf",
        bytes: include_bytes!("../files/IntosDisplayCF-Regular.ttf"),
        sha256: "2b67d39d3ea13f124136dee1d58923b2b9692f8fe9efe3c17f9af05d62890b76",
    },
    FontFile {
        name: "IntosDisplayCF-Bold.ttf",
        bytes: include_bytes!("../files/IntosDisplayCF-Bold.ttf"),
        sha256: "b19b2d1d75d0e3e788231745eebd2949e1722715960e458882e21dce12ea2dfa",
    },
    FontFile {
        name: "IntosDisplayCF-Italic.ttf",
        bytes: include_bytes!("../files/IntosDisplayCF-Italic.ttf"),
        sha256: "d9ec37e7d36d9406777acb9fcc2b01ac019cc8f5d9fa3f79000660cb88fab92e",
    },
];
