/// The version of the build.
pub const VERSION: &str = "2.01.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "IntosDisplayCF-Regular.ttf",
        include_bytes!("../files/IntosDisplayCF-Regular.ttf"),
        "598cc0205ff2ea0458089cd370e29542e3c1c454b0104d5873559a5d5c7c9d89",
    ),
    (
        "IntosDisplayCF-Bold.ttf",
        include_bytes!("../files/IntosDisplayCF-Bold.ttf"),
        "8d33ad67d974255ddd99073ee0688d00f63a27a4b06e1c649dddbe2095a75af8",
    ),
    (
        "IntosDisplayCF-Italic.ttf",
        include_bytes!("../files/IntosDisplayCF-Italic.ttf"),
        "c003595a747db48a0b85752a611e4550734f4a8e0f1deb93f316427b5bd86ac6",
    ),
];
