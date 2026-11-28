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
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "CaladeaCF-Regular.ttf",
        bytes: include_bytes!("../files/CaladeaCF-Regular.ttf"),
        sha256: "45eb9fe521d9c7520cc4087a2423c580d1856536daa37eb3b75222045ddfe22a",
    },
    FontFile {
        name: "CaladeaCF-Bold.ttf",
        bytes: include_bytes!("../files/CaladeaCF-Bold.ttf"),
        sha256: "771bcdc73d33f43a618994822290c985832f897ce5e053ea5791dcf728dccd6a",
    },
    FontFile {
        name: "CaladeaCF-Italic.ttf",
        bytes: include_bytes!("../files/CaladeaCF-Italic.ttf"),
        sha256: "c1bb01f6732d7f18e3192b041ddae234448914392bbdb8442f8730c4a3c1cf14",
    },
    FontFile {
        name: "CaladeaCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/CaladeaCF-BoldItalic.ttf"),
        sha256: "20fae9afdabd50e983d8f726d55f88ab767d21431d3c01b3c7c2cf451a77557d",
    },
];
