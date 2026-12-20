/// The version of the build.
pub const VERSION: &str = "7.06.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoCF-Regular.ttf",
        include_bytes!("../files/ArimoCF-Regular.ttf"),
        "54addb14807c8fdc0fa9d8cdcf3a66fec89f326621cefa96d03913ffcf93f032",
    ),
    (
        "ArimoCF-Bold.ttf",
        include_bytes!("../files/ArimoCF-Bold.ttf"),
        "1caf4913445bc8c3af37c83c749a788eb3fe8be6dd1382ee93e402d710c6f8d1",
    ),
    (
        "ArimoCF-Italic.ttf",
        include_bytes!("../files/ArimoCF-Italic.ttf"),
        "ed7c4d0feb25dbb374ddc9887ec8f2e28d0b04816b5ef585c38c7a17c98af20f",
    ),
    (
        "ArimoCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        "e46837dfddbe4a099fdd96ecfb4d94c8e18052eb7eba4de4266df658f81d1f02",
    ),
];
