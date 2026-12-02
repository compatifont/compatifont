/// The version of the build.
pub const VERSION: &str = "5.23.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoBlackCF-Regular.ttf",
        include_bytes!("../files/ArimoBlackCF-Regular.ttf"),
        "8b7834575bd3f4b484a035ba2359444ffe63ad2c5c82158a2b574fb394d01d11",
    ),
];
