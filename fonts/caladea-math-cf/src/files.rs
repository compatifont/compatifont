/// The version of the build.
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CaladeaMathCF-Regular.ttf",
        include_bytes!("../files/CaladeaMathCF-Regular.ttf"),
        "8bb565a3f35dfc98298196c17027e05899921656c57628f3d8766923282bc4ec",
    ),
];
