/// The version of the build.
pub const VERSION: &str = "1.46.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "NotoIndicCF-Regular.ttf",
        include_bytes!("../files/NotoIndicCF-Regular.ttf"),
        "b9857d8fff061a98bd87a031bebf0e186cd0f1da755583b17e16d8d258d36e28",
    ),
    (
        "NotoIndicCF-Bold.ttf",
        include_bytes!("../files/NotoIndicCF-Bold.ttf"),
        "b11ec57a3318f0d2ec71ce1b4b6d3d02eaa8a5ed1cdcee1b89a68e6e3f610283",
    ),
];
