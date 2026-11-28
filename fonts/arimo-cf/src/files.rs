/// The version of the build.
pub const VERSION: &str = "7.06.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoCF-Regular.ttf",
        include_bytes!("../files/ArimoCF-Regular.ttf"),
        "09c491cd3ed9b637a4509045a899c4f39cf3c195e00c84a16016d27d1c89c4e6",
    ),
    (
        "ArimoCF-Bold.ttf",
        include_bytes!("../files/ArimoCF-Bold.ttf"),
        "0b9e2cb9bb76b9552590426e333bedf0e5846ca3815ae9dbdaee41d7eb93629f",
    ),
    (
        "ArimoCF-Italic.ttf",
        include_bytes!("../files/ArimoCF-Italic.ttf"),
        "04c994f1a463f6e6a73b7cb94a4a10573ae27c04b1f545c05ef104514a09947c",
    ),
    (
        "ArimoCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        "34dbab7af8cabe47494c290b85e69dea6b210658901486ca471b11295801af0b",
    ),
];
