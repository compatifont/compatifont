/// The version of the build.
pub const VERSION: &str = "7.06.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "ArimoCF-Regular.ttf",
        include_bytes!("../files/ArimoCF-Regular.ttf"),
        "324b53de88d0b0d75fc27b5b47fc99387eb6b09d1bc28ca2489ebf56e173f2e0",
    ),
    (
        "ArimoCF-Bold.ttf",
        include_bytes!("../files/ArimoCF-Bold.ttf"),
        "f351e36fdcc34a496d7fe762d8dbd2a01ef7ef504495895b805998dc99784b7d",
    ),
    (
        "ArimoCF-Italic.ttf",
        include_bytes!("../files/ArimoCF-Italic.ttf"),
        "50f86cf0016308343d9ff9d9fa651dfd62a0e001699c12ac2927cec0fca87392",
    ),
    (
        "ArimoCF-BoldItalic.ttf",
        include_bytes!("../files/ArimoCF-BoldItalic.ttf"),
        "f382fbd1273e57df98e5d9ef085f984e0f42e301e40b0afba6413d317585da78",
    ),
];
