/// The version of the build.
pub const VERSION: &str = "6.27.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "CelebornCF-Regular.ttf",
        include_bytes!("../files/CelebornCF-Regular.ttf"),
        "2c3d1c4ab5432c44336fc65c68301af2ff7c0a062a3ce3a47a8412f999d8e6fb",
    ),
    (
        "CelebornCF-Bold.ttf",
        include_bytes!("../files/CelebornCF-Bold.ttf"),
        "b9ebb41c64caa1d8f1d7839d70aad0a443352c081cc9c562f8ef63fa84cd6637",
    ),
    (
        "CelebornCF-Italic.ttf",
        include_bytes!("../files/CelebornCF-Italic.ttf"),
        "11109332fb8ec52847eec1f902b6d1d81dae6c4a35cf4360e926d59659e8b764",
    ),
    (
        "CelebornCF-BoldItalic.ttf",
        include_bytes!("../files/CelebornCF-BoldItalic.ttf"),
        "f83bf3a4475cf20b44b1a761f08e3cd5e33c5149ce7287e1354a62f0365fc11d",
    ),
];
