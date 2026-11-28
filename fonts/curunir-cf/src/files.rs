/// The version of the build.
pub const VERSION: &str = "6.95.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CurunirCF-Regular.ttf",
        include_bytes!("../files/CurunirCF-Regular.ttf"),
        "c06912d35acbf0b21391d7db8b0ff55aa83766c5b3fea496de89cf6372e28097",
    ),
    (
        "CurunirCF-Bold.ttf",
        include_bytes!("../files/CurunirCF-Bold.ttf"),
        "df8f3e4f89bfb8253f4acf99d83192025b1b86f28d5d9633484e0ad5fda2e351",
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
