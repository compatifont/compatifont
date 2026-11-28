/// The version of the build.
pub const VERSION: &str = "6.95.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CurunirCF-Regular.ttf",
        include_bytes!("../files/CurunirCF-Regular.ttf"),
        "38b1e9a4a97eb9b4d8d55088327e6de85ed887dd8d089be8be496158286dd199",
    ),
    (
        "CurunirCF-Bold.ttf",
        include_bytes!("../files/CurunirCF-Bold.ttf"),
        "a96c017a61fe63ae508f2f25fc878d68c8f885fd4513b428810cff5ea0332f81",
    ),
    (
        "CurunirCF-Italic.ttf",
        include_bytes!("../files/CurunirCF-Italic.ttf"),
        "f6b3db97ad879d69b7f7d577edc500abc4162da3f5731fd1a72905d4d13c1147",
    ),
    (
        "CurunirCF-BoldItalic.ttf",
        include_bytes!("../files/CurunirCF-BoldItalic.ttf"),
        "6bdedc3ca31d94162b23c2cb5dbd410498289a5d8c39e0f7eab6bd7158896280",
    ),
];
