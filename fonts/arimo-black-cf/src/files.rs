/// The version of the build.
pub const VERSION: &str = "5.23.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoBlackCF-Regular.ttf",
        include_bytes!("../files/ArimoBlackCF-Regular.ttf"),
        "bb66c1995e1e72a66e870ff5ec50bf083cd90e451552f89b23e2ae18301a7f5b",
    ),
];
