/// The version of the build.
pub const VERSION: &str = "7.12.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TinosCF-Regular.ttf",
        include_bytes!("../files/TinosCF-Regular.ttf"),
        "c924ccae8f86c75ca3737065f31672aca106394aa521a2f55d668125ac676e53",
    ),
    (
        "TinosCF-Bold.ttf",
        include_bytes!("../files/TinosCF-Bold.ttf"),
        "461c5157c05936d67ae4f6d99b559828cca6f0230bbaa2d951467a892a4b104a",
    ),
    (
        "TinosCF-Italic.ttf",
        include_bytes!("../files/TinosCF-Italic.ttf"),
        "dede88a9a0b0d91571d706a6368d788ddc299e7a836ab04c04170ea0e4692693",
    ),
    (
        "TinosCF-BoldItalic.ttf",
        include_bytes!("../files/TinosCF-BoldItalic.ttf"),
        "35d46efece8f1a2ea29ea19c6e29cd8061c30f736226fce7f96d3820c50ad426",
    ),
];
