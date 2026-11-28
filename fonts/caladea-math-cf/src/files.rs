/// The version of the build.
pub const VERSION: &str = "6.99.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CaladeaMathCF-Regular.ttf",
        include_bytes!("../files/CaladeaMathCF-Regular.ttf"),
        "e77d663692f7ea26ae0e0cec56a478d2907626f22e69255de42e5a645b5d7ac0",
    ),
];
