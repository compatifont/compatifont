/// The version of the build.
pub const VERSION: &str = "7.12.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TinosCF-Regular.ttf",
        include_bytes!("../files/TinosCF-Regular.ttf"),
        "675e7c0d817a649cb422ed07de489f302a494167d5f77b22a9f578e4456a3e76",
    ),
    (
        "TinosCF-Bold.ttf",
        include_bytes!("../files/TinosCF-Bold.ttf"),
        "de816bda6dafa4d99f4ffbe5092c5297947d16c4bc95fc5aa96691d23bdecbc6",
    ),
    (
        "TinosCF-Italic.ttf",
        include_bytes!("../files/TinosCF-Italic.ttf"),
        "9b2ce5ffb12c19b3dceafe5b3c75d0b533426045d5472c85b9ca7675408864dd",
    ),
    (
        "TinosCF-BoldItalic.ttf",
        include_bytes!("../files/TinosCF-BoldItalic.ttf"),
        "3c3dfa7d9708cf7b75588d230a4713c773450ecab3d774fc991347cef972abea",
    ),
];
