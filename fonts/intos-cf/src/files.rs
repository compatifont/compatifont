/// The version of the build.
pub const VERSION: &str = "2.01.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "IntosCF-Regular.ttf",
        include_bytes!("../files/IntosCF-Regular.ttf"),
        "9680d99ae0b06c63bde5b54b3681ef836be58f91f0473023568c637bea9ca0f4",
    ),
    (
        "IntosCF-Bold.ttf",
        include_bytes!("../files/IntosCF-Bold.ttf"),
        "9192862a0a59906ad7b04f68f252a902a854a14706c933a302d509e801582792",
    ),
    (
        "IntosCF-Italic.ttf",
        include_bytes!("../files/IntosCF-Italic.ttf"),
        "9cd4def6e567c196936fc98785f0247ed4130852642106672eaee4328fe80c6a",
    ),
    (
        "IntosCF-BoldItalic.ttf",
        include_bytes!("../files/IntosCF-BoldItalic.ttf"),
        "199a56acb41562cf22bd02642a6dfef3550bd7ee4fb807a7929a8ea551914458",
    ),
];
