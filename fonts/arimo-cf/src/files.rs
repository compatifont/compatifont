/// The version of the build.
pub const VERSION: &str = "7.06.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoCF-Regular.ttf",
        include_bytes!("../files/ArimoCF-Regular.ttf"),
        "e6c429641da6fc4fa3041ea51aa5d98e45bec2107ccd0f93d1cce8d253a4dbc2",
    ),
    (
        "ArimoCF-Bold.ttf",
        include_bytes!("../files/ArimoCF-Bold.ttf"),
        "14118d3f79413e312659c326b80b6be2ec4e92245060ef84e180a12c35097c9e",
    ),
    (
        "ArimoCF-Italic.ttf",
        include_bytes!("../files/ArimoCF-Italic.ttf"),
        "12632bf35f9a14e68d302e6ec2fd44eb3dd13978bcd54a7caaba97cb16d0b58f",
    ),
    (
        "ArimoCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        "f2887398f217f06c60ae39f0256d71b87d86df096122beb85a8a9aba4f9d4c1b",
    ),
];
