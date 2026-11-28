/// The version of the build.
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CaladeaMathCF-Regular.ttf",
        include_bytes!("../files/CaladeaMathCF-Regular.ttf"),
        "552133b1bef94ac404a4fb7593bc5843064faa9e82fbaf6b7125ea48c04a337a",
    ),
];
