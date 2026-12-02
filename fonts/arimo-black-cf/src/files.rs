/// The version of the build.
pub const VERSION: &str = "5.23.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoBlackCF-Regular.ttf",
        include_bytes!("../files/ArimoBlackCF-Regular.ttf"),
        "518c1d57e38fee75e3d9c53dd8c00b9aab059741ce37639262fb80c29fd43ae2",
    ),
];
