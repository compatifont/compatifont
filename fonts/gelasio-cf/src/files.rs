/// The version of the build.
pub const VERSION: &str = "5.59.1";

/// The files of the build, one for each face: the file's name in the crate's folder, its
/// bytes and their SHA-256 in lowercase hexadecimal.
pub const FILES: &[(&str, &[u8], &str)] = &[
    (
        "GelasioCF-Regular.ttf",
        include_bytes!("../files/GelasioCF-Regular.ttf"),
        "08d9e2a36408a55b0869f5253db751d946337a1b745c9914c867d05bcf3912b1",
    ),
    (
        "GelasioCF-Bold.ttf",
        include_bytes!("../files/GelasioCF-Bold.ttf"),
        "5f7dbbd1bfe43dee8a3a5e48d375b11cc5d326a6f643c29396c2e85b0c58638c",
    ),
    (
        "GelasioCF-Italic.ttf",
        include_bytes!("../files/GelasioCF-Italic.ttf"),
        "a89ee0916a51cd3b3185de08a64600f700cc0e0866968c56cb99de7e7decc234",
    ),
    (
        "GelasioCF-BoldItalic.ttf",
        include_bytes!("../files/GelasioCF-BoldItalic.ttf"),
        "a87c740d5058822bebdd314ffc2f7d902634dacc15634df2bd04a97dda0c73c0",
    ),
];
