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
        sha256: "402f0c5a3d8a304193e9294aa892378a15d48ac86ccfb78ae82be253de0a4258",
    },
    FontFile {
        name: "CelebornCF-Bold.ttf",
        bytes: include_bytes!("../files/CelebornCF-Bold.ttf"),
        sha256: "45355baa335261814a21e8b6d2daa2c8b008e008ef5d707c3c9dfaa3e7958dba",
    },
    FontFile {
        name: "CelebornCF-Italic.ttf",
        bytes: include_bytes!("../files/CelebornCF-Italic.ttf"),
        sha256: "11109332fb8ec52847eec1f902b6d1d81dae6c4a35cf4360e926d59659e8b764",
    },
    FontFile {
        name: "CelebornCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/CelebornCF-BoldItalic.ttf"),
        sha256: "f83bf3a4475cf20b44b1a761f08e3cd5e33c5149ce7287e1354a62f0365fc11d",
    },
];
