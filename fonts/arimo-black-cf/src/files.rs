/// The version of the build.
pub const VERSION: &str = "5.23.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoBlackCF-Regular.ttf",
        include_bytes!("../files/ArimoBlackCF-Regular.ttf"),
        "08bab83ac654dd56697b44ea9dd88f0c5db712c752938dbd8e86af4aa75761bb",
    ),
];
