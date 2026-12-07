/// The version of the build.
pub const VERSION: &str = "6.00.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "PlumeriaCF-Regular.ttf",
        include_bytes!("../files/PlumeriaCF-Regular.ttf"),
        "7a7f6fcd25a6557e52da8037907d5be345df1ea088f87565f38fcda531cb1c84",
    ),
    (
        "PlumeriaCF-Bold.ttf",
        include_bytes!("../files/PlumeriaCF-Bold.ttf"),
        "494e9b94901facf2c09f9688534d0fde4ab315a01c752abae193f3d039ec67f6",
    ),
];
