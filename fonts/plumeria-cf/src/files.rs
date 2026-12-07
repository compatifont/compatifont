/// The version of the build.
pub const VERSION: &str = "6.00.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "PlumeriaCF-Regular.ttf",
        include_bytes!("../files/PlumeriaCF-Regular.ttf"),
        "8b88471d7bac4baba5f3475cb187e3f0cbd35fb7cd7649adf6dd842f089591f2",
    ),
    (
        "PlumeriaCF-Bold.ttf",
        include_bytes!("../files/PlumeriaCF-Bold.ttf"),
        "b8698e0ce3c0b7fbfc55861f7828c2f2f7d7da8dd041816393f0458aceaa2c63",
    ),
];
