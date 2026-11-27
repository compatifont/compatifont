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
pub const VERSION: &str = "6.27.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "CelebornCF-Regular.ttf",
        bytes: include_bytes!("../files/CelebornCF-Regular.ttf"),
        sha256: "b816af86e147ccdfd3c6125e2b3d804d11f53a9c883d68d993e4889b7cae9443",
    },
    FontFile {
        name: "CelebornCF-Bold.ttf",
        bytes: include_bytes!("../files/CelebornCF-Bold.ttf"),
        sha256: "1ac0b90fbfe6d2dbf350bdd44de7fa9b9b2e952461d65f284fe944c65ecff680",
    },
    FontFile {
        name: "CelebornCF-Italic.ttf",
        bytes: include_bytes!("../files/CelebornCF-Italic.ttf"),
        sha256: "0719899baa412a4714291441a9f4893c30c8eaa01ffdab8d1eaff2dc0a801daf",
    },
    FontFile {
        name: "CelebornCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/CelebornCF-BoldItalic.ttf"),
        sha256: "232120584cb28db3c19274a017371e130e870f0cbe627915facd2d36bde1d72b",
    },
];
