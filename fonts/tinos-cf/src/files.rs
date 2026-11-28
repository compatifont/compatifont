/// The version of the build.
pub const VERSION: &str = "7.12.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TinosCF-Regular.ttf",
        include_bytes!("../files/TinosCF-Regular.ttf"),
        "ab5926163e0338e69582457180eeeadd2e0888985bf3e8a36ea3d0a9c8c7f762",
    ),
    (
        "TinosCF-Bold.ttf",
        include_bytes!("../files/TinosCF-Bold.ttf"),
        "06f6bbec31563b645e314ba8cf0dc1abca661be76e9d4c7cb803849d260204e8",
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
