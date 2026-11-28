/// The version of the build.
pub const VERSION: &str = "2.40.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoNarrowCF-Regular.ttf",
        include_bytes!("../files/ArimoNarrowCF-Regular.ttf"),
        "36f83da3d43d3f37930bd7e3b63352ba66823e94b78e66d9cfd1068e4b559245",
    ),
    (
        "ArimoNarrowCF-Bold.ttf",
        include_bytes!("../files/ArimoNarrowCF-Bold.ttf"),
        "29a54be77147fc2abd07bc38a403964910d399b379afacba21806e548ce1f173",
    ),
    (
        "ArimoNarrowCF-Italic.ttf",
        include_bytes!("../files/ArimoNarrowCF-Italic.ttf"),
        "07c4de27e8204a6ba149daf62a17f75f609c9676e011296e7ff2b1dae4dfd899",
    ),
    (
        "ArimoNarrowCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoNarrowCF-BoldItalic.ttf"),
        "722f0b585f4681839663a7b20ffb757b15cd5c900ecc5895876ad7de8ff5aebb",
    ),
];
