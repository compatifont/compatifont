/// The version of the build.
pub const VERSION: &str = "5.15.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ComicReliefCF-Regular.ttf",
        include_bytes!("../files/ComicReliefCF-Regular.ttf"),
        "17723fd38135f7e771822379beef8e1f5e8c2cf9f2b66b042902c1c0cd8a117c",
    ),
    (
        "ComicReliefCF-Bold.ttf",
        include_bytes!("../files/ComicReliefCF-Bold.ttf"),
        "12363999f12d0f8fd10aa8cc308f424ff056255b0ef751353a55c9422eb4a87c",
    ),
    (
        "ComicReliefCF-Italic.ttf",
        include_bytes!("../files/ComicReliefCF-Italic.ttf"),
        "ecaced546ba9aa03f921acb355642d8506c332e9ae1fcfd1f34f848ad2f7d16d",
    ),
    (
        "ComicReliefCF-BoldItalic.ttf",
        include_bytes!("../files/ComicReliefCF-BoldItalic.ttf"),
        "0717abcad77b06dcd95f85e2e4aa14d524c2c51eabd45b0721668b2dae8cfe8a",
    ),
];
