/// The version of the build.
pub const VERSION: &str = "7.12.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TinosCF-Regular.ttf",
        include_bytes!("../files/TinosCF-Regular.ttf"),
        "414bf33f4d7ba97910b238640e6e1b9269f46a3041d2cb79b94d8489e6729fbf",
    ),
    (
        "TinosCF-Bold.ttf",
        include_bytes!("../files/TinosCF-Bold.ttf"),
        "15e736b489c1c8beac1e4a8d15e6bb4a5f6aa174cd4ff9d1f3b4ae9c6b94f8ad",
    ),
    (
        "TinosCF-Italic.ttf",
        include_bytes!("../files/TinosCF-Italic.ttf"),
        "120e0a775a9289bd5a067d3d6c319c3bdac795547bbf5a7854a9e263f26b642f",
    ),
    (
        "TinosCF-BoldItalic.ttf",
        include_bytes!("../files/TinosCF-BoldItalic.ttf"),
        "2568fe07da021df527946b838811254db22fb5e393ceb7011e5c926dc395d702",
    ),
];
