/// The version of the build.
pub const VERSION: &str = "6.95.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CurunirCF-Regular.ttf",
        include_bytes!("../files/CurunirCF-Regular.ttf"),
        "a59ab2986afb182c85b336f2e31b1111fcdea39e528c23c588a762cd2f41f6d1",
    ),
    (
        "CurunirCF-Bold.ttf",
        include_bytes!("../files/CurunirCF-Bold.ttf"),
        "1246333c77cc8c9d85ec07eaa82df1fbe831631af4ad061a0f454f1dd842d5ec",
    ),
    (
        "CurunirCF-Italic.ttf",
        include_bytes!("../files/CurunirCF-Italic.ttf"),
        "9f440d5f8da57976c1b5c3d955e539b981df7d801bbe36a6730fa74f82edad71",
    ),
    (
        "CurunirCF-BoldItalic.ttf",
        include_bytes!("../files/CurunirCF-BoldItalic.ttf"),
        "db4f1d11bec47b5d10b8d8d7ffb2d1ac6b4e5f333301550f5c50bb12782dd070",
    ),
];
