/// The version of the build.
pub const VERSION: &str = "5.33.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "DejaVuSansCF-Regular.ttf",
        include_bytes!("../files/DejaVuSansCF-Regular.ttf"),
        "c4152295fbc5fc1cb69c971510f8110668a35c487503afb41d670c1149bbacd4",
    ),
    (
        "DejaVuSansCF-Bold.ttf",
        include_bytes!("../files/DejaVuSansCF-Bold.ttf"),
        "7eb458c35816df166e2cfa3d791d4676b3c63222e6472970838f18d510b7e5ff",
    ),
    (
        "DejaVuSansCF-Italic.ttf",
        include_bytes!("../files/DejaVuSansCF-Italic.ttf"),
        "9a42ac115ecb1a4bf7308e746875ff7b7b6f5795d5d3c41c62e3384b44b48bdb",
    ),
    (
        "DejaVuSansCF-BoldItalic.ttf",
        include_bytes!("../files/DejaVuSansCF-BoldItalic.ttf"),
        "34d32d009596ef82b8f896e5b6b6ccfc3f5912fe00996d31e4ba22e261b941af",
    ),
];
