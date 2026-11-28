/// The version of the build.
pub const VERSION: &str = "2.40.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoNarrowCF-Regular.ttf",
        include_bytes!("../files/ArimoNarrowCF-Regular.ttf"),
        "f877f0fe04709e0f7dcc166e495f32567644b24c4096a678610915ff7c199be8",
    ),
    (
        "ArimoNarrowCF-Bold.ttf",
        include_bytes!("../files/ArimoNarrowCF-Bold.ttf"),
        "e000454b68a99a27756cb3aea449d92894b7ebfa41e6f5efc091354e28c4fe22",
    ),
    (
        "ArimoNarrowCF-Italic.ttf",
        include_bytes!("../files/ArimoNarrowCF-Italic.ttf"),
        "03800c2957490ebbf9a1ffda79da757c5a5128c578e6bdb851ebb135009cb7c9",
    ),
    (
        "ArimoNarrowCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoNarrowCF-BoldItalic.ttf"),
        "481342ca70b7a920bf653deecaca775ec175f21ec4d5afcc64c54e3509b78e6e",
    ),
];
