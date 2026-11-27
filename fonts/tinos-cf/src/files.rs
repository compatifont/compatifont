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
pub const VERSION: &str = "7.12.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "TinosCF-Regular.ttf",
        bytes: include_bytes!("../files/TinosCF-Regular.ttf"),
        sha256: "a3a8e4ba0234208cd85e7a9cf2e6a582f665bd6857ca319356b25e5fb3e1a6bd",
    },
    FontFile {
        name: "TinosCF-Bold.ttf",
        bytes: include_bytes!("../files/TinosCF-Bold.ttf"),
        sha256: "7e468163b65344dbf1f934d781306d122f41d3f2b4e9009163515a505f23e3b9",
    },
    FontFile {
        name: "TinosCF-Italic.ttf",
        bytes: include_bytes!("../files/TinosCF-Italic.ttf"),
        sha256: "2a0a68ddb51c405ccb285b5bb8077c6b296b7e0d7d7f6afe77f90a9132fb5788",
    },
    FontFile {
        name: "TinosCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/TinosCF-BoldItalic.ttf"),
        sha256: "1f759281a6cdcbce84a7ec9695d12d93fa6fc85dbcaca2958e90674282e50388",
    },
];
