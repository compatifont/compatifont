/// The version of the build.
pub const VERSION: &str = "7.12.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TinosCF-Regular.ttf",
        include_bytes!("../files/TinosCF-Regular.ttf"),
        "a3a8e4ba0234208cd85e7a9cf2e6a582f665bd6857ca319356b25e5fb3e1a6bd",
    ),
    (
        "TinosCF-Bold.ttf",
        include_bytes!("../files/TinosCF-Bold.ttf"),
        "7e468163b65344dbf1f934d781306d122f41d3f2b4e9009163515a505f23e3b9",
    ),
    (
        "TinosCF-Italic.ttf",
        include_bytes!("../files/TinosCF-Italic.ttf"),
        "2a0a68ddb51c405ccb285b5bb8077c6b296b7e0d7d7f6afe77f90a9132fb5788",
    ),
    (
        "TinosCF-BoldItalic.ttf",
        include_bytes!("../files/TinosCF-BoldItalic.ttf"),
        "1f759281a6cdcbce84a7ec9695d12d93fa6fc85dbcaca2958e90674282e50388",
    ),
];
