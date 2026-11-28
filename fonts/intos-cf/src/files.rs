/// The version of the build.
pub const VERSION: &str = "2.01.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "IntosCF-Regular.ttf",
        include_bytes!("../files/IntosCF-Regular.ttf"),
        "dbf46881a176be9b05b747da4e8567feab1d9f4ce5f9fad305ea2a09fa3417aa",
    ),
    (
        "IntosCF-Bold.ttf",
        include_bytes!("../files/IntosCF-Bold.ttf"),
        "8f98ca7086c6535d7ceb79ae9aea3047dcb445be34a02742889271b3ca5751d1",
    ),
    (
        "IntosCF-Italic.ttf",
        include_bytes!("../files/IntosCF-Italic.ttf"),
        "e9e9d56dc88102abd3c80a78101c146960bc7ad80c7b5d5000818e15ea74d965",
    ),
    (
        "IntosCF-BoldItalic.ttf",
        include_bytes!("../files/IntosCF-BoldItalic.ttf"),
        "22e58d0606cd1c1310b59ff6ee6216e4b7c5bd373800e5ee41067ce0b6202439",
    ),
];
