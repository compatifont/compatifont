/// The version of the build.
pub const VERSION: &str = "5.59.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "GelasioCF-Regular.ttf",
        include_bytes!("../files/GelasioCF-Regular.ttf"),
        "bafea24f8680420101c0352d309795e2c10961a3460e1ca5cf4e813821a60f5b",
    ),
    (
        "GelasioCF-Bold.ttf",
        include_bytes!("../files/GelasioCF-Bold.ttf"),
        "acbf33dff5387c6fedd212267644b4b9c722a64d0185a540d31d74962b288c66",
    ),
    (
        "GelasioCF-Italic.ttf",
        include_bytes!("../files/GelasioCF-Italic.ttf"),
        "6a8f9a607bee04f8948ae5005d05cc9d015e05fb1f771f0498ad5dfebea00857",
    ),
    (
        "GelasioCF-BoldItalic.ttf",
        include_bytes!("../files/GelasioCF-BoldItalic.ttf"),
        "89b69c1324fd0d4c4b17c65dc36a73066fa9a6776a50f41cc22c21fb6d2db327",
    ),
];
