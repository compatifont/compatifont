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
pub const VERSION: &str = "1.00.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "NotoSymbolsCF-Regular.ttf",
        bytes: include_bytes!("../files/NotoSymbolsCF-Regular.ttf"),
        sha256: "991574542352b074d60df6aa973468405bf3eeff50f5e1d779ed8bc2d16c176a",
    },
];
