/// The version of the build.
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CaladeaMathCF-Regular.ttf",
        include_bytes!("../files/CaladeaMathCF-Regular.ttf"),
        "c022e0e5cf241ba5d51fca36db2c7aea3d6b4e0bbee6b9a455d256c19fb04d1b",
    ),
];
