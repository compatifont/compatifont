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
pub const VERSION: &str = "6.95.1";

/// The files of the build, one for each face.
pub const FILES: &[FontFile] = &[
    FontFile {
        name: "CurunirCF-Regular.ttf",
        bytes: include_bytes!("../files/CurunirCF-Regular.ttf"),
        sha256: "45e76ea552ee3df7009e8a50e59a16ed3e5634ac5697d0662497225308a9cfae",
    },
    FontFile {
        name: "CurunirCF-Bold.ttf",
        bytes: include_bytes!("../files/CurunirCF-Bold.ttf"),
        sha256: "31aeff6eb44c2c1361bfb55fff01c3ac1f50fbbe1308a9f02a2cc2e39f59b183",
    },
    FontFile {
        name: "CurunirCF-Italic.ttf",
        bytes: include_bytes!("../files/CurunirCF-Italic.ttf"),
        sha256: "f9aff8692ca26f9c03bf6dfecea0bf9dddd96902c817af842ddad0510d8abea5",
    },
    FontFile {
        name: "CurunirCF-BoldItalic.ttf",
        bytes: include_bytes!("../files/CurunirCF-BoldItalic.ttf"),
        sha256: "3e28c9d51f24718e958dc8e46189b27bff1654267f5fcf3fe5f8fe8e9ba6c262",
    },
];
