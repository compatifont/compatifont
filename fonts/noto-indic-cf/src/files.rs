/// The version of the build.
pub const VERSION: &str = "1.46.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "NotoIndicCF-Regular.ttf",
        include_bytes!("../files/NotoIndicCF-Regular.ttf"),
        "7078c8b0bc681cee9146a13359dd32b3f9fe6e0cb022e6adef3917c012fcb6e7",
    ),
    (
        "NotoIndicCF-Bold.ttf",
        include_bytes!("../files/NotoIndicCF-Bold.ttf"),
        "d8fe97e5d3b52d67e062d71f2a594cf597729e244b8585c26d0031c6594411c7",
    ),
];
