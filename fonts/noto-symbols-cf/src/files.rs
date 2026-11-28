/// The version of the build.
pub const VERSION: &str = "1.00.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "NotoSymbolsCF-Regular.ttf",
        include_bytes!("../files/NotoSymbolsCF-Regular.ttf"),
        "991574542352b074d60df6aa973468405bf3eeff50f5e1d779ed8bc2d16c176a",
    ),
];
