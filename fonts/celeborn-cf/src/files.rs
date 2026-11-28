/// The version of the build.
pub const VERSION: &str = "6.27.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CelebornCF-Regular.ttf",
        include_bytes!("../files/CelebornCF-Regular.ttf"),
        "b7d0611afcb95ee2ac96887da5219e5d6a4042e3724ba6cf6f133d1bb749c9a2",
    ),
    (
        "CelebornCF-Bold.ttf",
        include_bytes!("../files/CelebornCF-Bold.ttf"),
        "e73343b9eafe9f88cd8735c3b0e484edcebfb1454486b25ca861762c4ff4c9cb",
    ),
    (
        "CelebornCF-Italic.ttf",
        include_bytes!("../files/CelebornCF-Italic.ttf"),
        "ae0e5df88c0cf6ddcfb6d997b9e003ec5783a28d3fe8dfb65a90c1968ea5175b",
    ),
    (
        "CelebornCF-BoldItalic.ttf",
        include_bytes!("../files/CelebornCF-BoldItalic.ttf"),
        "b0993170bc03e89d36e367ef6ee94a0368467fc92f2cb437270dded27776764b",
    ),
];
