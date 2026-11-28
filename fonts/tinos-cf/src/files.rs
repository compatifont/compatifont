/// The version of the build.
pub const VERSION: &str = "7.12.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "TinosCF-Regular.ttf",
        include_bytes!("../files/TinosCF-Regular.ttf"),
        "c51e7af4ca59eab985ee4195a28c17a4e42b060ee64e55b11ed26a721e4de8f0",
    ),
    (
        "TinosCF-Bold.ttf",
        include_bytes!("../files/TinosCF-Bold.ttf"),
        "fd6f575460701d87ba47fc7d19261a38331f1b38b32c10d2be41bdf5de16c420",
    ),
    (
        "TinosCF-Italic.ttf",
        include_bytes!("../files/TinosCF-Italic.ttf"),
        "9202bfc2234c7bba6002f07572288ce7884d6c3a884b211f62532b6870720719",
    ),
    (
        "TinosCF-BoldItalic.ttf",
        include_bytes!("../files/TinosCF-BoldItalic.ttf"),
        "631585897cf30ad23e1fa325b4e34cf098d8902d342b72fdccd34f8aecf41ac4",
    ),
];
