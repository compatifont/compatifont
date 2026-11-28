/// The version of the build.
pub const VERSION: &str = "2.40.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoNarrowCF-Regular.ttf",
        include_bytes!("../files/ArimoNarrowCF-Regular.ttf"),
        "f94e43370821f275c04607df479a4999dabb8321bbd07d34c917f8dfad41e789",
    ),
    (
        "ArimoNarrowCF-Bold.ttf",
        include_bytes!("../files/ArimoNarrowCF-Bold.ttf"),
        "8a1080929a758543d4cf94c8a075b72f19013eac10837352b1d616ece3e6f186",
    ),
    (
        "ArimoNarrowCF-Italic.ttf",
        include_bytes!("../files/ArimoNarrowCF-Italic.ttf"),
        "93e635053ac66ca7a568e6360eb45676c4804e0a6b207c8ed1476bca75b05810",
    ),
    (
        "ArimoNarrowCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoNarrowCF-BoldItalic.ttf"),
        "ea12b7e11317ea6c92cf458606fc70b3efb67689ecbc27665174790de7a79ecd",
    ),
];
