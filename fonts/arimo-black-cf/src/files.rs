/// The version of the build.
pub const VERSION: &str = "5.23.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoBlackCF-Regular.ttf",
        include_bytes!("../files/ArimoBlackCF-Regular.ttf"),
        "302363ed536761fff828555a16d988cd777e0e7a2e689c952780b12228f3ea97",
    ),
];
