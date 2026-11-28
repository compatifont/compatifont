/// The version of the build.
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CaladeaMathCF-Regular.ttf",
        include_bytes!("../files/CaladeaMathCF-Regular.ttf"),
        "a9d1eb782e9c9bee083d46900a9e4d2bc2c0458a644225d6ca6c269680561e7c",
    ),
];
