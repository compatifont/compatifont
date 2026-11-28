/// The version of the build.
pub const VERSION: &str = "5.71.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "SindarCF-Regular.ttf",
        include_bytes!("../files/SindarCF-Regular.ttf"),
        "3fb9aa085541c66aa6ec262dfe25452f4f5c7ab8d052759679852de9ad6c7f1e",
    ),
    (
        "SindarCF-Bold.ttf",
        include_bytes!("../files/SindarCF-Bold.ttf"),
        "8b38baa7afad021fd6c31d9ce2bd0ab444929922f7d8f6207a2b5d73f3c29aa8",
    ),
    (
        "SindarCF-Italic.ttf",
        include_bytes!("../files/SindarCF-Italic.ttf"),
        "d150eb1c2e9c53fb74787d096538e971f5f484160606e5c53e4f60d7b2d3687f",
    ),
    (
        "SindarCF-BoldItalic.ttf",
        include_bytes!("../files/SindarCF-BoldItalic.ttf"),
        "db9e6c990657d9a990b489f9ef5b707fe3af1cf4b68863853dc408798c4e2bc1",
    ),
];
