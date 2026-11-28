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
pub const VERSION: &str = "5.59.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "GelasioCF-Regular.ttf",
        bytes: include_bytes!("../files/GelasioCF-Regular.ttf"),
        sha256: "08d9e2a36408a55b0869f5253db751d946337a1b745c9914c867d05bcf3912b1",
    },
    FontFile {
        name: "GelasioCF-Bold.ttf",
        bytes: include_bytes!("../files/GelasioCF-Bold.ttf"),
        sha256: "5f7dbbd1bfe43dee8a3a5e48d375b11cc5d326a6f643c29396c2e85b0c58638c",
    },
    FontFile {
        name: "GelasioCF-Italic.ttf",
        bytes: include_bytes!("../files/GelasioCF-Italic.ttf"),
        sha256: "a89ee0916a51cd3b3185de08a64600f700cc0e0866968c56cb99de7e7decc234",
    },
    FontFile {
        name: "GelasioCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/GelasioCF-BoldItalic.ttf"),
        sha256: "a87c740d5058822bebdd314ffc2f7d902634dacc15634df2bd04a97dda0c73c0",
    },
];
